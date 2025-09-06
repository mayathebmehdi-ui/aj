<?php
/**
 * SEO Cloaking Script
 * 
 * This script performs user agent detection and serves different content
 * based on whether the visitor is a search engine bot or regular user.
 * 
 * Bot Detection: Serves static HTML content
 * Regular Users: Redirects to smartlink URL
 */

// Configuration
$SMARTLINK_URL = '{smartlink_url}';  // Will be replaced during deployment

// Get the requested path
$requestPath = $_SERVER['REQUEST_URI'];
$requestPath = parse_url($requestPath, PHP_URL_PATH);

// Remove leading slash and decode URL
$requestPath = ltrim($requestPath, '/');
$requestPath = urldecode($requestPath);

// Get user agent
$userAgent = $_SERVER['HTTP_USER_AGENT'] ?? '';

/**
 * Check if the request is from a search engine bot
 */
function isSearchEngineBot($userAgent) {
    $botPatterns = [
        'Googlebot',
        'Bingbot',
        'Slurp',           // Yahoo
        'DuckDuckBot',     // DuckDuckGo
        'Baiduspider',     // Baidu
        'YandexBot',       // Yandex
        'facebookexternalhit', // Facebook
        'Twitterbot',      // Twitter
        'LinkedInBot',     // LinkedIn
        'WhatsApp',        // WhatsApp
        'Applebot',        // Apple
        'ia_archiver'      // Internet Archive
    ];
    
    foreach ($botPatterns as $pattern) {
        if (stripos($userAgent, $pattern) !== false) {
            return true;
        }
    }
    
    return false;
}

/**
 * Serve static HTML content for bots
 */
function serveStaticContent($requestPath) {
    // Default to index.html if no specific file requested
    if (empty($requestPath) || $requestPath === '/') {
        $requestPath = 'index.html';
    }
    
    // Ensure .html extension
    if (!pathinfo($requestPath, PATHINFO_EXTENSION)) {
        $requestPath .= '.html';
    }
    
    // Security: Only allow .html files and prevent directory traversal
    if (strpos($requestPath, '..') !== false || 
        pathinfo($requestPath, PATHINFO_EXTENSION) !== 'html') {
        http_response_code(404);
        echo '<!DOCTYPE html><html><head><title>404 Not Found</title></head><body><h1>404 Not Found</h1></body></html>';
        exit;
    }
    
    // Check if HTML file exists
    $filePath = __DIR__ . '/' . $requestPath;
    
    if (file_exists($filePath) && is_readable($filePath)) {
        // Set appropriate headers
        header('Content-Type: text/html; charset=utf-8');
        header('Cache-Control: public, max-age=3600');
        
        // Serve the HTML file
        readfile($filePath);
        exit;
    } else {
        // File not found - serve 404
        http_response_code(404);
        echo '<!DOCTYPE html><html><head><title>404 Not Found</title></head><body><h1>404 Not Found</h1><p>The requested page was not found.</p></body></html>';
        exit;
    }
}

/**
 * Redirect regular users to smartlink
 */
function redirectToSmartlink($smartlinkUrl) {
    // Validate smartlink URL
    if (empty($smartlinkUrl) || !filter_var($smartlinkUrl, FILTER_VALIDATE_URL)) {
        http_response_code(500);
        echo '<!DOCTYPE html><html><head><title>Error</title></head><body><h1>Configuration Error</h1></body></html>';
        exit;
    }
    
    // Set redirect headers
    header('HTTP/1.1 302 Found');
    header('Location: ' . $smartlinkUrl);
    header('Cache-Control: no-cache, no-store, must-revalidate');
    header('Pragma: no-cache');
    header('Expires: 0');
    
    // Optional: Add a fallback HTML redirect
    echo '<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0;url=' . htmlspecialchars($smartlinkUrl) . '"><title>Redirecting...</title></head><body><p>Redirecting... <a href="' . htmlspecialchars($smartlinkUrl) . '">Click here if you are not redirected automatically</a></p></body></html>';
    exit;
}

// Log the request (optional - for debugging)
function logRequest($userAgent, $requestPath, $isBot) {
    $logFile = __DIR__ . '/access.log';
    $timestamp = date('Y-m-d H:i:s');
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $botStatus = $isBot ? 'BOT' : 'USER';
    
    $logEntry = "[$timestamp] $ip - $botStatus - $requestPath - $userAgent" . PHP_EOL;
    
    // Only log if log file is writable (don't fail if it's not)
    if (is_writable(dirname($logFile))) {
        file_put_contents($logFile, $logEntry, FILE_APPEND | LOCK_EX);
    }
}

// Main logic
try {
    $isBot = isSearchEngineBot($userAgent);
    
    // Optional: Log the request
    logRequest($userAgent, $requestPath, $isBot);
    
    if ($isBot) {
        // Serve static HTML content to bots
        serveStaticContent($requestPath);
    } else {
        // Redirect regular users to smartlink
        redirectToSmartlink($SMARTLINK_URL);
    }
    
} catch (Exception $e) {
    // Error handling - serve 500 error
    http_response_code(500);
    echo '<!DOCTYPE html><html><head><title>Server Error</title></head><body><h1>Server Error</h1><p>An error occurred while processing your request.</p></body></html>';
    
    // Log error if possible
    error_log("Cloaking script error: " . $e->getMessage());
}
?>
