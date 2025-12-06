"""freeCodeCamp platform scraper"""
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class FreeCodeCampScraper(BaseScraper):
    """Scraper for freeCodeCamp articles and tutorials"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'freecodecamp'
        self.selectors = {
            'title': [
                'h1.post-full-title',
                'h1.article-title',
                'h1',
                'meta[property="og:title"]'
            ],
            'description': [
                '.post-full-excerpt',
                'meta[name="description"]',
                'meta[property="og:description"]'
            ],
            'author': [
                '.author-name',
                '[rel="author"]',
                '.post-card-byline-content a'
            ],
            'reading_time': [
                '.reading-time',
                '[class*="reading"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape freeCodeCamp article page.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            Scraped article data
        """
        page = context.page
        url = context.request.url
        
        # Create base data
        data = self.create_base_data(url)
        
        # Extract title
        title = await self.extract_with_fallback(page, self.selectors['title'])
        if not title:
            title = await self.extract_meta_tag(page, property='og:title')
        data['title'] = title or 'Untitled Article'
        
        # Extract description
        description = await self.extract_with_fallback(page, self.selectors['description'])
        if not description:
            description = await self.extract_meta_tag(page, name='description')
        data['description'] = description or ''
        
        # Extract author
        author = await self.extract_with_fallback(page, self.selectors['author'])
        data['author'] = author or ''
        
        # Extract reading time as duration
        reading_time = await self.extract_with_fallback(page, self.selectors['reading_time'])
        if reading_time:
            data['duration'] = reading_time
        
        # Extract text content
        content_selectors = [
            '.post-full-content',
            'article',
            '.article-body',
            'main'
        ]
        text_content = await self.extract_text_content(page, content_selectors)
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        # Estimate reading time if not found
        if not data.get('duration') and data['word_count'] > 0:
            # Average reading speed: 200 words/minute
            minutes = max(1, data['word_count'] // 200)
            data['duration'] = f'{minutes} min read'
        
        return data

