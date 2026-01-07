"""
Idea Generator
Generates viral content ideas based on trending data
"""

from typing import Dict, List, Any, Optional
from pathlib import Path

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import PromptBuilder
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class IdeaGenerator(BaseGenerator):
    """
    Generates viral content ideas
    Uses trending data and AI to create relevant ideas
    """
    
    def __init__(self):
        super().__init__()
        self.trending_data: List[Dict] = []
        self.hashtag_data: List[Dict] = []
        self.sound_data: List[Dict] = []
    
    def load_trending_data(self):
        """Load trending data for context"""
        logger.info("Loading trending data for idea generation...")
        
        self.trending_data = JSONHandler.load(
            settings.paths.trending_file,
            default={"data": []}
        ).get("data", [])
        
        self.hashtag_data = JSONHandler.load(
            settings.paths.hashtags_file,
            default={"data": []}
        ).get("data", [])
        
        self.sound_data = JSONHandler.load(
            settings.paths.sounds_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info(
            f"Loaded {len(self.trending_data)} trending videos, "
            f"{len(self.hashtag_data)} hashtags, "
            f"{len(self.sound_data)} sounds"
        )
    
    def generate(
        self,
        count: int = 30,
        niche: Optional[str] = None,
        target_audience: Optional[str] = None
    ) -> List[Dict]:
        """Generate viral content ideas"""
        logger.info(f"Generating {count} viral content ideas...")
        
        self.load_trending_data()
        
        # Prepare context
        niche = niche or settings.content.default_niche
        target_audience = target_audience or settings.content.target_audience
        
        # Get trending context
        trending_topics = self._extract_trending_topics()
        top_hashtags = self._get_top_hashtags()
        trending_sounds = self._get_trending_sounds()
        
        # Build prompt
        prompt = PromptBuilder.ideas(
            niche=niche,
            count=count,
            target_audience=target_audience,
            trending_topics=trending_topics,
            top_hashtags=top_hashtags,
            trending_sounds=trending_sounds
        )
        
        # Generate with AI
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.8,
                max_tokens=4000,
                json_mode=True
            )
            
            # Parse response
            result = self._parse_json_response(response)
            ideas = result.get("ideas", [])
            
            # Add metadata and validate
            validated_ideas = []
            for idea in ideas:
                idea = self._add_metadata(idea)
                
                if self._validate_output(idea, ["title", "hook", "concept"]):
                    validated_ideas.append(idea)
            
            self.generated_content = validated_ideas
            
            # Save to file
            self.save_to_file(
                settings.paths.ideas_dir,
                f"ideas_{timestamp_iso().split('T')[0]}.json"
            )
            
            logger.success(f"Generated {len(validated_ideas)} viral ideas")
            return validated_ideas
            
        except Exception as e:
            logger.error(f"Failed to generate ideas: {e}")
            return []
    
    def _extract_trending_topics(self) -> str:
        """Extract trending topics from data"""
        if not self.trending_data:
            return "No trending data available"
        
        # Get top 10 trending video descriptions
        top_videos = sorted(
            self.trending_data,
            key=lambda x: x.get("virality_score", 0),
            reverse=True
        )[:10]
        
        topics = [
            f"- {v.get('description', '')[:100]}"
            for v in top_videos
        ]
        
        return "\n".join(topics)
    
    def _get_top_hashtags(self) -> str:
        """Get top hashtags"""
        if not self.hashtag_data:
            return "No hashtag data available"
        
        top_hashtags = sorted(
            self.hashtag_data,
            key=lambda x: x.get("view_count", 0),
            reverse=True
        )[:15]
        
        tags = [
            f"{h.get('display_name', '')} ({h.get('view_count', 0)} views)"
            for h in top_hashtags
        ]
        
        return ", ".join(tags)
    
    def _get_trending_sounds(self) -> str:
        """Get trending sounds"""
        if not self.sound_data:
            return "No sound data available"
        
        top_sounds = sorted(
            self.sound_data,
            key=lambda x: x.get("trend_score", 0),
            reverse=True
        )[:10]
        
        sounds = [
            f"{s.get('title', '')} by {s.get('author', '')} ({s.get('usage_growth', '')})"
            for s in top_sounds
        ]
        
        return "\n".join(sounds)
    
    def generate_single_idea(
        self,
        topic: str,
        niche: Optional[str] = None
    ) -> Dict:
        """Generate a single idea based on topic"""
        logger.info(f"Generating idea for topic: {topic}")
        
        niche = niche or settings.content.default_niche
        
        prompt = f"""Generate a viral TikTok content idea for the following:

Topic: {topic}
Niche: {niche}

Provide a complete content idea with:
1. Title
2. Hook (first 3 seconds)
3. Concept (what happens)
4. Twist/Payoff
5. Estimated viral potential (1-10)
6. Recommended hashtags
7. Sound type suggestion

Format as JSON:
{{
    "title": "...",
    "hook": "...",
    "concept": "...",
    "twist": "...",
    "viral_potential": 8,
    "hashtags": ["#tag1", "#tag2"],
    "sound_type": "trending audio"
}}
"""
        
        try:
            response = self._generate_with_ai(prompt, temperature=0.8, json_mode=True)
            idea = self._parse_json_response(response)
            idea = self._add_metadata(idea)
            
            return idea
            
        except Exception as e:
            logger.error(f"Failed to generate single idea: {e}")
            return {}
    
    def expand_idea(self, idea: Dict) -> Dict:
        """Expand an idea with more details"""
        logger.info(f"Expanding idea: {idea.get('title', '')}")
        
        prompt = f"""Expand this TikTok content idea with more details:

Title: {idea.get('title', '')}
Hook: {idea.get('hook', '')}
Concept: {idea.get('concept', '')}

Add:
1. Detailed shot-by-shot breakdown
2. Visual style suggestions
3. Music/sound recommendations
4. Editing tips
5. Engagement strategies (comments, shares)
6. Potential objections and how to handle them

Format as JSON with all original fields plus new "expansion" object.
"""
        
        try:
            response = self._generate_with_ai(prompt, temperature=0.7, json_mode=True)
            expanded = self._parse_json_response(response)
            
            # Merge with original idea
            expanded_idea = {**idea, **expanded}
            
            return expanded_idea
            
        except Exception as e:
            logger.error(f"Failed to expand idea: {e}")
            return idea
    
    def generate_series_ideas(
        self,
        theme: str,
        episode_count: int = 5
    ) -> List[Dict]:
        """Generate ideas for a content series"""
        logger.info(f"Generating {episode_count}-part series on: {theme}")
        
        prompt = f"""Create a {episode_count}-part TikTok series about: {theme}

Each episode should:
- Build on previous episodes
- Have a cliffhanger or hook to next episode
- Be standalone watchable
- Increase engagement progressively

Format as JSON array with {episode_count} episodes, each with:
- episode_number
- title
- hook
- concept
- connection_to_series
- cliffhanger (if applicable)
- hashtags

Output JSON:
{{
    "series_title": "...",
    "episodes": [...]
}}
"""
        
        try:
            response = self._generate_with_ai(
                prompt,
                temperature=0.8,
                max_tokens=3000,
                json_mode=True
            )
            result = self._parse_json_response(response)
            
            episodes = result.get("episodes", [])
            
            # Add metadata
            for ep in episodes:
                ep = self._add_metadata(ep)
                ep["series_title"] = result.get("series_title", theme)
            
            return episodes
            
        except Exception as e:
            logger.error(f"Failed to generate series: {e}")
            return []
    
    def generate_niche_specific_ideas(
        self,
        niche: str,
        sub_niche: Optional[str] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate ideas for a specific niche"""
        logger.info(f"Generating {count} ideas for niche: {niche}")
        
        from config.constants import NICHES
        
        niche_config = NICHES.get(niche, {})
        keywords = niche_config.get("keywords", [])
        hashtags = niche_config.get("hashtags", [])
        
        context = f"Niche: {niche}\n"
        if sub_niche:
            context += f"Sub-niche: {sub_niche}\n"
        context += f"Keywords: {', '.join(keywords)}\n"
        context += f"Popular hashtags: {', '.join(hashtags)}\n"
        
        prompt = f"""{context}

Generate {count} viral content ideas specifically for this niche.

Focus on:
- Niche-specific pain points
- Community inside jokes
- Educational value
- Entertainment within niche
- Trending topics in this niche

Each idea should be highly relevant to the niche audience.

Format as JSON array with {count} ideas.
"""
        
        try:
            response = self._generate_with_ai(
                prompt,
                temperature=0.85,
                max_tokens=3000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            ideas = result.get("ideas", [])
            
            # Add niche metadata
            for idea in ideas:
                idea = self._add_metadata(idea)
                idea["niche"] = niche
                if sub_niche:
                    idea["sub_niche"] = sub_niche
            
            return ideas
            
        except Exception as e:
            logger.error(f"Failed to generate niche ideas: {e}")
            return []