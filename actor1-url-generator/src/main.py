"""Learning Resource URL Generator - Main Module"""
import asyncio
import json
import re
from typing import Any, Dict, List
from urllib.parse import urlparse

from apify import Actor
from apify_client import ApifyClient


DEFAULT_DOMAINS = [
    'coursera.org',
    'udemy.com',
    'freecodecamp.org',
    'medium.com',
    'youtube.com',
    'realpython.com'
]


async def main() -> None:
    """Main entry point for the Learning Resource URL Generator Actor."""
    async with Actor:
        # Get input
        actor_input = await Actor.get_input() or {}
        topics = actor_input.get('topics', [])
        max_urls_per_topic = actor_input.get('maxUrlsPerTopic', 10)
        target_domains = actor_input.get('targetDomains', DEFAULT_DOMAINS)
        model = actor_input.get('openRouterModel', 'perplexity/sonar-reasoning-pro')
        
        # Validate input
        if not topics:
            Actor.log.error('No topics provided in input')
            await Actor.exit(exit_code=1)
            return
        
        Actor.log.info(f'Starting URL generation for {len(topics)} topics')
        Actor.log.info(f'Model: {model}')
        Actor.log.info(f'Target domains: {", ".join(target_domains)}')
        
        # Process each topic
        total_urls = 0
        for topic in topics:
            Actor.log.info(f'Processing topic: {topic}')
            
            try:
                urls = await generate_urls_for_topic(
                    topic, max_urls_per_topic, target_domains, model
                )
                
                # Store to dataset
                for url_data in urls:
                    await Actor.push_data(url_data)
                    total_urls += 1
                
                Actor.log.info(f'Generated {len(urls)} URLs for topic: {topic}')
                
                # Rate limiting between topics
                if len(topics) > 1:
                    await asyncio.sleep(1)
                    
            except Exception as e:
                Actor.log.error(f'Failed to process topic "{topic}": {e}')
                continue
        
        Actor.log.info(f'URL generation complete. Total URLs generated: {total_urls}')


async def generate_urls_for_topic(
    topic: str,
    max_urls: int,
    domains: List[str],
    model: str
) -> List[Dict[str, Any]]:
    """Generate URLs for a specific topic using AI.
    
    Args:
        topic: Learning topic to search for
        max_urls: Maximum number of URLs to generate
        domains: List of target domain names
        model: OpenRouter model to use
    
    Returns:
        List of URL data dictionaries
    """
    # Create AI prompt
    prompt = create_prompt(topic, max_urls, domains)
    search_query = f"{topic} tutorial course {' OR '.join(domains)}"
    
    # Call OpenRouter with retry logic
    response = await call_openrouter_with_retry(model, prompt)
    
    if not response:
        Actor.log.warning(f'No response from AI for topic: {topic}')
        return []
    
    # Parse AI response
    urls = parse_ai_response(response, topic, search_query)
    
    # Filter by target domains
    urls = filter_by_domains(urls, domains)
    
    # Limit to max_urls
    urls = urls[:max_urls]
    
    return urls


def create_prompt(topic: str, max_urls: int, domains: List[str]) -> str:
    """Create AI prompt for URL generation.
    
    Args:
        topic: Learning topic
        max_urls: Maximum URLs to return
        domains: Target domains
    
    Returns:
        Formatted prompt string
    """
    domains_str = ', '.join(domains)
    
    prompt = f"""Find the top {max_urls} learning resources for the topic: "{topic}"

Only include resources from these educational platforms: {domains_str}

For each resource, provide:
1. url: The direct URL to the learning resource
2. platform: The domain name (e.g., "coursera.org")
3. confidence_score: Your confidence that this is relevant (0.0 to 1.0)
4. description: Brief description (1-2 sentences)

Return your response as a JSON array of objects with these fields.

Example format:
[
  {{
    "url": "https://coursera.org/learn/example",
    "platform": "coursera.org",
    "confidence_score": 0.95,
    "description": "Comprehensive course on the topic"
  }}
]

Return ONLY the JSON array, no additional text."""
    
    return prompt


async def call_openrouter_with_retry(
    model: str,
    prompt: str,
    max_retries: int = 3
) -> str:
    """Call OpenRouter Actor with retry logic.
    
    Args:
        model: Model identifier
        prompt: Prompt text
        max_retries: Maximum retry attempts
    
    Returns:
        Response text from AI model
    """
    fallback_models = [
        'openai/gpt-4o-mini',
        'anthropic/claude-3.5-sonnet'
    ]
    
    models_to_try = [model] + fallback_models
    
    for model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                Actor.log.info(f'Calling OpenRouter with model: {model_name} (attempt {attempt + 1}/{max_retries})')
                
                # Get Apify client
                apify_client = Actor.apify_client
                
                # Call OpenRouter Actor
                run = await Actor.call(
                    actor_id='apify/openrouter',
                    run_input={
                        'model': model_name,
                        'messages': [
                            {
                                'role': 'system',
                                'content': 'You are an expert educational resource curator. Always respond with valid JSON arrays.'
                            },
                            {
                                'role': 'user',
                                'content': prompt
                            }
                        ],
                        'temperature': 0.7,
                        'max_tokens': 2000
                    }
                )
                
                if not run:
                    Actor.log.warning(f'OpenRouter Actor call returned no result')
                    continue
                
                # Get output from key-value store
                run_client = apify_client.run(run['id'])
                kvs_client = run_client.key_value_store()
                output = await kvs_client.get_record('OUTPUT')
                
                if output and output.get('value'):
                    response_text = output['value'].get('content', '')
                    if response_text:
                        Actor.log.info(f'Successfully got response from {model_name}')
                        return response_text
                
                Actor.log.warning(f'No output content from OpenRouter')
                
            except Exception as e:
                Actor.log.warning(f'OpenRouter call failed: {e}')
                
                # Exponential backoff
                if attempt < max_retries - 1:
                    delay = 2 ** attempt
                    Actor.log.info(f'Retrying in {delay} seconds...')
                    await asyncio.sleep(delay)
        
        # If primary model failed, try fallback
        if model_name == model and models_to_try.index(model_name) < len(models_to_try) - 1:
            Actor.log.warning(f'Model {model_name} failed, trying fallback model')
    
    Actor.log.error('All OpenRouter attempts failed')
    return ''


def parse_ai_response(response: str, topic: str, search_query: str) -> List[Dict[str, Any]]:
    """Parse AI response and extract URL data.
    
    Args:
        response: Raw AI response text
        topic: Original topic
        search_query: Search query used
    
    Returns:
        List of parsed URL data
    """
    urls = []
    
    try:
        # Try to find JSON array in response
        json_match = re.search(r'\[[\s\S]*\]', response)
        
        if json_match:
            json_str = json_match.group(0)
            data = json.loads(json_str)
            
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and 'url' in item:
                        # Validate URL format
                        url = item.get('url', '')
                        if not url.startswith('http'):
                            continue
                        
                        # Extract domain
                        parsed = urlparse(url)
                        domain = parsed.netloc.lower()
                        
                        # Get platform from AI or extract from URL
                        platform = item.get('platform', domain)
                        
                        # Ensure confidence score is valid
                        confidence = item.get('confidence_score', 0.5)
                        if not isinstance(confidence, (int, float)):
                            confidence = 0.5
                        confidence = max(0.0, min(1.0, float(confidence)))
                        
                        urls.append({
                            'url': url,
                            'topic': topic,
                            'source_platform': platform,
                            'confidence_score': confidence,
                            'search_query_used': search_query,
                            'description': item.get('description', '')
                        })
            
            Actor.log.info(f'Parsed {len(urls)} URLs from AI response')
        else:
            Actor.log.warning('No JSON array found in AI response')
            
    except json.JSONDecodeError as e:
        Actor.log.error(f'Failed to parse JSON from AI response: {e}')
    except Exception as e:
        Actor.log.error(f'Error parsing AI response: {e}')
    
    return urls


def filter_by_domains(urls: List[Dict[str, Any]], target_domains: List[str]) -> List[Dict[str, Any]]:
    """Filter URLs to only include target domains.
    
    Args:
        urls: List of URL data dictionaries
        target_domains: List of allowed domain names
    
    Returns:
        Filtered list of URLs
    """
    filtered = []
    seen_urls = set()
    
    for url_data in urls:
        url = url_data['url']
        
        # Skip duplicates
        if url in seen_urls:
            continue
        
        # Check if URL matches any target domain
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www. prefix for comparison
        domain_clean = domain.replace('www.', '')
        
        # Check if domain matches any target
        matches = False
        for target in target_domains:
            target_clean = target.replace('www.', '')
            if target_clean in domain_clean or domain_clean in target_clean:
                matches = True
                # Update source_platform to match target domain format
                url_data['source_platform'] = target
                break
        
        if matches:
            filtered.append(url_data)
            seen_urls.add(url)
    
    Actor.log.info(f'Filtered to {len(filtered)} URLs matching target domains')
    return filtered


if __name__ == '__main__':
    asyncio.run(main())

