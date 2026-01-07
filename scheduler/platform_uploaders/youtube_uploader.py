"""
YouTube Uploader
Uploads videos to YouTube Shorts
"""

import asyncio
from pathlib import Path
from typing import Dict, List, Optional

from playwright.async_api import async_playwright

from config.settings import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class YouTubeUploader:
    """
    YouTube Shorts uploader
    """
    
    def __init__(self):
        self.upload_url = "https://studio.youtube.com/channel/upload"
        self.browser = None
        self.context = None
        self.page = None
    
    async def initialize_browser(self):
        """Initialize browser for YouTube"""
        logger.info("Initializing browser for YouTube...")
        
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 720}
        )
        
        self.page = await self.context.new_page()
    
    async def upload(
        self,
        video_path: str,
        caption: str = "",
        hashtags: List[str] = None,
        thumbnail: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """Upload video to YouTube Shorts"""
        logger.info(f"Uploading to YouTube Shorts: {video_path}")
        
        if not Path(video_path).exists():
            return {"success": False, "error": "File not found"}
        
        try:
            if not self.page:
                await self.initialize_browser()
            
            # Note: YouTube requires OAuth login
            # This is a simplified example
            logger.warning("YouTube upload requires manual OAuth setup")
            
            # Go to YouTube Studio
            await self.page.goto(self.upload_url)
            await asyncio.sleep(5)
            
            # Click create -> Upload videos
            await self.page.click('[aria-label="Create"]')
            await asyncio.sleep(2)
            await self.page.click('text=Upload videos')
            
            # Select file
            file_input = await self.page.query_selector('input[type="file"]')
            await file_input.set_input_files(video_path)
            await asyncio.sleep(10)
            
            # Add title (caption)
            title = caption[:100] if caption else "My Short"
            title_input = await self.page.query_selector('#textbox')
            await title_input.fill(title)
            
            # Add description with hashtags
            description = caption
            if hashtags:
                description += "\n\n" + " ".join(hashtags)
            description += "\n\n#Shorts"  # Required for Shorts
            
            desc_input = await self.page.query_selector('[aria-label="Description"]')
            await desc_input.fill(description)
            
            # Select "Made for kids" option
            await self.page.click('text=No, it\'s not made for kids')
            
            # Click Next multiple times
            for _ in range(3):
                await self.page.click('button:has-text("Next")')
                await asyncio.sleep(3)
            
            # Publish
            await self.page.click('button:has-text("Publish")')
            await asyncio.sleep(10)
            
            logger.success("Video uploaded to YouTube Shorts")
            return {"success": True, "platform": "youtube"}
            
        except Exception as e:
            logger.error(f"YouTube upload error: {e}")
            return {"success": False, "error": str(e)}