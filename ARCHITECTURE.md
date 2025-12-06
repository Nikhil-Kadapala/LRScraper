# System Architecture: Learning Resource Curation System

## High-Level Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         USER INPUT                          │
│                  (Learning Topics/Skills)                   │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                     ACTOR 1: URL GENERATOR                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  1. Parse input topics                                │  │
│  │  2. Call OpenRouter Actor (Perplexity Sonar)         │  │
│  │  3. Construct AI prompts with domain filtering       │  │
│  │  4. Parse AI responses (JSON extraction)             │  │
│  │  5. Validate URLs and map to platforms               │  │
│  │  6. Store to default dataset                         │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
                    ┌────────────────┐
                    │   DATASET 1    │
                    │  (URL List)    │
                    └────────┬───────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│              ACTOR 2: CONTENT VALIDATOR + SCRAPER           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  1. Read URLs from Dataset 1                         │  │
│  │  2. HTTP Validation (status, content-type, size)     │  │
│  │  3. Platform Detection                               │  │
│  │  4. Platform-Specific Scraping (Playwright+Camoufox) │  │
│  │  5. Content Extraction                               │  │
│  │     ├─ Pricing Detection                             │  │
│  │     ├─ Format Classification                         │  │
│  │     └─ Quality Scoring (Rule-Based)                  │  │
│  │  6. LLM Quality Assessment (OpenRouter)              │  │
│  │  7. Store enriched data to default dataset           │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
                    ┌────────────────┐
                    │   DATASET 2    │
                    │ (Enriched Data)│
                    └────────────────┘
```

## Data Flow Diagram

```
Topics Input
    │
    ├─ ["Python FastAPI", "React hooks", "Docker deployment"]
    │
    ▼
Actor 1 Processing
    │
    ├─ For each topic:
    │   ├─ Create AI prompt with domain filters
    │   ├─ Call Perplexity Sonar (via OpenRouter)
    │   ├─ Parse JSON response
    │   └─ Extract URLs + metadata
    │
    ▼
Dataset 1 Output
    │
    ├─ {url, topic, source_platform, confidence_score, search_query_used}
    ├─ Example: {
    │     url: "https://coursera.org/learn/fastapi",
    │     topic: "Python FastAPI",
    │     source_platform: "coursera.org",
    │     confidence_score: 0.92,
    │     search_query_used: "Python FastAPI tutorial coursera"
    │   }
    │
    ▼
Actor 2 Processing
    │
    ├─ For each URL:
    │   ├─ HTTP Validation
    │   │   └─ Skip if 404/5xx, log error
    │   ├─ Platform Detection
    │   │   └─ coursera | udemy | freecodecamp | medium | youtube | realpython
    │   ├─ Platform-Specific Scraping
    │   │   ├─ Load page with Playwright+Camoufox
    │   │   ├─ Extract using platform selectors
    │   │   └─ Gather: title, description, author, metadata
    │   ├─ Content Analysis
    │   │   ├─ Pricing Detection → "free" | "paid" | "freemium"
    │   │   ├─ Format Classification → ["video", "text", "interactive"]
    │   │   └─ Quality Scoring → 0-100 (rule-based)
    │   ├─ LLM Assessment (optional)
    │   │   ├─ Extract preview text (first 200 words)
    │   │   ├─ Call OpenRouter with GPT-4o-mini
    │   │   └─ Get LLM quality score + assessment
    │   └─ Combine Scores
    │       └─ Final score = 0.6 * rule_score + 0.4 * llm_score
    │
    ▼
Dataset 2 Output
    │
    └─ {title, url, description, author, platform, pricing, formats,
        duration, difficulty_level, rating, word_count, preview_text,
        content_quality_score, llm_quality_score, llm_assessment,
        validation_status, error_message, scraped_at}
```

## Actor 1: URL Generator Architecture

### Directory Structure
```
actor1-url-generator/
├── .actor/
│   ├── actor.json              # Actor metadata
│   ├── input_schema.json       # Input validation schema
│   └── output_schema.json      # Output dataset schema
├── src/
│   ├── __init__.py
│   └── main.py                 # Main entry point
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Container configuration
└── README.md                   # Actor documentation
```

### Code Structure (`src/main.py`)

```python
# High-level flow

async def main():
    async with Actor:
        # 1. Get input
        actor_input = await Actor.get_input() or {}
        topics = actor_input.get('topics', [])
        max_urls_per_topic = actor_input.get('maxUrlsPerTopic', 10)
        target_domains = actor_input.get('targetDomains', DEFAULT_DOMAINS)
        model = actor_input.get('openRouterModel', 'perplexity/sonar-reasoning-pro')
        
        # 2. Validate input
        if not topics:
            Actor.log.error('No topics provided')
            return
        
        # 3. Process each topic
        for topic in topics:
            urls = await generate_urls_for_topic(
                topic, max_urls_per_topic, target_domains, model
            )
            
            # 4. Store to dataset
            for url_data in urls:
                await Actor.push_data(url_data)

async def generate_urls_for_topic(topic, max_urls, domains, model):
    # Create AI prompt
    prompt = create_prompt(topic, max_urls, domains)
    
    # Call OpenRouter Actor with retry logic
    response = await call_openrouter_with_retry(model, prompt)
    
    # Parse and validate response
    urls = parse_ai_response(response)
    
    # Filter by target domains
    urls = filter_by_domains(urls, domains)
    
    return urls
```

### Key Functions

1. **`create_prompt(topic, max_urls, domains)`**
   - Constructs AI prompt with clear instructions
   - Includes domain filtering
   - Specifies JSON response format

2. **`call_openrouter_with_retry(model, prompt, max_retries=3)`**
   - Calls `apify/openrouter` Actor
   - Implements exponential backoff
   - Falls back to alternative model on failure

3. **`parse_ai_response(response)`**
   - Extracts JSON from AI response
   - Validates URL format
   - Maps to output schema

4. **`filter_by_domains(urls, target_domains)`**
   - Validates URLs against target domains
   - Removes duplicates
   - Calculates confidence scores

## Actor 2: Content Validator + Scraper Architecture

### Directory Structure
```
src/                            # Actor 2 source code
├── __init__.py
├── main.py                     # Main orchestrator
├── scrapers/
│   ├── __init__.py
│   ├── base.py                 # BaseScraper abstract class
│   ├── coursera.py             # CourseraScraper
│   ├── udemy.py                # UdemyScraper
│   ├── freecodecamp.py         # FreeCodeCampScraper
│   ├── medium.py               # MediumScraper
│   ├── youtube.py              # YouTubeScraper
│   └── realpython.py           # RealPythonScraper
├── validators/
│   ├── __init__.py
│   ├── http_validator.py       # HTTPValidator class
│   └── content_validator.py    # ContentValidator class
├── extractors/
│   ├── __init__.py
│   ├── pricing_detector.py     # PricingDetector class
│   ├── format_classifier.py    # FormatClassifier class
│   └── quality_scorer.py       # QualityScorer class
└── llm/
    ├── __init__.py
    └── quality_assessor.py     # LLMQualityAssessor class
```

### Code Structure (`src/main.py`)

```python
# High-level orchestration

async def main():
    async with Actor:
        # 1. Get input and determine source
        actor_input = await Actor.get_input() or {}
        urls = await get_source_urls(actor_input)
        
        # 2. Initialize components
        scrapers = initialize_scrapers()
        validators = initialize_validators()
        extractors = initialize_extractors()
        llm_assessor = initialize_llm_assessor(actor_input)
        
        # 3. Create crawler
        crawler = create_crawler(actor_input)
        
        # 4. Process each URL
        @crawler.router.default_handler
        async def request_handler(context):
            url = context.request.url
            
            # Validate
            validation_result = await validators['http'].validate(context)
            if not validation_result.valid:
                await Actor.push_data({
                    'url': url,
                    'validation_status': 'failed',
                    'error_message': validation_result.error
                })
                return
            
            # Detect platform and scrape
            platform = detect_platform(url)
            scraper = scrapers.get(platform)
            data = await scraper.scrape(context)
            
            # Extract additional info
            data['pricing'] = extractors['pricing'].detect(context, data)
            data['formats'] = extractors['format'].classify(context, data)
            data['content_quality_score'] = extractors['quality'].score(data)
            
            # LLM assessment
            if llm_assessor:
                llm_result = await llm_assessor.assess(data)
                data.update(llm_result)
            
            # Store result
            await Actor.push_data(data)
        
        # 5. Run crawler
        await crawler.run(urls)

async def get_source_urls(actor_input):
    if actor_input.get('topics'):
        # Call Actor 1
        actor1_run = await Actor.call(...)
        dataset_id = actor1_run['defaultDatasetId']
    elif actor_input.get('sourceDatasetId'):
        dataset_id = actor_input['sourceDatasetId']
    else:
        # Get from sourceActorRunId
        ...
    
    # Read dataset
    dataset = Actor.apify_client.dataset(dataset_id)
    items = dataset.list_items().items
    return [item['url'] for item in items]
```

### Module Details

#### Base Scraper (`src/scrapers/base.py`)

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseScraper(ABC):
    """Abstract base class for platform-specific scrapers"""
    
    def __init__(self):
        self.platform_name = None
    
    @abstractmethod
    async def scrape(self, context) -> Dict[str, Any]:
        """
        Scrape content from page
        
        Args:
            context: PlaywrightCrawlingContext
        
        Returns:
            Dict with: title, description, author, etc.
        """
        pass
    
    async def extract_text_content(self, page) -> str:
        """Extract main text content from page"""
        pass
    
    async def extract_word_count(self, text: str) -> int:
        """Calculate word count"""
        return len(text.split())
    
    async def extract_preview_text(self, text: str, words: int = 200) -> str:
        """Extract first N words"""
        return ' '.join(text.split()[:words])
```

#### Platform Scraper Example (`src/scrapers/coursera.py`)

```python
class CourseraScraper(BaseScraper):
    def __init__(self):
        super().__init__()
        self.platform_name = 'coursera'
        self.selectors = {
            'title': ['h1.cds-119', 'h1[data-e2e="course-title"]'],
            'description': ['.cds-119.css-h1jogs-Paragraph', 'meta[name="description"]'],
            'instructor': ['.cds-CommonCard-instructorName', '[data-testid="instructor-name"]'],
            'duration': ['[data-testid="course-duration"]', '.rc-WeekView'],
            'rating': ['[data-testid="rating"]', '.ratings-text'],
        }
    
    async def scrape(self, context) -> Dict[str, Any]:
        page = context.page
        
        # Extract with fallback selectors
        title = await self.extract_with_fallback(page, self.selectors['title'])
        description = await self.extract_with_fallback(page, self.selectors['description'])
        instructor = await self.extract_with_fallback(page, self.selectors['instructor'])
        
        # Extract text content
        text_content = await self.extract_text_content(page)
        word_count = await self.extract_word_count(text_content)
        preview_text = await self.extract_preview_text(text_content)
        
        return {
            'url': context.request.url,
            'platform': self.platform_name,
            'title': title,
            'description': description,
            'author': instructor,
            'word_count': word_count,
            'preview_text': preview_text,
            'validation_status': 'success',
            'scraped_at': datetime.utcnow().isoformat()
        }
    
    async def extract_with_fallback(self, page, selectors):
        """Try multiple selectors until one works"""
        for selector in selectors:
            try:
                element = await page.locator(selector).first
                if element:
                    return await element.text_content()
            except:
                continue
        return None
```

#### HTTP Validator (`src/validators/http_validator.py`)

```python
class ValidationResult:
    def __init__(self, valid: bool, error: str = None):
        self.valid = valid
        self.error = error

class HTTPValidator:
    async def validate(self, context) -> ValidationResult:
        response = context.response
        
        # Check status code
        if response.status == 404 or response.status == 410:
            return ValidationResult(False, f"Page not found: {response.status}")
        
        if response.status >= 500:
            return ValidationResult(False, f"Server error: {response.status}")
        
        if response.status != 200 and response.status < 300:
            return ValidationResult(False, f"Unexpected status: {response.status}")
        
        # Check content type
        content_type = response.headers.get('content-type', '')
        if 'text/html' not in content_type and 'application/xhtml' not in content_type:
            return ValidationResult(False, f"Invalid content type: {content_type}")
        
        # Check size
        content = await context.page.content()
        if len(content) < 200:
            return ValidationResult(False, "Content too small (< 200 bytes)")
        
        return ValidationResult(True)
```

#### Pricing Detector (`src/extractors/pricing_detector.py`)

```python
class PricingDetector:
    def __init__(self):
        self.free_patterns = ['free', 'no cost', 'gratis', '$0', '0.00', 'audit']
        self.paid_patterns = ['$', '€', '£', 'USD', 'buy', 'purchase', 'pay']
        self.freemium_patterns = ['free tier', 'upgrade', 'premium', 'pro']
    
    def detect(self, context, scraped_data) -> str:
        page_text = scraped_data.get('preview_text', '').lower()
        
        # Check for free indicators
        has_free = any(pattern in page_text for pattern in self.free_patterns)
        
        # Check for paid indicators
        has_paid = any(pattern in page_text for pattern in self.paid_patterns)
        
        # Check for freemium
        has_freemium = any(pattern in page_text for pattern in self.freemium_patterns)
        
        if has_freemium or (has_free and has_paid):
            return 'freemium'
        elif has_paid:
            return 'paid'
        elif has_free:
            return 'free'
        else:
            return 'unknown'
```

#### Format Classifier (`src/extractors/format_classifier.py`)

```python
class FormatClassifier:
    async def classify(self, context, scraped_data) -> List[str]:
        page = context.page
        formats = []
        
        # Check for video
        has_video = await self.detect_video(page)
        if has_video:
            formats.append('video')
        
        # Check for text
        word_count = scraped_data.get('word_count', 0)
        if word_count > 200:
            formats.append('text')
        
        # Check for interactive elements
        has_interactive = await self.detect_interactive(page)
        if has_interactive:
            formats.append('interactive_course')
        
        return formats
    
    async def detect_video(self, page) -> bool:
        # Check for video tags
        video_count = await page.locator('video').count()
        if video_count > 0:
            return True
        
        # Check for iframes with video sources
        iframes = await page.locator('iframe').all()
        for iframe in iframes:
            src = await iframe.get_attribute('src') or ''
            if any(domain in src for domain in ['youtube.com', 'vimeo.com', 'wistia.com']):
                return True
        
        return False
```

#### Quality Scorer (`src/extractors/quality_scorer.py`)

```python
class QualityScorer:
    def score(self, data: Dict[str, Any]) -> int:
        """Calculate rule-based quality score (0-100)"""
        score = 0
        
        # Content length (25 points)
        word_count = data.get('word_count', 0)
        if word_count >= 2000:
            score += 25
        elif word_count >= 1000:
            score += 20
        elif word_count >= 500:
            score += 15
        elif word_count >= 200:
            score += 10
        
        # Structure (20 points)
        if data.get('title'):
            score += 5
        if data.get('description'):
            score += 5
        if data.get('author'):
            score += 5
        # Has proper structure
        if word_count > 0:
            score += 5
        
        # Multimedia (20 points)
        formats = data.get('formats', [])
        if 'video' in formats:
            score += 15
        if 'interactive_course' in formats:
            score += 10
        
        # Metadata richness (20 points)
        if data.get('rating'):
            score += 5
            if float(data.get('rating', 0)) > 4.0:
                score += 5
        if data.get('duration'):
            score += 5
        if data.get('difficulty_level'):
            score += 5
        
        # Engagement (15 points)
        rating_count = data.get('rating_count', 0)
        if rating_count > 1000:
            score += 10
        elif rating_count > 100:
            score += 5
        
        return min(score, 100)
```

#### LLM Quality Assessor (`src/llm/quality_assessor.py`)

```python
class LLMQualityAssessor:
    def __init__(self, model: str = 'openai/gpt-4o-mini'):
        self.model = model
        self.enabled = True
    
    async def assess(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess content quality using LLM"""
        
        # Skip if content quality is too low
        if data.get('content_quality_score', 0) < 30:
            return {}
        
        # Create prompt
        prompt = self.create_assessment_prompt(data)
        
        # Call OpenRouter
        try:
            actor_run = await Actor.call(
                actor_id='apify/openrouter',
                run_input={
                    'model': self.model,
                    'messages': [
                        {'role': 'system', 'content': self.get_system_prompt()},
                        {'role': 'user', 'content': prompt}
                    ],
                    'response_format': {'type': 'json_object'}
                }
            )
            
            # Parse response
            result = self.parse_llm_response(actor_run)
            
            # Calculate combined score
            rule_score = data.get('content_quality_score', 0)
            llm_score = result.get('quality_score', 0)
            combined_score = int(0.6 * rule_score + 0.4 * llm_score)
            
            return {
                'llm_quality_score': llm_score,
                'llm_assessment': result.get('assessment', ''),
                'content_quality_score': combined_score
            }
        except Exception as e:
            Actor.log.warning(f"LLM assessment failed: {e}")
            return {}
```

## Actor-to-Actor Integration Patterns

### Pattern 1: Direct Chaining (Automatic)
```python
# User provides topics to Actor 2
# Actor 2 calls Actor 1 internally

async def get_source_urls(actor_input):
    if actor_input.get('topics'):
        Actor.log.info("Calling Actor 1 to generate URLs...")
        
        actor1_run = await Actor.call(
            actor_id='YOUR_USERNAME/url-generator',
            run_input={
                'topics': actor_input['topics'],
                'maxUrlsPerTopic': actor_input.get('maxUrlsPerTopic', 10),
                'targetDomains': actor_input.get('targetDomains')
            }
        )
        
        if not actor1_run:
            raise RuntimeError("Actor 1 failed to run")
        
        dataset_id = actor1_run['defaultDatasetId']
        Actor.log.info(f"Actor 1 completed. Dataset: {dataset_id}")
    else:
        # Manual chaining
        dataset_id = actor_input['sourceDatasetId']
    
    # Read dataset
    dataset_client = Actor.apify_client.dataset(dataset_id)
    items = dataset_client.list_items().items
    
    return items
```

### Pattern 2: Manual Chaining
```python
# User runs Actor 1 first, then Actor 2 with dataset ID

# Actor 1 logs dataset ID
Actor.log.info(f"URLs saved to dataset: {Actor.get_env()['APIFY_DEFAULT_DATASET_ID']}")

# Actor 2 reads from provided dataset ID
dataset_id = actor_input.get('sourceDatasetId')
dataset_client = Actor.apify_client.dataset(dataset_id)
items = dataset_client.list_items().items
```

## Utility Functions

### Platform Detection
```python
def detect_platform(url: str) -> str:
    """Detect platform from URL"""
    from urllib.parse import urlparse
    
    domain = urlparse(url).netloc.lower()
    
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
```

### Retry Logic with Exponential Backoff
```python
async def retry_with_backoff(func, max_retries=3, initial_delay=2):
    """Retry function with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            
            delay = initial_delay * (2 ** attempt)
            Actor.log.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
            await asyncio.sleep(delay)
```

## Performance Optimization

### Concurrency Configuration
```python
# Actor 2 crawler configuration
crawler = PlaywrightCrawler(
    max_requests_per_crawl=actor_input.get('maxRequestsPerCrawl', 0),
    max_concurrency=actor_input.get('maxConcurrency', 3),
    max_request_retries=1,
    request_handler_timeout_secs=actor_input.get('timeoutPerUrl', 120),
    browser_pool=BrowserPool(plugins=[CamoufoxPlugin()])
)
```

### Memory Management
- Actor 1: 1024 MB (lightweight, API calls only)
- Actor 2: 4096 MB (browser automation, concurrent instances)

### Rate Limiting
```python
# Add delays between requests
@crawler.pre_navigation_hook
async def pre_navigation(context):
    # Rate limit: 2 seconds between page loads
    await asyncio.sleep(2)
```

## Error Handling Strategy

### Actor 1 Errors
- API failures: Retry with backoff, fallback to alternative model
- Invalid responses: Skip entry, log warning
- Empty results: Log error, return empty dataset

### Actor 2 Errors
- HTTP errors (404/5xx): Log to dataset with error status
- Scraping failures: Retry once, then log error
- Timeout: Mark as failed, continue with next URL
- LLM failures: Continue without LLM assessment

## Monitoring and Logging

### Actor 1 Logging
```python
Actor.log.info(f"Processing topic: {topic}")
Actor.log.info(f"Generated {len(urls)} URLs for topic: {topic}")
Actor.log.warning(f"Failed to parse AI response for topic: {topic}")
Actor.log.error(f"OpenRouter API failed after {max_retries} retries")
```

### Actor 2 Logging
```python
Actor.log.info(f"Processing URL: {url}")
Actor.log.info(f"Platform detected: {platform}")
Actor.log.info(f"Scraped successfully: {title}")
Actor.log.warning(f"LLM assessment skipped for low-quality content")
Actor.log.error(f"Scraping failed: {error_message}")
```

## Testing Strategy

### Unit Tests
- Test each scraper with mock HTML
- Test validators with various HTTP responses
- Test extractors with sample data
- Test LLM assessor with mock responses

### Integration Tests
- Test Actor 1 with sample topics
- Test Actor 2 with known URLs
- Test Actor-to-Actor chaining
- Test error propagation

### End-to-End Tests
- Run complete workflow with real topics
- Verify dataset schemas
- Validate quality scores
- Check error handling

