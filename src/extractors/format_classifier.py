"""Format classification for learning resources"""
from typing import Any, Dict, List

from playwright.async_api import Page


class FormatClassifier:
    """Classifies learning resource formats"""
    
    async def classify(
        self,
        page: Page,
        scraped_data: Dict[str, Any]
    ) -> List[str]:
        """Classify content formats.
        
        Args:
            page: Playwright page
            scraped_data: Already scraped data
        
        Returns:
            List of format identifiers
        """
        formats = []
        
        # Check for video format
        if await self.detect_video(page, scraped_data):
            formats.append('video')
        
        # Check for text/article format
        word_count = scraped_data.get('word_count', 0)
        if word_count > 200:
            formats.append('text')
        
        # Check for interactive elements
        if await self.detect_interactive(page):
            formats.append('interactive_course')
        
        # Check for quiz elements
        if await self.detect_quiz(page):
            formats.append('quiz')
        
        # Default to text if nothing else detected
        if not formats:
            formats.append('text')
        
        return formats
    
    async def detect_video(self, page: Page, scraped_data: Dict[str, Any]) -> bool:
        """Detect if content includes video.
        
        Args:
            page: Playwright page
            scraped_data: Scraped data
        
        Returns:
            True if video detected
        """
        # YouTube is always video
        if scraped_data.get('platform') == 'youtube':
            return True
        
        # Check for video tags
        try:
            video_count = await page.locator('video').count()
            if video_count > 0:
                return True
        except Exception:
            pass
        
        # Check for video iframes
        try:
            iframe_selectors = [
                'iframe[src*="youtube.com"]',
                'iframe[src*="vimeo.com"]',
                'iframe[src*="wistia.com"]',
                'iframe[src*="player"]'
            ]
            
            for selector in iframe_selectors:
                try:
                    count = await page.locator(selector).count()
                    if count > 0:
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        
        # Check for video player classes
        try:
            video_player_classes = [
                '.video-player',
                '[class*="video-player"]',
                '.player',
                '[class*="wistia"]',
                '[id*="player"]'
            ]
            
            for selector in video_player_classes:
                try:
                    count = await page.locator(selector).count()
                    if count > 0:
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        
        return False
    
    async def detect_interactive(self, page: Page) -> bool:
        """Detect interactive course elements.
        
        Args:
            page: Playwright page
        
        Returns:
            True if interactive elements detected
        """
        interactive_selectors = [
            # Code editors
            '.codepen-embed',
            'iframe[src*="codepen"]',
            'iframe[src*="jsfiddle"]',
            'iframe[src*="repl.it"]',
            'iframe[src*="codesandbox"]',
            
            # Course modules
            '.course-modules',
            '[class*="curriculum"]',
            '[class*="syllabus"]',
            '.lessons',
            '[class*="lesson"]',
            
            # Interactive exercises
            '.exercise',
            '[class*="exercise"]',
            '.practice',
            '[class*="practice"]'
        ]
        
        for selector in interactive_selectors:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    return True
            except Exception:
                continue
        
        return False
    
    async def detect_quiz(self, page: Page) -> bool:
        """Detect quiz elements.
        
        Args:
            page: Playwright page
        
        Returns:
            True if quiz detected
        """
        quiz_selectors = [
            '.quiz',
            '[class*="quiz"]',
            '[data-testid*="quiz"]',
            '.assessment',
            '[class*="assessment"]',
            'form[class*="question"]'
        ]
        
        for selector in quiz_selectors:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    return True
            except Exception:
                continue
        
        return False

