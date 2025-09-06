"""SFTP deployment functionality for uploading files to remote servers."""

import paramiko
import logging
import os
from typing import List, Dict, Optional
from pathlib import Path
import io
from .config import config

class SFTPDeployer:
    """Handles SFTP deployment of files to remote servers."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.sftp_configs = config.get_sftp_configs()
    
    def deploy_file_to_domain(self, domain: str, file_content: str, filename: str) -> bool:
        """
        Deploy a file to the specific domain's server.
        
        Args:
            domain: Target domain name
            file_content: Content of the file to upload
            filename: Name of the file (e.g., 'index.html', 'index.php')
            
        Returns:
            True if deployment successful, False otherwise
        """
        # Find matching SFTP config for this domain
        # For now, we'll use a round-robin approach or first available
        # In production, you might want domain-to-server mapping
        
        for i, sftp_config in enumerate(self.sftp_configs):
            try:
                success = self._upload_file_to_server(
                    sftp_config, file_content, filename, domain
                )
                if success:
                    return True
            except Exception as e:
                self.logger.error(f"Failed to deploy to server {i+1}: {e}")
                continue
        
        self.logger.error(f"Failed to deploy {filename} for domain {domain} to any server")
        return False
    
    def deploy_files_batch(self, deployments: List[Dict]) -> Dict[str, bool]:
        """
        Deploy multiple files in batch.
        
        Args:
            deployments: List of deployment dictionaries with keys:
                        'domain', 'file_content', 'filename'
                        
        Returns:
            Dictionary mapping domain to success status
        """
        results = {}
        
        for deployment in deployments:
            domain = deployment['domain']
            file_content = deployment['file_content']
            filename = deployment['filename']
            
            success = self.deploy_file_to_domain(domain, file_content, filename)
            results[domain] = success
        
        success_count = sum(1 for v in results.values() if v)
        self.logger.info(f"Deployed {success_count}/{len(deployments)} files successfully")
        
        return results
    
    def _upload_file_to_server(self, sftp_config: Dict, file_content: str, 
                              filename: str, domain: str) -> bool:
        """
        Upload file to a specific SFTP server.
        
        Args:
            sftp_config: SFTP server configuration
            file_content: Content to upload
            filename: Target filename
            domain: Domain name (for logging)
            
        Returns:
            True if successful, False otherwise
        """
        ssh_client = None
        sftp_client = None
        
        try:
            # Create SSH client
            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Connect to server
            self.logger.info(f"Connecting to {sftp_config['host']}:{sftp_config['port']}")
            
            ssh_client.connect(
                hostname=sftp_config['host'],
                port=sftp_config['port'],
                username=sftp_config['username'],
                password=sftp_config['password'],
                timeout=30
            )
            
            # Create SFTP client
            sftp_client = ssh_client.open_sftp()
            
            # Determine upload path
            upload_path = os.path.join(sftp_config['root_path'], filename)
            
            # Upload file
            file_obj = io.StringIO(file_content)
            
            # Convert string to bytes for upload
            file_bytes = io.BytesIO(file_content.encode('utf-8'))
            
            sftp_client.putfo(file_bytes, upload_path)
            
            self.logger.info(f"Successfully uploaded {filename} for domain {domain}")
            
            return True
            
        except paramiko.AuthenticationException:
            self.logger.error(f"Authentication failed for {sftp_config['host']}")
            return False
            
        except paramiko.SSHException as e:
            self.logger.error(f"SSH connection error to {sftp_config['host']}: {e}")
            return False
            
        except Exception as e:
            self.logger.error(f"Error uploading to {sftp_config['host']}: {e}")
            return False
            
        finally:
            # Clean up connections
            if sftp_client:
                try:
                    sftp_client.close()
                except:
                    pass
            
            if ssh_client:
                try:
                    ssh_client.close()
                except:
                    pass
    
    def test_connections(self) -> Dict[int, bool]:
        """
        Test all SFTP connections.
        
        Returns:
            Dictionary mapping server index to connection status
        """
        results = {}
        
        for i, sftp_config in enumerate(self.sftp_configs):
            try:
                ssh_client = paramiko.SSHClient()
                ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                
                ssh_client.connect(
                    hostname=sftp_config['host'],
                    port=sftp_config['port'],
                    username=sftp_config['username'],
                    password=sftp_config['password'],
                    timeout=10
                )
                
                ssh_client.close()
                results[i] = True
                self.logger.info(f"Connection test successful for server {i+1}")
                
            except Exception as e:
                results[i] = False
                self.logger.error(f"Connection test failed for server {i+1}: {e}")
        
        return results
    
    def deploy_cloaking_files(self, php_content: str, htaccess_content: str, 
                             use_advanced: bool = False) -> List[bool]:
        """
        Deploy cloaking PHP and .htaccess files to all servers.
        
        Args:
            php_content: Content of the index.php file
            htaccess_content: Content of the .htaccess file
            use_advanced: Whether to use advanced cloaking system
            
        Returns:
            List of success statuses for each server
        """
        results = []
        
        for i, sftp_config in enumerate(self.sftp_configs):
            try:
                # Choose PHP filename based on mode
                php_filename = 'advanced_cloaking.php' if use_advanced else 'index.php'
                htaccess_filename = 'advanced_.htaccess' if use_advanced else '.htaccess'
                
                # Deploy PHP file
                php_success = self._upload_file_to_server(
                    sftp_config, php_content, php_filename, f'server_{i+1}'
                )
                
                # Deploy .htaccess file
                htaccess_success = self._upload_file_to_server(
                    sftp_config, htaccess_content, htaccess_filename, f'server_{i+1}'
                )
                
                # If using advanced mode, also create the main index.php that includes advanced_cloaking.php
                if use_advanced:
                    simple_index = '<?php include "advanced_cloaking.php"; ?>'
                    index_success = self._upload_file_to_server(
                        sftp_config, simple_index, 'index.php', f'server_{i+1}'
                    )
                    # Copy advanced .htaccess to regular .htaccess
                    htaccess_copy_success = self._upload_file_to_server(
                        sftp_config, htaccess_content, '.htaccess', f'server_{i+1}'
                    )
                    php_success = php_success and index_success and htaccess_copy_success
                
                success = php_success and htaccess_success
                results.append(success)
                
                if success:
                    self.logger.info(f"Successfully deployed cloaking files to server {i+1}")
                else:
                    self.logger.error(f"Failed to deploy cloaking files to server {i+1}")
                    
            except Exception as e:
                self.logger.error(f"Error deploying cloaking files to server {i+1}: {e}")
                results.append(False)
        
        return results
