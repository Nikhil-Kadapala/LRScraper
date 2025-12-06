"""Medium platform scraper"""
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class MediumScraper(BaseScraper):
    """Scraper for Medium articles"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'medium'
        self.selectors = {
            'title': [
                'h1[data-testid="storyTitle"]',
                'h1',
                'article h1',
                'meta[property="og:title"]'
            ],
            'description': [
                'h2.subtitle',
                '.pw-subtitle-paragraph',
                'meta[name="description"]',
                'meta[property="og:description"]'
            ],
            'author': [
                'a[rel="author"]',
                '.pw-author-name',
                '[data-testid="authorName"]',
                'meta[name="author"]'
            ],
            'reading_time': [
                '[data-testid="storyReadTime"]',
                '.reading-time',
                'span[class*="readingTime"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape Medium article page.
        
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
        
        # Extract description/subtitle
        description = await self.extract_with_fallback(page, self.selectors['description'])
        if not description:
            description = await self.extract_meta_tag(page, name='description')
        data['description'] = description or ''
        
        # Extract author
        author = await self.extract_with_fallback(page, self.selectors['author'])
        if not author:
            author = await self.extract_meta_tag(page, name='author')
        data['author'] = author or ''
        
        # Extract reading time
        reading_time = await self.extract_with_fallback(page, self.selectors['reading_time'])
        if reading_time:
            data['duration'] = reading_time
        
        # Extract text content
        content_selectors = [
            'article',
            '[class*="article"]',
            'main'
        ]
        text_content = await self.extract_text_content(page, content_selectors)
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        # Estimate reading time if not found
        if not data.get('duration') and data['word_count'] > 0:
            minutes = max(1, data['word_count'] // 200)
            data['duration'] = f'{minutes} min read'
        
        # Check for paywall indicator
        try:
            paywall = await page.locator('[data-testid="paywall"]').count()
            if paywall > 0:
                data['has_paywall'] = True
        except Exception:
            pass
        
        return data

