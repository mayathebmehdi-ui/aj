"""OpenAI integration for content generation with LangChain support."""

import openai
import logging
import time
from typing import Optional, Dict
from .config import config

# Try to import LangChain components
try:
    from .langchain_content_generator import LangChainContentGenerator
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

class ContentGenerator:
    """Handles AI content generation using OpenAI GPT-4 with optional LangChain support."""
    
    def __init__(self, use_langchain: bool = True):
        self.client = None  # lazy init to avoid requiring API key at import/CLI startup
        self.logger = logging.getLogger(__name__)
        self.use_langchain = use_langchain and LANGCHAIN_AVAILABLE
        
        # Initialize LangChain generator if available and requested
        if self.use_langchain:
            try:
                self.langchain_generator = LangChainContentGenerator()
                self.logger.info("LangChain content generator initialized successfully")
            except Exception as e:
                self.logger.warning(f"Failed to initialize LangChain generator: {e}")
                self.use_langchain = False
                self.langchain_generator = None
        else:
            self.langchain_generator = None
            if not LANGCHAIN_AVAILABLE:
                self.logger.info("LangChain not available, using basic OpenAI integration")
        
        # Default prompt template - can be customized
        self.prompt_template = """Write a comprehensive, SEO-optimized article about "{keyword}". 

The article should be:
- At least 800 words long
- Well-structured with subheadings
- Informative and engaging
- Naturally incorporating the keyword throughout
- Written in a professional yet accessible tone

Please provide only the article content without any meta-commentary or explanations."""
    
    def set_prompt_template(self, template: str) -> None:
        """
        Set a custom prompt template.
        
        Args:
            template: Prompt template with {keyword} placeholder
        """
        if '{keyword}' not in template:
            raise ValueError("Prompt template must contain {keyword} placeholder")
        
        self.prompt_template = template
        self.logger.info("Updated prompt template")
    
    def generate_content(self, keyword: str, max_retries: int = 3, 
                        content_type: Optional[str] = None) -> str:
        """
        Generate content for a given keyword using OpenAI API or LangChain.
        
        Args:
            keyword: The target keyword for content generation
            max_retries: Maximum number of retry attempts
            content_type: Optional content type for LangChain (auto-detected if not provided)
            
        Returns:
            Generated article content as string
            
        Raises:
            Exception: If content generation fails after max retries
        """
        # Use LangChain if available
        if self.use_langchain and self.langchain_generator:
            try:
                result = self.langchain_generator.generate_content(keyword, content_type)
                return result.get('content', result) if isinstance(result, dict) else str(result)
            except Exception as e:
                self.logger.warning(f"LangChain generation failed, falling back to basic OpenAI: {e}")
                # Fall back to basic OpenAI generation
        
        # Basic OpenAI generation
        prompt = self.prompt_template.format(keyword=keyword)
        
        for attempt in range(max_retries):
            try:
                self.logger.info(f"Generating content for keyword: '{keyword}' (attempt {attempt + 1})")
                
                client = self._ensure_client()
                response = client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional content writer specializing in SEO-optimized articles. Write high-quality, original content that provides real value to readers."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=2500,
                    temperature=0.7,
                    top_p=1,
                    frequency_penalty=0.3,
                    presence_penalty=0.3
                )
                
                content = response.choices[0].message.content.strip()
                
                if not content:
                    raise ValueError("Empty response from OpenAI API")
                
                self.logger.info(f"Successfully generated {len(content)} characters for '{keyword}'")
                
                return content
                
            except openai.RateLimitError as e:
                self.logger.warning(f"Rate limit exceeded, waiting before retry: {e}")
                if attempt < max_retries - 1:
                    time.sleep(60)  # Wait 1 minute before retry
                    continue
                raise Exception(f"Rate limit exceeded after {max_retries} attempts")
                
            except openai.APIError as e:
                self.logger.error(f"OpenAI API error: {e}")
                if attempt < max_retries - 1:
                    time.sleep(10)  # Wait 10 seconds before retry
                    continue
                raise Exception(f"OpenAI API error after {max_retries} attempts: {e}")
                
            except Exception as e:
                self.logger.error(f"Unexpected error generating content: {e}")
                if attempt < max_retries - 1:
                    time.sleep(5)
                    continue
                raise Exception(f"Content generation failed after {max_retries} attempts: {e}")

    def _ensure_client(self):
        """Create OpenAI client on demand and validate API key."""
        if self.client is None:
            if not config.openai_api_key:
                raise ValueError("OPENAI_API_KEY is missing in config.env; cannot generate content.")
            self.client = openai.OpenAI(api_key=config.openai_api_key)
        return self.client
    
    def generate_batch_content(self, keywords: list, delay: float = 1.0) -> Dict[str, str]:
        """
        Generate content for multiple keywords with rate limiting.
        
        Args:
            keywords: List of keywords to generate content for
            delay: Delay between API calls in seconds
            
        Returns:
            Dictionary mapping keywords to generated content
        """
        results = {}
        
        for i, keyword in enumerate(keywords):
            try:
                content = self.generate_content(keyword)
                results[keyword] = content
                
                # Add delay between requests to respect rate limits
                if i < len(keywords) - 1:  # Don't delay after last request
                    time.sleep(delay)
                    
            except Exception as e:
                self.logger.error(f"Failed to generate content for '{keyword}': {e}")
                results[keyword] = None
        
        success_count = sum(1 for v in results.values() if v is not None)
        self.logger.info(f"Generated content for {success_count}/{len(keywords)} keywords")
        
        return results
    
    def get_generator_info(self) -> Dict[str, any]:
        """Get information about the current generator configuration."""
        info = {
            'langchain_available': LANGCHAIN_AVAILABLE,
            'using_langchain': self.use_langchain,
            'generator_type': 'LangChain' if self.use_langchain else 'Basic OpenAI'
        }
        
        if self.use_langchain and self.langchain_generator:
            info['supported_content_types'] = ['seo_article', 'product_review', 'howto_guide', 'listicle']
            info['auto_content_detection'] = True
        else:
            info['supported_content_types'] = ['generic']
            info['auto_content_detection'] = False
            
        return info
    
    def switch_to_basic_mode(self):
        """Switch to basic OpenAI mode (disable LangChain)."""
        self.use_langchain = False
        self.logger.info("Switched to basic OpenAI mode")
    
    def switch_to_langchain_mode(self):
        """Switch to LangChain mode if available."""
        if LANGCHAIN_AVAILABLE:
            if not self.langchain_generator:
                try:
                    self.langchain_generator = LangChainContentGenerator()
                    self.use_langchain = True
                    self.logger.info("Switched to LangChain mode")
                except Exception as e:
                    self.logger.error(f"Failed to switch to LangChain mode: {e}")
            else:
                self.use_langchain = True
                self.logger.info("Switched to LangChain mode")
        else:
            self.logger.warning("LangChain not available, staying in basic mode")
