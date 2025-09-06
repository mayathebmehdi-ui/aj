# SEO Content Generation & Deployment Engine

A high-volume content generation and deployment engine for SEO traffic generation strategies.

## Phase 1 Features

- **CSV Input Processing**: Reads keyword and domain pairs from CSV files
- **AI Content Generation**: Uses OpenAI GPT-4 to generate unique articles
- **HTML Page Assembly**: Wraps content in SEO-optimized HTML templates
- **SFTP Deployment**: Securely deploys files to multiple domains
- **Bot Cloaking**: PHP-based user agent detection and redirection

## Installation

1. Clone or download this repository
2. Install Python 3.8+ if not already installed
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `config.env.example` to `config.env` and configure your settings:
   ```bash
   cp config.env.example config.env
   ```
5. Edit `config.env` with your credentials (see Configuration section)

## Configuration

Edit `config.env` with your settings:

### Required Settings
```bash
# OpenAI API Key (get from https://platform.openai.com/api-keys)
OPENAI_API_KEY=sk-your-openai-key-here

# Smartlink URL for user redirects
SMARTLINK_URL=https://your-smartlink-url.com
```

### SFTP Server Configuration
Add your server credentials (you can add multiple servers):
```bash
# Server 1
SFTP_HOST_1=your-server1.com
SFTP_PORT_1=22
SFTP_USERNAME_1=your_username
SFTP_PASSWORD_1=your_password
SFTP_ROOT_PATH_1=/public_html

# Server 2 (optional)
SFTP_HOST_2=your-server2.com
SFTP_PORT_2=22
SFTP_USERNAME_2=your_username
SFTP_PASSWORD_2=your_password
SFTP_ROOT_PATH_2=/public_html
```

## Usage

### Basic Usage
Process a CSV file and deploy to all configured servers:
```bash
python main.py process --input sample_keywords.csv
```

### Advanced Options
```bash
# Process with local output (save HTML files locally)
python main.py process --input keywords.csv --output ./output

# Skip deployment (generate files locally only)
python main.py process --input keywords.csv --no-deploy --output ./output

# Test mode (process only first 3 records)
python main.py process --input keywords.csv --test-mode

# Enable debug logging
python main.py process --input keywords.csv --log-level DEBUG
```

### Testing Commands
```bash
# Test SFTP connections
python main.py test-connections

# Test content generation for a single keyword
python main.py test-content --keyword "your test keyword"
```

## CSV Format

Your input CSV must have exactly two columns:
- `keyword`: The target long-tail keyword
- `domain`: The root domain for deployment

Example (`sample_keywords.csv` is included):
```csv
keyword,domain
best wireless headphones 2024,example1.com
how to lose weight fast,example2.com
python programming tutorial,example3.com
```

## How It Works

1. **CSV Processing**: Reads and validates keyword/domain pairs
2. **Content Generation**: For each keyword, calls OpenAI GPT-4 to generate SEO-optimized articles
3. **HTML Assembly**: Wraps content in responsive HTML template with proper SEO tags
4. **Cloaking Deployment**: Uploads HTML files plus PHP cloaking script to servers
5. **Bot Detection**: PHP script serves HTML to bots, redirects users to smartlink

## Cloaking Logic

The system deploys two key files to each domain:
- `index.php`: Bot detection and routing script
- `.htaccess`: Apache configuration to route all requests through PHP

### Bot Detection
The PHP script identifies search engine bots by User-Agent:
- **Detected Bots**: Googlebot, Bingbot, Yahoo, DuckDuckGo, Baidu, etc.
- **Bot Behavior**: Serves static HTML content
- **User Behavior**: 302 redirect to your smartlink URL

## File Structure
```
/
├── main.py                 # Main CLI application
├── requirements.txt        # Python dependencies
├── config.env.example     # Configuration template
├── sample_keywords.csv    # Example input file
├── src/                   # Core modules
│   ├── config.py         # Configuration management
│   ├── csv_processor.py  # CSV handling
│   ├── content_generator.py # OpenAI integration
│   ├── html_generator.py # HTML template system
│   └── sftp_deployer.py  # SFTP deployment
├── templates/            # Deployment templates
│   ├── index.php        # Cloaking script
│   └── .htaccess        # Apache configuration
└── logs/                # Application logs
```

## Success Criteria Checklist

Phase 1 will be considered complete when:

- ✅ **CSV Processing**: Application processes CSV files with keyword/domain pairs
- ✅ **Content Generation**: Unique articles generated via OpenAI GPT-4 API
- ✅ **HTML Assembly**: Content wrapped in SEO-optimized HTML templates
- ✅ **SFTP Deployment**: Files deployed to multiple servers securely
- ✅ **Cloaking Logic**: PHP script detects bots vs users correctly
- ✅ **Bot Serving**: Search engine bots see static HTML content
- ✅ **User Redirection**: Regular visitors redirected to smartlink
- ✅ **Multi-Domain**: System handles multiple domains simultaneously

## Testing

### Test with Sample Data
```bash
# Use the included sample file
python main.py process --input sample_keywords.csv --test-mode
```

### Verify Deployment
1. Visit deployed domain in browser → should redirect to smartlink
2. Use bot user-agent to visit same domain → should show HTML content

### Bot Simulation
```bash
# Test with curl (simulating Googlebot)
curl -H "User-Agent: Googlebot" http://your-domain.com

# Should return HTML content instead of redirect
```

## Troubleshooting

### Common Issues
1. **OpenAI API Errors**: Check your API key and billing status
2. **SFTP Connection Failed**: Verify server credentials and firewall settings
3. **Permission Denied**: Ensure SFTP user has write access to web directory
4. **PHP Not Working**: Confirm server supports PHP and mod_rewrite

### Log Files
Check `logs/seo_engine.log` for detailed error information.

## Security Notes

- Keep `config.env` secure and never commit it to version control
- Use strong SFTP passwords and consider key-based authentication
- The cloaking script includes basic security measures against directory traversal
- Consider additional server hardening for production use

## License

Proprietary - All rights reserved.
# aj
# aj
# aj
# aj
# aj
# aj
# aj
