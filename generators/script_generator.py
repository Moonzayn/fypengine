"""
Script Generator
Generates video scripts optimized for TikTok
"""

from typing import Dict, List, Any, Optional

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import PromptBuilder
from utils.logger import get_logger
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class ScriptGenerator(BaseGenerator):
    """
    Generates TikTok video scripts
    Optimized for retention and engagement
    """
    
    def __init__(self):
        super().__init__()
    
    def generate(
        self,
        ideas: Optional[List[Dict]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate video scripts from ideas"""
        logger.info(f"Generating {count} video scripts...")
        
        if not ideas:
            # Load ideas from file or generate simple ones
            ideas = self._get_default_ideas(count)
        
        scripts = []
        
        for i, idea in enumerate(ideas[:count]):
            logger.info(f"Generating script {i+1}/{count}: {idea.get('title', '')}")
            
            script = self.generate_single_script(
                idea=idea,
                duration=30
            )
            
            if script:
                scripts.append(script)
        
        self.generated_content = scripts
        
        # Save to file
        self.save_to_file(
            settings.paths.scripts_dir,
            f"scripts_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated {len(scripts)} scripts")
        return scripts
    
    def generate_single_script(
        self,
        idea: Dict,
        duration: int = 30,
        style: str = "engaging"
    ) -> Dict:
        """Generate a single video script"""
        logger.debug(f"Generating script for: {idea.get('title', '')}")
        
        # Build prompt
        prompt = PromptBuilder.script(
            idea=str(idea),
            duration=duration,
            style=style,
            niche=idea.get("niche", settings.content.default_niche)
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=2000,
                json_mode=True
            )
            
            script = self._parse_json_response(response)
            script = self._add_metadata(script)
            
            # Add original idea reference
            script["original_idea"] = idea.get("title", "")
            script["idea_id"] = idea.get("id", "")
            
            # Validate
            required_fields = ["title", "script", "duration"]
            if not self._validate_output(script, required_fields):
                logger.warning("Script validation failed")
                return {}
            
            return script
            
        except Exception as e:
            logger.error(f"Failed to generate script: {e}")
            return {}
    
    def generate_short_script(
        self,
        concept: str,
        duration: int = 15
    ) -> Dict:
        """Generate a 15-second short script"""
        logger.info(f"Generating 15-sec script for: {concept}")
        
        from config.prompts import AIPrompts
        
        prompt = AIPrompts.SHORT_SCRIPT_15SEC.format(
            concept=concept,
            style="punchy and engaging"
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.75,
                max_tokens=1000,
                json_mode=True
            )
            
            script = self._parse_json_response(response)
            script = self._add_metadata(script)
            script["duration"] = duration
            
            return script
            
        except Exception as e:
            logger.error(f"Failed to generate short script: {e}")
            return {}
    
    def optimize_script_for_retention(self, script: Dict) -> Dict:
        """Optimize script for maximum retention"""
        logger.info("Optimizing script for retention...")
        
        current_script = script.get("full_script", "")
        
        prompt = f"""Analyze and optimize this TikTok script for maximum retention:

CURRENT SCRIPT:
{current_script}

OPTIMIZE FOR:
1. Stronger hook (stop scroll in 1 second)
2. Pattern interrupts every 5-7 seconds
3. Open loops and curiosity gaps
4. Faster pacing
5. Stronger CTA

Provide:
- Optimized script
- Retention prediction (%)
- Key improvements made
- Potential drop-off points

Format as JSON.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.6,
                max_tokens=2000,
                json_mode=True
            )
            
            optimized = self._parse_json_response(response)
            
            # Merge with original
            optimized_script = {**script, **optimized}
            optimized_script["optimized"] = True
            
            return optimized_script
            
        except Exception as e:
            logger.error(f"Failed to optimize script: {e}")
            return script
    
    def add_b_roll_notes(self, script: Dict) -> Dict:
        """Add B-roll suggestions to script"""
        logger.info("Adding B-roll notes to script...")
        
        from generators.broll_generator import BRollGenerator
        
        broll_gen = BRollGenerator()
        broll_suggestions = broll_gen.generate_for_script(script)
        
        script["broll_suggestions"] = broll_suggestions
        
        return script
    
    def generate_variations(
        self,
        script: Dict,
        variation_count: int = 3
    ) -> List[Dict]:
        """Generate variations of a script"""
        logger.info(f"Generating {variation_count} script variations...")
        
        base_script = script.get("full_script", "")
        title = script.get("title", "")
        
        prompt = f"""Generate {variation_count} variations of this TikTok script:

ORIGINAL:
Title: {title}
Script: {base_script}

Create {variation_count} variations with:
- Different hooks
- Different angles/perspectives
- Different tones (humorous, serious, educational, etc.)
- Same core message

Format as JSON array with {variation_count} complete scripts.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.85,
                max_tokens=3000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            variations = result.get("variations", [])
            
            # Add metadata
            for i, var in enumerate(variations):
                var = self._add_metadata(var)
                var["variation_of"] = script.get("id", "")
                var["variation_number"] = i + 1
            
            return variations
            
        except Exception as e:
            logger.error(f"Failed to generate variations: {e}")
            return []
    
    def _get_default_ideas(self, count: int) -> List[Dict]:
        """Get default ideas if none provided"""
        return [
            {
                "id": f"default_{i}",
                "title": f"Content Idea {i}",
                "concept": "Engaging content concept",
                "hook": "Attention-grabbing hook"
            }
            for i in range(count)
        ]
    
    def format_for_teleprompter(self, script: Dict) -> str:
        """Format script for teleprompter use"""
        full_script = script.get("full_script", "")
        
        # Add pauses, emphasis
        formatted = full_script.replace("[PAUSE]", "\n\n... PAUSE ...\n\n")
        formatted = formatted.replace("*", "**")  # Emphasis
        
        # Add timing markers
        script_sections = script.get("script", {})
        if isinstance(script_sections, dict):
            output = []
            for section, data in script_sections.items():
                if isinstance(data, dict):
                    time = data.get("time", "")
                    dialogue = data.get("dialogue", "")
                    if dialogue:
                        output.append(f"[{time}] {section.upper()}")
                        output.append(dialogue)
                        output.append("")
            
            formatted = "\n".join(output)
        
        return formatted