"""
Thumbnail Text Generator
Generates attention-grabbing thumbnail text overlays
"""

from typing import Dict, List, Any, Optional

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import AIPrompts
from utils.logger import get_logger
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class ThumbnailGenerator(BaseGenerator):
    """
    Generates thumbnail text and design suggestions
    Optimized for click-through rate
    """
    
    def __init__(self):
        super().__init__()
    
    def generate(
        self,
        contents: Optional[List[Dict]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate thumbnail text for multiple contents"""
        logger.info(f"Generating thumbnail text for {count} contents...")
        
        if not contents:
            contents = [{"title": f"Video {i}"} for i in range(count)]
        
        thumbnails = []
        
        for i, content in enumerate(contents[:count]):
            logger.info(f"Generating thumbnail {i+1}/{count}")
            
            thumbnail = self.generate_single_thumbnail(content)
            
            if thumbnail:
                thumbnails.append(thumbnail)
        
        self.generated_content = thumbnails
        
        # Save to file
        self.save_to_file(
            settings.paths.thumbnails_dir,
            f"thumbnails_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated {len(thumbnails)} thumbnail designs")
        return thumbnails
    
    def generate_single_thumbnail(
        self,
        content: Dict,
        target_emotion: Optional[str] = None
    ) -> Dict:
        """Generate thumbnail text for a single video"""
        logger.debug(f"Generating thumbnail for: {content.get('title', '')}")
        
        title = content.get("title", "")
        concept = content.get("concept", "")
        content_type = content.get("type", "general")
        
        emotion = target_emotion or content.get("target_emotion", "curiosity")
        
        prompt = AIPrompts.THUMBNAIL_TEXT.format(
            title=title,
            content_type=content_type,
            emotion=emotion
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.8,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            
            # Add content reference
            result["content_id"] = content.get("id", "")
            result["content_title"] = title
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate thumbnail: {e}")
            return {}
    
    def generate_text_only(
        self,
        title: str,
        max_words: int = 4
    ) -> List[str]:
        """Generate short thumbnail text options"""
        logger.info(f"Generating short thumbnail text for: {title}")
        
        prompt = f"""Generate {max_words}-word (or less) thumbnail text for this video:

Title: {title}

Create 5 options that:
- Maximum {max_words} words
- Create curiosity
- Use power words
- Are readable at small size
- High contrast friendly

Format as JSON array of text options.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.85,
                max_tokens=500,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("options", [])
            
        except Exception as e:
            logger.error(f"Failed to generate text options: {e}")
            return []
    
    def generate_with_emoji(
        self,
        title: str,
        concept: str
    ) -> Dict:
        """Generate thumbnail text with strategic emoji placement"""
        logger.info("Generating thumbnail with emoji...")
        
        prompt = f"""Generate thumbnail text with strategic emoji placement:

Title: {title}
Concept: {concept}

Create thumbnail text that:
- Uses 1-2 relevant emojis
- Emojis enhance meaning
- Text is still readable without emojis
- Maximum 5 words total
- High visual impact

Provide 3 variations with different emoji placements.

Format as JSON.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.8,
                max_tokens=800,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate emoji thumbnail: {e}")
            return {}
    
    def generate_design_suggestions(
        self,
        thumbnail_text: str,
        video_style: str = "dynamic"
    ) -> Dict:
        """Generate complete design suggestions for thumbnail"""
        logger.info("Generating design suggestions...")
        
        prompt = f"""Provide complete thumbnail design suggestions:

Text: "{thumbnail_text}"
Video Style: {video_style}

Suggest:
1. Font family (readable options)
2. Font size (relative to frame)
3. Color scheme (text + background/stroke)
4. Placement (where on frame)
5. Effects (shadow, stroke, glow, etc.)
6. Animation suggestions (if applicable)
7. Background treatment
8. Contrast recommendations

Format as JSON with all design specs.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=1200,
                json_mode=True
            )
            
            design = self._parse_json_response(response)
            design["thumbnail_text"] = thumbnail_text
            
            return design
            
        except Exception as e:
            logger.error(f"Failed to generate design suggestions: {e}")
            return {}
    
    def ab_test_variations(
        self,
        base_title: str,
        count: int = 3
    ) -> List[Dict]:
        """Generate variations for A/B testing thumbnails"""
        logger.info(f"Generating {count} A/B test variations...")
        
        prompt = f"""Generate {count} thumbnail text variations for A/B testing:

Base Title: {base_title}

Create {count} different variations using:
- Different word choices
- Different emphases
- Different power words
- Different lengths

Each should have distinct appeal while conveying same core message.

Format as JSON array with {count} variations, each with:
- text
- strategy_used
- expected_appeal
- target_audience_segment
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.85,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            variations = result.get("variations", []) if isinstance(result, dict) else result
            
            # Add metadata
            for i, var in enumerate(variations):
                var["test_variant"] = chr(65 + i)  # A, B, C
                var["base_title"] = base_title
            
            return variations
            
        except Exception as e:
            logger.error(f"Failed to generate A/B variations: {e}")
            return []
    
    def optimize_for_platform(
        self,
        thumbnail_text: str,
        platform: str = "tiktok"
    ) -> Dict:
        """Optimize thumbnail text for specific platform"""
        logger.info(f"Optimizing thumbnail for {platform}...")
        
        platform_specs = {
            "tiktok": {
                "aspect_ratio": "9:16",
                "safe_area": "center 60%",
                "max_text_length": "4-5 words",
                "style": "bold, high contrast"
            },
            "instagram": {
                "aspect_ratio": "9:16 or 4:5",
                "safe_area": "avoid top/bottom 20%",
                "max_text_length": "3-4 words",
                "style": "clean, minimal"
            },
            "youtube": {
                "aspect_ratio": "16:9",
                "safe_area": "center, avoid edges",
                "max_text_length": "5-7 words",
                "style": "bold, clickbait friendly"
            }
        }
        
        specs = platform_specs.get(platform, platform_specs["tiktok"])
        
        prompt = f"""Optimize this thumbnail text for {platform.upper()}:

Current Text: "{thumbnail_text}"

Platform Specs:
{specs}

Provide:
- Optimized text (if needed)
- Placement recommendations
- Size recommendations
- Color/contrast suggestions
- Platform-specific tips

Format as JSON.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=800,
                json_mode=True
            )
            
            optimized = self._parse_json_response(response)
            optimized["original_text"] = thumbnail_text
            optimized["platform"] = platform
            
            return optimized
            
        except Exception as e:
            logger.error(f"Failed to optimize for platform: {e}")
            return {}