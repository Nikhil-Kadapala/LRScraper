# Learning Resource URL Generator

## Overview

This Actor discovers educational content URLs using Perplexity Sonar AI via OpenRouter. It targets popular learning platforms like Coursera, Udemy, freeCodeCamp, Medium, YouTube, and RealPython.

## Features

- AI-powered URL discovery using Perplexity Sonar Reasoning Pro
- Domain filtering for educational platforms
- Confidence scoring for relevance
- Batch processing of multiple topics
- Error handling with retry logic

## Input

- **topics** (required): Array of learning topics/skills to search for
- **maxUrlsPerTopic** (optional): Maximum URLs per topic (default: 10)
- **targetDomains** (optional): Array of platform domains to target
- **openRouterModel** (optional): AI model to use (default: perplexity/sonar-reasoning-pro)

## Output

Dataset with the following fields:
- `url`: Discovered learning resource URL
- `topic`: Associated learning topic
- `source_platform`: Platform domain
- `confidence_score`: AI confidence in relevance (0-1)
- `search_query_used`: Query sent to AI model
- `description`: Brief description from AI

## Usage

### Via Apify Console
1. Navigate to the Actor in Apify Console
2. Enter your learning topics
3. Click "Start"
4. View results in the dataset

### Via API
```bash
curl -X POST https://api.apify.com/v2/acts/YOUR_USERNAME~learning-resource-url-generator/runs \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -d '{
    "topics": ["Python FastAPI", "React hooks"],
    "maxUrlsPerTopic": 10
  }'
```

### Via Python
```python
from apify_client import ApifyClient

client = ApifyClient('YOUR_API_TOKEN')
run = client.actor('YOUR_USERNAME/learning-resource-url-generator').call(
    run_input={
        'topics': ['Python FastAPI', 'React hooks'],
        'maxUrlsPerTopic': 10
    }
)

# Get results
dataset_id = run['defaultDatasetId']
items = client.dataset(dataset_id).list_items().items
```

## Integration with Content Scraper

This Actor is designed to work with the **Learning Resource Content Scraper** Actor:

1. Run this Actor to generate URLs
2. Pass the output dataset to the Content Scraper
3. Get enriched learning resource data

## Cost

- Runs on Apify platform compute units
- OpenRouter API costs: ~$0.0001 per API call
- Estimated: $0.01-0.05 per 100 topics

## Requirements

- Apify API token (automatic in Apify environment)
- No additional API keys required (uses OpenRouter Actor)

## Resources

- [Apify Documentation](https://docs.apify.com)
- [OpenRouter Models](https://openrouter.ai/models)
- [Perplexity Sonar](https://docs.perplexity.ai/)

