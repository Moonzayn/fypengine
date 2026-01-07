"""
Base Generator Class
Foundation for all AI-powered generators
"""

import os
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import json

from config.settings import get_settings
from config.prompts import AIPrompts
from utils.logger import get_logger
from utils.helpers import timestamp_iso, generate_id

logger = get_logger(__name__)
settings = get_settings()


class AIProvider:
    """AI provider wrapper supporting multiple providers"""
    
    def __init__(self):
        self.provider = settings.ai.provider
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize AI client based on provider"""
        if self.provider == "openai":
            self._init_openai()
        elif self.provider == "anthropic":
            self._init_anthropic()
        elif self.provider == "google":
            self._init_google()
        else:
            raise ValueError(f"Unsupported AI provider: {self.provider}")
    
    def _init_openai(self):
        """Initialize OpenAI client"""
        try:
            import openai
            openai.api_key = settings.ai.openai_api_key
            self.client = openai
            logger.info("OpenAI client initialized")
        except ImportError:
            logger.error("OpenAI package not installed")
            raise
    
    def _init_anthropic(self):
        """Initialize Anthropic client"""
        try:
            import anthropic
            self.client = anthropic.Anthropic(
                api_key=settings.ai.anthropic_api_key
            )
            logger.info("Anthropic client initialized")
        except ImportError:
            logger.error("Anthropic package not installed")
            raise
    
    def _init_google(self):
        """Initialize Google AI client"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.ai.google_api_key)
            self.client = genai
            logger.info("Google AI client initialized")
        except ImportError:
            logger.error("Google AI package not installed")
            raise
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        json_mode: bool = False
    ) -> str:
        """Generate content using configured AI provider"""
        
        if self.provider == "openai":
            return self._generate_openai(prompt, temperature, max_tokens, json_mode)
        elif self.provider == "anthropic":
            return self._generate_anthropic(prompt, temperature, max_tokens)
        elif self.provider == "google":
            return self._generate_google(prompt, temperature, max_tokens)
    
    def _generate_openai(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool
    ) -> str:
        """Generate using OpenAI"""
        try:
            messages = [{"role": "user", "content": prompt}]
            
            kwargs = {
                "model": settings.ai.openai_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            
            response = self.client.chat.completions.create(**kwargs)
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            raise
    
    def _generate_anthropic(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate using Anthropic"""
        try:
            response = self.client.messages.create(
                model=settings.ai.anthropic_model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic generation error: {e}")
            raise
    
    def _generate_google(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> str:
        """Generate using Google AI"""
        try:
            model = self.client.GenerativeModel(settings.ai.google_model)
            
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            
            response = model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Google AI generation error: {e}")
            raise


class BaseGenerator(ABC):
    """
    Base class for all content generators
    Provides common AI generation functionality
    """
    
    def __init__(self):
        self.ai = AIProvider()
        self.generated_content: List[Dict] = []
    
    @abstractmethod
    def generate(self, **kwargs) -> List[Dict]:
        """Generate content - must be implemented by subclasses"""
        pass
    
    def _generate_with_ai(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        json_mode: bool = True
    ) -> str:
        """Generate content using AI"""
        logger.debug(f"Generating with AI (temp={temperature}, max_tokens={max_tokens})")
        
        try:
            response = self.ai.generate(
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode
            )
            
            return response
            
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            raise
    
    def _parse_json_response(self, response: str) -> Dict:
        """Parse JSON response from AI"""
        try:
            # Try direct JSON parse
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            import re
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            # Try to find JSON object
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            
            logger.error(f"Failed to parse JSON response: {response[:200]}")
            raise ValueError("Could not parse JSON from AI response")
    
    def _add_metadata(self, content: Dict) -> Dict:
        """Add metadata to generated content"""
        content["id"] = content.get("id", generate_id("gen"))
        content["generated_at"] = timestamp_iso()
        content["generator"] = self.__class__.__name__
        return content
    
    def _validate_output(self, content: Dict, required_fields: List[str]) -> bool:
        """Validate generated content has required fields"""
        for field in required_fields:
            if field not in content:
                logger.warning(f"Missing required field: {field}")
                return False
        return True
    
    def save_to_file(self, output_dir: str, filename: str):
        """Save generated content to file"""
        from utils.file_handler import JSONHandler, FileHandler
        from pathlib import Path
        
        output_path = Path(output_dir) / filename
        FileHandler.ensure_dir(output_path)
        
        data = {
            "generated_at": timestamp_iso(),
            "generator": self.__class__.__name__,
            "count": len(self.generated_content),
            "items": self.generated_content
        }
        
        JSONHandler.save(output_path, data)
        logger.info(f"Saved {len(self.generated_content)} items to {output_path}")
        
        return output_path