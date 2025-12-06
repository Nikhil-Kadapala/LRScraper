"""Content validator for scraped data quality"""
from typing import Dict, Any


class ContentValidator:
    """Validates scraped content for quality and completeness"""
    
    def __init__(self, min_word_count: int = 200):
        """Initialize content validator.
        
        Args:
            min_word_count: Minimum word count for quality validation
        """
        self.min_word_count = min_word_count
    
    def validate(self, data: Dict[str, Any]) -> bool:
        """Validate scraped content.
        
        Args:
            data: Scraped data dictionary
        
        Returns:
            True if content meets quality standards
        """
        # Check required fields
        required_fields = ['url', 'title', 'platform']
        for field in required_fields:
            if not data.get(field):
                return False
        
        # Check word count
        word_count = data.get('word_count', 0)
        
        # Allow videos with low word count
        formats = data.get('formats', [])
        has_video = 'video' in formats
        
        if not has_video and word_count < self.min_word_count:
            return False
        
        return True
    
    def get_validation_issues(self, data: Dict[str, Any]) -> list:
        """Get list of validation issues.
        
        Args:
            data: Scraped data dictionary
        
        Returns:
            List of validation issue descriptions
        """
        issues = []
        
        # Check required fields
        required_fields = {
            'url': 'Missing URL',
            'title': 'Missing title',
            'platform': 'Missing platform'
        }
        
        for field, message in required_fields.items():
            if not data.get(field):
                issues.append(message)
        
        # Check word count
        word_count = data.get('word_count', 0)
        formats = data.get('formats', [])
        has_video = 'video' in formats
        
        if not has_video and word_count < self.min_word_count:
            issues.append(f'Word count too low: {word_count} (min: {self.min_word_count})')
        
        return issues

