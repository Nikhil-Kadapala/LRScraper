"""Rule-based quality scoring for learning resources"""
from typing import Any, Dict


class QualityScorer:
    """Calculates quality scores based on content metrics"""
    
    def score(self, data: Dict[str, Any]) -> int:
        """Calculate quality score (0-100).
        
        Args:
            data: Scraped data dictionary
        
        Returns:
            Quality score (0-100)
        """
        score = 0
        
        # Content length scoring (25 points max)
        score += self.score_content_length(data)
        
        # Structure scoring (20 points max)
        score += self.score_structure(data)
        
        # Multimedia scoring (20 points max)
        score += self.score_multimedia(data)
        
        # Metadata richness (20 points max)
        score += self.score_metadata(data)
        
        # Engagement indicators (15 points max)
        score += self.score_engagement(data)
        
        return min(score, 100)
    
    def score_content_length(self, data: Dict[str, Any]) -> int:
        """Score based on content length.
        
        Args:
            data: Scraped data
        
        Returns:
            Points for content length (0-25)
        """
        word_count = data.get('word_count', 0)
        
        if word_count >= 2000:
            return 25
        elif word_count >= 1000:
            return 20
        elif word_count >= 500:
            return 15
        elif word_count >= 200:
            return 10
        else:
            # Allow videos with low word count
            formats = data.get('formats', [])
            if 'video' in formats:
                return 10
            return 0
    
    def score_structure(self, data: Dict[str, Any]) -> int:
        """Score based on content structure.
        
        Args:
            data: Scraped data
        
        Returns:
            Points for structure (0-20)
        """
        score = 0
        
        # Has title (5 points)
        if data.get('title') and len(data['title']) > 3:
            score += 5
        
        # Has description (5 points)
        if data.get('description') and len(data['description']) > 20:
            score += 5
        
        # Has author (5 points)
        if data.get('author'):
            score += 5
        
        # Has substantial content (5 points)
        if data.get('word_count', 0) > 0 or 'video' in data.get('formats', []):
            score += 5
        
        return score
    
    def score_multimedia(self, data: Dict[str, Any]) -> int:
        """Score based on multimedia content.
        
        Args:
            data: Scraped data
        
        Returns:
            Points for multimedia (0-20)
        """
        score = 0
        formats = data.get('formats', [])
        
        # Has video (15 points)
        if 'video' in formats:
            score += 15
        
        # Has interactive elements (10 points)
        if 'interactive_course' in formats:
            score += 10
        
        # Has quiz (5 points)
        if 'quiz' in formats:
            score += 5
        
        # Cap at 20
        return min(score, 20)
    
    def score_metadata(self, data: Dict[str, Any]) -> int:
        """Score based on metadata richness.
        
        Args:
            data: Scraped data
        
        Returns:
            Points for metadata (0-20)
        """
        score = 0
        
        # Has rating (5 points)
        if data.get('rating'):
            score += 5
            
            # High rating bonus (5 points)
            try:
                rating = float(data['rating'])
                if rating > 4.0:
                    score += 5
            except (ValueError, TypeError):
                pass
        
        # Has duration info (5 points)
        if data.get('duration'):
            score += 5
        
        # Has difficulty level (5 points)
        if data.get('difficulty_level'):
            score += 5
        
        return score
    
    def score_engagement(self, data: Dict[str, Any]) -> int:
        """Score based on engagement indicators.
        
        Args:
            data: Scraped data
        
        Returns:
            Points for engagement (0-15)
        """
        score = 0
        
        # High rating count
        rating_count = data.get('rating_count', 0)
        
        if rating_count > 1000:
            score += 10
        elif rating_count > 100:
            score += 5
        
        # High view count (for videos)
        views = data.get('views', 0)
        
        if views > 10000:
            score += 5
        elif views > 1000:
            score += 3
        
        return min(score, 15)

