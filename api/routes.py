"""
API Routes
All API endpoints for the system
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from config.settings import get_settings
from utils.logger import get_logger
from utils.file_handler import JSONHandler, FileHandler
from utils.helpers import timestamp_iso

logger = get_logger(__name__)
settings = get_settings()

# ============================================
# Pydantic Models
# ============================================

class ScrapingRequest(BaseModel):
    target: str = "all"  # all, trending, hashtags, sounds, competitors
    max_items: int = 50

class AnalysisRequest(BaseModel):
    analysis_type: str = "all"  # all, virality, timing, niche, competitor, briefing

class GenerationRequest(BaseModel):
    generation_type: str  # ideas, scripts, hooks, captions, hashtags, thumbnails, broll
    count: int = 10
    context: Optional[Dict] = None

class RepurposeRequest(BaseModel):
    video_path: str
    operation: str  # crop, subtitle, export
    options: Optional[Dict] = None

class ScheduleRequest(BaseModel):
    file_path: str
    datetime: str
    platform: str
    caption: str = ""
    hashtags: Optional[List[str]] = None

# ============================================
# Scraping Router
# ============================================

scraping_router = APIRouter()

@scraping_router.post("/start")
async def start_scraping(request: ScrapingRequest, background_tasks: BackgroundTasks):
    """Start scraping process"""
    logger.info(f"Starting {request.target} scraping...")
    
    async def run_scraping():
        from scrapers import (
            TrendingScraper,
            HashtagScraper,
            SoundScraper,
            CompetitorScraper
        )
        
        results = {}
        
        if request.target in ["all", "trending"]:
            scraper = TrendingScraper()
            data = await scraper.run()
            results["trending"] = len(data)
        
        if request.target in ["all", "hashtags"]:
            scraper = HashtagScraper()
            data = await scraper.run()
            results["hashtags"] = len(data)
        
        if request.target in ["all", "sounds"]:
            scraper = SoundScraper()
            data = await scraper.run()
            results["sounds"] = len(data)
        
        if request.target in ["all", "competitors"]:
            scraper = CompetitorScraper()
            data = await scraper.run()
            results["competitors"] = len(data)
        
        logger.success(f"Scraping completed: {results}")
    
    background_tasks.add_task(run_scraping)
    
    return {
        "status": "started",
        "target": request.target,
        "message": "Scraping started in background"
    }

@scraping_router.get("/status")
async def scraping_status():
    """Get scraping status"""
    # Check last scraped time from files
    status = {}
    
    for data_type in ["trending", "hashtags", "sounds", "competitors"]:
        file_path = settings.paths.data_dir / f"{data_type}.json"
        if file_path.exists():
            data = JSONHandler.load(file_path, default={})
            status[data_type] = {
                "last_scraped": data.get("scraped_at", "unknown"),
                "count": len(data.get("data", []))
            }
        else:
            status[data_type] = {"last_scraped": "never", "count": 0}
    
    return status

# ============================================
# Analysis Router
# ============================================

analysis_router = APIRouter()

@analysis_router.post("/run")
async def run_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Run analysis"""
    logger.info(f"Running {request.analysis_type} analysis...")
    
    async def perform_analysis():
        from analyzers import (
            ViralityAnalyzer,
            TimingAnalyzer,
            NicheAnalyzer,
            CompetitorAnalyzer,
            DailyBriefing
        )
        
        results = {}
        
        if request.analysis_type in ["all", "virality"]:
            analyzer = ViralityAnalyzer()
            results["virality"] = analyzer.analyze()
        
        if request.analysis_type in ["all", "timing"]:
            analyzer = TimingAnalyzer()
            results["timing"] = analyzer.analyze()
        
        if request.analysis_type in ["all", "niche"]:
            analyzer = NicheAnalyzer()
            results["niche"] = analyzer.analyze()
        
        if request.analysis_type in ["all", "competitor"]:
            analyzer = CompetitorAnalyzer()
            results["competitor"] = analyzer.analyze()
        
        if request.analysis_type in ["all", "briefing"]:
            briefing = DailyBriefing()
            results["briefing"] = briefing.generate()
        
        logger.success(f"Analysis completed")
    
    background_tasks.add_task(perform_analysis)
    
    return {
        "status": "started",
        "analysis_type": request.analysis_type,
        "message": "Analysis started in background"
    }

@analysis_router.get("/results/{analysis_type}")
async def get_analysis_results(analysis_type: str):
    """Get analysis results"""
    file_map = {
        "virality": "virality_analysis.json",
        "timing": "timing_analysis.json",
        "niche": "niche_analysis.json",
        "competitor": "competitor_analysis.json",
        "briefing": "daily_briefing_latest.json"
    }
    
    filename = file_map.get(analysis_type)
    if not filename:
        raise HTTPException(status_code=404, detail="Analysis type not found")
    
    file_path = settings.paths.analysis_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Analysis results not found")
    
    return JSONHandler.load(file_path)

# ============================================
# Generation Router
# ============================================

generation_router = APIRouter()

@generation_router.post("/generate")
async def generate_content(request: GenerationRequest, background_tasks: BackgroundTasks):
    """Generate AI content"""
    logger.info(f"Generating {request.count} {request.generation_type}...")
    
    async def run_generation():
        from generators import (
            IdeaGenerator,
            ScriptGenerator,
            HookGenerator,
            CaptionGenerator,
            HashtagGenerator,
            ThumbnailGenerator,
            BRollGenerator
        )
        
        generator_map = {
            "ideas": IdeaGenerator,
            "scripts": ScriptGenerator,
            "hooks": HookGenerator,
            "captions": CaptionGenerator,
            "hashtags": HashtagGenerator,
            "thumbnails": ThumbnailGenerator,
            "broll": BRollGenerator
        }
        
        generator_class = generator_map.get(request.generation_type)
        if not generator_class:
            return
        
        generator = generator_class()
        results = await generator.generate(count=request.count)
        
        logger.success(f"Generated {len(results)} {request.generation_type}")
    
    background_tasks.add_task(run_generation)
    
    return {
        "status": "started",
        "type": request.generation_type,
        "count": request.count,
        "message": "Generation started in background"
    }

@generation_router.get("/results/{generation_type}")
async def get_generation_results(generation_type: str):
    """Get generated content"""
    # Find latest file
    output_dirs = {
        "ideas": settings.paths.ideas_dir,
        "scripts": settings.paths.scripts_dir,
        "hooks": settings.paths.output_dir / "hooks",
        "captions": settings.paths.captions_dir,
        "hashtags": settings.paths.output_dir / "hashtags",
        "thumbnails": settings.paths.thumbnails_dir,
        "broll": settings.paths.output_dir / "broll"
    }
    
    output_dir = output_dirs.get(generation_type)
    if not output_dir:
        raise HTTPException(status_code=404, detail="Generation type not found")
    
    # Get latest file
    files = list(output_dir.glob("*.json"))
    if not files:
        raise HTTPException(status_code=404, detail="No generated content found")
    
    latest_file = max(files, key=lambda f: f.stat().st_mtime)
    return JSONHandler.load(latest_file)

# ============================================
# Repurpose Router
# ============================================

repurpose_router = APIRouter()

@repurpose_router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """Upload video for processing"""
    logger.info(f"Uploading video: {file.filename}")
    
    # Save uploaded file
    upload_dir = settings.paths.cache_dir / "uploads"
    upload_dir.mkdir(exist_ok=True)
    
    file_path = upload_dir / file.filename
    
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    return {
        "filename": file.filename,
        "path": str(file_path),
        "size_mb": file_path.stat().st_size / (1024 * 1024)
    }

@repurpose_router.post("/process")
async def process_video(request: RepurposeRequest, background_tasks: BackgroundTasks):
    """Process video with operation"""
    logger.info(f"Processing video: {request.operation}")
    
    async def run_processing():
        from repurpose import VideoCropper, SubtitleGenerator, FormatExporter
        
        if request.operation == "crop":
            cropper = VideoCropper()
            result = cropper.crop_to_vertical(request.video_path)
        
        elif request.operation == "subtitle":
            subtitle_gen = SubtitleGenerator()
            result = subtitle_gen.add_subtitles_to_video(request.video_path)
        
        elif request.operation == "export":
            exporter = FormatExporter()
            result = exporter.export_all_formats(request.video_path)
        
        else:
            result = None
        
        logger.success(f"Processing completed: {result}")
    
    background_tasks.add_task(run_processing)
    
    return {
        "status": "started",
        "operation": request.operation,
        "message": "Processing started in background"
    }

@repurpose_router.get("/processed")
async def get_processed_videos():
    """List processed videos"""
    from utils.file_handler import VideoFileHandler
    
    videos = VideoFileHandler.list_videos(settings.paths.rendered_dir)
    return {"videos": videos, "count": len(videos)}

# ============================================
# Scheduler Router
# ============================================

scheduler_router = APIRouter()

@scheduler_router.get("/schedule")
async def get_schedule():
    """Get current schedule"""
    from scheduler import PostScheduler
    
    scheduler = PostScheduler()
    return {
        "summary": scheduler.get_schedule_summary(),
        "posts": [p.to_dict() for p in scheduler.posts]
    }

@scheduler_router.post("/schedule")
async def add_scheduled_post(request: ScheduleRequest):
    """Add scheduled post"""
    from scheduler import PostScheduler
    
    scheduler = PostScheduler()
    post = scheduler.add_post(
        file_path=request.file_path,
        datetime_str=request.datetime,
        platform=request.platform,
        caption=request.caption,
        hashtags=request.hashtags
    )
    
    if post:
        return {"success": True, "post": post.to_dict()}
    else:
        raise HTTPException(status_code=400, detail="Failed to schedule post")

@scheduler_router.delete("/schedule/{post_id}")
async def remove_scheduled_post(post_id: str):
    """Remove scheduled post"""
    from scheduler import PostScheduler
    
    scheduler = PostScheduler()
    success = scheduler.remove_post(post_id)
    
    if success:
        return {"success": True, "message": f"Post {post_id} removed"}
    else:
        raise HTTPException(status_code=404, detail="Post not found")

@scheduler_router.post("/autopost/{action}")
async def control_autopost(action: str, background_tasks: BackgroundTasks):
    """Control auto poster (start/stop)"""
    from scheduler import AutoPoster
    
    auto_poster = AutoPoster()
    
    if action == "start":
        background_tasks.add_task(auto_poster.start)
        return {"status": "started", "message": "Auto poster started"}
    
    elif action == "stop":
        auto_poster.stop()
        return {"status": "stopped", "message": "Auto poster stopped"}
    
    else:
        raise HTTPException(status_code=400, detail="Invalid action")

# ============================================
# Data Router
# ============================================

data_router = APIRouter()

@data_router.get("/trending")
async def get_trending_data():
    """Get trending data"""
    data = JSONHandler.load(settings.paths.trending_file, default={})
    return data

@data_router.get("/hashtags")
async def get_hashtag_data():
    """Get hashtag data"""
    data = JSONHandler.load(settings.paths.hashtags_file, default={})
    return data

@data_router.get("/sounds")
async def get_sound_data():
    """Get sound data"""
    data = JSONHandler.load(settings.paths.sounds_file, default={})
    return data

@data_router.get("/competitors")
async def get_competitor_data():
    """Get competitor data"""
    data = JSONHandler.load(settings.paths.competitors_file, default={})
    return data

@data_router.get("/files/{category}")
async def list_files(category: str):
    """List files in category"""
    category_dirs = {
        "scripts": settings.paths.scripts_dir,
        "captions": settings.paths.captions_dir,
        "ideas": settings.paths.ideas_dir,
        "thumbnails": settings.paths.thumbnails_dir,
        "rendered": settings.paths.rendered_dir,
        "analysis": settings.paths.analysis_dir
    }
    
    target_dir = category_dirs.get(category)
    if not target_dir:
        raise HTTPException(status_code=404, detail="Category not found")
    
    files = []
    for file_path in target_dir.glob("*"):
        if file_path.is_file():
            files.append({
                "name": file_path.name,
                "size_kb": file_path.stat().st_size / 1024,
                "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
            })
    
    return {"category": category, "files": files, "count": len(files)}

@data_router.get("/download/{category}/{filename}")
async def download_file(category: str, filename: str):
    """Download a file"""
    category_dirs = {
        "scripts": settings.paths.scripts_dir,
        "captions": settings.paths.captions_dir,
        "ideas": settings.paths.ideas_dir,
        "thumbnails": settings.paths.thumbnails_dir,
        "rendered": settings.paths.rendered_dir,
        "analysis": settings.paths.analysis_dir
    }
    
    target_dir = category_dirs.get(category)
    if not target_dir:
        raise HTTPException(status_code=404, detail="Category not found")
    
    file_path = target_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )

# ============================================
# Utility Endpoints
# ============================================

@data_router.post("/clear/{data_type}")
async def clear_data(data_type: str):
    """Clear data of specific type"""
    file_map = {
        "trending": settings.paths.trending_file,
        "hashtags": settings.paths.hashtags_file,
        "sounds": settings.paths.sounds_file,
        "competitors": settings.paths.competitors_file
    }
    
    file_path = file_map.get(data_type)
    if not file_path:
        raise HTTPException(status_code=404, detail="Data type not found")
    
    JSONHandler.save(file_path, {"data": [], "cleared_at": timestamp_iso()})
    
    return {"success": True, "message": f"Cleared {data_type} data"}

@data_router.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    from utils.file_handler import DataManager
    
    data_manager = DataManager(settings.paths.data_dir)
    stats = data_manager.get_stats()
    
    # Count output files
    output_stats = {}
    for dir_name in ["scripts", "captions", "ideas", "thumbnails", "rendered"]:
        dir_path = getattr(settings.paths, f"{dir_name}_dir", None)
        if dir_path and dir_path.exists():
            count = len(list(dir_path.glob("*")))
            output_stats[dir_name] = count
    
    return {
        "data_stats": stats,
        "output_stats": output_stats,
        "total_storage_mb": sum(
            s["size_kb"] for s in stats.values()
        ) / 1024 if stats else 0
    }