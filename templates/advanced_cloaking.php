<?php
/**
 * Advanced SEO Cloaking System
 * 
 * Multi-layer bot detection with anti-fingerprinting measures
 * Combines User-Agent, IP ranges, behavioral analysis, and timing patterns
 */

// Configuration - will be replaced during deployment
$SMARTLINK_URL = '{smartlink_url}';
$DEBUG_MODE = false; // Set to true for testing only

// Advanced bot detection class
class SmartCloaking {
    private $botPatterns = [
        // Major search engines
        'googlebot', 'bingbot', 'slurp', 'duckduckbot', 'baiduspider', 'yandexbot',
        // Social media crawlers
        'facebookexternalhit', 'twitterbot', 'linkedinbot', 'whatsapp', 'telegrambot',
        // Other legitimate crawlers
        'applebot', 'ia_archiver', 'archive.org_bot', 'semrushbot', 'ahrefsbot',
        'mj12bot', 'dotbot', 'rogerbot', 'exabot', 'facebot', 'developers.google.com',
        // Monitoring services
        'uptimerobot', 'pingdom', 'gtmetrix', 'pagespeed', 'lighthouse',
        // SEO tools
        'screaming frog', 'sitebulb', 'deepcrawl', 'oncrawl'
    ];
    
    private $botIpRanges = [
        // Google IP ranges (simplified - in production, use complete lists)
        '66.249.64.0/19', '64.233.160.0/19', '72.14.192.0/18', '209.85.128.0/17',
        '216.239.32.0/19', '74.125.0.0/16', '173.194.0.0/16', '108.177.8.0/21',
        // Bing IP ranges
        '40.77.167.0/24', '157.55.39.0/24', '207.46.13.0/24', '65.52.104.0/24',
        // Add more ranges as needed
    ];
    
    private $humanBehaviorIndicators = [
        'HTTP_ACCEPT_LANGUAGE', 'HTTP_ACCEPT_ENCODING', 'HTTP_ACCEPT_CHARSET',
        'HTTP_DNT', 'HTTP_UPGRADE_INSECURE_REQUESTS', 'HTTP_SEC_FETCH_SITE'
    ];
    
    public function __construct() {
        $this->startSession();
    }
    
    private function startSession() {
        if (session_status() == PHP_SESSION_NONE) {
            session_start();
        }
    }
    
    /**
     * Main detection method - combines multiple signals
     */
    public function isBot(): bool {
        $score = 0;
        $reasons = [];
        
        // 1. User-Agent analysis (40 points max)
        $uaScore = $this->analyzeUserAgent();
        $score += $uaScore['score'];
        if ($uaScore['score'] > 0) $reasons[] = $uaScore['reason'];
        
        // 2. IP range check (30 points max)
        $ipScore = $this->checkBotIpRanges();
        $score += $ipScore['score'];
        if ($ipScore['score'] > 0) $reasons[] = $ipScore['reason'];
        
        // 3. HTTP headers analysis (20 points max)
        $headerScore = $this->analyzeHeaders();
        $score += $headerScore['score'];
        if ($headerScore['score'] > 0) $reasons[] = $headerScore['reason'];
        
        // 4. Behavioral patterns (10 points max)
        $behaviorScore = $this->analyzeBehavior();
        $score += $behaviorScore['score'];
        if ($behaviorScore['score'] > 0) $reasons[] = $behaviorScore['reason'];
        
        // Log detection details
        $this->logDetection($score, $reasons);
        
        // Threshold: 50+ points = bot
        return $score >= 50;
    }
    
    private function analyzeUserAgent(): array {
        $userAgent = strtolower($_SERVER['HTTP_USER_AGENT'] ?? '');
        
        if (empty($userAgent)) {
            return ['score' => 35, 'reason' => 'Empty User-Agent'];
        }
        
        // Direct bot pattern match
        foreach ($this->botPatterns as $pattern) {
            if (strpos($userAgent, $pattern) !== false) {
                return ['score' => 40, 'reason' => "Bot pattern: $pattern"];
            }
        }
        
        // Suspicious patterns
        $suspiciousPatterns = [
            'curl', 'wget', 'python', 'java', 'perl', 'ruby', 'go-http',
            'postman', 'insomnia', 'http_request', 'scrapy', 'requests'
        ];
        
        foreach ($suspiciousPatterns as $pattern) {
            if (strpos($userAgent, $pattern) !== false) {
                return ['score' => 30, 'reason' => "Suspicious tool: $pattern"];
            }
        }
        
        // Check for realistic browser signatures
        if (!$this->hasRealisticBrowserSignature($userAgent)) {
            return ['score' => 25, 'reason' => 'Unrealistic browser signature'];
        }
        
        return ['score' => 0, 'reason' => 'Normal User-Agent'];
    }
    
    private function hasRealisticBrowserSignature(string $userAgent): bool {
        $browserPatterns = [
            'mozilla/', 'chrome/', 'safari/', 'firefox/', 'edge/', 'opera/'
        ];
        
        $hasValidBrowser = false;
        foreach ($browserPatterns as $pattern) {
            if (strpos($userAgent, $pattern) !== false) {
                $hasValidBrowser = true;
                break;
            }
        }
        
        // Should have OS info
        $osPatterns = ['windows', 'macintosh', 'linux', 'android', 'iphone', 'ipad'];
        $hasValidOS = false;
        foreach ($osPatterns as $pattern) {
            if (strpos($userAgent, $pattern) !== false) {
                $hasValidOS = true;
                break;
            }
        }
        
        return $hasValidBrowser && $hasValidOS;
    }
    
    private function checkBotIpRanges(): array {
        $clientIp = $this->getClientIP();
        
        foreach ($this->botIpRanges as $range) {
            if ($this->ipInRange($clientIp, $range)) {
                return ['score' => 30, 'reason' => "Bot IP range: $range"];
            }
        }
        
        return ['score' => 0, 'reason' => 'Normal IP'];
    }
    
    private function getClientIP(): string {
        $headers = ['HTTP_CF_CONNECTING_IP', 'HTTP_X_FORWARDED_FOR', 'HTTP_X_REAL_IP', 'REMOTE_ADDR'];
        
        foreach ($headers as $header) {
            if (!empty($_SERVER[$header])) {
                $ips = explode(',', $_SERVER[$header]);
                return trim($ips[0]);
            }
        }
        
        return $_SERVER['REMOTE_ADDR'] ?? '';
    }
    
    private function ipInRange(string $ip, string $range): bool {
        if (strpos($range, '/') === false) {
            return $ip === $range;
        }
        
        list($subnet, $bits) = explode('/', $range);
        $ip = ip2long($ip);
        $subnet = ip2long($subnet);
        $mask = -1 << (32 - $bits);
        $subnet &= $mask;
        
        return ($ip & $mask) == $subnet;
    }
    
    private function analyzeHeaders(): array {
        $score = 0;
        $reasons = [];
        
        // Missing common browser headers
        $requiredHeaders = ['HTTP_ACCEPT', 'HTTP_ACCEPT_LANGUAGE', 'HTTP_ACCEPT_ENCODING'];
        $missingHeaders = 0;
        
        foreach ($requiredHeaders as $header) {
            if (empty($_SERVER[$header])) {
                $missingHeaders++;
            }
        }
        
        if ($missingHeaders >= 2) {
            $score += 15;
            $reasons[] = "Missing $missingHeaders common headers";
        }
        
        // Suspicious header values
        $accept = $_SERVER['HTTP_ACCEPT'] ?? '';
        if ($accept === '*/*' || empty($accept)) {
            $score += 10;
            $reasons[] = 'Suspicious Accept header';
        }
        
        // No referer (sometimes normal, but combined with other signals)
        if (empty($_SERVER['HTTP_REFERER']) && $score > 0) {
            $score += 5;
            $reasons[] = 'No referer';
        }
        
        return ['score' => $score, 'reason' => implode(', ', $reasons)];
    }
    
    private function analyzeBehavior(): array {
        $score = 0;
        $reasons = [];
        
        // Session analysis
        if (!isset($_SESSION['visit_count'])) {
            $_SESSION['visit_count'] = 1;
            $_SESSION['first_visit'] = time();
        } else {
            $_SESSION['visit_count']++;
        }
        
        // Very rapid requests (less than 1 second between requests)
        if (isset($_SESSION['last_request'])) {
            $timeDiff = time() - $_SESSION['last_request'];
            if ($timeDiff < 1) {
                $score += 10;
                $reasons[] = 'Rapid requests';
            }
        }
        $_SESSION['last_request'] = time();
        
        // No JavaScript capabilities (if we can detect)
        if (!isset($_SESSION['js_detected']) && $_SESSION['visit_count'] > 1) {
            $score += 5;
            $reasons[] = 'No JavaScript detected';
        }
        
        return ['score' => $score, 'reason' => implode(', ', $reasons)];
    }
    
    private function logDetection(int $score, array $reasons): void {
        if (!$GLOBALS['DEBUG_MODE']) return;
        
        $logData = [
            'timestamp' => date('Y-m-d H:i:s'),
            'ip' => $this->getClientIP(),
            'user_agent' => $_SERVER['HTTP_USER_AGENT'] ?? '',
            'score' => $score,
            'reasons' => $reasons,
            'is_bot' => $score >= 50,
            'request_uri' => $_SERVER['REQUEST_URI'] ?? ''
        ];
        
        $logLine = json_encode($logData) . "\n";
        file_put_contents(__DIR__ . '/cloaking_log.json', $logLine, FILE_APPEND | LOCK_EX);
    }
    
    /**
     * Serve content to bots with realistic delays
     */
    public function serveBotContent(string $requestPath): void {
        // Add realistic delay (bots expect some processing time)
        usleep(rand(100000, 500000)); // 0.1-0.5 seconds
        
        $htmlFile = $this->resolveHtmlFile($requestPath);
        
        if (file_exists($htmlFile) && is_readable($htmlFile)) {
            // Set realistic headers
            header('Content-Type: text/html; charset=utf-8');
            header('Cache-Control: public, max-age=3600');
            header('Last-Modified: ' . gmdate('D, d M Y H:i:s', filemtime($htmlFile)) . ' GMT');
            
            // Serve content
            readfile($htmlFile);
        } else {
            $this->serve404();
        }
        
        exit;
    }
    
    /**
     * Redirect users with anti-detection measures
     */
    public function redirectUser(string $smartlinkUrl): void {
        // Vary redirect method to avoid patterns
        $methods = ['302', '301', 'js', 'meta'];
        $method = $methods[array_rand($methods)];
        
        // Add random delay to avoid timing patterns
        usleep(rand(50000, 200000)); // 0.05-0.2 seconds
        
        switch ($method) {
            case '301':
                header('HTTP/1.1 301 Moved Permanently');
                header('Location: ' . $smartlinkUrl);
                break;
                
            case '302':
                header('HTTP/1.1 302 Found');
                header('Location: ' . $smartlinkUrl);
                break;
                
            case 'js':
                echo $this->getJavaScriptRedirect($smartlinkUrl);
                break;
                
            case 'meta':
                echo $this->getMetaRedirect($smartlinkUrl);
                break;
        }
        
        exit;
    }
    
    private function resolveHtmlFile(string $requestPath): string {
        $requestPath = ltrim($requestPath, '/');
        $requestPath = urldecode($requestPath);
        
        if (empty($requestPath) || $requestPath === '/') {
            $requestPath = 'index.html';
        }
        
        if (!pathinfo($requestPath, PATHINFO_EXTENSION)) {
            $requestPath .= '.html';
        }
        
        // Security: prevent directory traversal
        if (strpos($requestPath, '..') !== false || 
            pathinfo($requestPath, PATHINFO_EXTENSION) !== 'html') {
            return '';
        }
        
        return __DIR__ . '/' . $requestPath;
    }
    
    private function serve404(): void {
        http_response_code(404);
        echo '<!DOCTYPE html><html><head><title>404 Not Found</title></head>';
        echo '<body><h1>404 Not Found</h1><p>The requested page was not found.</p></body></html>';
    }
    
    private function getJavaScriptRedirect(string $url): string {
        return '<!DOCTYPE html><html><head><title>Loading...</title></head><body>' .
               '<script>setTimeout(function(){window.location.href="' . htmlspecialchars($url) . '";}, ' . rand(500, 1500) . ');</script>' .
               '<noscript><meta http-equiv="refresh" content="2;url=' . htmlspecialchars($url) . '"></noscript>' .
               '<p>Redirecting... <a href="' . htmlspecialchars($url) . '">Click here if not redirected</a></p>' .
               '</body></html>';
    }
    
    private function getMetaRedirect(string $url): string {
        $delay = rand(1, 3);
        return '<!DOCTYPE html><html><head>' .
               '<meta http-equiv="refresh" content="' . $delay . ';url=' . htmlspecialchars($url) . '">' .
               '<title>Redirecting...</title></head><body>' .
               '<p>Redirecting... <a href="' . htmlspecialchars($url) . '">Click here if not redirected</a></p>' .
               '</body></html>';
    }
}

// Main execution
try {
    $cloaking = new SmartCloaking();
    $requestPath = $_SERVER['REQUEST_URI'] ?? '';
    $requestPath = parse_url($requestPath, PHP_URL_PATH);
    
    if ($cloaking->isBot()) {
        $cloaking->serveBotContent($requestPath);
    } else {
        $cloaking->redirectUser($SMARTLINK_URL);
    }
    
} catch (Exception $e) {
    // Fallback error handling
    http_response_code(500);
    echo '<!DOCTYPE html><html><head><title>Server Error</title></head>';
    echo '<body><h1>Server Error</h1><p>An error occurred. Please try again later.</p></body></html>';
    
    if ($GLOBALS['DEBUG_MODE']) {
        error_log("Cloaking error: " . $e->getMessage());
    }
}
?>
