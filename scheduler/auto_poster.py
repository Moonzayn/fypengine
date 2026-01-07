"""
Auto Poster
Automatically posts scheduled content to platforms
"""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .post_scheduler import PostScheduler, ScheduledPost
from .platform_uploaders.tiktok_uploader import TikTokUploader
from .platform_uploaders.instagram_uploader import InstagramUploader
from .platform_uploaders.youtube_uploader import YouTubeUploader
from config.settings import get_settings
from utils.logger import get_logger
from utils.helpers import parse_timestamp

logger = get_logger(__name__)
settings = get_settings()


class AutoPoster:
    """
    Automated posting system for scheduled content
    """
    
    def __init__(self):
        self.scheduler = PostScheduler()
        self.job_scheduler = AsyncIOScheduler()
        self.uploaders = {
            "tiktok": TikTokUploader(),
            "instagram": InstagramUploader(),
            "youtube": YouTubeUploader()
        }
        self.running = False
        self.check_interval = 60  # Check every minute
    
    async def start(self):
        """Start the auto poster"""
        logger.info("Starting auto poster...")
        
        if self.running:
            logger.warning("Auto poster is already running")
            return
        
        # Add job to check for posts
        self.job_scheduler.add_job(
            self.check_and_post,
            trigger=IntervalTrigger(seconds=self.check_interval),
            id="post_checker",
            replace_existing=True
        )
        
        # Start scheduler
        self.job_scheduler.start()
        self.running = True
        
        logger.success("Auto poster started")
    
    def stop(self):
        """Stop the auto poster"""
        logger.info("Stopping auto poster...")
        
        if not self.running:
            logger.warning("Auto poster is not running")
            return
        
        self.job_scheduler.shutdown()
        self.running = False
        
        logger.success("Auto poster stopped")
    
    async def check_and_post(self):
        """Check for due posts and upload them"""
        logger.debug("Checking for posts to upload...")
        
        # Get overdue posts
        overdue = self.scheduler.get_overdue_posts()
        
        if overdue:
            logger.info(f"Found {len(overdue)} overdue posts")
            
            for post in overdue:
                await self.post_content(post)
        
        # Get upcoming posts within 1 minute
        upcoming = self.scheduler.get_upcoming_posts(hours=0.017)  # ~1 minute
        
        for post in upcoming:
            # Schedule exact posting
            post_time = parse_timestamp(post.datetime)
            delay = (post_time - datetime.now()).total_seconds()
            
            if delay > 0:
                logger.info(f"Scheduling post {post.id} in {delay:.0f} seconds")
                asyncio.create_task(self._delayed_post(post, delay))
    
    async def _delayed_post(self, post: ScheduledPost, delay: float):
        """Post content after delay"""
        await asyncio.sleep(delay)
        await self.post_content(post)
    
    async def post_content(self, post: ScheduledPost) -> bool:
        """Post content to platform"""
        logger.info(f"Posting {post.id} to {post.platform}...")
        
        # Validate file exists
        if not Path(post.file).exists():
            error = f"File not found: {post.file}"
            logger.error(error)
            self.scheduler.mark_as_failed(post.id, error)
            return False
        
        # Get appropriate uploader
        uploader = self.uploaders.get(post.platform)
        if not uploader:
            error = f"No uploader for platform: {post.platform}"
            logger.error(error)
            self.scheduler.mark_as_failed(post.id, error)
            return False
        
        try:
            # Upload to platform
            result = await uploader.upload(
                video_path=post.file,
                caption=post.caption,
                hashtags=post.hashtags,
                thumbnail=post.thumbnail if post.thumbnail else None,
                metadata=post.metadata
            )
            
            if result["success"]:
                # Mark as posted
                self.scheduler.mark_as_posted(post.id)
                logger.success(f"✓ Posted {post.id} to {post.platform}")
                
                # Log URL if available
                if result.get("url"):
                    logger.info(f"Post URL: {result['url']}")
                
                return True
            else:
                # Mark as failed
                error = result.get("error", "Unknown upload error")
                self.scheduler.mark_as_failed(post.id, error)
                logger.error(f"✗ Failed to post {post.id}: {error}")
                return False
                
        except Exception as e:
            error = str(e)
            logger.error(f"Error posting {post.id}: {error}")
            self.scheduler.mark_as_failed(post.id, error)
            return False
    
    async def post_immediately(
        self,
        file_path: str,
        platform: str,
        caption: str = "",
        hashtags: List[str] = None
    ) -> bool:
        """Post content immediately without scheduling"""
        logger.info(f"Posting immediately to {platform}...")
        
        # Create temporary scheduled post
        temp_post = ScheduledPost(
            id=f"immediate_{datetime.now().timestamp()}",
            datetime=datetime.now().isoformat(),
            file=file_path,
            platform=platform,
            caption=caption,
            hashtags=hashtags or [],
            status="pending"
        )
        
        # Post it
        return await self.post_content(temp_post)
    
    async def retry_failed_posts(self) -> int:
        """Retry all failed posts"""
        logger.info("Retrying failed posts...")
        
        failed_posts = [p for p in self.scheduler.posts if p.status == "failed"]
        retry_count = 0
        
        for post in failed_posts:
            logger.info(f"Retrying post {post.id}...")
            
            # Reset status
            post.status = "pending"
            post.error_message = ""
            
            # Try posting
            success = await self.post_content(post)
            if success:
                retry_count += 1
        
        logger.info(f"Successfully retried {retry_count}/{len(failed_posts)} posts")
        return retry_count
    
    async def run(self):
        """Run the auto poster continuously"""
        logger.info("Starting auto poster service...")
        
        await self.start()
        
        try:
            # Keep running
            while self.running:
                await asyncio.sleep(10)
                
                # Periodic status update
                summary = self.scheduler.get_schedule_summary()
                if summary["pending"] > 0:
                    logger.debug(
                        f"Status: {summary['pending']} pending, "
                        f"{summary['posted']} posted, "
                        f"{summary['failed']} failed"
                    )
                
        except KeyboardInterrupt:
            logger.info("Stopping auto poster...")
            self.stop()
    
    def get_status(self) -> Dict:
        """Get current status of auto poster"""
        summary = self.scheduler.get_schedule_summary()
        
        return {
            "running": self.running,
            "schedule_summary": summary,
            "uploaders_available": list(self.uploaders.keys()),
            "check_interval": self.check_interval
        }