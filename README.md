# Learning Resource Curation System

A comprehensive two-Actor system for discovering, validating, and curating educational content from multiple learning platforms using AI-powered URL generation and intelligent content scraping.

## System Overview

This system consists of two integrated Apify Actors:

1. **Actor 1: URL Generator** - Discovers learning resources using Perplexity Sonar AI
2. **Actor 2: Content Scraper** - Validates and scrapes educational content with quality assessment

## Features

### URL Generator (Actor 1)
- 🤖 AI-powered URL discovery using Perplexity Sonar Reasoning Pro
- 🎯 Domain filtering for 6 educational platforms
- 🔄 Retry logic with fallback models
- 📊 Confidence scoring for relevance

### Content Scraper (Actor 2)
- ✅ Pre-scrape HTTP validation
- 🎓 Platform-specific scrapers for:
  - Coursera
  - Udemy
  - freeCodeCamp
  - Medium
  - YouTube
  - RealPython
- 💰 Automatic pricing detection
- 📹 Format classification (video, text, interactive)
- ⭐ Dual quality scoring (rule-based + LLM)
- 🔗 Automatic Actor-to-Actor chaining

## Quick Start

### Option 1: End-to-End (Automatic Chaining)

Run Actor 2 with topics, and it will automatically call Actor 1:

```python
from apify_client import ApifyClient

client = ApifyClient('YOUR_API_TOKEN')

# Actor 2 automatically calls Actor 1 internally
run = client.actor('YOUR_USERNAME/learning-resource-content-scraper').call(
    run_input={
        'topics': ['Python FastAPI', 'React hooks', 'Docker deployment'],
        'maxUrlsPerTopic': 10,
        'enableLLMAssessment': True
    }
)

# Get enriched results
items = client.dataset(run['defaultDatasetId']).list_items().items
for item in items:
    print(f"{item['title']} - Quality: {item['content_quality_score']}/100")
```

### Option 2: Manual Chaining

Run actors separately for more control:

```python
# Step 1: Generate URLs
actor1_run = client.actor('YOUR_USERNAME/learning-resource-url-generator').call(
    run_input={
        'topics': ['Python FastAPI', 'React hooks'],
        'maxUrlsPerTopic': 10
    }
)

dataset_id = actor1_run['defaultDatasetId']

# Step 2: Scrape content
actor2_run = client.actor('YOUR_USERNAME/learning-resource-content-scraper').call(
    run_input={
        'sourceDatasetId': dataset_id,
        'enableLLMAssessment': True
    }
)
```

## Project Structure

```
LRScraper/
├── actor1-url-generator/       # Actor 1 (URL Generator)
│   ├── .actor/
│   │   ├── actor.json
│   │   ├── input_schema.json
│   │   └── dataset_schema.json
│   ├── src/
│   │   └── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── README.md
├── src/                         # Actor 2 (Content Scraper)
│   ├── main.py
│   ├── scrapers/
│   │   ├── base.py
│   │   ├── coursera.py
│   │   ├── udemy.py
│   │   ├── freecodecamp.py
│   │   ├── medium.py
│   │   ├── youtube.py
│   │   └── realpython.py
│   ├── validators/
│   │   ├── http_validator.py
│   │   └── content_validator.py
│   ├── extractors/
│   │   ├── pricing_detector.py
│   │   ├── format_classifier.py
│   │   └── quality_scorer.py
│   └── llm/
│       └── quality_assessor.py
├── .actor/                      # Actor 2 configuration
│   ├── actor.json
│   ├── input_schema.json
│   └── dataset_schema.json
├── PRD.md                       # Product Requirements
├── ARCHITECTURE.md              # System Architecture
├── CHANGELOG.md                 # Version History
├── requirements.txt
└── Dockerfile
```

## Supported Platforms

| Platform | Content Type | Pricing Detection | Video Detection | Quality Metrics |
|----------|--------------|-------------------|-----------------|-----------------|
| Coursera | Courses | ✅ | ✅ | Rating, Duration, Difficulty |
| Udemy | Courses | ✅ | ✅ | Rating, Reviews Count |
| freeCodeCamp | Articles/Tutorials | ✅ | ✅ | Reading Time, Word Count |
| Medium | Articles | ✅ (Paywall) | ❌ | Reading Time, Word Count |
| YouTube | Videos | ✅ | ✅ | Views, Duration |
| RealPython | Tutorials/Courses | ✅ | ✅ | Difficulty Level |

## Output Data

Each scraped resource includes:

### Core Metadata
- `title`, `url`, `description`, `author`, `platform`

### Pricing Information
- `pricing`: free | paid | freemium | unknown
- `price_amount`, `price_currency` (if available)

### Format Classification
- `formats`: Array of detected formats (video, text, interactive_course, quiz)

### Quality Indicators
- `duration`: Content duration or reading time
- `difficulty_level`: beginner | intermediate | advanced
- `rating`: User rating (0-5)
- `rating_count`: Number of ratings
- `word_count`: Text content word count
- `content_quality_score`: Combined quality score (0-100)
- `llm_quality_score`: AI-assessed quality (0-100)
- `llm_assessment`: AI quality evaluation text

### Validation
- `validation_status`: success | failed | low_quality
- `error_message`: Error details if failed

## Configuration

### Actor 1 (URL Generator)

```json
{
  "topics": ["Python FastAPI", "React hooks"],
  "maxUrlsPerTopic": 10,
  "targetDomains": [
    "coursera.org",
    "udemy.com",
    "freecodecamp.org",
    "medium.com",
    "youtube.com",
    "realpython.com"
  ],
  "openRouterModel": "perplexity/sonar-reasoning-pro"
}
```

### Actor 2 (Content Scraper)

```json
{
  "topics": ["Python FastAPI"],
  "timeoutPerUrl": 120,
  "minWordCount": 200,
  "enableLLMAssessment": true,
  "llmModel": "openai/gpt-4o-mini",
  "maxConcurrency": 3
}
```

## Performance

### Actor 1 (URL Generator)
- **Speed**: 10-20 seconds per topic
- **Cost**: ~$0.0001 per API call (OpenRouter)
- **Estimated**: $0.01-0.05 per 100 topics

### Actor 2 (Content Scraper)
- **Speed**: 15-30 seconds per URL (with concurrency)
- **Concurrency**: 3 parallel browsers (configurable)
- **Memory**: 4096 MB recommended
- **Cost**: Compute units + LLM assessment (~$0.0001 per call)

### Example: 10 Topics × 10 URLs/Topic
- Actor 1: ~3 minutes
- Actor 2: ~8-15 minutes (with concurrency)
- Total: ~15-20 minutes end-to-end

## Local Development

### Run Actor 1 Locally
```bash
cd actor1-url-generator
apify run
```

### Run Actor 2 Locally
```bash
cd /path/to/LRScraper
apify run
```

### Deploy to Apify

```bash
# Login
apify login

# Deploy Actor 1
cd actor1-url-generator
apify push

# Deploy Actor 2
cd ..
apify push
```

## Error Handling

### Actor 1
- API failures: Retry with exponential backoff
- Invalid responses: Skip and log
- Rate limiting: 1-second delays between calls

### Actor 2
- HTTP errors (404/5xx): Log to dataset with error status
- Scraping failures: Retry once, then skip
- Timeout: Mark as failed, continue with next URL
- LLM failures: Continue without LLM assessment

## Quality Scoring

### Rule-Based Scoring (0-100)
- Content length: 25 points
- Structure (title, description, author): 20 points
- Multimedia (video, interactive): 20 points
- Metadata richness (rating, duration): 20 points
- Engagement indicators (views, rating count): 15 points

### LLM Scoring
- AI assessment of content quality and relevance
- Combined score: 60% rule-based + 40% LLM

## Requirements

- Apify account
- Python 3.12+
- Apify SDK (`apify`)
- Crawlee with Playwright
- Camoufox browser
- OpenRouter (via Apify Actor, no separate API key needed)

## Resources

- [PRD.md](PRD.md) - Product Requirements Document
- [ARCHITECTURE.md](ARCHITECTURE.md) - System Architecture
- [CHANGELOG.md](CHANGELOG.md) - Version History
- [Apify Documentation](https://docs.apify.com)
- [OpenRouter Models](https://openrouter.ai/models)

## License

This project is provided as-is for educational purposes.

## Support

For issues or questions:
1. Check the [PRD.md](PRD.md) for detailed specifications
2. Review [ARCHITECTURE.md](ARCHITECTURE.md) for implementation details
3. Check Actor logs in Apify Console for debugging

## Contributing

Contributions welcome! Areas for improvement:
- Additional platform scrapers (Khan Academy, Codecademy, etc.)
- Content deduplication
- Multi-language support
- Enhanced quality metrics
