"""
Advanced content generation using LangChain for better prompt management and content quality.
"""

import logging
from typing import Dict, List, Optional, Any
import importlib
import time
from .config import config

# Dynamically import LangChain modules to avoid linter import warnings when not installed
LANGCHAIN_IMPORTS_OK: bool = False

try:
    _prompts = importlib.import_module('langchain.prompts')
    _chains = importlib.import_module('langchain.chains')
    _schema_output_parser = importlib.import_module('langchain.schema.output_parser')
    _lc_openai = importlib.import_module('langchain_openai')
    # Prefer community callback import to avoid deprecation warnings
    try:
        _callbacks = importlib.import_module('langchain_community.callbacks.manager')
    except Exception:
        _callbacks = importlib.import_module('langchain.callbacks')

    ChatPromptTemplate = getattr(_prompts, 'ChatPromptTemplate')
    LLMChain = getattr(_chains, 'LLMChain')
    BaseOutputParserBase = getattr(_schema_output_parser, 'BaseOutputParser')
    ChatOpenAI = getattr(_lc_openai, 'ChatOpenAI')
    get_openai_callback = getattr(_callbacks, 'get_openai_callback')

    LANGCHAIN_IMPORTS_OK = True
except Exception:
    # Minimal fallbacks so the module can load without LangChain
    class BaseOutputParserBase:  # type: ignore
        def parse(self, text: str):
            return text

    ChatPromptTemplate = None  # type: ignore
    LLMChain = None  # type: ignore
    ChatOpenAI = None  # type: ignore

    def get_openai_callback():  # type: ignore
        class _DummyCtx:
            def __enter__(self):
                class _Dummy:
                    total_cost = 0.0
                    total_tokens = 0
                self.cb = _Dummy()
                return self.cb

            def __exit__(self, exc_type, exc, tb):
                return False

        return _DummyCtx()

class SEOContentOutputParser(BaseOutputParserBase):
    """Custom output parser for SEO content structure."""
    
    def parse(self, text: str) -> Dict[str, Any]:
        """Parse the LLM output into structured content."""
        lines = text.strip().split('\n')
        
        # Try to extract title, meta description, and content
        result = {
            'title': '',
            'meta_description': '',
            'content': text,
            'headings': [],
            'word_count': len(text.split())
        }
        
        # Look for structured elements
        current_section = 'content'
        content_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check for title indicators
            if line.lower().startswith('title:') or line.lower().startswith('titre:'):
                result['title'] = line.split(':', 1)[1].strip()
                continue
            
            # Check for meta description indicators
            if (line.lower().startswith('meta description:') or 
                line.lower().startswith('description:') or
                line.lower().startswith('meta:')):
                result['meta_description'] = line.split(':', 1)[1].strip()
                continue
            
            # Detect headings
            if line.startswith('#'):
                result['headings'].append(line)
                content_lines.append(line)
            else:
                content_lines.append(line)
        
        # If we found structured content, use it
        if content_lines:
            result['content'] = '\n'.join(content_lines)
        
        return result

class LangChainContentGenerator:
    """Advanced content generator using LangChain."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        if not LANGCHAIN_IMPORTS_OK:
            raise ImportError("LangChain is not installed. Please install with: pip install langchain langchain-openai")
        
        # Initialize ChatOpenAI
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0.7,
            max_tokens=2500,
            openai_api_key=config.openai_api_key
        )
        
        # Output parser
        self.output_parser = SEOContentOutputParser()
        
        # Initialize prompt templates
        self._setup_prompt_templates()
        
        # Initialize chains
        self._setup_chains()
    
    def _setup_prompt_templates(self):
        """Setup various prompt templates for different content types."""
        
        # Main SEO article template
        self.seo_article_template = ChatPromptTemplate.from_messages([
            ("system", """You are a professional SEO content writer with expertise in creating high-quality, search engine optimized articles. Your content should be:

- Comprehensive and informative (minimum 800 words)
- Well-structured with clear headings and subheadings
- Naturally incorporating the target keyword throughout
- Written in an engaging, professional tone
- Optimized for search engines while remaining readable
- Including relevant examples and actionable insights

Format your response with:
- Clear headings using ## and ###
- Well-organized paragraphs
- Natural keyword integration
- Valuable, unique information"""),
            
            ("human", """Write a comprehensive SEO-optimized article about: "{keyword}"

Target audience: {audience}
Content focus: {focus}
Tone: {tone}

Please create an in-depth article that provides real value to readers while being optimized for search engines.""")
        ])
        
        # Product review template
        self.product_review_template = ChatPromptTemplate.from_messages([
            ("system", """You are an expert product reviewer who creates detailed, unbiased reviews that help consumers make informed decisions. Your reviews should include:

- Detailed product analysis
- Pros and cons
- Comparison with alternatives
- User experience insights
- Clear recommendations
- SEO optimization"""),
            
            ("human", """Write a comprehensive product review for: "{keyword}"

Include detailed analysis of features, benefits, drawbacks, and recommendations.
Make it SEO-friendly while maintaining authenticity and helpfulness.""")
        ])
        
        # How-to guide template
        self.howto_guide_template = ChatPromptTemplate.from_messages([
            ("system", """You are an expert tutorial writer who creates clear, step-by-step guides that are easy to follow and highly actionable. Your guides should:

- Provide clear, numbered steps
- Include helpful tips and warnings
- Be comprehensive yet easy to understand
- Include relevant examples
- Be SEO optimized"""),
            
            ("human", """Create a comprehensive how-to guide for: "{keyword}"

Provide detailed, step-by-step instructions that beginners can follow.
Include tips, common mistakes to avoid, and additional resources.""")
        ])
        
        # Listicle template
        self.listicle_template = ChatPromptTemplate.from_messages([
            ("system", """You are a content creator who specializes in creating engaging, informative listicles that provide real value. Your listicles should:

- Have a compelling structure with numbered points
- Include detailed explanations for each item
- Provide actionable insights
- Be well-researched and accurate
- Include relevant examples"""),
            
            ("human", """Create an engaging listicle about: "{keyword}"

Structure it as a numbered list with detailed explanations for each point.
Make it comprehensive, informative, and SEO-friendly.""")
        ])
    
    def _setup_chains(self):
        """Setup LangChain chains for different content types."""
        
        self.seo_article_chain = LLMChain(
            llm=self.llm,
            prompt=self.seo_article_template,
            output_parser=self.output_parser
        )
        
        self.product_review_chain = LLMChain(
            llm=self.llm,
            prompt=self.product_review_template,
            output_parser=self.output_parser
        )
        
        self.howto_guide_chain = LLMChain(
            llm=self.llm,
            prompt=self.howto_guide_template,
            output_parser=self.output_parser
        )
        
        self.listicle_chain = LLMChain(
            llm=self.llm,
            prompt=self.listicle_template,
            output_parser=self.output_parser
        )
    
    def detect_content_type(self, keyword: str) -> str:
        """Detect the most appropriate content type based on keyword."""
        keyword_lower = keyword.lower()
        
        # Product review indicators
        review_indicators = ['best', 'top', 'review', 'vs', 'comparison', 'buying guide']
        if any(indicator in keyword_lower for indicator in review_indicators):
            return 'product_review'
        
        # How-to guide indicators
        howto_indicators = ['how to', 'how do', 'tutorial', 'guide', 'step by step', 'learn']
        if any(indicator in keyword_lower for indicator in howto_indicators):
            return 'howto_guide'
        
        # Listicle indicators
        listicle_indicators = ['tips', 'ways', 'methods', 'strategies', 'ideas', 'examples']
        if any(indicator in keyword_lower for indicator in listicle_indicators):
            return 'listicle'
        
        # Default to SEO article
        return 'seo_article'
    
    def generate_content(self, keyword: str, content_type: Optional[str] = None, 
                        custom_params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Generate content using LangChain with automatic content type detection.
        
        Args:
            keyword: Target keyword
            content_type: Optional content type override
            custom_params: Optional custom parameters for the prompt
            
        Returns:
            Dictionary with generated content and metadata
        """
        try:
            # Auto-detect content type if not provided
            if not content_type:
                content_type = self.detect_content_type(keyword)
            
            # Set default parameters
            params = {
                'keyword': keyword,
                'audience': 'general audience interested in the topic',
                'focus': 'comprehensive information and practical value',
                'tone': 'professional yet accessible'
            }
            
            # Update with custom parameters
            if custom_params:
                params.update(custom_params)
            
            # Select appropriate chain
            chain = self._get_chain_by_type(content_type)
            
            self.logger.info(f"Generating {content_type} content for: '{keyword}'")
            
            # Generate content with cost tracking
            with get_openai_callback() as cb:
                if content_type == 'seo_article':
                    result = chain.invoke(params)
                else:
                    result = chain.invoke({"keyword": keyword})
            
            # Parse result if it's a string
            if isinstance(result, str):
                result = self.output_parser.parse(result)
            
            # Add metadata
            result['content_type'] = content_type
            result['keyword'] = keyword
            result['generation_cost'] = cb.total_cost
            result['tokens_used'] = cb.total_tokens
            
            self.logger.info(f"Generated {result.get('word_count', 0)} words for '{keyword}' "
                           f"(Cost: ${cb.total_cost:.4f}, Tokens: {cb.total_tokens})")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error generating content for '{keyword}': {e}")
            raise
    
    def _get_chain_by_type(self, content_type: str) -> LLMChain:
        """Get the appropriate chain for content type."""
        chains = {
            'seo_article': self.seo_article_chain,
            'product_review': self.product_review_chain,
            'howto_guide': self.howto_guide_chain,
            'listicle': self.listicle_chain
        }
        
        return chains.get(content_type, self.seo_article_chain)
    
    def generate_batch_content(self, keywords: List[str], delay: float = 1.0) -> Dict[str, Dict]:
        """Generate content for multiple keywords with rate limiting and cost tracking."""
        results = {}
        total_cost = 0.0
        total_tokens = 0
        
        for i, keyword in enumerate(keywords):
            try:
                result = self.generate_content(keyword)
                results[keyword] = result
                
                total_cost += result.get('generation_cost', 0)
                total_tokens += result.get('tokens_used', 0)
                
                # Rate limiting
                if i < len(keywords) - 1:
                    time.sleep(delay)
                    
            except Exception as e:
                self.logger.error(f"Failed to generate content for '{keyword}': {e}")
                results[keyword] = None
        
        success_count = sum(1 for v in results.values() if v is not None)
        
        self.logger.info(f"Batch generation complete: {success_count}/{len(keywords)} successful")
        self.logger.info(f"Total cost: ${total_cost:.4f}, Total tokens: {total_tokens}")
        
        return results
    
    def create_custom_chain(self, template: str, name: str) -> LLMChain:
        """Create a custom chain with a user-provided template."""
        try:
            prompt = ChatPromptTemplate.from_template(template)
            chain = LLMChain(
                llm=self.llm,
                prompt=prompt,
                output_parser=self.output_parser
            )
            
            self.logger.info(f"Created custom chain: {name}")
            return chain
            
        except Exception as e:
            self.logger.error(f"Error creating custom chain '{name}': {e}")
            raise
    
    def update_model_settings(self, **kwargs):
        """Update LLM model settings."""
        valid_params = ['temperature', 'max_tokens', 'model']
        
        for param, value in kwargs.items():
            if param in valid_params:
                setattr(self.llm, param, value)
                self.logger.info(f"Updated {param} to {value}")
            else:
                self.logger.warning(f"Invalid parameter: {param}")
        
        # Recreate chains with new settings
        self._setup_chains()
