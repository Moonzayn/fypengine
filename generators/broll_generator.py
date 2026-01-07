"""
B-Roll Generator
Generates B-roll suggestions for video scripts
"""

from typing import Dict, List, Any, Optional

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import AIPrompts
from utils.logger import get_logger
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class BRollGenerator(BaseGenerator):
    """
    Generates B-roll suggestions and shot lists
    Helps maintain visual variety and engagement
    """
    
    def __init__(self):
        super().__init__()
    
    def generate(
        self,
        scripts: Optional[List[Dict]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate B-roll suggestions for multiple scripts"""
        logger.info(f"Generating B-roll for {count} scripts...")
        
        if not scripts:
            logger.warning("No scripts provided")
            return []
        
        broll_sets = []
        
        for i, script in enumerate(scripts[:count]):
            logger.info(f"Generating B-roll {i+1}/{count}")
            
            broll = self.generate_for_script(script)
            
            if broll:
                broll_sets.append(broll)
        
        self.generated_content = broll_sets
        
        # Save to file
        self.save_to_file(
            settings.paths.output_dir / "broll",
            f"broll_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated B-roll for {len(broll_sets)} scripts")
        return broll_sets
    
    def generate_for_script(
        self,
        script: Dict,
        video_style: str = "dynamic"
    ) -> Dict:
        """Generate B-roll suggestions for a single script"""
        logger.debug(f"Generating B-roll for: {script.get('title', '')}")
        
        title = script.get("title", "")
        full_script = script.get("full_script", "")
        duration = script.get("duration", 30)
        niche = script.get("niche", settings.content.default_niche)
        
        # Get script sections if available
        script_sections = script.get("script", {})
        
        prompt = AIPrompts.BROLL_SUGGESTIONS.format(
            script=full_script or str(script_sections),
            style=video_style,
            niche=niche
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=2000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result = self._add_metadata(result)
            
            # Add script reference
            result["script_id"] = script.get("id", "")
            result["script_title"] = title
            result["duration"] = duration
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to generate B-roll: {e}")
            return {}
    
    def generate_shot_list(
        self,
        script: Dict,
        include_technical_specs: bool = True
    ) -> Dict:
        """Generate detailed shot list with technical specs"""
        logger.info("Generating detailed shot list...")
        
        title = script.get("title", "")
        full_script = script.get("full_script", "")
        
        prompt = f"""Create a detailed shot list for this TikTok video:

Title: {title}
Script:
{full_script}

For each shot provide:
1. Shot number
2. Timestamp
3. Shot type (close-up, medium, wide, etc.)
4. Camera movement (static, pan, zoom, etc.)
5. Subject/action
6. Lighting notes
7. Props/elements needed
8. Transition to next shot

{"Include technical camera settings (ISO, aperture, etc.)" if include_technical_specs else ""}

Format as JSON with complete shot list.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=2500,
                json_mode=True
            )
            
            shot_list = self._parse_json_response(response)
            shot_list = self._add_metadata(shot_list)
            shot_list["script_id"] = script.get("id", "")
            
            return shot_list
            
        except Exception as e:
            logger.error(f"Failed to generate shot list: {e}")
            return {}
    
    def suggest_stock_footage(
        self,
        script: Dict,
        source_preference: str = "any"
    ) -> List[Dict]:
        """Suggest stock footage clips for B-roll"""
        logger.info("Suggesting stock footage...")
        
        full_script = script.get("full_script", "")
        niche = script.get("niche", "general")
        
        prompt = f"""Suggest stock footage clips for this video:

Script: {full_script}
Niche: {niche}
Source Preference: {source_preference} (pexels/pixabay/unsplash/any)

For each suggestion provide:
- Search keywords for stock sites
- Type of footage (people/nature/urban/abstract/etc.)
- Duration needed
- Mood/style
- Why it fits the script

Suggest 5-10 specific stock clips.

Format as JSON array.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=1500,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("stock_footage", [])
            
        except Exception as e:
            logger.error(f"Failed to suggest stock footage: {e}")
            return []
    
    def generate_filming_checklist(
        self,
        script: Dict
    ) -> Dict:
        """Generate pre-production filming checklist"""
        logger.info("Generating filming checklist...")
        
        title = script.get("title", "")
        full_script = script.get("full_script", "")
        
        prompt = f"""Create a pre-production checklist for filming this video:

Title: {title}
Script: {full_script}

Checklist should include:
1. Equipment needed (camera, lights, audio, etc.)
2. Props and materials
3. Location requirements
4. Wardrobe/styling
5. People needed (actors, crew)
6. Prep work before filming
7. Safety considerations
8. Backup plans

Format as JSON with categorized checklist items.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=1500,
                json_mode=True
            )
            
            checklist = self._parse_json_response(response)
            checklist = self._add_metadata(checklist)
            checklist["script_id"] = script.get("id", "")
            
            return checklist
            
        except Exception as e:
            logger.error(f"Failed to generate checklist: {e}")
            return {}
    
    def suggest_transitions(
        self,
        script: Dict,
        transition_style: str = "dynamic"
    ) -> List[Dict]:
        """Suggest transitions between shots"""
        logger.info(f"Suggesting {transition_style} transitions...")
        
        duration = script.get("duration", 30)
        
        prompt = f"""Suggest transitions for a {duration}-second TikTok video.

Style: {transition_style}

For each transition suggest:
- Type (cut, fade, swipe, zoom, etc.)
- Timing (when it happens)
- Why it works
- Difficulty level (easy/medium/hard)
- Apps/tools that can create it

Suggest 5-7 transitions that maintain engagement.

Format as JSON array.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.75,
                max_tokens=1200,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("transitions", [])
            
        except Exception as e:
            logger.error(f"Failed to suggest transitions: {e}")
            return []
    
    def generate_visual_effects_ideas(
        self,
        script: Dict
    ) -> List[Dict]:
        """Generate visual effects ideas to enhance video"""
        logger.info("Generating visual effects ideas...")
        
        title = script.get("title", "")
        concept = script.get("concept", "")
        
        prompt = f"""Suggest visual effects for this TikTok video:

Title: {title}
Concept: {concept}

Suggest:
- Text overlays (when and what)
- Graphics/stickers
- Filters/color grading
- Speed changes (slow-mo, time-lapse)
- Split screen opportunities
- Green screen uses
- Other creative effects

Each suggestion should include:
- What effect
- When to use it (timestamp)
- Why it enhances the video
- How to create it (app/technique)

Format as JSON array.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.8,
                max_tokens=1500,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("effects", [])
            
        except Exception as e:
            logger.error(f"Failed to generate effects ideas: {e}")
            return []