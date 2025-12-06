"""RealPython platform scraper"""
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class RealPythonScraper(BaseScraper):
    """Scraper for RealPython tutorials"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'realpython'
        self.selectors = {
            'title': [
                'h1.article-title',
                'h1.course-title',
                'h1',
                'meta[property="og:title"]'
            ],
            'description': [
                '.article-body p:first-of-type',
                '.course-description',
                'meta[name="description"]',
                'meta[property="og:description"]'
            ],
            'author': [
                '.author-name',
                '[rel="author"]',
                '.byline a'
            ],
            'duration': [
                '.course-duration',
                '[class*="duration"]'
            ],
            'difficulty': [
                '.badge',
                '[class*="level"]',
                '[class*="difficulty"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape RealPython tutorial page.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            Scraped tutorial data
        """
        page = context.page
        url = context.request.url
        
        # Create base data
        data = self.create_base_data(url)
        
        # Extract title
        title = await self.extract_with_fallback(page, self.selectors['title'])
        if not title:
            title = await self.extract_meta_tag(page, property='og:title')
        data['title'] = title or 'Untitled Tutorial'
        
        # Extract description
        description = await self.extract_with_fallback(page, self.selectors['description'])
        if not description:
            description = await self.extract_meta_tag(page, name='description')
        data['description'] = description or ''
        
        # Extract author
        author = await self.extract_with_fallback(page, self.selectors['author'])
        data['author'] = author or ''
        
        # Extract duration
        duration = await self.extract_with_fallback(page, self.selectors['duration'])
        data['duration'] = duration or ''
        
        # Extract difficulty level
        difficulty = await self.extract_with_fallback(page, self.selectors['difficulty'])
        if difficulty:
            difficulty_lower = difficulty.lower()
            if 'basic' in difficulty_lower or 'beginner' in difficulty_lower:
                data['difficulty_level'] = 'beginner'
            elif 'intermediate' in difficulty_lower:
                data['difficulty_level'] = 'intermediate'
            elif 'advanced' in difficulty_lower:
                data['difficulty_level'] = 'advanced'
        
        # Extract text content
        content_selectors = [
            '.article-body',
            '.tutorial-content',
            'article',
            'main'
        ]
        text_content = await self.extract_text_content(page, content_selectors)
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        # Estimate reading time if not already set and we have word count
        if not data.get('duration') and data['word_count'] > 0:
            minutes = max(1, data['word_count'] // 200)
            data['duration'] = f'{minutes} min read'
        
        return data

