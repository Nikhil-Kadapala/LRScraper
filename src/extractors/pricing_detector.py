"""Pricing detection for learning resources"""
import re
from typing import Any, Dict, Optional

from playwright.async_api import Page


class PricingDetector:
    """Detects pricing information from learning resource pages"""
    
    def __init__(self):
        """Initialize pricing detector"""
        self.free_patterns = [
            r'\bfree\b',
            r'no cost',
            r'gratis',
            r'\$0\b',
            r'\b0\.00\b',
            r'audit',
            r'free trial',
            r'free course'
        ]
        
        self.paid_patterns = [
            r'\$\d+',
            r'€\d+',
            r'£\d+',
            r'\bUSD\b',
            r'\buy\b',
            r'purchase',
            r'\bpay\b',
            r'payment',
            r'subscribe',
            r'subscription'
        ]
        
        self.freemium_patterns = [
            r'free tier',
            r'upgrade',
            r'premium',
            r'\bpro\b',
            r'limited access',
            r'full access'
        ]
    
    async def detect(
        self,
        page: Page,
        scraped_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect pricing information.
        
        Args:
            page: Playwright page
            scraped_data: Already scraped data containing text
        
        Returns:
            Dictionary with pricing information
        """
        # Get text content for analysis
        page_text = scraped_data.get('preview_text', '')
        if not page_text:
            page_text = scraped_data.get('description', '')
        
        page_text_lower = page_text.lower()
        
        # Check page for price elements
        try:
            # Look for common price selectors
            price_selectors = [
                '.price',
                '[class*="price"]',
                '[data-testid*="price"]',
                '[class*="cost"]',
                '.pricing'
            ]
            
            price_elements = []
            for selector in price_selectors:
                try:
                    elements = await page.locator(selector).all()
                    for element in elements[:5]:  # Limit to first 5
                        text = await element.text_content()
                        if text:
                            price_elements.append(text.lower())
                except Exception:
                    continue
            
            price_text = ' '.join(price_elements)
        except Exception:
            price_text = ''
        
        # Combine all text for analysis
        combined_text = f'{page_text_lower} {price_text}'
        
        # Check for patterns
        has_free = any(re.search(pattern, combined_text, re.IGNORECASE) 
                      for pattern in self.free_patterns)
        has_paid = any(re.search(pattern, combined_text, re.IGNORECASE) 
                      for pattern in self.paid_patterns)
        has_freemium = any(re.search(pattern, combined_text, re.IGNORECASE) 
                          for pattern in self.freemium_patterns)
        
        # Platform-specific logic
        platform = scraped_data.get('platform', '')
        
        if platform == 'youtube':
            # YouTube is generally free
            pricing = 'free'
            # Check for membership content
            if 'member' in combined_text or 'join' in combined_text:
                pricing = 'freemium'
        elif platform == 'freecodecamp':
            # freeCodeCamp is generally free
            pricing = 'free'
        elif platform == 'medium':
            # Check for paywall
            if scraped_data.get('has_paywall'):
                pricing = 'paid'
            elif 'member' in combined_text:
                pricing = 'freemium'
            else:
                pricing = 'free'
        else:
            # General detection logic
            if has_freemium or (has_free and has_paid):
                pricing = 'freemium'
            elif has_paid:
                pricing = 'paid'
            elif has_free:
                pricing = 'free'
            else:
                pricing = 'unknown'
        
        # Try to extract price amount
        price_amount = self.extract_price_amount(combined_text)
        
        result = {'pricing': pricing}
        
        if price_amount:
            result['price_amount'] = price_amount['amount']
            result['price_currency'] = price_amount['currency']
        
        return result
    
    def extract_price_amount(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract numeric price and currency from text.
        
        Args:
            text: Text to search
        
        Returns:
            Dictionary with amount and currency, or None
        """
        # Common currency patterns
        currency_patterns = [
            (r'\$(\d+(?:\.\d{2})?)', 'USD'),
            (r'€(\d+(?:\.\d{2})?)', 'EUR'),
            (r'£(\d+(?:\.\d{2})?)', 'GBP'),
            (r'(\d+(?:\.\d{2})?)\s*USD', 'USD'),
            (r'(\d+(?:\.\d{2})?)\s*EUR', 'EUR'),
            (r'(\d+(?:\.\d{2})?)\s*GBP', 'GBP')
        ]
        
        for pattern, currency in currency_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    amount = float(match.group(1))
                    return {
                        'amount': amount,
                        'currency': currency
                    }
                except (ValueError, IndexError):
                    continue
        
        return None

