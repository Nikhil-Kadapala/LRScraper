"""Base scraper class for all platform-specific scrapers"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from crawlee.crawlers import PlaywrightCrawlingContext
from playwright.async_api import Locator, Page


class BaseScraper(ABC):
    """Abstract base class for platform-specific scrapers"""
    
    def __init__(self):
        """Initialize base scraper"""
        self.platform_name: Optional[str] = None
        self.selectors: Dict[str, List[str]] = {}
    
    @abstractmethod
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape content from page.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            Dictionary with scraped data
        """
        pass
    
    async def extract_with_fallback(
        self,
        page: Page,
        selectors: List[str],
        attribute: Optional[str] = None
    ) -> Optional[str]:
        """Extract text with fallback selectors.
        
        Args:
            page: Playwright page
            selectors: List of CSS selectors to try
            attribute: Optional attribute to extract (e.g., 'href', 'content')
        
        Returns:
            Extracted text or None
        """
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                
                # Wait briefly for element
                await locator.wait_for(timeout=2000, state='attached')
                
                if attribute:
                    value = await locator.get_attribute(attribute)
                    if value:
                        return value.strip()
                else:
                    text = await locator.text_content()
                    if text:
                        return text.strip()
            except Exception:
                continue
        
        return None
    
    async def extract_all_with_fallback(
        self,
        page: Page,
        selectors: List[str]
    ) -> List[str]:
        """Extract all matching elements with fallback selectors.
        
        Args:
            page: Playwright page
            selectors: List of CSS selectors to try
        
        Returns:
            List of extracted text values
        """
        for selector in selectors:
            try:
                locators = await page.locator(selector).all()
                if locators:
                    texts = []
                    for loc in locators:
                        text = await loc.text_content()
                        if text:
                            texts.append(text.strip())
                    if texts:
                        return texts
            except Exception:
                continue
        
        return []
    
    async def extract_text_content(self, page: Page, selectors: Optional[List[str]] = None) -> str:
        """Extract main text content from page.
        
        Args:
            page: Playwright page
            selectors: Optional specific selectors for main content
        
        Returns:
            Extracted text content
        """
        if selectors:
            # Try specific content selectors
            for selector in selectors:
                try:
                    locator = page.locator(selector).first
                    text = await locator.text_content()
                    if text and len(text) > 100:
                        return text.strip()
                except Exception:
                    continue
        
        # Fallback to common content containers
        common_selectors = [
            'article',
            'main',
            '[role="main"]',
            '.content',
            '.post-content',
            '.article-content',
            '#content'
        ]
        
        for selector in common_selectors:
            try:
                locator = page.locator(selector).first
                text = await locator.text_content()
                if text and len(text) > 100:
                    return text.strip()
            except Exception:
                continue
        
        # Ultimate fallback: body text
        try:
            body_text = await page.locator('body').text_content()
            return body_text.strip() if body_text else ''
        except Exception:
            return ''
    
    def extract_word_count(self, text: str) -> int:
        """Calculate word count from text.
        
        Args:
            text: Text content
        
        Returns:
            Word count
        """
        if not text:
            return 0
        return len(text.split())
    
    def extract_preview_text(self, text: str, words: int = 200) -> str:
        """Extract first N words from text.
        
        Args:
            text: Text content
            words: Number of words to extract
        
        Returns:
            Preview text
        """
        if not text:
            return ''
        
        words_list = text.split()
        preview_words = words_list[:words]
        return ' '.join(preview_words)
    
    async def extract_meta_tag(
        self,
        page: Page,
        name: Optional[str] = None,
        property: Optional[str] = None
    ) -> Optional[str]:
        """Extract content from meta tag.
        
        Args:
            page: Playwright page
            name: Meta tag name attribute
            property: Meta tag property attribute
        
        Returns:
            Meta tag content or None
        """
        try:
            if name:
                selector = f'meta[name="{name}"]'
            elif property:
                selector = f'meta[property="{property}"]'
            else:
                return None
            
            return await self.extract_with_fallback(page, [selector], attribute='content')
        except Exception:
            return None
    
    def create_base_data(self, url: str) -> Dict[str, Any]:
        """Create base data structure with common fields.
        
        Args:
            url: Page URL
        
        Returns:
            Base data dictionary
        """
        return {
            'url': url,
            'platform': self.platform_name,
            'validation_status': 'success',
            'scraped_at': datetime.utcnow().isoformat() + 'Z'
        }

