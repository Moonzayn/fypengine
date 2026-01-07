"""
Validation Utilities
"""

import re
import os
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

from .logger import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Custom validation error"""
    pass


def validate_video_file(
    path: Union[str, Path],
    max_size_mb: float = 500,
    allowed_formats: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Validate video file
    
    Returns dict with validation result and file info
    """
    path = Path(path)
    result = {
        "valid": True,
        "path": str(path),
        "errors": [],
        "warnings": [],
        "info": {}
    }
    
    # Default allowed formats
    if allowed_formats is None:
        allowed_formats = [".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"]
    
    # Check if file exists
    if not path.exists():
        result["valid"] = False
        result["errors"].append(f"File not found: {path}")
        return result
    
    # Check if it's a file (not directory)
    if not path.is_file():
        result["valid"] = False
        result["errors"].append(f"Path is not a file: {path}")
        return result
    
    # Check file extension
    ext = path.suffix.lower()
    if ext not in allowed_formats:
        result["valid"] = False
        result["errors"].append(
            f"Invalid format: {ext}. Allowed: {', '.join(allowed_formats)}"
        )
    
    # Check file size
    size_mb = path.stat().st_size / (1024 * 1024)
    result["info"]["size_mb"] = round(size_mb, 2)
    
    if size_mb > max_size_mb:
        result["valid"] = False
        result["errors"].append(
            f"File too large: {size_mb:.2f}MB. Maximum: {max_size_mb}MB"
        )
    elif size_mb > max_size_mb * 0.8:
        result["warnings"].append(
            f"File size is close to limit: {size_mb:.2f}MB / {max_size_mb}MB"
        )
    
    # Check if file is readable
    try:
        with open(path, "rb") as f:
            # Read first few bytes to verify it's a valid file
            header = f.read(12)
            if len(header) < 12:
                result["valid"] = False
                result["errors"].append("File appears to be corrupted or empty")
    except IOError as e:
        result["valid"] = False
        result["errors"].append(f"Cannot read file: {e}")
    
    result["info"]["extension"] = ext
    result["info"]["filename"] = path.name
    
    return result


def validate_json_structure(
    data: Any,
    required_fields: Optional[List[str]] = None,
    field_types: Optional[Dict[str, type]] = None
) -> Dict[str, Any]:
    """
    Validate JSON structure
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "errors": [],
        "warnings": []
    }
    
    # Check required fields
    if required_fields and isinstance(data, dict):
        for field in required_fields:
            if field not in data:
                result["valid"] = False
                result["errors"].append(f"Missing required field: {field}")
            elif data[field] is None or data[field] == "":
                result["warnings"].append(f"Field is empty: {field}")
    
    # Check field types
    if field_types and isinstance(data, dict):
        for field, expected_type in field_types.items():
            if field in data and data[field] is not None:
                if not isinstance(data[field], expected_type):
                    result["valid"] = False
                    result["errors"].append(
                        f"Invalid type for {field}: expected {expected_type.__name__}, "
                        f"got {type(data[field]).__name__}"
                    )
    
    return result


def validate_url(
    url: str,
    allowed_domains: Optional[List[str]] = None,
    require_https: bool = False
) -> Dict[str, Any]:
    """
    Validate URL
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "url": url,
        "errors": [],
        "parsed": None
    }
    
    if not url:
        result["valid"] = False
        result["errors"].append("URL is empty")
        return result
    
    try:
        parsed = urlparse(url)
        result["parsed"] = {
            "scheme": parsed.scheme,
            "domain": parsed.netloc,
            "path": parsed.path
        }
        
        # Check scheme
        if not parsed.scheme:
            result["valid"] = False
            result["errors"].append("URL missing scheme (http/https)")
        elif require_https and parsed.scheme != "https":
            result["valid"] = False
            result["errors"].append("URL must use HTTPS")
        elif parsed.scheme not in ["http", "https"]:
            result["valid"] = False
            result["errors"].append(f"Invalid scheme: {parsed.scheme}")
        
        # Check domain
        if not parsed.netloc:
            result["valid"] = False
            result["errors"].append("URL missing domain")
        elif allowed_domains:
            domain = parsed.netloc.lower()
            if not any(domain.endswith(d) for d in allowed_domains):
                result["valid"] = False
                result["errors"].append(
                    f"Domain not allowed: {domain}. "
                    f"Allowed: {', '.join(allowed_domains)}"
                )
        
    except Exception as e:
        result["valid"] = False
        result["errors"].append(f"Invalid URL format: {e}")
    
    return result


def validate_hashtag(hashtag: str) -> Dict[str, Any]:
    """
    Validate hashtag format
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "hashtag": hashtag,
        "errors": [],
        "warnings": [],
        "normalized": None
    }
    
    if not hashtag:
        result["valid"] = False
        result["errors"].append("Hashtag is empty")
        return result
    
    # Normalize: add # if missing
    if not hashtag.startswith("#"):
        hashtag = f"#{hashtag}"
    
    result["normalized"] = hashtag
    
    # Check length
    tag_content = hashtag[1:]  # Remove #
    if len(tag_content) < 2:
        result["valid"] = False
        result["errors"].append("Hashtag too short (minimum 2 characters)")
    elif len(tag_content) > 100:
        result["valid"] = False
        result["errors"].append("Hashtag too long (maximum 100 characters)")
    
    # Check for invalid characters
    if not re.match(r'^#[\w\u0080-\uFFFF]+$', hashtag):
        result["valid"] = False
        result["errors"].append("Hashtag contains invalid characters")
    
    # Check for common issues
    if tag_content.isdigit():
        result["warnings"].append("Hashtag is numbers only - may have low reach")
    
    if len(tag_content) > 30:
        result["warnings"].append("Long hashtags may be less effective")
    
    return result


def validate_datetime(
    datetime_str: str,
    allow_past: bool = False,
    max_future_days: int = 365
) -> Dict[str, Any]:
    """
    Validate datetime string
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "input": datetime_str,
        "errors": [],
        "warnings": [],
        "parsed": None
    }
    
    if not datetime_str:
        result["valid"] = False
        result["errors"].append("Datetime is empty")
        return result
    
    # Try parsing with different formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M",
        "%m/%d/%Y %H:%M"
    ]
    
    parsed_dt = None
    for fmt in formats:
        try:
            parsed_dt = datetime.strptime(datetime_str, fmt)
            break
        except ValueError:
            continue
    
    if parsed_dt is None:
        result["valid"] = False
        result["errors"].append(
            f"Cannot parse datetime. Expected formats: YYYY-MM-DD HH:MM"
        )
        return result
    
    result["parsed"] = parsed_dt.isoformat()
    
    now = datetime.now()
    
    # Check if in past
    if parsed_dt < now and not allow_past:
        result["valid"] = False
        result["errors"].append("Datetime is in the past")
    
    # Check if too far in future
    days_ahead = (parsed_dt - now).days
    if days_ahead > max_future_days:
        result["valid"] = False
        result["errors"].append(
            f"Datetime too far in future. Maximum: {max_future_days} days"
        )
    
    # Warnings for edge cases
    if 0 <= days_ahead <= 1:
        result["warnings"].append("Scheduling very soon - ensure content is ready")
    
    return result


def validate_platform(platform: str) -> Dict[str, Any]:
    """
    Validate platform name
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "platform": platform,
        "errors": [],
        "normalized": None
    }
    
    if not platform:
        result["valid"] = False
        result["errors"].append("Platform is empty")
        return result
    
    # Normalize to lowercase
    normalized = platform.lower().strip()
    
    # Map common variations
    platform_map = {
        "tiktok": "tiktok",
        "tik tok": "tiktok",
        "tt": "tiktok",
        "instagram": "instagram",
        "ig": "instagram",
        "insta": "instagram",
        "reels": "instagram",
        "ig reels": "instagram",
        "instagram reels": "instagram",
        "youtube": "youtube",
        "yt": "youtube",
        "shorts": "youtube",
        "youtube shorts": "youtube",
        "yt shorts": "youtube"
    }
    
    if normalized in platform_map:
        result["normalized"] = platform_map[normalized]
    else:
        result["valid"] = False
        result["errors"].append(
            f"Unknown platform: {platform}. "
            f"Supported: tiktok, instagram, youtube"
        )
    
    return result


def validate_caption(
    caption: str,
    platform: str = "tiktok",
    max_hashtags: int = 5
) -> Dict[str, Any]:
    """
    Validate caption for platform
    
    Returns dict with validation result
    """
    result = {
        "valid": True,
        "caption": caption,
        "errors": [],
        "warnings": [],
        "stats": {}
    }
    
    if not caption:
        result["warnings"].append("Caption is empty")
        return result
    
    # Platform-specific limits
    limits = {
        "tiktok": {"max_length": 2200, "max_hashtags": 100},
        "instagram": {"max_length": 2200, "max_hashtags": 30},
        "youtube": {"max_length": 100, "max_hashtags": 15}
    }
    
    platform_limits = limits.get(platform.lower(), limits["tiktok"])
    
    # Check length
    result["stats"]["length"] = len(caption)
    if len(caption) > platform_limits["max_length"]:
        result["valid"] = False
        result["errors"].append(
            f"Caption too long: {len(caption)}/{platform_limits['max_length']}"
        )
    
    # Count and check hashtags
    hashtags = re.findall(r'#\w+', caption)
    result["stats"]["hashtag_count"] = len(hashtags)
    
    if len(hashtags) > platform_limits["max_hashtags"]:
        result["valid"] = False
        result["errors"].append(
            f"Too many hashtags: {len(hashtags)}/{platform_limits['max_hashtags']}"
        )
    elif len(hashtags) > max_hashtags:
        result["warnings"].append(
            f"Consider using fewer hashtags for better reach: {len(hashtags)}/{max_hashtags} recommended"
        )
    
    # Check for banned words (basic)
    banned_patterns = [
        r'\b(follow\s*for\s*follow|f4f|l4l|like\s*for\s*like)\b',
    ]
    
    for pattern in banned_patterns:
        if re.search(pattern, caption, re.IGNORECASE):
            result["warnings"].append(
                "Caption contains phrases that may reduce reach"
            )
            break
    
    return result


def validate_script(
    script: str,
    min_duration: int = 15,
    max_duration: int = 60,
    words_per_second: float = 2.5
) -> Dict[str, Any]:
    """
    Validate video script
    
    Returns dict with validation result and timing estimates
    """
    result = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "stats": {}
    }
    
    if not script:
        result["valid"] = False
        result["errors"].append("Script is empty")
        return result
    
    # Count words (excluding stage directions in brackets)
    clean_script = re.sub(r'\[.*?\]', '', script)
    words = len(clean_script.split())
    result["stats"]["word_count"] = words
    
    # Estimate duration
    estimated_seconds = words / words_per_second
    result["stats"]["estimated_duration"] = round(estimated_seconds, 1)
    
    if estimated_seconds < min_duration:
        result["warnings"].append(
            f"Script may be too short: ~{estimated_seconds:.1f}s "
            f"(minimum recommended: {min_duration}s)"
        )
    
    if estimated_seconds > max_duration:
        result["valid"] = False
        result["errors"].append(
            f"Script too long: ~{estimated_seconds:.1f}s "
            f"(maximum: {max_duration}s)"
        )
    
    # Check for hook (should be strong opening)
    first_sentence = script.split('.')[0] if '.' in script else script[:50]
    result["stats"]["hook_length"] = len(first_sentence.split())
    
    if len(first_sentence.split()) > 10:
        result["warnings"].append(
            "Hook may be too long - aim for under 10 words in first sentence"
        )
    
    return result


def validate_all(validations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Combine multiple validation results
    
    Returns combined validation result
    """
    combined = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "details": []
    }
    
    for validation in validations:
        if not validation.get("valid", True):
            combined["valid"] = False
        
        combined["errors"].extend(validation.get("errors", []))
        combined["warnings"].extend(validation.get("warnings", []))
        combined["details"].append(validation)
    
    return combined