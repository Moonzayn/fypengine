"""
Instagram Uploader
Uploads videos to Instagram Reels using automation
"""

import asyncio
from pathlib import Path
from typing import Dict, List, Optional

from playwright.async_api import async_playwright

from config.settings import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class InstagramUploader:
    """
    Instagram Reels uploader using browser automation
    """
    
    def __init__(self):
        self.username = settings.instagram.username
        self.password = settings.instagram.password
        self.upload_url = "https://www.instagram.com/"
        self.browser = None
        self.context = None
        self.page = None
    
    async def initialize_browser(self):
        """Initialize browser for Instagram"""
        logger.info("Initializing browser for Instagram...")
        
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        # Mobile viewport for Instagram
        self.context = await self.browser.new_context(
            viewport={'width': 375, 'height': 812},
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X)',
            device_scale_factor=3
        )
        
        self.page = await self.context.new_page()
    
    async def login(self) -> bool:
        """Login to Instagram"""
        logger.info("Logging in to Instagram...")
        
        try:
            await self.page.goto("https://www.instagram.com/accounts/login/")
            await asyncio.sleep(3)
            
            # Accept cookies if present
            try:
                await self.page.click('button:has-text("Accept")', timeout=3000)
            except:
                pass
            
            # Fill login form
            await self.page.fill('input[name="username"]', self.username)
            await self.page.fill('input[name="password"]', self.password)
            
            # Submit
            await self.page.click('button[type="submit"]')
            await asyncio.sleep(5)
            
            # Check for "Save Your Login Info" and skip
            try:
                await self.page.click('button:has-text("Not Now")', timeout=5000)
            except:
                pass
            
            # Check for notifications prompt and skip
            try:
                await self.page.click('button:has-text("Not Now")', timeout=5000)
            except:
                pass
            
            logger.success("Logged in to Instagram")
            return True
            
        except Exception as e:
            logger.error(f"Instagram login failed: {e}")
            return False
    
    async def upload(
        self,
        video_path: str,
        caption: str = "",
        hashtags: List[str] = None,
        thumbnail: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """Upload video to Instagram Reels"""
        logger.info(f"Uploading to Instagram Reels: {video_path}")
        
        if not Path(video_path).exists():
            return {"success": False, "error": "File not found"}
        
        try:
            if not self.page:
                await self.initialize_browser()
                await self.login()
            
            # Click create button
            await self.page.click('[aria-label="New post"]')
            await asyncio.sleep(2)
            
            # Select Reel
            await self.page.click('text=Reel')
            await asyncio.sleep(2)
            
            # Upload file
            file_input = await self.page.query_selector('input[type="file"]')
            await file_input.set_input_files(video_path)
            await asyncio.sleep(10)
            
            # Click Next
            await self.page.click('button:has-text("Next")')
            await asyncio.sleep(3)
            
            # Add caption
            caption_with_hashtags = caption
            if hashtags:
                caption_with_hashtags += "\n\n" + " ".join(hashtags)
            
            caption_input = await self.page.query_selector('textarea[aria-label="Write a caption..."]')
            if caption_input:
                await caption_input.fill(caption_with_hashtags)
            
            # Share
            await self.page.click('button:has-text("Share")')
            await asyncio.sleep(10)
            
            logger.success("Video posted to Instagram Reels")
            return {"success": True, "platform": "instagram"}
            
        except Exception as e:
            logger.error(f"Instagram upload error: {e}")
            return {"success": False, "error": str(e)}