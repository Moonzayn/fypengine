"""
Hashtag Generator
Generates optimal hashtag mixes for TikTok videos
"""

from typing import Dict, List, Any, Optional
from collections import defaultdict

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import AIPrompts
from config.constants import HASHTAG_SIZE_CATEGORIES
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class HashtagGenerator(BaseGenerator):
    """
    Generates strategic hashtag combinations
    Optimized for maximum reach and discoverability
    """
    
    def __init__(self):
        super().__init__()
        self.hashtag_data: List[Dict] = []
        self.trending_data: List[Dict] = []
    
    def load_data(self):
        """Load hashtag and trending data"""
        logger.info("Loading hashtag data...")
        
        self.hashtag_data = JSONHandler.load(
            settings.paths.hashtags_file,
            default={"data": []}
        ).get("data", [])
        
        self.trending_data = JSONHandler.load(
            settings.paths.trending_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info(f"Loaded {len(self.hashtag_data)} hashtags")
    
    def generate(
        self,
        contents: Optional[List[Dict]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate hashtag sets for multiple contents"""
        logger.info(f"Generating hashtag sets for {count} contents...")
        
        self.load_data()
        
        if not contents:
            contents = [{"title": f"Content {i}", "concept": "General"} for i in range(count)]
        
        hashtag_sets = []
        
        for i, content in enumerate(contents[:count]):
            logger.info(f"Generating hashtags {i+1}/{count}")
            
            hashtags = self.generate_optimal_set(content)
            
            if hashtags:
                hashtag_sets.append(hashtags)
        
        self.generated_content = hashtag_sets
        
        # Save to file
        self.save_to_file(
            settings.paths.output_dir / "hashtags",
            f"hashtag_sets_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated {len(hashtag_sets)} hashtag sets")
        return hashtag_sets
    
    def generate_optimal_set(
        self,
        content: Dict,
        max_hashtags: int = 5
    ) -> Dict:
        """Generate optimal hashtag mix (1 mega + 2 medium + 1 niche + 1 micro)"""
        logger.debug(f"Generating optimal hashtag set for: {content.get('title', '')}")
        
        self.load_data()
        
        # Extract content info
        title = content.get("title", "")
        concept = content.get("concept", "")
        description = content.get("description", "")
        niche = content.get("niche", settings.content.default_niche)
        
        content_text = f"{title} {concept} {description}"
        
        # Use AI to get relevant hashtags
        prompt = AIPrompts.OPTIMAL_HASHTAGS.format(
            content=content_text,
            niche=niche,
            trending=self._get_trending_hashtags_context()
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            
            # Add content reference
            result["content_id"] = content.get("id", "")
            result["content_title"] = title
            
            # Ensure we have hashtag mix
            if "hashtags" not in result or len(result["hashtags"]) == 0:
                result = self._fallback_hashtag_mix(content_text, niche, max_hashtags)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate optimal hashtags: {e}")
            return self._fallback_hashtag_mix(content_text, niche, max_hashtags)
    
    def generate_by_strategy(
        self,
        content: Dict,
        strategy: str = "balanced"
    ) -> Dict:
        """Generate hashtags based on specific strategy"""
        logger.info(f"Generating hashtags with {strategy} strategy...")
        
        strategies = {
            "viral_reach": "Focus on mega and large hashtags for maximum reach",
            "niche_targeting": "Focus on niche and micro hashtags for targeted audience",
            "balanced": "Mix of all sizes for balanced reach and targeting",
            "ranking": "Focus on low-competition hashtags for easy ranking",
            "trending": "Use only trending and rising hashtags"
        }
        
        strategy_desc = strategies.get(strategy, strategies["balanced"])
        
        title = content.get("title", "")
        concept = content.get("concept", "")
        niche = content.get("niche", settings.content.default_niche)
        
        prompt = f"""Generate 5 TikTok hashtags using {strategy.upper()} strategy.

Strategy: {strategy_desc}

Content:
- Title: {title}
- Concept: {concept}
- Niche: {niche}

Available trending hashtags:
{self._get_trending_hashtags_context()}

Provide 5 hashtags that align with this strategy.

Format as JSON:
{{
    "hashtags": [
        {{
            "tag": "#example",
            "category": "mega|medium|niche|micro",
            "estimated_views": "1.5B",
            "why_chosen": "..."
        }}
    ],
    "strategy": "{strategy}",
    "expected_outcome": "..."
}}
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.65,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            result["strategy"] = strategy
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate strategy hashtags: {e}")
            return {}
    
    def generate_ab_test_sets(
        self,
        content: Dict,
        set_count: int = 3
    ) -> List[Dict]:
        """Generate multiple hashtag sets for A/B testing"""
        logger.info(f"Generating {set_count} hashtag sets for A/B testing...")
        
        strategies = ["viral_reach", "niche_targeting", "balanced", "ranking"]
        
        sets = []
        
        for i in range(set_count):
            strategy = strategies[i % len(strategies)]
            
            hashtag_set = self.generate_by_strategy(content, strategy)
            hashtag_set["test_variant"] = chr(65 + i)  # A, B, C, etc.
            
            sets.append(hashtag_set)
        
        return sets
    
    def analyze_hashtag_performance(
        self,
        hashtags: List[str]
    ) -> Dict:
        """Analyze potential performance of hashtag set"""
        logger.info(f"Analyzing hashtag set: {hashtags}")
        
        self.load_data()
        
        analysis = {
            "hashtags": hashtags,
            "total_reach": 0,
            "avg_competition": "unknown",
            "diversity_score": 0,
            "recommendations": []
        }
        
        # Analyze each hashtag
        hashtag_details = []
        total_views = 0
        competition_levels = []
        
        for tag in hashtags:
            tag_clean = tag.lstrip("#").lower()
            
            # Find in data
            for h in self.hashtag_data:
                if h.get("name", "").lower() == tag_clean:
                    hashtag_details.append(h)
                    total_views += h.get("view_count", 0)
                    competition_levels.append(h.get("competition_level", "medium"))
                    break
        
        analysis["total_reach"] = total_views
        
        # Calculate diversity
        categories = set()
        for detail in hashtag_details:
            view_count = detail.get("view_count", 0)
            if view_count >= 1_000_000_000:
                categories.add("mega")
            elif view_count >= 100_000_000:
                categories.add("medium")
            elif view_count >= 10_000_000:
                categories.add("niche")
            else:
                categories.add("micro")
        
        analysis["diversity_score"] = len(categories) * 25  # Max 100 for 4 categories
        
        # Average competition
        if competition_levels:
            from collections import Counter
            most_common = Counter(competition_levels).most_common(1)[0][0]
            analysis["avg_competition"] = most_common
        
        # Recommendations
        if len(categories) < 3:
            analysis["recommendations"].append("Add more diverse hashtag sizes for better reach")
        
        if "mega" not in categories:
            analysis["recommendations"].append("Consider adding 1 mega hashtag for discovery")
        
        if "micro" not in categories:
            analysis["recommendations"].append("Add micro hashtag for easier ranking")
        
        return analysis
    
    def find_related_hashtags(
        self,
        seed_hashtag: str,
        count: int = 10
    ) -> List[Dict]:
        """Find related hashtags to a seed hashtag"""
        logger.info(f"Finding {count} related hashtags to: {seed_hashtag}")
        
        self.load_data()
        
        seed_clean = seed_hashtag.lstrip("#").lower()
        
        # Find seed in data
        seed_data = None
        for h in self.hashtag_data:
            if h.get("name", "").lower() == seed_clean:
                seed_data = h
                break
        
        if not seed_data:
            logger.warning(f"Seed hashtag not found in data: {seed_hashtag}")
            return []
        
        # Get related from data
        related = seed_data.get("related_hashtags", [])
        
        # If we have enough, return them
        if len(related) >= count:
            return [{"hashtag": tag, "source": "data"} for tag in related[:count]]
        
        # Otherwise, use AI to generate related
        prompt = f"""Find {count} hashtags related to {seed_hashtag}.

These hashtags should be:
- Thematically similar
- Used by same audience
- Complement the seed hashtag
- Mix of different sizes

Format as JSON array of hashtags with their estimated view counts.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=800,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("related_hashtags", [])
            
        except Exception as e:
            logger.error(f"Failed to find related hashtags: {e}")
            return []
    
    def _get_trending_hashtags_context(self) -> str:
        """Get trending hashtags as context string"""
        if not self.hashtag_data:
            return "No trending data available"
        
        # Get top 20 trending
        top_hashtags = sorted(
            self.hashtag_data,
            key=lambda x: x.get("view_count", 0),
            reverse=True
        )[:20]
        
        context = []
        for h in top_hashtags:
            tag = h.get("display_name", "")
            views = h.get("view_count", 0)
            trend = h.get("trend_direction", "stable")
            competition = h.get("competition_level", "medium")
            
            from utils.helpers import format_number
            context.append(
                f"{tag} - {format_number(views)} views, {trend}, {competition} competition"
            )
        
        return "\n".join(context)
    
    def _fallback_hashtag_mix(
        self,
        content_text: str,
        niche: str,
        max_count: int
    ) -> Dict:
        """Fallback hashtag generation if AI fails"""
        logger.info("Using fallback hashtag generation...")
        
        from config.constants import NICHES
        
        hashtags = []
        
        # Get niche hashtags
        niche_config = NICHES.get(niche, NICHES.get("entertainment", {}))
        niche_tags = niche_config.get("hashtags", [])
        
        if niche_tags:
            hashtags.extend(niche_tags[:3])
        
        # Add generic popular tags
        generic_tags = ["#fyp", "#viral", "#trending"]
        hashtags.extend(generic_tags)
        
        # Limit to max
        hashtags = hashtags[:max_count]
        
        return {
            "hashtags": [
                {
                    "tag": tag,
                    "category": "fallback",
                    "relevance_score": 50
                }
                for tag in hashtags
            ],
            "hashtag_string": " ".join(hashtags),
            "strategy_note": "Fallback mix - niche + popular tags",
            "fallback": True
        }
    
    def validate_hashtags(self, hashtags: List[str]) -> Dict:
        """Validate hashtag set before posting"""
        logger.info(f"Validating {len(hashtags)} hashtags...")
        
        from utils.validators import validate_hashtag
        
        validation = {
            "valid": True,
            "hashtags": [],
            "errors": [],
            "warnings": []
        }
        
        for tag in hashtags:
            result = validate_hashtag(tag)
            
            validation["hashtags"].append({
                "tag": tag,
                "valid": result["valid"],
                "normalized": result.get("normalized", tag)
            })
            
            if not result["valid"]:
                validation["valid"] = False
                validation["errors"].extend(result.get("errors", []))
            
            validation["warnings"].extend(result.get("warnings", []))
        
        # Check total count
        if len(hashtags) > 30:
            validation["valid"] = False
            validation["errors"].append(f"Too many hashtags: {len(hashtags)}/30 max")
        
        if len(hashtags) < 3:
            validation["warnings"].append("Less than 3 hashtags - may limit reach")
        
        return validation