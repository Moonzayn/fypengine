"""
Hook Generator
Generates high-retention hooks for videos
"""

from typing import Dict, List, Any, Optional

from .base_generator import BaseGenerator
from config.settings import get_settings
from config.prompts import PromptBuilder, AIPrompts
from config.constants import HOOK_TYPES, EMOTIONAL_TRIGGERS
from utils.logger import get_logger
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class HookGenerator(BaseGenerator):
    """
    Generates viral hooks for TikTok videos
    Optimized for scroll-stopping power
    """
    
    def __init__(self):
        super().__init__()
    
    def generate(
        self,
        topics: Optional[List[str]] = None,
        count: int = 10
    ) -> List[Dict]:
        """Generate multiple hooks"""
        logger.info(f"Generating {count} viral hooks...")
        
        if not topics:
            topics = ["general content"]
        
        all_hooks = []
        
        for topic in topics:
            hooks = self.generate_for_topic(
                topic=topic,
                count=count
            )
            all_hooks.extend(hooks)
        
        self.generated_content = all_hooks
        
        # Save to file
        self.save_to_file(
            settings.paths.output_dir / "hooks",
            f"hooks_{timestamp_iso().split('T')[0]}.json"
        )
        
        logger.success(f"Generated {len(all_hooks)} hooks")
        return all_hooks
    
    def generate_for_topic(
        self,
        topic: str,
        count: int = 10,
        audience: Optional[str] = None,
        niche: Optional[str] = None
    ) -> List[Dict]:
        """Generate hooks for a specific topic"""
        logger.info(f"Generating {count} hooks for: {topic}")
        
        audience = audience or settings.content.target_audience
        niche = niche or settings.content.default_niche
        
        # Build prompt
        prompt = PromptBuilder.hooks(
            topic=topic,
            count=count,
            audience=audience,
            niche=niche
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.85,  # Higher temp for creativity
                max_tokens=2000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            hooks = result.get("hooks", [])
            
            # Add metadata
            validated_hooks = []
            for hook in hooks:
                hook = self._add_metadata(hook)
                hook["topic"] = topic
                
                if self._validate_output(hook, ["text", "category"]):
                    validated_hooks.append(hook)
            
            return validated_hooks
            
        except Exception as e:
            logger.error(f"Failed to generate hooks: {e}")
            return []
    
    def generate_by_type(
        self,
        hook_type: str,
        topic: str,
        count: int = 5
    ) -> List[Dict]:
        """Generate hooks of a specific type"""
        logger.info(f"Generating {count} {hook_type} hooks...")
        
        if hook_type not in HOOK_TYPES:
            logger.warning(f"Unknown hook type: {hook_type}")
            hook_type = "curiosity_gap"
        
        type_descriptions = {
            "question": "Start with an intriguing question",
            "controversy": "Make a controversial statement",
            "curiosity_gap": "Create information gap that must be filled",
            "shock_value": "Use surprising or shocking opening",
            "social_proof": "Reference popularity or social proof",
            "fomo": "Create fear of missing out",
            "story": "Begin with story hook",
            "challenge": "Issue a challenge",
            "secret": "Promise to reveal a secret",
            "direct_address": "Directly address the viewer"
        }
        
        description = type_descriptions.get(hook_type, "Create engaging hook")
        
        prompt = f"""Generate {count} TikTok hooks using the {hook_type.replace('_', ' ').upper()} technique.

Topic: {topic}
Technique: {description}

Each hook must:
- Be under 10 words
- Stop the scroll immediately
- Create open loop or curiosity
- Sound natural when spoken

Format as JSON array with {count} hooks, each containing:
- text (the hook)
- delivery_style (how to say it)
- visual_suggestion (what to show)
- estimated_stop_rate (percentage)

Output JSON:
{{
    "hooks": [...]
}}
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.9,
                max_tokens=1500,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            hooks = result.get("hooks", [])
            
            # Add metadata
            for hook in hooks:
                hook = self._add_metadata(hook)
                hook["type"] = hook_type
                hook["topic"] = topic
            
            return hooks
            
        except Exception as e:
            logger.error(f"Failed to generate {hook_type} hooks: {e}")
            return []
    
    def generate_pattern_interrupts(
        self,
        context: str,
        count: int = 5
    ) -> List[Dict]:
        """Generate pattern interrupt hooks"""
        logger.info(f"Generating {count} pattern interrupt hooks...")
        
        prompt = AIPrompts.PATTERN_INTERRUPT_HOOKS.format(
            topic=context,
            count=count
        )
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.95,  # Very high for creativity
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                hooks = result
            else:
                hooks = result.get("hooks", [])
            
            # Add metadata
            for hook in hooks:
                hook = self._add_metadata(hook)
                hook["type"] = "pattern_interrupt"
            
            return hooks
            
        except Exception as e:
            logger.error(f"Failed to generate pattern interrupts: {e}")
            return []
    
    def optimize_hook(self, hook: str) -> Dict:
        """Optimize an existing hook"""
        logger.info(f"Optimizing hook: {hook}")
        
        prompt = f"""Analyze and optimize this TikTok hook:

CURRENT HOOK: "{hook}"

Provide:
1. Optimized version (shorter, punchier, more intriguing)
2. Why the optimization works
3. Estimated scroll-stop rate (%)
4. Alternative variations (3)
5. Delivery suggestions

Format as JSON.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.7,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            result["original_hook"] = hook
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to optimize hook: {e}")
            return {"original_hook": hook, "optimized_hook": hook}
    
    def generate_with_emotion(
        self,
        topic: str,
        emotion: str,
        count: int = 5
    ) -> List[Dict]:
        """Generate hooks targeting specific emotion"""
        logger.info(f"Generating {count} hooks targeting emotion: {emotion}")
        
        if emotion not in EMOTIONAL_TRIGGERS:
            logger.warning(f"Unknown emotion: {emotion}")
            emotion = "curiosity"
        
        prompt = f"""Generate {count} TikTok hooks that trigger {emotion.upper()}.

Topic: {topic}
Target Emotion: {emotion}

Each hook should make viewers feel {emotion} within 1-2 seconds.

Format as JSON array with {count} hooks.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.85,
                max_tokens=1000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            hooks = result.get("hooks", [])
            
            # Add metadata
            for hook in hooks:
                hook = self._add_metadata(hook)
                hook["target_emotion"] = emotion
                hook["topic"] = topic
            
            return hooks
            
        except Exception as e:
            logger.error(f"Failed to generate emotional hooks: {e}")
            return []
    
    def test_hook_effectiveness(self, hooks: List[str]) -> List[Dict]:
        """Test and rank hooks by effectiveness"""
        logger.info(f"Testing {len(hooks)} hooks for effectiveness...")
        
        hooks_text = "\n".join([f"{i+1}. {h}" for i, h in enumerate(hooks)])
        
        prompt = f"""Analyze these TikTok hooks and rank them by effectiveness:

{hooks_text}

For each hook, provide:
- Effectiveness score (1-10)
- Strengths
- Weaknesses
- Improvement suggestions
- Estimated scroll-stop rate (%)

Rank from most to least effective.

Format as JSON array, ordered by effectiveness.
"""
        
        try:
            response = self._generate_with_ai(
                prompt=prompt,
                temperature=0.5,  # Lower for analytical task
                max_tokens=2000,
                json_mode=True
            )
            
            result = self._parse_json_response(response)
            
            if isinstance(result, list):
                return result
            return result.get("analysis", [])
            
        except Exception as e:
            logger.error(f"Failed to test hooks: {e}")
            return []