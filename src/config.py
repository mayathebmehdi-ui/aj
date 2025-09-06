"""Configuration management for the SEO content generation engine."""

import os
from dotenv import load_dotenv
from typing import Dict, List, Optional
import logging

# Load environment variables
load_dotenv('config.env')

class Config:
    """Configuration class for managing application settings."""
    
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.smartlink_url = os.getenv('SMARTLINK_URL')
        # Do not raise at import time; validate in consumers when needed
        if not self.openai_api_key:
            logging.debug("OPENAI_API_KEY not set yet; will validate when generating content")
        if not self.smartlink_url:
            logging.debug("SMARTLINK_URL not set yet; will validate when deploying cloaking files")
    
    def get_sftp_configs(self) -> List[Dict[str, str]]:
        """Get all SFTP server configurations from environment variables."""
        configs = []
        i = 1
        
        while True:
            host = os.getenv(f'SFTP_HOST_{i}')
            if not host:
                break
                
            config = {
                'host': host,
                'port': int(os.getenv(f'SFTP_PORT_{i}', '22')),
                'username': os.getenv(f'SFTP_USERNAME_{i}'),
                'password': os.getenv(f'SFTP_PASSWORD_{i}'),
                'root_path': os.getenv(f'SFTP_ROOT_PATH_{i}', '/public_html')
            }
            
            # Validate required fields
            if not all([config['username'], config['password']]):
                logging.warning(f"Incomplete SFTP configuration for server {i}, skipping")
                i += 1
                continue
                
            configs.append(config)
            i += 1
        
        if not configs:
            logging.debug("No SFTP server configurations found; deployment will be disabled unless provided")
        
        return configs

# Global config instance
config = Config()
