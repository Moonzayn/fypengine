"""
TikTok Content Intelligence LITE - Configuration Module
"""

from .settings import Settings, get_settings
from .prompts import AIPrompts
from .constants import (
    SUPPORTED_PLATFORMS,
    VIDEO_FORMATS,
    ASPECT_RATIOS,
    NICHES,
    ENGAGEMENT_WEIGHTS,
    VIRALITY_THRESHOLDS
)

__all__ = [
    'Settings',
    'get_settings',
    'AIPrompts',
    'SUPPORTED_PLATFORMS',
    'VIDEO_FORMATS',
    'ASPECT_RATIOS',
    'NICHES',
    'ENGAGEMENT_WEIGHTS',
    'VIRALITY_THRESHOLDS'
]