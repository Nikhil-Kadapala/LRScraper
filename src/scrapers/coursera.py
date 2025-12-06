"""Coursera platform scraper"""
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class CourseraScraper(BaseScraper):
    """Scraper for Coursera courses"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'coursera'
        self.selectors = {
            'title': [
                'h1.cds-119',
                'h1[data-e2e="course-title"]',
                'h1.banner-title',
                'h1'
            ],
            'description': [
                '.cds-119.css-h1jogs-Paragraph',
                '[data-testid="course-description"]',
                '.description',
                'meta[name="description"]'
            ],
            'instructor': [
                '.cds-CommonCard-instructorName',
                '[data-testid="instructor-name"]',
                '.instructor-name',
                '[class*="instructor"]'
            ],
            'duration': [
                '[data-testid="course-duration"]',
                '.duration',
                '[class*="duration"]'
            ],
            'rating': [
                '[data-testid="rating"]',
                '.ratings-text',
                '[class*="rating"]'
            ],
            'difficulty': [
                '[data-testid="difficulty-level"]',
                '.difficulty',
                '[class*="level"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape Coursera course page.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            Scraped course data
        """
        page = context.page
        url = context.request.url
        
        # Create base data
        data = self.create_base_data(url)
        
        # Extract title
        title = await self.extract_with_fallback(page, self.selectors['title'])
        if not title:
            title = await self.extract_meta_tag(page, property='og:title')
        data['title'] = title or 'Untitled Course'
        
        # Extract description
        description = await self.extract_with_fallback(page, self.selectors['description'])
        if not description:
            description = await self.extract_meta_tag(page, name='description')
        data['description'] = description or ''
        
        # Extract instructor/author
        instructor = await self.extract_with_fallback(page, self.selectors['instructor'])
        data['author'] = instructor or ''
        
        # Extract duration
        duration = await self.extract_with_fallback(page, self.selectors['duration'])
        data['duration'] = duration or ''
        
        # Extract rating
        rating_text = await self.extract_with_fallback(page, self.selectors['rating'])
        if rating_text:
            # Try to extract numeric rating
            import re
            rating_match = re.search(r'(\d+\.?\d*)', rating_text)
            if rating_match:
                try:
                    data['rating'] = float(rating_match.group(1))
                except ValueError:
                    pass
        
        # Extract difficulty level
        difficulty = await self.extract_with_fallback(page, self.selectors['difficulty'])
        if difficulty:
            difficulty_lower = difficulty.lower()
            if 'beginner' in difficulty_lower:
                data['difficulty_level'] = 'beginner'
            elif 'intermediate' in difficulty_lower:
                data['difficulty_level'] = 'intermediate'
            elif 'advanced' in difficulty_lower:
                data['difficulty_level'] = 'advanced'
        
        # Extract text content
        content_selectors = ['article', 'main', '.course-content', '.description']
        text_content = await self.extract_text_content(page, content_selectors)
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        return data

