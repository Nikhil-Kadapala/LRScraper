"""Learning Resource Content Validator + Scraper - Main Module"""
import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from apify import Actor
from camoufox import AsyncNewBrowser
from crawlee.browsers import BrowserPool, PlaywrightBrowserController, PlaywrightBrowserPlugin
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext
from typing_extensions import override

from .scrapers import (
    BaseScraper, CourseraScraper, UdemyScraper, FreeCodeCampScraper,
    MediumScraper, YouTubeScraper, RealPythonScraper
)
from .validators import HTTPValidator, ContentValidator
from .extractors import PricingDetector, FormatClassifier, QualityScorer
from .llm import LLMQualityAssessor


class CamoufoxPlugin(PlaywrightBrowserPlugin):
    """Browser plugin that uses Camoufox Browser"""
    
    @override
    async def new_browser(self) -> PlaywrightBrowserController:
        if not self._playwright:
            raise RuntimeError('Playwright browser plugin is not initialized.')
        
        return PlaywrightBrowserController(
            browser=await AsyncNewBrowser(self._playwright, headless=True),
            max_open_pages_per_browser=1,
            header_generator=None,
        )


async def main() -> None:
    """Main entry point for the Content Validator + Scraper Actor."""
    async with Actor:
        # Get input
        actor_input = await Actor.get_input() or {}
        
        # Get source URLs (from Actor 1, dataset, or direct input)
        urls = await get_source_urls(actor_input)
        
        if not urls:
            Actor.log.error('No URLs to process')
            await Actor.exit(exit_code=1)
            return
        
        Actor.log.info(f'Processing {len(urls)} URLs')
        
        # Initialize components
        scrapers = initialize_scrapers()
        validators = initialize_validators(actor_input)
        extractors = initialize_extractors()
        llm_assessor = initialize_llm_assessor(actor_input)
        
        # Create crawler
        crawler = create_crawler(actor_input, scrapers, validators, extractors, llm_assessor)
        
        # Run crawler
        await crawler.run(urls)
        
        Actor.log.info('Scraping complete')


async def get_source_urls(actor_input: Dict[str, Any]) -> List[str]:
    """Get source URLs from various input sources.
    
    Args:
        actor_input: Actor input dictionary
    
    Returns:
        List of URLs to process
    """
    # Option 1: Call Actor 1 if topics provided
    if actor_input.get('topics'):
        Actor.log.info('Calling Actor 1 to generate URLs...')
        
        actor1_run = await Actor.call(
            actor_id='nikhilk/learning-resource-url-generator',  # Update with your username
            run_input={
                'topics': actor_input['topics'],
                'maxUrlsPerTopic': actor_input.get('maxUrlsPerTopic', 10),
                'targetDomains': actor_input.get('targetDomains'),
                'openRouterModel': actor_input.get('openRouterModel')
            }
        )
        
        if not actor1_run:
            raise RuntimeError('Actor 1 failed to run')
        
        dataset_id = actor1_run['defaultDatasetId']
        Actor.log.info(f'Actor 1 completed. Dataset: {dataset_id}')
    
    # Option 2: Use provided dataset ID
    elif actor_input.get('sourceDatasetId'):
        dataset_id = actor_input['sourceDatasetId']
        Actor.log.info(f'Using provided dataset: {dataset_id}')
    
    # Option 3: Use Actor 1 run ID
    elif actor_input.get('sourceActorRunId'):
        run_id = actor_input['sourceActorRunId']
        Actor.log.info(f'Getting dataset from Actor run: {run_id}')
        
        run_client = Actor.apify_client.run(run_id)
        run_info = await run_client.get()
        dataset_id = run_info['defaultDatasetId']
    
    # Option 4: Direct URL list
    elif actor_input.get('startUrls'):
        Actor.log.info('Using direct URL list from input')
        return [item['url'] for item in actor_input['startUrls']]
    
    else:
        raise ValueError('No URL source provided. Use topics, sourceDatasetId, sourceActorRunId, or startUrls')
    
    # Read dataset
    dataset_client = Actor.apify_client.dataset(dataset_id)
    items = await dataset_client.list_items()
    
    urls = [item['url'] for item in items.items if item.get('url')]
    
    Actor.log.info(f'Retrieved {len(urls)} URLs from dataset')
    
    return urls


def initialize_scrapers() -> Dict[str, BaseScraper]:
    """Initialize platform-specific scrapers.
    
    Returns:
        Dictionary mapping platform names to scraper instances
    """
    return {
        'coursera': CourseraScraper(),
        'udemy': UdemyScraper(),
        'freecodecamp': FreeCodeCampScraper(),
        'medium': MediumScraper(),
        'youtube': YouTubeScraper(),
        'realpython': RealPythonScraper()
    }


def initialize_validators(actor_input: Dict[str, Any]) -> Dict[str, Any]:
    """Initialize validators.
    
    Args:
        actor_input: Actor input configuration
    
    Returns:
        Dictionary with validator instances
    """
    min_word_count = actor_input.get('minWordCount', 200)
    
    return {
        'http': HTTPValidator(min_content_size=200),
        'content': ContentValidator(min_word_count=min_word_count)
    }


def initialize_extractors() -> Dict[str, Any]:
    """Initialize content extractors.
    
    Returns:
        Dictionary with extractor instances
    """
    return {
        'pricing': PricingDetector(),
        'format': FormatClassifier(),
        'quality': QualityScorer()
    }


def initialize_llm_assessor(actor_input: Dict[str, Any]) -> Optional[LLMQualityAssessor]:
    """Initialize LLM quality assessor.
    
    Args:
        actor_input: Actor input configuration
    
    Returns:
        LLM assessor instance or None if disabled
    """
    enabled = actor_input.get('enableLLMAssessment', True)
    
    if not enabled:
        return None
    
    model = actor_input.get('llmModel', 'openai/gpt-4o-mini')
    
    return LLMQualityAssessor(model=model, enabled=True)


def detect_platform(url: str) -> str:
    """Detect platform from URL.
    
    Args:
        url: Resource URL
    
    Returns:
        Platform identifier
    """
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    platform_map = {
        'coursera.org': 'coursera',
        'udemy.com': 'udemy',
        'freecodecamp.org': 'freecodecamp',
        'medium.com': 'medium',
        'youtube.com': 'youtube',
        'realpython.com': 'realpython'
    }
    
    for key, value in platform_map.items():
        if key in domain:
            return value
    
    return 'generic'


def create_crawler(
    actor_input: Dict[str, Any],
    scrapers: Dict[str, BaseScraper],
    validators: Dict[str, Any],
    extractors: Dict[str, Any],
    llm_assessor: Optional[LLMQualityAssessor]
) -> PlaywrightCrawler:
    """Create and configure Playwright crawler.
    
    Args:
        actor_input: Actor input configuration
        scrapers: Platform scrapers
        validators: Validators
        extractors: Content extractors
        llm_assessor: LLM assessor (optional)
    
    Returns:
        Configured PlaywrightCrawler
    """
    max_concurrency = actor_input.get('maxConcurrency', 3)
    timeout_per_url = actor_input.get('timeoutPerUrl', 120)
    max_requests = actor_input.get('maxRequestsPerCrawl', 0)
    
    crawler = PlaywrightCrawler(
        max_requests_per_crawl=max_requests,
        max_request_retries=1,
        request_handler_timeout=timedelta(seconds=timeout_per_url),
        browser_pool=BrowserPool(plugins=[CamoufoxPlugin()]),
        max_concurrency=max_concurrency,
        # Note: max_concurrency is controlled by the browser_pool
    )
    
    @crawler.router.default_handler
    async def request_handler(context: PlaywrightCrawlingContext) -> None:
        """Handle each URL request"""
        url = context.request.url
        Actor.log.info(f'Processing: {url}')
        
        # HTTP validation
        validation_result = await validators['http'].validate(context)
        
        if not validation_result.valid:
            Actor.log.warning(f'Validation failed: {validation_result.error}')
            await Actor.push_data({
                'url': url,
                'validation_status': 'failed',
                'error_message': validation_result.error,
                'scraped_at': datetime.utcnow().isoformat() + 'Z'
            })
            return
        
        # Detect platform
        platform = detect_platform(url)
        scraper = scrapers.get(platform)
        
        if not scraper:
            Actor.log.warning(f'No scraper for platform: {platform}')
            await Actor.push_data({
                'url': url,
                'platform': platform,
                'validation_status': 'failed',
                'error_message': f'No scraper available for platform: {platform}',
                'scraped_at': datetime.utcnow().isoformat() + 'Z'
            })
            return
        
        try:
            # Scrape content
            data = await scraper.scrape(context)
            
            # Extract pricing
            pricing_data = await extractors['pricing'].detect(context.page, data)
            data.update(pricing_data)
            
            # Classify format
            formats = await extractors['format'].classify(context.page, data)
            data['formats'] = formats
            
            # Calculate quality score
            quality_score = extractors['quality'].score(data)
            data['content_quality_score'] = quality_score
            
            # Content validation
            if not validators['content'].validate(data):
                issues = validators['content'].get_validation_issues(data)
                Actor.log.warning(f'Content validation failed: {"; ".join(issues)}')
                data['validation_status'] = 'low_quality'
                data['error_message'] = '; '.join(issues)
            
            # LLM quality assessment
            if llm_assessor and data.get('validation_status') != 'low_quality':
                try:
                    llm_result = await llm_assessor.assess(data)
                    data.update(llm_result)
                except Exception as e:
                    Actor.log.warning(f'LLM assessment error: {e}')
            
            # Store result
            await Actor.push_data(data)
            
            Actor.log.info(f'Successfully scraped: {data.get("title", url)}')
            
        except Exception as e:
            Actor.log.error(f'Scraping error for {url}: {e}')
            await Actor.push_data({
                'url': url,
                'platform': platform,
                'validation_status': 'failed',
                'error_message': f'Scraping error: {str(e)}',
                'scraped_at': datetime.utcnow().isoformat() + 'Z'
            })
    
    @crawler.pre_navigation_hook
    async def pre_navigation(context: PlaywrightCrawlingContext) -> None:
        """Add delay between requests for rate limiting"""
        await asyncio.sleep(2)
    
    return crawler


if __name__ == '__main__':
    asyncio.run(main())
