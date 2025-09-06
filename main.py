#!/usr/bin/env python3
"""
SEO Content Generation & Deployment Engine
Main CLI application for automated content generation and deployment.
"""

import click
import logging
import sys
import os
from pathlib import Path
from typing import Optional, List
from tqdm import tqdm
import colorama
from colorama import Fore, Style

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.config import config
from src.csv_processor import CSVProcessor
from src.content_generator import ContentGenerator
from src.html_generator import HTMLGenerator
from src.sftp_deployer import SFTPDeployer

# Initialize colorama for cross-platform colored output
colorama.init()

class SEOEngine:
    """Main SEO content generation and deployment engine."""
    
    def __init__(self, use_langchain: bool = True):
        self.setup_logging()
        self.csv_processor = CSVProcessor()
        self.content_generator = ContentGenerator(use_langchain=use_langchain)
        self.html_generator = HTMLGenerator()
        self.sftp_deployer = SFTPDeployer()
        
    def setup_logging(self, log_level: str = 'INFO'):
        """Setup logging configuration."""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # Create logs directory if it doesn't exist
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format=log_format,
            handlers=[
                logging.FileHandler(log_dir / 'seo_engine.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def load_cloaking_templates(self) -> tuple[str, str]:
        """Load PHP and .htaccess template files."""
        templates_dir = Path(__file__).parent / 'templates'
        
        # Load PHP template
        php_file = templates_dir / 'index.php'
        if not php_file.exists():
            raise FileNotFoundError(f"PHP template not found: {php_file}")
        
        with open(php_file, 'r', encoding='utf-8') as f:
            php_content = f.read()
        
        # Load .htaccess template
        htaccess_file = templates_dir / '.htaccess'
        if not htaccess_file.exists():
            raise FileNotFoundError(f".htaccess template not found: {htaccess_file}")
        
        with open(htaccess_file, 'r', encoding='utf-8') as f:
            htaccess_content = f.read()
        
        return php_content, htaccess_content
    
    def load_advanced_cloaking_templates(self) -> tuple[str, str]:
        """Load advanced PHP and .htaccess template files."""
        templates_dir = Path(__file__).parent / 'templates'
        
        # Load advanced PHP template
        php_file = templates_dir / 'advanced_cloaking.php'
        if not php_file.exists():
            raise FileNotFoundError(f"Advanced PHP template not found: {php_file}")
        
        with open(php_file, 'r', encoding='utf-8') as f:
            php_content = f.read()
        
        # Load advanced .htaccess template
        htaccess_file = templates_dir / 'advanced_.htaccess'
        if not htaccess_file.exists():
            raise FileNotFoundError(f"Advanced .htaccess template not found: {htaccess_file}")
        
        with open(htaccess_file, 'r', encoding='utf-8') as f:
            htaccess_content = f.read()
        
        return php_content, htaccess_content
    
    def process_csv_file(self, csv_path: str, output_dir: Optional[str] = None, 
                        deploy: bool = True, test_mode: bool = False,
                        content_type: Optional[str] = None, advanced_cloaking: bool = False) -> bool:
        """
        Process CSV file and generate/deploy content.
        
        Args:
            csv_path: Path to input CSV file
            output_dir: Optional local output directory
            deploy: Whether to deploy files via SFTP
            test_mode: If True, only process first 3 records
            content_type: Optional content type override
            advanced_cloaking: Whether to use advanced cloaking system
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Read and validate CSV
            click.echo(f"{Fore.BLUE}📁 Reading CSV file: {csv_path}{Style.RESET_ALL}")
            records = self.csv_processor.read_csv(csv_path)
            records = self.csv_processor.validate_domains(records)
            
            if test_mode:
                records = records[:3]
                click.echo(f"{Fore.YELLOW}🧪 Test mode: Processing only {len(records)} records{Style.RESET_ALL}")
            
            click.echo(f"{Fore.GREEN}✅ Loaded {len(records)} valid records{Style.RESET_ALL}")
            
            # Show generator info
            generator_info = self.content_generator.get_generator_info()
            click.echo(f"{Fore.CYAN}🤖 Using: {generator_info['generator_type']}{Style.RESET_ALL}")
            if generator_info['auto_content_detection']:
                click.echo(f"{Fore.CYAN}📝 Auto-detecting content types{Style.RESET_ALL}")
            
            # Setup output directory
            if output_dir:
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
            
            # Generate content and HTML for each record
            successful_deployments = 0
            
            with tqdm(records, desc="Processing records", unit="record") as pbar:
                for record in pbar:
                    keyword = record['keyword']
                    domain = record['domain']
                    
                    pbar.set_description(f"Processing: {keyword[:30]}...")
                    
                    try:
                        # Generate content
                        content = self.content_generator.generate_content(keyword, content_type=content_type)
                        
                        # Generate HTML
                        html_content = self.html_generator.generate_html(keyword, content, domain)
                        
                        # Save locally if output directory specified
                        if output_dir:
                            safe_filename = self._make_safe_filename(keyword)
                            html_file = output_path / f"{safe_filename}.html"
                            self.html_generator.save_html_file(html_content, str(html_file))
                        
                        # Deploy via SFTP if enabled
                        if deploy:
                            success = self.sftp_deployer.deploy_file_to_domain(
                                domain, html_content, f"{self._make_safe_filename(keyword)}.html"
                            )
                            if success:
                                successful_deployments += 1
                        else:
                            successful_deployments += 1
                            
                    except Exception as e:
                        self.logger.error(f"Error processing {keyword}: {e}")
                        continue
            
            # Deploy cloaking files if deploying
            if deploy:
                cloaking_type = "Advanced" if advanced_cloaking else "Standard"
                click.echo(f"{Fore.BLUE}🔒 Deploying {cloaking_type} cloaking files...{Style.RESET_ALL}")
                
                if advanced_cloaking:
                    php_content, htaccess_content = self.load_advanced_cloaking_templates()
                else:
                    php_content, htaccess_content = self.load_cloaking_templates()
                
                # Replace smartlink URL placeholder
                php_content = php_content.replace('{smartlink_url}', config.smartlink_url)
                
                cloaking_results = self.sftp_deployer.deploy_cloaking_files(
                    php_content, htaccess_content, use_advanced=advanced_cloaking
                )
                cloaking_success = sum(cloaking_results)
                
                click.echo(f"{Fore.GREEN}✅ Deployed cloaking files to {cloaking_success}/{len(cloaking_results)} servers{Style.RESET_ALL}")
            
            # Summary
            click.echo(f"\n{Fore.CYAN}📊 SUMMARY:{Style.RESET_ALL}")
            click.echo(f"  Total records processed: {len(records)}")
            click.echo(f"  Successful deployments: {successful_deployments}")
            click.echo(f"  Success rate: {(successful_deployments/len(records)*100):.1f}%")
            
            return successful_deployments > 0
            
        except Exception as e:
            click.echo(f"{Fore.RED}❌ Error processing CSV: {e}{Style.RESET_ALL}")
            self.logger.error(f"CSV processing failed: {e}")
            return False
    
    def _make_safe_filename(self, keyword: str) -> str:
        """Convert keyword to safe filename."""
        # Remove or replace unsafe characters
        safe_name = "".join(c for c in keyword if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_name = safe_name.replace(' ', '_').lower()
        return safe_name[:50]  # Limit length
    
    def test_connections(self) -> bool:
        """Test SFTP connections."""
        click.echo(f"{Fore.BLUE}🔌 Testing SFTP connections...{Style.RESET_ALL}")
        
        results = self.sftp_deployer.test_connections()
        
        for server_idx, success in results.items():
            status = f"{Fore.GREEN}✅ Connected" if success else f"{Fore.RED}❌ Failed"
            click.echo(f"  Server {server_idx + 1}: {status}{Style.RESET_ALL}")
        
        success_count = sum(results.values())
        total_count = len(results)
        
        click.echo(f"\n{Fore.CYAN}Connection Summary: {success_count}/{total_count} servers accessible{Style.RESET_ALL}")
        
        return success_count > 0

# CLI Commands
@click.group()
@click.version_option(version='1.0.0')
def cli():
    """SEO Content Generation & Deployment Engine"""
    pass

@cli.command()
@click.option('--input', '-i', required=True, help='Input CSV file path')
@click.option('--output', '-o', help='Local output directory (optional)')
@click.option('--no-deploy', is_flag=True, help='Skip SFTP deployment')
@click.option('--test-mode', is_flag=True, help='Process only first 3 records')
@click.option('--log-level', default='INFO', help='Logging level (DEBUG, INFO, WARNING, ERROR)')
@click.option('--no-langchain', is_flag=True, help='Disable LangChain and use basic OpenAI')
@click.option('--content-type', help='Force specific content type (seo_article, product_review, howto_guide, listicle)')
@click.option('--advanced-cloaking', is_flag=True, help='Use advanced multi-layer bot detection system')
def process(input: str, output: Optional[str], no_deploy: bool, test_mode: bool, 
           log_level: str, no_langchain: bool, content_type: Optional[str], advanced_cloaking: bool):
    """Process CSV file and generate/deploy content."""
    
    engine = SEOEngine(use_langchain=not no_langchain)
    engine.setup_logging(log_level)
    
    click.echo(f"{Fore.MAGENTA}🚀 SEO Content Generation Engine v1.0{Style.RESET_ALL}")
    click.echo(f"{Fore.MAGENTA}{'='*50}{Style.RESET_ALL}")
    
    # Validate input file
    if not Path(input).exists():
        click.echo(f"{Fore.RED}❌ Input file not found: {input}{Style.RESET_ALL}")
        sys.exit(1)
    
    # Process the CSV file
    success = engine.process_csv_file(
        csv_path=input,
        output_dir=output,
        deploy=not no_deploy,
        test_mode=test_mode,
        content_type=content_type,
        advanced_cloaking=advanced_cloaking
    )
    
    if success:
        click.echo(f"\n{Fore.GREEN}🎉 Process completed successfully!{Style.RESET_ALL}")
        sys.exit(0)
    else:
        click.echo(f"\n{Fore.RED}💥 Process failed!{Style.RESET_ALL}")
        sys.exit(1)

@cli.command()
def test_connections():
    """Test SFTP server connections."""
    engine = SEOEngine()
    
    click.echo(f"{Fore.MAGENTA}🔧 Connection Test{Style.RESET_ALL}")
    click.echo(f"{Fore.MAGENTA}{'='*20}{Style.RESET_ALL}")
    
    success = engine.test_connections()
    
    if success:
        click.echo(f"\n{Fore.GREEN}✅ At least one server is accessible{Style.RESET_ALL}")
        sys.exit(0)
    else:
        click.echo(f"\n{Fore.RED}❌ No servers are accessible{Style.RESET_ALL}")
        sys.exit(1)

@cli.command()
@click.option('--keyword', required=True, help='Test keyword for content generation')
def test_content(keyword: str):
    """Test content generation for a single keyword."""
    engine = SEOEngine()
    
    click.echo(f"{Fore.MAGENTA}📝 Content Generation Test{Style.RESET_ALL}")
    click.echo(f"{Fore.MAGENTA}{'='*30}{Style.RESET_ALL}")
    
    try:
        click.echo(f"{Fore.BLUE}Generating content for: {keyword}{Style.RESET_ALL}")
        
        content = engine.content_generator.generate_content(keyword)
        html_content = engine.html_generator.generate_html(keyword, content)
        
        click.echo(f"{Fore.GREEN}✅ Content generated successfully!{Style.RESET_ALL}")
        click.echo(f"Content length: {len(content)} characters")
        click.echo(f"HTML length: {len(html_content)} characters")
        
        # Save to test file
        test_file = Path(f"test_{engine._make_safe_filename(keyword)}.html")
        engine.html_generator.save_html_file(html_content, str(test_file))
        
        click.echo(f"Test file saved: {test_file}")
        
    except Exception as e:
        click.echo(f"{Fore.RED}❌ Content generation failed: {e}{Style.RESET_ALL}")
        sys.exit(1)

@cli.command()
def info():
    """Show information about available content generation capabilities."""
    engine = SEOEngine()
    
    click.echo(f"{Fore.MAGENTA}ℹ️  SEO Engine Information{Style.RESET_ALL}")
    click.echo(f"{Fore.MAGENTA}{'='*30}{Style.RESET_ALL}")
    
    generator_info = engine.content_generator.get_generator_info()
    
    click.echo(f"Generator Type: {Fore.CYAN}{generator_info['generator_type']}{Style.RESET_ALL}")
    click.echo(f"LangChain Available: {Fore.GREEN if generator_info['langchain_available'] else Fore.RED}{generator_info['langchain_available']}{Style.RESET_ALL}")
    click.echo(f"Using LangChain: {Fore.GREEN if generator_info['using_langchain'] else Fore.RED}{generator_info['using_langchain']}{Style.RESET_ALL}")
    click.echo(f"Auto Content Detection: {Fore.GREEN if generator_info['auto_content_detection'] else Fore.RED}{generator_info['auto_content_detection']}{Style.RESET_ALL}")
    
    click.echo(f"\nSupported Content Types:")
    for content_type in generator_info['supported_content_types']:
        click.echo(f"  • {Fore.CYAN}{content_type}{Style.RESET_ALL}")
    
    if generator_info['using_langchain']:
        click.echo(f"\n{Fore.GREEN}✨ LangChain Features Available:{Style.RESET_ALL}")
        click.echo("  • Intelligent content type detection")
        click.echo("  • Specialized prompt templates")
        click.echo("  • Structured output parsing")
        click.echo("  • Cost and token tracking")
        click.echo("  • Advanced SEO optimization")

@cli.command()
@click.option('--keyword', required=True, help='Test keyword for content generation')
@click.option('--content-type', help='Specific content type to test')
@click.option('--no-langchain', is_flag=True, help='Test with basic OpenAI only')
def test_langchain(keyword: str, content_type: Optional[str], no_langchain: bool):
    """Test LangChain content generation capabilities."""
    engine = SEOEngine(use_langchain=not no_langchain)
    
    click.echo(f"{Fore.MAGENTA}🧪 LangChain Content Test{Style.RESET_ALL}")
    click.echo(f"{Fore.MAGENTA}{'='*30}{Style.RESET_ALL}")
    
    generator_info = engine.content_generator.get_generator_info()
    click.echo(f"Using: {Fore.CYAN}{generator_info['generator_type']}{Style.RESET_ALL}")
    
    try:
        click.echo(f"{Fore.BLUE}Generating content for: {keyword}{Style.RESET_ALL}")
        
        if content_type:
            click.echo(f"{Fore.BLUE}Content type: {content_type}{Style.RESET_ALL}")
        elif generator_info['auto_content_detection']:
            click.echo(f"{Fore.BLUE}Auto-detecting content type...{Style.RESET_ALL}")
        
        content = engine.content_generator.generate_content(keyword, content_type=content_type)
        
        click.echo(f"{Fore.GREEN}✅ Content generated successfully!{Style.RESET_ALL}")
        click.echo(f"Content length: {len(content)} characters")
        click.echo(f"Word count: {len(content.split())} words")
        
        # Show first 200 characters as preview
        preview = content[:200] + "..." if len(content) > 200 else content
        click.echo(f"\n{Fore.CYAN}Preview:{Style.RESET_ALL}")
        click.echo(preview)
        
        # Save to test file
        test_file = Path(f"langchain_test_{engine._make_safe_filename(keyword)}.html")
        html_content = engine.html_generator.generate_html(keyword, content)
        engine.html_generator.save_html_file(html_content, str(test_file))
        
        click.echo(f"\n{Fore.GREEN}Test file saved: {test_file}{Style.RESET_ALL}")
        
    except Exception as e:
        click.echo(f"{Fore.RED}❌ Content generation failed: {e}{Style.RESET_ALL}")
        sys.exit(1)

if __name__ == '__main__':
    cli()
