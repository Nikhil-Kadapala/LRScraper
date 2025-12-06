"""Udemy platform scraper"""
import re
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class UdemyScraper(BaseScraper):
    """Scraper for Udemy courses"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'udemy'
        self.selectors = {
            'title': [
                '[data-purpose="course-header-title"]',
                'h1.clp-lead__title',
                'h1.udlite-heading-xl',
                'h1'
            ],
            'description': [
                '[data-purpose="safely-set-inner-html:description:description"]',
                '.course-description',
                '[class*="description"]',
                'meta[name="description"]'
            ],
            'instructor': [
                '[data-purpose="instructor-name-top"]',
                '.instructor-name',
                '[class*="instructor"]'
            ],
            'duration': [
                '[data-purpose="video-content-length"]',
                '.curriculum-length',
                '[class*="duration"]'
            ],
            'rating': [
                '[data-purpose="rating-number"]',
                '.star-rating-module--rating-number',
                '[class*="rating"]'
            ],
            'rating_count': [
                '[data-purpose="rating-count"]',
                '[class*="rating-count"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape Udemy course page.
        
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
        
        # Extract instructor
        instructor = await self.extract_with_fallback(page, self.selectors['instructor'])
        data['author'] = instructor or ''
        
        # Extract duration
        duration = await self.extract_with_fallback(page, self.selectors['duration'])
        data['duration'] = duration or ''
        
        # Extract rating
        rating_text = await self.extract_with_fallback(page, self.selectors['rating'])
        if rating_text:
            rating_match = re.search(r'(\d+\.?\d*)', rating_text)
            if rating_match:
                try:
                    data['rating'] = float(rating_match.group(1))
                except ValueError:
                    pass
        
        # Extract rating count
        rating_count_text = await self.extract_with_fallback(page, self.selectors['rating_count'])
        if rating_count_text:
            # Extract number, removing commas
            count_match = re.search(r'([\d,]+)', rating_count_text)
            if count_match:
                try:
                    data['rating_count'] = int(count_match.group(1).replace(',', ''))
                except ValueError:
                    pass
        
        # Extract text content
        content_selectors = ['[data-purpose="course-description"]', 'article', 'main']
        text_content = await self.extract_text_content(page, content_selectors)
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        return data

