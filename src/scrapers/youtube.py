"""YouTube platform scraper"""
import re
from typing import Any, Dict

from crawlee.crawlers import PlaywrightCrawlingContext

from .base import BaseScraper


class YouTubeScraper(BaseScraper):
    """Scraper for YouTube videos"""
    
    def __init__(self):
        super().__init__()
        self.platform_name = 'youtube'
        self.selectors = {
            'title': [
                'h1.ytd-watch-metadata',
                'h1.title',
                'meta[property="og:title"]'
            ],
            'description': [
                '#description',
                'meta[property="og:description"]',
                'meta[name="description"]'
            ],
            'author': [
                'ytd-channel-name a',
                'link[itemprop="name"]',
                '.ytd-channel-name'
            ],
            'duration': [
                'meta[itemprop="duration"]',
                '.ytp-time-duration'
            ],
            'views': [
                '#info .view-count',
                'meta[itemprop="interactionCount"]'
            ]
        }
    
    async def scrape(self, context: PlaywrightCrawlingContext) -> Dict[str, Any]:
        """Scrape YouTube video page.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            Scraped video data
        """
        page = context.page
        url = context.request.url
        
        # Create base data
        data = self.create_base_data(url)
        
        # Extract title
        title = await self.extract_with_fallback(page, self.selectors['title'])
        if not title:
            title = await self.extract_meta_tag(page, property='og:title')
        data['title'] = title or 'Untitled Video'
        
        # Extract description
        description = await self.extract_with_fallback(page, self.selectors['description'])
        if not description:
            description = await self.extract_meta_tag(page, name='description')
        data['description'] = description or ''
        
        # Extract author/channel
        author = await self.extract_with_fallback(page, self.selectors['author'])
        data['author'] = author or ''
        
        # Extract duration
        duration_meta = await self.extract_meta_tag(page, name='itemprop', property='duration')
        if duration_meta:
            # Parse ISO 8601 duration (PT1H23M45S)
            duration_str = self.parse_iso_duration(duration_meta)
            data['duration'] = duration_str
        else:
            duration = await self.extract_with_fallback(page, self.selectors['duration'])
            if duration:
                data['duration'] = duration
        
        # Extract view count
        views_text = await self.extract_with_fallback(page, self.selectors['views'])
        if views_text:
            # Extract number from text
            views_match = re.search(r'([\d,]+)', views_text)
            if views_match:
                try:
                    views = int(views_match.group(1).replace(',', ''))
                    data['views'] = views
                except ValueError:
                    pass
        
        # Extract text content from description
        text_content = description or ''
        data['word_count'] = self.extract_word_count(text_content)
        data['preview_text'] = self.extract_preview_text(text_content)
        
        # YouTube videos are always video format
        data['formats'] = ['video']
        
        return data
    
    def parse_iso_duration(self, duration: str) -> str:
        """Parse ISO 8601 duration to readable format.
        
        Args:
            duration: ISO 8601 duration string (e.g., PT1H23M45S)
        
        Returns:
            Readable duration string
        """
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
        if not match:
            return duration
        
        hours, minutes, seconds = match.groups()
        
        parts = []
        if hours:
            parts.append(f'{hours}h')
        if minutes:
            parts.append(f'{minutes}m')
        if seconds:
            parts.append(f'{seconds}s')
        
        return ' '.join(parts) if parts else '0s'

