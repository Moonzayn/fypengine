"""
Post Scheduler
Manages scheduled posts across platforms
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import uuid

from config.settings import get_settings
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso, parse_timestamp
from utils.validators import validate_video_file, validate_datetime, validate_platform

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class ScheduledPost:
    """Scheduled post data structure"""
    id: str
    datetime: str
    file: str
    platform: str
    caption: str = ""
    hashtags: List[str] = None
    thumbnail: str = ""
    status: str = "pending"  # pending, posted, failed
    created_at: str = ""
    posted_at: str = ""
    error_message: str = ""
    metadata: Dict = None
    
    def __post_init__(self):
        if not self.id:
            self.id = generate_id("post")
        if not self.created_at:
            self.created_at = timestamp_iso()
        if self.hashtags is None:
            self.hashtags = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ScheduledPost':
        """Create from dictionary"""
        return cls(**data)


class PostScheduler:
    """
    Manages post scheduling across all platforms
    """
    
    def __init__(self):
        self.scheduler_file = settings.paths.scheduler_file
        self.posts: List[ScheduledPost] = []
        self.load_schedule()
    
    def load_schedule(self):
        """Load scheduled posts from file"""
        if self.scheduler_file.exists():
            data = JSONHandler.load(self.scheduler_file, default=[])
            
            if isinstance(data, list):
                self.posts = [ScheduledPost.from_dict(p) for p in data]
            else:
                self.posts = []
            
            logger.info(f"Loaded {len(self.posts)} scheduled posts")
        else:
            self.posts = []
            self.save_schedule()
    
    def save_schedule(self):
        """Save schedule to file"""
        data = [post.to_dict() for post in self.posts]
        JSONHandler.save(self.scheduler_file, data)
        logger.debug(f"Saved {len(self.posts)} scheduled posts")
    
    def add_post(
        self,
        file_path: str,
        datetime_str: str,
        platform: str,
        caption: str = "",
        hashtags: List[str] = None,
        thumbnail: str = "",
        metadata: Dict = None
    ) -> Optional[ScheduledPost]:
        """Add a new scheduled post"""
        logger.info(f"Adding scheduled post for {platform} at {datetime_str}")
        
        # Validate file
        video_validation = validate_video_file(file_path)
        if not video_validation["valid"]:
            logger.error(f"Invalid video file: {video_validation['errors']}")
            return None
        
        # Validate datetime
        dt_validation = validate_datetime(datetime_str)
        if not dt_validation["valid"]:
            logger.error(f"Invalid datetime: {dt_validation['errors']}")
            return None
        
        # Validate platform
        platform_validation = validate_platform(platform)
        if not platform_validation["valid"]:
            logger.error(f"Invalid platform: {platform_validation['errors']}")
            return None
        
        # Create scheduled post
        post = ScheduledPost(
            id=generate_id("post"),
            datetime=datetime_str,
            file=file_path,
            platform=platform_validation["normalized"],
            caption=caption,
            hashtags=hashtags or [],
            thumbnail=thumbnail,
            metadata=metadata or {}
        )
        
        # Add to schedule
        self.posts.append(post)
        
        # Sort by datetime
        self._sort_posts()
        
        # Save
        self.save_schedule()
        
        logger.success(f"Added post {post.id} scheduled for {datetime_str}")
        return post
    
    def remove_post(self, post_id: str) -> bool:
        """Remove a scheduled post"""
        logger.info(f"Removing post {post_id}")
        
        original_count = len(self.posts)
        self.posts = [p for p in self.posts if p.id != post_id]
        
        if len(self.posts) < original_count:
            self.save_schedule()
            logger.success(f"Removed post {post_id}")
            return True
        
        logger.warning(f"Post {post_id} not found")
        return False
    
    def update_post(self, post_id: str, **updates) -> bool:
        """Update a scheduled post"""
        logger.info(f"Updating post {post_id}")
        
        for post in self.posts:
            if post.id == post_id:
                # Update fields
                for key, value in updates.items():
                    if hasattr(post, key):
                        setattr(post, key, value)
                
                self.save_schedule()
                logger.success(f"Updated post {post_id}")
                return True
        
        logger.warning(f"Post {post_id} not found")
        return False
    
    def get_post(self, post_id: str) -> Optional[ScheduledPost]:
        """Get a specific post by ID"""
        for post in self.posts:
            if post.id == post_id:
                return post
        return None
    
    def get_pending_posts(self) -> List[ScheduledPost]:
        """Get all pending posts"""
        return [p for p in self.posts if p.status == "pending"]
    
    def get_posts_by_platform(self, platform: str) -> List[ScheduledPost]:
        """Get posts for specific platform"""
        platform = platform.lower()
        return [p for p in self.posts if p.platform == platform]
    
    def get_posts_by_date(self, date: str) -> List[ScheduledPost]:
        """Get posts for specific date"""
        target_date = date.split("T")[0] if "T" in date else date
        return [
            p for p in self.posts
            if p.datetime.startswith(target_date)
        ]
    
    def get_upcoming_posts(self, hours: int = 24) -> List[ScheduledPost]:
        """Get posts scheduled for the next N hours"""
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        
        upcoming = []
        for post in self.posts:
            if post.status != "pending":
                continue
            
            try:
                post_time = parse_timestamp(post.datetime)
                if now <= post_time <= cutoff:
                    upcoming.append(post)
            except Exception as e:
                logger.debug(f"Error parsing datetime for post {post.id}: {e}")
        
        return upcoming
    
    def get_overdue_posts(self) -> List[ScheduledPost]:
        """Get posts that should have been posted"""
        now = datetime.now()
        
        overdue = []
        for post in self.posts:
            if post.status != "pending":
                continue
            
            try:
                post_time = parse_timestamp(post.datetime)
                if post_time < now:
                    overdue.append(post)
            except Exception:
                continue
        
        return overdue
    
    def mark_as_posted(self, post_id: str) -> bool:
        """Mark post as successfully posted"""
        return self.update_post(
            post_id,
            status="posted",
            posted_at=timestamp_iso()
        )
    
    def mark_as_failed(self, post_id: str, error: str) -> bool:
        """Mark post as failed"""
        return self.update_post(
            post_id,
            status="failed",
            error_message=error
        )
    
    def reschedule_post(
        self,
        post_id: str,
        new_datetime: str
    ) -> bool:
        """Reschedule a post to new time"""
        logger.info(f"Rescheduling post {post_id} to {new_datetime}")
        
        # Validate new datetime
        dt_validation = validate_datetime(new_datetime)
        if not dt_validation["valid"]:
            logger.error(f"Invalid datetime: {dt_validation['errors']}")
            return False
        
        success = self.update_post(
            post_id,
            datetime=new_datetime,
            status="pending"  # Reset to pending
        )
        
        if success:
            self._sort_posts()
            self.save_schedule()
        
        return success
    
    def duplicate_post(
        self,
        post_id: str,
        new_datetime: str
    ) -> Optional[ScheduledPost]:
        """Duplicate a post for another time"""
        original = self.get_post(post_id)
        if not original:
            logger.error(f"Post {post_id} not found")
            return None
        
        return self.add_post(
            file_path=original.file,
            datetime_str=new_datetime,
            platform=original.platform,
            caption=original.caption,
            hashtags=original.hashtags,
            thumbnail=original.thumbnail,
            metadata=original.metadata
        )
    
    def batch_schedule(
        self,
        files: List[str],
        start_datetime: str,
        interval_hours: int,
        platform: str,
        caption_template: str = "",
        hashtags: List[str] = None
    ) -> List[ScheduledPost]:
        """Schedule multiple posts with interval"""
        logger.info(f"Batch scheduling {len(files)} posts")
        
        scheduled = []
        current_dt = parse_timestamp(start_datetime)
        
        for i, file_path in enumerate(files):
            # Calculate datetime for this post
            post_dt = current_dt + timedelta(hours=interval_hours * i)
            datetime_str = post_dt.strftime("%Y-%m-%d %H:%M:%S")
            
            # Generate caption
            caption = caption_template.format(
                index=i+1,
                total=len(files),
                date=post_dt.strftime("%Y-%m-%d"),
                time=post_dt.strftime("%H:%M")
            )
            
            # Add post
            post = self.add_post(
                file_path=file_path,
                datetime_str=datetime_str,
                platform=platform,
                caption=caption,
                hashtags=hashtags
            )
            
            if post:
                scheduled.append(post)
        
        logger.success(f"Scheduled {len(scheduled)} posts")
        return scheduled
    
    def clear_all(self):
        """Clear all scheduled posts"""
        logger.warning("Clearing all scheduled posts")
        self.posts = []
        self.save_schedule()
    
    def clear_posted(self):
        """Remove all posted entries"""
        original_count = len(self.posts)
        self.posts = [p for p in self.posts if p.status != "posted"]
        removed = original_count - len(self.posts)
        
        if removed > 0:
            self.save_schedule()
            logger.info(f"Removed {removed} posted entries")
    
    def _sort_posts(self):
        """Sort posts by datetime"""
        self.posts.sort(key=lambda p: p.datetime)
    
    def get_schedule_summary(self) -> Dict:
        """Get summary of scheduled posts"""
        pending = [p for p in self.posts if p.status == "pending"]
        posted = [p for p in self.posts if p.status == "posted"]
        failed = [p for p in self.posts if p.status == "failed"]
        
        # Platform breakdown
        platform_counts = {}
        for post in pending:
            platform_counts[post.platform] = platform_counts.get(post.platform, 0) + 1
        
        # Next post
        next_post = None
        if pending:
            next_post = {
                "id": pending[0].id,
                "datetime": pending[0].datetime,
                "platform": pending[0].platform
            }
        
        return {
            "total_posts": len(self.posts),
            "pending": len(pending),
            "posted": len(posted),
            "failed": len(failed),
            "platform_breakdown": platform_counts,
            "next_post": next_post,
            "overdue": len(self.get_overdue_posts())
        }
    
    def export_schedule(self, output_path: Optional[str] = None) -> str:
        """Export schedule to CSV or JSON"""
        if not output_path:
            output_path = str(
                settings.paths.output_dir / f"schedule_export_{timestamp_iso().split('T')[0]}.json"
            )
        
        export_data = {
            "exported_at": timestamp_iso(),
            "summary": self.get_schedule_summary(),
            "posts": [post.to_dict() for post in self.posts]
        }
        
        JSONHandler.save(Path(output_path), export_data)
        logger.info(f"Exported schedule to {output_path}")
        return output_path
    
    def import_schedule(self, import_path: str, merge: bool = False) -> int:
        """Import schedule from file"""
        logger.info(f"Importing schedule from {import_path}")
        
        data = JSONHandler.load(Path(import_path))
        
        if not isinstance(data, dict) or "posts" not in data:
            logger.error("Invalid import file format")
            return 0
        
        imported_posts = []
        for post_data in data["posts"]:
            try:
                post = ScheduledPost.from_dict(post_data)
                imported_posts.append(post)
            except Exception as e:
                logger.debug(f"Error importing post: {e}")
        
        if merge:
            # Merge with existing
            existing_ids = {p.id for p in self.posts}
            new_posts = [p for p in imported_posts if p.id not in existing_ids]
            self.posts.extend(new_posts)
            count = len(new_posts)
        else:
            # Replace existing
            self.posts = imported_posts
            count = len(imported_posts)
        
        self._sort_posts()
        self.save_schedule()
        
        logger.success(f"Imported {count} posts")
        return count