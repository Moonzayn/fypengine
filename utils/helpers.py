"""
Helper Functions and Utilities
"""

import re
import uuid
import asyncio
import hashlib
from datetime import datetime, timedelta
from typing import Any, Callable, List, Optional, TypeVar, Union
from functools import wraps
import unicodedata

T = TypeVar('T')


def generate_id(prefix: str = "") -> str:
    """Generate unique ID with optional prefix"""
    unique_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    
    if prefix:
        return f"{prefix}_{timestamp}_{unique_id}"
    return f"{timestamp}_{unique_id}"


def timestamp_now(format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Get current timestamp as string"""
    return datetime.now().strftime(format_str)


def timestamp_iso() -> str:
    """Get current timestamp in ISO format"""
    return datetime.now().isoformat()


def parse_timestamp(timestamp_str: str) -> datetime:
    """Parse timestamp string to datetime"""
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M:%S"
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except ValueError:
            continue
    
    raise ValueError(f"Cannot parse timestamp: {timestamp_str}")


def format_number(num: Union[int, float], precision: int = 1) -> str:
    """Format large numbers with K, M, B suffixes"""
    if num is None:
        return "0"
    
    num = float(num)
    
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.{precision}f}B"
    elif num >= 1_000_000:
        return f"{num / 1_000_000:.{precision}f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.{precision}f}K"
    else:
        return str(int(num))


def parse_formatted_number(formatted: str) -> int:
    """Parse formatted number back to integer"""
    if not formatted:
        return 0
    
    formatted = formatted.strip().upper().replace(",", "")
    
    multipliers = {
        'K': 1_000,
        'M': 1_000_000,
        'B': 1_000_000_000
    }
    
    for suffix, multiplier in multipliers.items():
        if formatted.endswith(suffix):
            try:
                return int(float(formatted[:-1]) * multiplier)
            except ValueError:
                return 0
    
    try:
        return int(float(formatted))
    except ValueError:
        return 0


def clean_text(text: str, remove_emojis: bool = False) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)
    
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # Remove emojis if requested
    if remove_emojis:
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE
        )
        text = emoji_pattern.sub("", text)
    
    return text.strip()


def extract_hashtags(text: str) -> List[str]:
    """Extract hashtags from text"""
    if not text:
        return []
    
    pattern = r'#(\w+)'
    hashtags = re.findall(pattern, text)
    return [f"#{tag}" for tag in hashtags]


def extract_mentions(text: str) -> List[str]:
    """Extract mentions from text"""
    if not text:
        return []
    
    pattern = r'@(\w+)'
    mentions = re.findall(pattern, text)
    return [f"@{mention}" for mention in mentions]


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text"""
    if not text:
        return []
    
    pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    return re.findall(pattern, text)


def calculate_engagement_rate(
    likes: int,
    comments: int,
    shares: int,
    views: int,
    saves: int = 0
) -> float:
    """Calculate engagement rate as percentage"""
    if views == 0:
        return 0.0
    
    total_engagement = likes + (comments * 2) + (shares * 3) + (saves * 2)
    return round((total_engagement / views) * 100, 2)


def calculate_virality_score(
    views: int,
    likes: int,
    comments: int,
    shares: int,
    saves: int = 0,
    watch_time_percent: float = 50.0
) -> float:
    """Calculate virality score (0-100)"""
    if views == 0:
        return 0.0
    
    # Engagement rate component (max 30 points)
    engagement_rate = calculate_engagement_rate(likes, comments, shares, views, saves)
    engagement_score = min(engagement_rate * 3, 30)
    
    # View velocity component (max 30 points)
    # Assumes views in 24 hours
    view_score = min((views / 10000) * 3, 30)
    
    # Share ratio component (max 20 points)
    share_ratio = (shares / max(likes, 1)) * 100
    share_score = min(share_ratio * 2, 20)
    
    # Watch time component (max 20 points)
    watch_score = (watch_time_percent / 100) * 20
    
    total_score = engagement_score + view_score + share_score + watch_score
    return round(min(total_score, 100), 1)


def time_ago(dt: Union[datetime, str]) -> str:
    """Convert datetime to human-readable 'time ago' format"""
    if isinstance(dt, str):
        dt = parse_timestamp(dt)
    
    now = datetime.now()
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes}m ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours}h ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days}d ago"
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks}w ago"
    else:
        months = int(seconds / 2592000)
        return f"{months}mo ago"


def slugify(text: str, max_length: int = 50) -> str:
    """Convert text to URL-friendly slug"""
    if not text:
        return ""
    
    # Normalize and lowercase
    text = unicodedata.normalize("NFKD", text.lower())
    
    # Remove non-ASCII characters
    text = text.encode("ascii", "ignore").decode("ascii")
    
    # Replace spaces and special chars with hyphens
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    
    # Trim to max length
    text = text[:max_length].strip("-")
    
    return text


def chunk_list(lst: List[T], chunk_size: int) -> List[List[T]]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def flatten_list(nested_list: List[List[T]]) -> List[T]:
    """Flatten nested list"""
    return [item for sublist in nested_list for item in sublist]


def remove_duplicates(lst: List[T], key: Optional[Callable] = None) -> List[T]:
    """Remove duplicates while preserving order"""
    seen = set()
    result = []
    
    for item in lst:
        k = key(item) if key else item
        if k not in seen:
            seen.add(k)
            result.append(item)
    
    return result


def retry_async(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Decorator for async retry with exponential backoff"""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
            
            raise last_exception
        return wrapper
    return decorator


def retry_sync(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Decorator for sync retry with exponential backoff"""
    import time
    
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        time.sleep(current_delay)
                        current_delay *= backoff
            
            raise last_exception
        return wrapper
    return decorator


async def async_timeout(coro, timeout_seconds: float):
    """Execute coroutine with timeout"""
    try:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)
    except asyncio.TimeoutError:
        raise TimeoutError(f"Operation timed out after {timeout_seconds} seconds")


def hash_string(text: str, algorithm: str = "sha256") -> str:
    """Generate hash of string"""
    return hashlib.new(algorithm, text.encode()).hexdigest()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max length with suffix"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def safe_get(data: dict, *keys, default: Any = None) -> Any:
    """Safely get nested dictionary value"""
    for key in keys:
        try:
            data = data[key]
        except (KeyError, TypeError, IndexError):
            return default
    return data


def merge_dicts(*dicts: dict) -> dict:
    """Deep merge multiple dictionaries"""
    result = {}
    
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for key, value in d.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = merge_dicts(result[key], value)
            else:
                result[key] = value
    
    return result


def get_optimal_posting_time(timezone_offset: int = 0) -> str:
    """Get optimal posting time based on current time"""
    now = datetime.now()
    hour = now.hour
    
    # Peak hours based on TikTok analytics
    peak_hours = [
        (7, 9),    # Morning commute
        (12, 14),  # Lunch break
        (19, 22),  # Evening prime time
    ]
    
    # Find next peak hour
    for start, end in peak_hours:
        if hour < start:
            target_hour = start
            break
        elif start <= hour < end:
            # Currently in peak time
            return now.strftime("%H:%M")
    else:
        # After all peaks, schedule for tomorrow morning
        target_hour = peak_hours[0][0]
        now += timedelta(days=1)
    
    return now.replace(hour=target_hour, minute=0).strftime("%Y-%m-%d %H:%M")