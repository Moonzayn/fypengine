"""
FastAPI Server
Main API server for TikTok Content Intelligence LITE
"""

import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import HTTPException
import uvicorn

from config.settings import get_settings
from utils.logger import get_logger
from .routes import (
    scraping_router,
    analysis_router,
    generation_router,
    repurpose_router,
    scheduler_router,
    data_router
)

logger = get_logger(__name__)
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="TikTok Content Intelligence LITE API",
    description="No-Database Content Automation System",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.server.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
frontend_path = settings.paths.base_dir / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

# Include routers
app.include_router(scraping_router, prefix="/api/scraping", tags=["scraping"])
app.include_router(analysis_router, prefix="/api/analysis", tags=["analysis"])
app.include_router(generation_router, prefix="/api/generation", tags=["generation"])
app.include_router(repurpose_router, prefix="/api/repurpose", tags=["repurpose"])
app.include_router(scheduler_router, prefix="/api/scheduler", tags=["scheduler"])
app.include_router(data_router, prefix="/api/data", tags=["data"])

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )

# Root endpoint
@app.get("/")
async def root():
    """Serve frontend dashboard"""
    frontend_file = frontend_path / "index.html"
    if frontend_file.exists():
        return FileResponse(frontend_file)
    return {"message": "TikTok Content Intelligence LITE API", "docs": "/api/docs"}

# Health check
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "TikTok Content Intelligence LITE",
        "version": "1.0.0"
    }

# System status
@app.get("/api/status")
async def system_status():
    """Get system status"""
    from scheduler import AutoPoster
    from utils.file_handler import DataManager
    
    data_manager = DataManager(settings.paths.data_dir)
    auto_poster = AutoPoster()
    
    return {
        "data_stats": data_manager.get_stats(),
        "auto_poster": auto_poster.get_status(),
        "paths": {
            "data": str(settings.paths.data_dir),
            "output": str(settings.paths.output_dir),
            "rendered": str(settings.paths.rendered_dir)
        }
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("API server starting...")
    
    # Ensure directories exist
    for path_attr in dir(settings.paths):
        if path_attr.endswith("_dir"):
            path = getattr(settings.paths, path_attr)
            if isinstance(path, Path):
                path.mkdir(parents=True, exist_ok=True)
    
    logger.success("API server initialized")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("API server shutting down...")

async def start_server():
    """Start the API server"""
    config = uvicorn.Config(
        app=app,
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.reload,
        log_level="info"
    )
    server = uvicorn.Server(config)
    await server.serve()

def run_server():
    """Run server synchronously"""
    asyncio.run(start_server())

if __name__ == "__main__":
    run_server()