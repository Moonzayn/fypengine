"""
TikTok Uploader
Uploads videos to TikTok using Playwright automation
"""

import asyncio
import os
from pathlib import Path
from typing import Dict, List, Optional

from playwright.async_api import async_playwright, Page

from config.settings import get_settings
from utils.logger import get_logger
from utils.helpers import retry_async

logger = get_logger(__name__)
settings = get_settings()


class TikTokUploader:
    """
    TikTok video uploader using browser automation
    """
    
    def __init__(self):
        self.username = settings.tiktok.username
        self.password = settings.tiktok.password
        self.upload_url = "https://www.tiktok.com/upload"
        self.browser = None
        self.context = None
        self.page = None
    
    async def initialize_browser(self):
        """Initialize browser for automation"""
        logger.info("Initializing browser for TikTok upload...")
        
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=False,  # Can't be headless for file upload
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage'
            ]
        )
        
        self.context = await self.browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        
        self.page = await self.context.new_page()
    
    async def login(self) -> bool:
        """Login to TikTok"""
        logger.info("Logging in to TikTok...")
        
        try:
            # Go to TikTok
            await self.page.goto("https://www.tiktok.com/login")
            await asyncio.sleep(3)
            
            # Click login with phone/email
            await self.page.click('[data-e2e="login-type-email"]', timeout=5000)
            await asyncio.sleep(2)
            
            # Enter credentials
            await self.page.fill('input[name="username"]', self.username)
            await self.page.fill('input[type="password"]', self.password)
            
            # Click login button
            await self.page.click('button[type="submit"]')
            await asyncio.sleep(5)
            
            # Check if logged in
            try:
                await self.page.wait_for_selector('[data-e2e="profile-icon"]', timeout=10000)
                logger.success("Logged in to TikTok")
                return True
            except:
                logger.warning("Login may require captcha or verification")
                # Wait for manual intervention
                await asyncio.sleep(30)
                return True
                
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False
    
    @retry_async(max_retries=3, delay=2.0)
    async def upload(
        self,
        video_path: str,
        caption: str = "",
        hashtags: List[str] = None,
        thumbnail: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """Upload video to TikTok"""
        logger.info(f"Uploading to TikTok: {video_path}")
        
        # Validate file
        if not Path(video_path).exists():
            return {"success": False, "error": "File not found"}
        
        try:
            # Initialize browser if needed
            if not self.page:
                await self.initialize_browser()
                await self.login()
            
            # Go to upload page
            await self.page.goto(self.upload_url)
            await asyncio.sleep(3)
            
            # Click upload button and select file
            file_input = await self.page.query_selector('input[type="file"]')
            if file_input:
                await file_input.set_input_files(video_path)
            else:
                # Alternative method
                await self.page.click('[data-e2e="upload-btn"]')
                await asyncio.sleep(2)
                file_input = await self.page.query_selector('input[type="file"]')
                await file_input.set_input_files(video_path)
            
            logger.info("File uploaded, waiting for processing...")
            await asyncio.sleep(10)
            
            # Add caption
            caption_with_hashtags = caption
            if hashtags:
                caption_with_hashtags += " " + " ".join(hashtags)
            
            caption_box = await self.page.query_selector('[data-e2e="caption-editor"]')
            if not caption_box:
                caption_box = await self.page.query_selector('.notranslate.public-DraftEditor-content')
            
            if caption_box:
                await caption_box.click()
                await self.page.keyboard.type(caption_with_hashtags)
            
            # Select thumbnail if provided
            if thumbnail and Path(thumbnail).exists():
                try:
                    cover_btn = await self.page.query_selector('[data-e2e="cover-btn"]')
                    if cover_btn:
                        await cover_btn.click()
                        await asyncio.sleep(2)
                        # Upload custom thumbnail
                        thumb_input = await self.page.query_selector('input[accept="image/*"]')
                        if thumb_input:
                            await thumb_input.set_input_files(thumbnail)
                            await asyncio.sleep(2)
                            # Confirm selection
                            await self.page.click('button:has-text("Save")')
                except Exception as e:
                    logger.debug(f"Could not set thumbnail: {e}")
            
            # Privacy settings (if needed)
            if metadata and metadata.get("privacy"):
                privacy = metadata["privacy"]
                if privacy == "private":
                    await self.page.click('[data-e2e="privacy-private"]')
                elif privacy == "friends":
                    await self.page.click('[data-e2e="privacy-friends"]')
            
            # Wait for upload to complete
            await asyncio.sleep(5)
            
            # Click post button
            post_btn = await self.page.query_selector('[data-e2e="post-btn"]')
            if not post_btn:
                post_btn = await self.page.query_selector('button:has-text("Post")')
            
            if post_btn:
                await post_btn.click()
                logger.info("Clicking post button...")
                
                # Wait for success
                await asyncio.sleep(10)
                
                # Check for success message
                try:
                    await self.page.wait_for_selector(
                        '[data-e2e="upload-success"]',
                        timeout=30000
                    )
                    logger.success("Video posted successfully to TikTok")
                    return {"success": True, "platform": "tiktok"}
                    
                except:
                    # Check if still uploading
                    if await self.page.query_selector('[data-e2e="upload-progress"]'):
                        logger.info("Upload still in progress...")
                        await asyncio.sleep(30)
                    
                    return {"success": True, "platform": "tiktok", "note": "Upload initiated"}
            
            return {"success": False, "error": "Could not find post button"}
            
        except Exception as e:
            logger.error(f"TikTok upload error: {e}")
            return {"success": False, "error": str(e)}
        
        finally:
            # Keep browser open for debugging
            pass
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()