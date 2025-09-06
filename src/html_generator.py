"""HTML page generation and template management."""

import logging
from typing import Optional
from pathlib import Path

class HTMLGenerator:
    """Handles HTML page generation from content and templates."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Default HTML template
        self.html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <meta name="description" content="{meta_description}">
    <meta name="keywords" content="{keywords}">
    <style>
        body {{
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f4f4f4;
        }}
        .container {{
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 0 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
        }}
        h3 {{
            color: #7f8c8d;
        }}
        p {{
            margin-bottom: 15px;
            text-align: justify;
        }}
        .article-content {{
            margin-top: 20px;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #eee;
            text-align: center;
            color: #7f8c8d;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{h1_title}</h1>
        <div class="article-content">
            {content}
        </div>
        <div class="footer">
            <p>&copy; 2024. All rights reserved.</p>
        </div>
    </div>
</body>
</html>"""
    
    def set_template(self, template: str) -> None:
        """
        Set a custom HTML template.
        
        Args:
            template: HTML template with placeholders
        """
        required_placeholders = ['{title}', '{h1_title}', '{content}']
        missing_placeholders = [p for p in required_placeholders if p not in template]
        
        if missing_placeholders:
            raise ValueError(f"Template missing required placeholders: {missing_placeholders}")
        
        self.html_template = template
        self.logger.info("Updated HTML template")
    
    def load_template_from_file(self, template_path: str) -> None:
        """
        Load HTML template from a file.
        
        Args:
            template_path: Path to the HTML template file
        """
        template_file = Path(template_path)
        
        if not template_file.exists():
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
        with open(template_file, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        self.set_template(template_content)
        self.logger.info(f"Loaded template from {template_path}")
    
    def generate_html(self, keyword: str, content: str, domain: str = "") -> str:
        """
        Generate complete HTML page from content.
        
        Args:
            keyword: The target keyword for title and H1
            content: The article content
            domain: Optional domain name for customization
            
        Returns:
            Complete HTML page as string
        """
        # Format content with proper paragraph tags if needed
        formatted_content = self._format_content(content)
        
        # Generate meta description from first part of content
        meta_description = self._generate_meta_description(content, keyword)
        
        # Fill in the template
        html_page = self.html_template.format(
            title=keyword,
            h1_title=keyword,
            content=formatted_content,
            meta_description=meta_description,
            keywords=keyword,
            domain=domain
        )
        
        self.logger.info(f"Generated HTML page for keyword: '{keyword}'")
        
        return html_page
    
    def _format_content(self, content: str) -> str:
        """
        Format content with proper HTML paragraph tags.
        
        Args:
            content: Raw content text
            
        Returns:
            HTML-formatted content
        """
        # Split content into paragraphs
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        
        formatted_paragraphs = []
        
        for paragraph in paragraphs:
            # Check if it's a heading (starts with #)
            if paragraph.startswith('#'):
                # Convert markdown-style headings to HTML
                if paragraph.startswith('###'):
                    heading = paragraph.replace('### ', '').strip()
                    formatted_paragraphs.append(f'<h3>{heading}</h3>')
                elif paragraph.startswith('##'):
                    heading = paragraph.replace('## ', '').strip()
                    formatted_paragraphs.append(f'<h2>{heading}</h2>')
                elif paragraph.startswith('#'):
                    heading = paragraph.replace('# ', '').strip()
                    formatted_paragraphs.append(f'<h2>{heading}</h2>')
            else:
                # Regular paragraph
                formatted_paragraphs.append(f'<p>{paragraph}</p>')
        
        return '\n'.join(formatted_paragraphs)
    
    def _generate_meta_description(self, content: str, keyword: str, max_length: int = 160) -> str:
        """
        Generate meta description from content.
        
        Args:
            content: Article content
            keyword: Target keyword
            max_length: Maximum description length
            
        Returns:
            Meta description string
        """
        # Get first paragraph or first 200 characters
        first_part = content[:200].strip()
        
        # Find the end of the first sentence
        sentence_end = first_part.find('. ')
        if sentence_end > 50:  # If we found a reasonable sentence
            description = first_part[:sentence_end + 1]
        else:
            # Use first 150 characters and add ellipsis
            description = first_part[:max_length - 3] + "..."
        
        # Ensure keyword is mentioned
        if keyword.lower() not in description.lower():
            description = f"Learn about {keyword}. {description}"
        
        # Trim to max length
        if len(description) > max_length:
            description = description[:max_length - 3] + "..."
        
        return description
    
    def save_html_file(self, html_content: str, file_path: str) -> None:
        """
        Save HTML content to file.
        
        Args:
            html_content: Complete HTML page content
            file_path: Path where to save the file
        """
        output_path = Path(file_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"Saved HTML file: {file_path}")
