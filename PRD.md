# Product Requirements Document: Learning Resource Curation System

## Overview

A two-Actor system on the Apify platform designed to discover, validate, and curate educational content from multiple learning platforms using AI-powered URL generation and intelligent content scraping.

## System Components

### Actor 1: URL Generator
**Purpose**: Discover relevant learning resources using Perplexity Sonar Reasoning Pro AI model

**Responsibilities**:
- Accept learning topics/skills as input
- Query Perplexity Sonar via OpenRouter API for educational content discovery
- Apply domain filtering to target specific educational platforms
- Generate structured dataset of URLs with metadata

**Target Platforms**:
- coursera.org
- udemy.com
- freecodecamp.org
- medium.com
- youtube.com
- realpython.com

### Actor 2: Content Validator + Scraper
**Purpose**: Validate, scrape, and enrich learning resource metadata

**Responsibilities**:
- Read URLs from Actor 1's dataset
- Perform pre-scrape validation (HTTP status, content-type, size)
- Execute platform-specific scraping with Playwright + Camoufox
- Extract metadata, pricing, format, and quality indicators
- Assess content quality using LLM (GPT-4o-mini via OpenRouter)
- Generate enriched dataset with validated learning resources

## Actor 1: URL Generator Specifications

### Input Schema

```json
{
  "topics": {
    "type": "array",
    "items": {"type": "string"},
    "description": "Learning topics or skills to search for",
    "example": ["Python FastAPI", "React hooks", "Docker deployment"]
  },
  "maxUrlsPerTopic": {
    "type": "integer",
    "default": 10,
    "description": "Maximum number of URLs to generate per topic"
  },
  "targetDomains": {
    "type": "array",
    "items": {"type": "string"},
    "default": ["coursera.org", "udemy.com", "freecodecamp.org", "medium.com", "youtube.com", "realpython.com"],
    "description": "Educational platforms to target"
  },
  "openRouterModel": {
    "type": "string",
    "default": "perplexity/sonar-reasoning-pro",
    "description": "OpenRouter model to use for URL generation"
  }
}
```

### Output Schema

Dataset fields:
- `url` (string): Discovered learning resource URL
- `topic` (string): Associated learning topic
- `source_platform` (string): Platform domain (e.g., "coursera.org")
- `confidence_score` (number): AI confidence in relevance (0-1)
- `search_query_used` (string): Query sent to AI model

### OpenRouter Integration

**API Call Structure**:
```python
await Actor.call(
    actor_id='apify/openrouter',
    run_input={
        'model': 'perplexity/sonar-reasoning-pro',
        'messages': [{
            'role': 'user',
            'content': prompt
        }]
    }
)
```

**Prompt Engineering**:
- System: "You are an expert educational resource curator"
- User: "Find the top {maxUrlsPerTopic} learning resources for '{topic}' from these platforms: {domains}. Return JSON array with: url, platform, confidence_score (0-1), description"
- Response parsing: Extract JSON, validate URLs, map to output schema

### Error Handling

1. **OpenRouter API Failures**:
   - Retry with exponential backoff (3 attempts, 2s, 4s, 8s delays)
   - Fallback to alternative model: `openai/gpt-4o-mini`
   - Log all failures to Actor log

2. **Invalid Responses**:
   - Skip non-parseable JSON
   - Validate URL format
   - Filter out URLs not matching target domains
   - Log skipped entries with reason

3. **Rate Limiting**:
   - Implement 1-second delay between API calls
   - Batch topics if count > 10

## Actor 2: Content Validator + Scraper Specifications

### Input Schema

```json
{
  "sourceDatasetId": {
    "type": "string",
    "description": "Dataset ID from Actor 1 containing URLs to scrape",
    "editor": "textfield"
  },
  "sourceActorRunId": {
    "type": "string",
    "description": "Actor 1 run ID (alternative to sourceDatasetId)",
    "editor": "textfield"
  },
  "topics": {
    "type": "array",
    "items": {"type": "string"},
    "description": "If provided, Actor 2 will call Actor 1 internally"
  },
  "timeoutPerUrl": {
    "type": "integer",
    "default": 120,
    "description": "Maximum scraping time per URL (seconds)"
  },
  "minWordCount": {
    "type": "integer",
    "default": 200,
    "description": "Minimum word count for quality validation"
  },
  "enableLLMAssessment": {
    "type": "boolean",
    "default": true,
    "description": "Enable LLM-based quality assessment"
  },
  "llmModel": {
    "type": "string",
    "default": "openai/gpt-4o-mini",
    "description": "Model for quality assessment"
  },
  "maxConcurrency": {
    "type": "integer",
    "default": 3,
    "description": "Maximum concurrent browser instances"
  }
}
```

### Output Schema

Dataset fields:

**Core Metadata**:
- `url` (string): Resource URL
- `title` (string): Content title
- `description` (string): Content description/summary
- `author` (string): Content creator/instructor
- `platform` (string): Source platform

**Pricing Information**:
- `pricing` (string): "free" | "paid" | "freemium" | "unknown"
- `price_amount` (number, optional): Numeric price if available
- `price_currency` (string, optional): Currency code

**Format Classification**:
- `formats` (array): ["video", "text", "interactive_course", "quiz", "project"]
- `has_video` (boolean): Video content detected
- `has_interactive` (boolean): Interactive elements detected

**Quality Indicators**:
- `duration` (string, optional): Content duration (e.g., "4 hours", "10 weeks")
- `difficulty_level` (string, optional): "beginner" | "intermediate" | "advanced"
- `rating` (number, optional): User rating (0-5)
- `rating_count` (integer, optional): Number of ratings
- `word_count` (integer): Text content word count
- `preview_text` (string): First 200 words
- `content_quality_score` (number): Combined quality score (0-100)
- `llm_quality_score` (number, optional): LLM-assessed quality (0-100)
- `llm_assessment` (string, optional): LLM quality assessment text

**Validation Status**:
- `validation_status` (string): "success" | "failed" | "skipped"
- `error_message` (string, optional): Error details if validation failed
- `scraped_at` (string): ISO timestamp

### Pre-Scrape Validation

**HTTP Validator** (`src/validators/http_validator.py`):
1. **Status Check**: 
   - Accept: 200-299
   - Skip: 404, 410
   - Log and skip: 500-599
   - Action: Log to dataset with `validation_status: "failed"`

2. **Content-Type Check**:
   - Accept: `text/html`, `application/xhtml+xml`
   - Skip: PDF, images, videos (log as skipped)

3. **Size Check**:
   - Minimum response size: 200 bytes
   - Skip if smaller (likely error page)

4. **Timeout**:
   - Per-URL timeout: 120 seconds
   - Navigation timeout: 60 seconds
   - Use Playwright timeout configuration

### Platform-Specific Scraping Logic

#### Platform Detection
```python
def detect_platform(url: str) -> str:
    domain_map = {
        'coursera.org': 'coursera',
        'udemy.com': 'udemy',
        'freecodecamp.org': 'freecodecamp',
        'medium.com': 'medium',
        'youtube.com': 'youtube',
        'realpython.com': 'realpython'
    }
    # Parse domain and return platform
```

#### Coursera (`src/scrapers/coursera.py`)
**Selectors**:
- Title: `h1.cds-119`, `h1[data-e2e="course-title"]`
- Description: `.cds-119.css-h1jogs-Paragraph`, meta description
- Instructor: `.cds-CommonCard-instructorName`, `[data-testid="instructor-name"]`
- Duration: `[data-testid="course-duration"]`, `.rc-WeekView` count
- Pricing: `.rc-ProductPrice`, text contains "Free", "Audit", "Enroll"
- Rating: `[data-testid="rating"]`, `.ratings-text`

**Pricing Detection**:
- Free: "Audit for free", "Free course", "Enroll for free"
- Paid: Price element with $, €, £
- Freemium: Both free and paid options present

**JavaScript Requirements**: High (SPA with dynamic content)

#### Udemy (`src/scrapers/udemy.py`)
**Selectors**:
- Title: `[data-purpose="course-header-title"]`, `h1.clp-lead__title`
- Description: `[data-purpose="safely-set-inner-html:description:description"]`
- Instructor: `[data-purpose="instructor-name-top"]`
- Duration: `[data-purpose="video-content-length"]`
- Pricing: `.price-text--price-part`, `.original-price`
- Rating: `[data-purpose="rating-number"]`
- Video detection: `video-player`, course preview

**Pricing Detection**:
- Free: "Free" badge, price = $0
- Paid: Price element, often with strikethrough original price
- Check for promotional pricing

**JavaScript Requirements**: High (dynamic pricing, lazy-loaded content)

#### freeCodeCamp (`src/scrapers/freecodecamp.py`)
**Selectors**:
- Title: `h1`, article title
- Description: First paragraph, meta description
- Author: `.author-name`, byline
- Duration: Estimate from word count
- Video: `iframe[src*="youtube"]`, `iframe[src*="vimeo"]`, `<video>`

**Pricing Detection**:
- Always free
- Check for external course links (may be paid)

**Format Classification**:
- Video tutorial: YouTube/Vimeo embed detected
- Text article: Primarily text content
- Interactive: Check for embedded CodePen, JSFiddle

**JavaScript Requirements**: Low (mostly static HTML)

#### Medium (`src/scrapers/medium.py`)
**Selectors**:
- Title: `h1`, article title
- Description: `h2.subtitle`, first paragraph
- Author: `a[rel="author"]`, `.pw-author-name`
- Word count: Extract all article text
- Reading time: `.reading-time`, estimate from word count

**Pricing Detection**:
- Free: No paywall indicator
- Paid: "Member-only story", paywall div present

**Paywall Handling**:
- Extract preview text before paywall
- Flag as `pricing: "paid"` if paywall detected

**JavaScript Requirements**: Medium (some dynamic content)

#### YouTube (`src/scrapers/youtube.py`)
**Selectors**:
- Title: `h1.ytd-watch-metadata`, `meta[property="og:title"]`
- Description: `#description`, `meta[property="og:description"]`
- Author: `ytd-channel-name a`, `link[itemprop="name"]`
- Duration: `meta[itemprop="duration"]`, player duration
- Views: `#info .view-count`

**Format Classification**:
- Always video format
- Check for playlist membership
- Detect tutorial series

**Pricing Detection**:
- Free: Standard YouTube video
- Paid: "Join this channel", membership content

**JavaScript Requirements**: High (heavy client-side rendering)

#### RealPython (`src/scrapers/realpython.py`)
**Selectors**:
- Title: `h1.article-title`, `h1.course-title`
- Description: `.article-body p:first-of-type`, `.course-description`
- Author: `.author-name`, byline
- Duration: `.course-duration`, estimate from content
- Difficulty: `.badge`, course metadata
- Video: Check for video player, Wistia embeds

**Pricing Detection**:
- Free: "Free tutorial", no membership gate
- Paid: "Real Python Members", "Unlock Full Access"

**Format Classification**:
- Video course: Wistia player detected
- Text tutorial: Article structure
- Interactive: Code examples, REPL embeds

**JavaScript Requirements**: Medium (some dynamic elements)

### Content Extraction

#### Pricing Detector (`src/extractors/pricing_detector.py`)

**Detection Rules**:
1. Text pattern matching:
   - Free: "free", "no cost", "gratis", "$0", "0.00"
   - Paid: "$", "€", "£", "USD", "buy", "purchase", "payment"
   - Freemium: "free tier", "upgrade", "premium"

2. DOM patterns:
   - Price elements: `.price`, `[data-testid*="price"]`, `.cost`
   - Free badges: `.free-badge`, `[aria-label*="free"]`
   - Subscription indicators: "monthly", "annual", "subscription"

3. Platform-specific logic:
   - Coursera: Check audit mode vs paid certificate
   - Udemy: Extract current price, check for free label
   - Medium: Detect paywall div

**Output**: `pricing` field + optional `price_amount` and `price_currency`

#### Format Classifier (`src/extractors/format_classifier.py`)

**Video Detection**:
- `<video>` tags
- `<iframe>` with src matching: youtube.com, vimeo.com, wistia.com
- Video player classes: `.video-player`, `.plyr`
- Platform-specific: Udemy player, Coursera video modules

**Text Detection**:
- Article structure: `<article>`, `.post-content`, `.article-body`
- Paragraph count > 5
- Word count > 200

**Interactive Detection**:
- Code editors: CodePen, JSFiddle, Repl.it embeds
- Quiz elements: `.quiz`, `[data-testid="quiz"]`
- Exercise components: `.exercise`, `.practice`
- Course modules with sections

**Output**: `formats` array (can have multiple values)

#### Quality Scorer (`src/extractors/quality_scorer.py`)

**Rule-Based Scoring (0-100)**:

1. **Content Length** (25 points):
   - < 200 words: 0 points
   - 200-500 words: 10 points
   - 500-1000 words: 15 points
   - 1000-2000 words: 20 points
   - > 2000 words: 25 points

2. **Structure** (20 points):
   - Has title: 5 points
   - Has description: 5 points
   - Has author: 5 points
   - Has proper headings (h1-h3): 5 points

3. **Multimedia** (20 points):
   - Has video: 15 points
   - Has images: 5 points
   - Has code examples: 10 points (detect `<code>`, `<pre>`)

4. **Metadata Richness** (20 points):
   - Has rating: 5 points
   - Rating > 4.0: 5 points
   - Has duration info: 5 points
   - Has difficulty level: 5 points

5. **Engagement Indicators** (15 points):
   - Rating count > 100: 5 points
   - Rating count > 1000: 10 points
   - Social shares detected: 5 points

**Minimum Quality Threshold**:
- Skip if `content_quality_score` < 30
- Flag as low quality if < 50
- Mark as high quality if > 70

### LLM Quality Assessment

**LLM Assessor** (`src/llm/quality_assessor.py`)

**When to Use**:
- Only if `enableLLMAssessment: true`
- Only for content passing rule-based minimum (score > 30)
- Rate limit: max 1 call per second

**Prompt Structure**:
```
System: You are an expert educational content evaluator.

User: Evaluate this learning resource preview for quality, relevance, and educational value.

Title: {title}
Platform: {platform}
Topic: {topic}
Preview: {preview_text}

Provide:
1. Quality score (0-100)
2. Brief assessment (2-3 sentences)
3. Strengths and weaknesses

Return JSON: {"quality_score": number, "assessment": string, "strengths": string, "weaknesses": string}
```

**Implementation**:
```python
actor_run = await Actor.call(
    actor_id='apify/openrouter',
    run_input={
        'model': llm_model,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt}
        ],
        'response_format': {'type': 'json_object'}
    }
)
```

**Output Integration**:
- `llm_quality_score`: Extracted score
- `llm_assessment`: Combined assessment text
- `content_quality_score`: Weighted average (60% rule-based, 40% LLM)

## Actor Chaining Configuration

### Integration Pattern

**Option A: Manual Chaining** (User-driven):
1. User runs Actor 1 with topics
2. Actor 1 outputs dataset ID
3. User runs Actor 2 with `sourceDatasetId`

**Option B: Automatic Chaining** (Recommended):
1. User runs Actor 2 with `topics` array
2. Actor 2 calls Actor 1 internally
3. Actor 2 reads Actor 1's dataset
4. Actor 2 processes all URLs

### Implementation

**Actor 2 Input Handling**:
```python
if input.get('topics'):
    # Call Actor 1
    actor1_run = await Actor.call(
        actor_id='YOUR_USERNAME/url-generator',
        run_input={'topics': input['topics']}
    )
    dataset_id = actor1_run['defaultDatasetId']
else:
    # Use provided dataset ID or run ID
    dataset_id = input.get('sourceDatasetId') or \
                  Actor.apify_client.run(input['sourceActorRunId']).get()['defaultDatasetId']

# Read dataset
dataset_client = Actor.apify_client.dataset(dataset_id)
items = dataset_client.list_items().items
```

### Error Propagation

- If Actor 1 fails: Actor 2 fails with clear error message
- If Actor 1 returns 0 URLs: Actor 2 logs warning and exits
- If Actor 2 scraping fails for some URLs: Log errors, continue with others

## Anti-Scraping Strategies

### Camoufox Configuration
- Headless browser with fingerprint randomization
- Stealth mode enabled
- Rotating user agents
- GeoIP support for location-based content

### Rate Limiting
- Max 3 concurrent browser instances (configurable)
- 2-second delay between page loads per domain
- Exponential backoff for failed requests

### Error Handling
- Retry failed pages: 1 time with 5-second delay
- Skip after retry fails: Log to dataset with error
- Rotate user agent on 403/429 errors

## Performance Considerations

### Actor 1:
- Expected: 10-20 seconds per topic
- API calls: 1 per topic
- Cost: $0.0001 per API call (OpenRouter event pricing)

### Actor 2:
- Expected: 15-30 seconds per URL (browser scraping)
- Concurrency: 3 parallel browsers
- Memory: 4096 MB recommended
- Cost: Compute units + LLM assessment ($0.0001 per call)

### Estimated Processing Times:
- 10 topics × 10 URLs/topic = 100 URLs
- Actor 1: ~3 minutes
- Actor 2: ~8-15 minutes (with concurrency)
- Total: ~15-20 minutes end-to-end

## Success Criteria

1. **Actor 1**:
   - Successfully discovers URLs for 95%+ of topics
   - All URLs match target domains
   - Confidence scores populated for all results

2. **Actor 2**:
   - Successfully scrapes 80%+ of URLs
   - All mandatory fields populated for successful scrapes
   - Failed URLs logged with clear error messages
   - LLM assessment completes without errors

3. **System**:
   - End-to-end chaining works without manual intervention
   - Dataset schemas validate correctly
   - Error handling prevents complete failures
   - Logs provide clear debugging information

## Future Enhancements

1. **Additional Platforms**: Khan Academy, Codecademy, Pluralsight, LinkedIn Learning
2. **Content Deduplication**: Detect same course across platforms
3. **Automated Quality Alerts**: Notify when high-quality resources found
4. **Scheduling**: Periodic scraping for content updates
5. **API Integration**: Direct platform APIs where available
6. **Multi-language Support**: Content in languages beyond English

