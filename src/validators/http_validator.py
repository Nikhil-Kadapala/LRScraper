"""HTTP validator for pre-scrape validation"""
from typing import Optional

from crawlee.crawlers import PlaywrightCrawlingContext


class ValidationResult:
    """Result of HTTP validation"""
    
    def __init__(self, valid: bool, error: Optional[str] = None):
        self.valid = valid
        self.error = error


class HTTPValidator:
    """Validates HTTP responses before scraping"""
    
    def __init__(self, min_content_size: int = 200):
        """Initialize HTTP validator.
        
        Args:
            min_content_size: Minimum acceptable content size in bytes
        """
        self.min_content_size = min_content_size
    
    async def validate(self, context: PlaywrightCrawlingContext) -> ValidationResult:
        """Validate HTTP response.
        
        Args:
            context: Playwright crawling context
        
        Returns:
            ValidationResult with status and error message
        """
        response = context.response
        
        if not response:
            return ValidationResult(False, 'No response received')
        
        # Check status code
        status = response.status
        
        # Skip not found and gone
        if status == 404 or status == 410:
            return ValidationResult(False, f'Page not found: {status}')
        
        # Skip server errors
        if status >= 500:
            return ValidationResult(False, f'Server error: {status}')
        
        # Accept 2xx and 3xx
        if status >= 400:
            return ValidationResult(False, f'HTTP error: {status}')
        
        # Check content type
        content_type = response.headers.get('content-type', '').lower()
        
        valid_types = ['text/html', 'application/xhtml', 'application/xhtml+xml']
        is_html = any(valid_type in content_type for valid_type in valid_types)
        
        if not is_html:
            return ValidationResult(False, f'Invalid content type: {content_type}')
        
        # Check content size
        try:
            content = await context.page.content()
            content_size = len(content.encode('utf-8'))
            
            if content_size < self.min_content_size:
                return ValidationResult(
                    False,
                    f'Content too small: {content_size} bytes (min: {self.min_content_size})'
                )
        except Exception as e:
            return ValidationResult(False, f'Failed to read content: {e}')
        
        return ValidationResult(True)

