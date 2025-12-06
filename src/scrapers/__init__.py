"""Platform-specific scrapers for educational content"""
from .base import BaseScraper
from .coursera import CourseraScraper
from .udemy import UdemyScraper
from .freecodecamp import FreeCodeCampScraper
from .medium import MediumScraper
from .youtube import YouTubeScraper
from .realpython import RealPythonScraper

__all__ = [
    'BaseScraper',
    'CourseraScraper',
    'UdemyScraper',
    'FreeCodeCampScraper',
    'MediumScraper',
    'YouTubeScraper',
    'RealPythonScraper'
]

