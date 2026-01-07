"""
Caption Generator
Generates SEO-optimized captions for TikTok videos
"""

from typing import Dict, List, Any, Optional

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import PromptBuilder, AIPrompts
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso, clean_text

logger = get_logger(__name__)
settings = get_settings()


class CaptionGenerator(BaseGenerator):
    """
    Generates SEO-optimized captions for TikTok
    Includes engagement hooks and strategic hashtags
    """
    
    def __init__(self):
        super().__init__()
        self.hashtag_data: List[Dict] = []
    
    def load_hashtag_data(self):
        """Load hashtag data for suggestions"""
        self.hashtag_data = JSONHandler.load(
            settings.paths.hashtags_file,
            default={"data": []}
        ).get("data", [])
    
    def generate(
        self,
        scripts: Optional[List[Dict]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate captions for scripts"""
        logger.info(f"Generating {count} captions...")
        
        if not scripts:
            scripts = [{"title": f"Video {i}", "concept": "Engaging content"} for i in range(count)]
        
        captions = []
        
        for i, script in enumerate(scripts[:count]):
            logger.info(f"Generating caption {i+1}/{count}")
            
            caption = self.generate_single_caption(script)
            
            if caption:
                captions.append(caption)
        
        self.generated_content = captions
        
        # Save to file
        self.save_to_file(
            settings.paths.captions_dir,
            f"captions_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated {len(captions)} captions")
        return captions
    
    def generate_single_caption(
        self,
        content: Dict,
        include_hashtags: bool = True,
        max_length: int = 2200
    ) -> Dict:
        """Generate a single SEO-optimized caption"""
        logger.debug(f"Generating caption for: {content.get('title', '')}")
        
        self.load_hashtag_data()
        
        # Extract content info
        title = content.get("title", "")
        concept = content.get("concept", "")
        description = content.get("description", "")
        niche = content.get("niche", settings.content.default_niche)
        
        content_summary = f"Title: {title}\nConcept: {concept}\nDescription: {description}"
        
        # Get relevant keywords
        keywords = self._extract_keywords(content_summary)
        
        # Build prompt
        prompt = PromptBuilder.caption(
            content_summary=content_summary,
            niche=niche,
            keywords=keywords
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            
            # Add content reference
            result["content_id"] = content.get("id", "")
            result["content_title"] = title
            
            # Validate length
            caption_text = result.get("caption", "")
            if len(caption_text) > max_length:
                result["caption"] = caption_text[:max_length-3] + "..."
                result["truncated"] = True
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate caption: {e}")
            return {}
    
    def generate_engagement_caption(
        self,
        content: Dict,
        engagement_goal: str = "comments"
    ) -> Dict:
        """Generate caption optimized for specific engagement type"""
        logger.info(f"Generating {engagement_goal}-focused caption...")
        
        title = content.get("title", "")
        concept = content.get("concept", "")
        
        engagement_strategies = {
            "comments": "Ask a polarizing question or request opinions in comments",
            "shares": "Create shareworthy value that viewers want to send to friends",
            "saves": "Provide valuable information viewers want to reference later",
            "profile_visits": "Tease more content on profile, create curiosity"
        }
        
        strategy = engagement_strategies.get(engagement_goal, engagement_strategies["comments"])
        
        prompt = f"""Generate a TikTok caption optimized for {engagement_goal.upper()}.

Content:
- Title: {title}
- Concept: {concept}

Strategy: {strategy}

Create a caption that:
1. Hooks attention in first line
2. Provides context/value
3. Drives {engagement_goal} with specific CTA
4. Uses strategic line breaks
5. Includes relevant emojis

Format as JSON:
{{
    "caption": "...",
    "engagement_cta": "...",
    "expected_engagement_type": "{engagement_goal}",
    "strategy_used": "..."
}}
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.75,
                max_tokens=800,
                json_mode=True
            )
            
            caption = self._parse_json_response(response)
            caption = self._add_metadata(caption)
            caption["engagement_goal"] = engagement_goal
            
            return caption
            
        except Exception as e:
            logger.error(f"Failed to generate engagement caption: {e}")
            return {}
    
    def generate_with_keywords(
        self,
        content: Dict,
        keywords: List[str]
    ) -> Dict:
        """Generate caption with specific keywords for SEO"""
        logger.info(f"Generating SEO caption with keywords: {keywords}")
        
        title = content.get("title", "")
        concept = content.get("concept", "")
        
        prompt = f"""Generate a TikTok caption that naturally incorporates these SEO keywords:

Keywords: {', '.join(keywords)}

Content:
- Title: {title}
- Concept: {concept}

Requirements:
- Use ALL keywords naturally (not forced)
- Optimize for TikTok search
- Maintain readability
- Include engagement hook
- Max 2200 characters

Format as JSON with caption and which keywords were used where.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.65,
                max_tokens=1000,
                json_mode=True
            )
            
            caption = self._parse_json_response(response)
            caption = self._add_metadata(caption)
            caption["target_keywords"] = keywords
            
            return caption
            
        except Exception as e:
            logger.error(f"Failed to generate keyword caption: {e}")
            return {}
    
    def generate_variations(
        self,
        content: Dict,
        count: int = 3
    ) -> List[Dict]:
        """Generate multiple caption variations"""
        logger.info(f"Generating {count} caption variations...")
        
        title = content.get("title", "")
        concept = content.get("concept", "")
        
        prompt = f"""Generate {count} different caption variations for this TikTok video:

Content:
- Title: {title}
- Concept: {concept}

Create {count} variations with different:
- Tones (casual, professional, humorous, etc.)
- CTAs (different engagement asks)
- Length (short, medium, long)

Format as JSON array with {count} complete captions.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.8,
                max_tokens=2000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            variations = result.get("variations", []) if isinstance(result, dict) else result
            
            # Add metadata
            for i, var in enumerate(variations):
                var = self._add_metadata(var)
                var["variation_number"] = i + 1
                var["content_id"] = content.get("id", "")
            
            return variations
            
        except Exception as e:
            logger.error(f"Failed to generate caption variations: {e}")
            return []
    
    def optimize_caption(self, caption: str, goal: str = "engagement") -> Dict:
        """Optimize an existing caption"""
        logger.info(f"Optimizing caption for {goal}...")
        
        prompt = f"""Optimize this TikTok caption for maximum {goal}:

CURRENT CAPTION:
{caption}

Provide:
1. Optimized version
2. What was improved
3. SEO keywords added/optimized
4. Engagement improvements
5. Expected performance boost

Format as JSON.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result["original_caption"] = caption
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to optimize caption: {e}")
            return {"original_caption": caption, "optimized_caption": caption}
    
    def add_call_to_action(
        self,
        caption: str,
        cta_type: str = "comment"
    ) -> str:
        """Add strategic CTA to caption"""
        cta_templates = {
            "comment": [
                "💬 Drop your thoughts in the comments!",
                "👇 Comment below!",
                "What do you think? Let me know! 👇",
                "Comment your answer! 💭"
            ],
            "share": [
                "📤 Share this with someone who needs to see it!",
                "Tag a friend who needs this! 👥",
                "Send this to your bestie! 💌"
            ],
            "save": [
                "📌 Save this for later!",
                "🔖 Bookmark this!",
                "Save this before you forget! ⭐"
            ],
            "follow": [
                "✨ Follow for more!",
                "👉 Follow @username for daily tips!",
                "Don't miss the next one - follow! 🔔"
            ],
            "profile": [
                "🔗 Link in bio!",
                "Check my profile for more! 👀",
                "More on my page! ⬆️"
            ]
        }
        
        import random
        ctas = cta_templates.get(cta_type, cta_templates["comment"])
        selected_cta = random.choice(ctas)
        
        # Add CTA with proper spacing
        if caption.endswith("\n"):
            return caption + "\n" + selected_cta
        else:
            return caption + "\n\n" + selected_cta
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        import re
        
        # Clean text
        text = clean_text(text, remove_emojis=True).lower()
        
        # Extract words
        words = re.findall(r'\b\w{4,}\b', text)
        
        # Remove common words
        stop_words = {
            'this', 'that', 'with', 'from', 'have', 'been',
            'will', 'would', 'could', 'should', 'about', 'what',
            'when', 'where', 'which', 'their', 'there', 'these'
        }
        
        keywords = [w for w in words if w not in stop_words]
        
        # Get unique and limit
        return list(dict.fromkeys(keywords))[:10]
    
    def generate_series_captions(
        self,
        series_title: str,
        episodes: List[Dict]
    ) -> List[Dict]:
        """Generate connected captions for a video series"""
        logger.info(f"Generating series captions for: {series_title}")
        
        captions = []
        
        for i, episode in enumerate(episodes):
            episode_num = i + 1
            total_episodes = len(episodes)
            
            prompt = f"""Generate a caption for episode {episode_num} of {total_episodes} in a TikTok series.

Series Title: {series_title}
Episode {episode_num}: {episode.get('title', '')}
Concept: {episode.get('concept', '')}

Caption should:
- Reference it's part of a series (Part {episode_num}/{total_episodes})
- Reference previous episode if not first
- Tease next episode if not last
- Maintain series continuity
- Drive engagement

Format as JSON.
"""
            
            try:
                response = self._generate_with_ai(
                    prompt=prompt,
                    temperature=0.7,
                    max_tokens=800,
                    json_mode=True
                )
                
                caption = self._parse_json_response(response)
                caption = self._add_metadata(caption)
                caption["series_title"] = series_title
                caption["episode_number"] = episode_num
                caption["total_episodes"] = total_episodes
                
                captions.append(caption)
                
            except Exception as e:
                logger.error(f"Failed to generate series caption {episode_num}: {e}")
        
        return captions