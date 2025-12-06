"""LLM-based quality assessment for learning resources"""
import json
from typing import Any, Dict

from apify import Actor


class LLMQualityAssessor:
    """Assesses content quality using LLM"""
    
    def __init__(self, model: str = 'openai/gpt-4o-mini', enabled: bool = True):
        """Initialize LLM quality assessor.
        
        Args:
            model: OpenRouter model identifier
            enabled: Whether LLM assessment is enabled
        """
        self.model = model
        self.enabled = enabled
        self.system_prompt = """You are an expert educational content evaluator. 
Your task is to assess the quality, relevance, and educational value of learning resources.
Always respond with valid JSON matching the requested format."""
    
    async def assess(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess content quality using LLM.
        
        Args:
            data: Scraped data dictionary
        
        Returns:
            Dictionary with LLM assessment results
        """
        if not self.enabled:
            return {}
        
        # Skip if content quality is too low (optimization)
        rule_based_score = data.get('content_quality_score', 0)
        if rule_based_score < 30:
            Actor.log.info('Skipping LLM assessment for low-quality content')
            return {}
        
        # Create assessment prompt
        prompt = self.create_prompt(data)
        
        try:
            Actor.log.info(f'Calling LLM for quality assessment (model: {self.model})')
            
            # Call OpenRouter Actor
            run = await Actor.call(
                actor_id='apify/openrouter',
                run_input={
                    'model': self.model,
                    'messages': [
                        {'role': 'system', 'content': self.system_prompt},
                        {'role': 'user', 'content': prompt}
                    ],
                    'temperature': 0.3,  # Lower temperature for consistent evaluation
                    'max_tokens': 500
                }
            )
            
            if not run:
                Actor.log.warning('OpenRouter call returned no result')
                return {}
            
            # Get output
            apify_client = Actor.apify_client
            run_client = apify_client.run(run['id'])
            kvs_client = run_client.key_value_store()
            output = await kvs_client.get_record('OUTPUT')
            
            if not output or not output.get('value'):
                Actor.log.warning('No output from OpenRouter')
                return {}
            
            response_text = output['value'].get('content', '')
            
            if not response_text:
                Actor.log.warning('Empty response from LLM')
                return {}
            
            # Parse response
            assessment = self.parse_response(response_text)
            
            if not assessment:
                Actor.log.warning('Failed to parse LLM response')
                return {}
            
            # Calculate combined score
            llm_score = assessment.get('quality_score', 0)
            combined_score = int(0.6 * rule_based_score + 0.4 * llm_score)
            
            Actor.log.info(f'LLM assessment complete. Score: {llm_score}/100')
            
            return {
                'llm_quality_score': llm_score,
                'llm_assessment': assessment.get('assessment', ''),
                'content_quality_score': combined_score
            }
            
        except Exception as e:
            Actor.log.warning(f'LLM assessment failed: {e}')
            return {}
    
    def create_prompt(self, data: Dict[str, Any]) -> str:
        """Create assessment prompt from data.
        
        Args:
            data: Scraped data
        
        Returns:
            Formatted prompt
        """
        title = data.get('title', 'Unknown')
        platform = data.get('platform', 'Unknown')
        topic = data.get('topic', 'General')
        description = data.get('description', '')
        preview_text = data.get('preview_text', '')
        
        # Limit preview text length
        if len(preview_text) > 1000:
            preview_text = preview_text[:1000] + '...'
        
        prompt = f"""Evaluate this learning resource for quality and educational value.

Title: {title}
Platform: {platform}
Topic: {topic}
Description: {description}

Content Preview:
{preview_text}

Please assess:
1. Quality score (0-100): Overall quality considering clarity, depth, and usefulness
2. Assessment (2-3 sentences): Brief evaluation of strengths and weaknesses
3. Relevance: How relevant is this content for learning the topic?

Respond with JSON in this exact format:
{{
  "quality_score": <number 0-100>,
  "assessment": "<brief assessment text>",
  "relevance": "<high|medium|low>"
}}"""
        
        return prompt
    
    def parse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response.
        
        Args:
            response_text: Raw response from LLM
        
        Returns:
            Parsed assessment dictionary
        """
        try:
            # Try to find JSON in response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)
                
                # Validate and normalize
                quality_score = data.get('quality_score', 50)
                
                # Ensure score is in valid range
                if not isinstance(quality_score, (int, float)):
                    quality_score = 50
                quality_score = max(0, min(100, int(quality_score)))
                
                assessment = data.get('assessment', '')
                relevance = data.get('relevance', 'medium')
                
                return {
                    'quality_score': quality_score,
                    'assessment': assessment,
                    'relevance': relevance
                }
            
            Actor.log.warning('No JSON found in LLM response')
            return {}
            
        except json.JSONDecodeError as e:
            Actor.log.error(f'JSON parse error: {e}')
            return {}
        except Exception as e:
            Actor.log.error(f'Error parsing LLM response: {e}')
            return {}

