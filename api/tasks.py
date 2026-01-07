"""
Background Tasks
Long-running tasks management
"""

import asyncio
from typing import Dict, Any
from uuid import uuid4
from datetime import datetime

from utils.logger import get_logger

logger = get_logger(__name__)


class TaskManager:
    """Manages background tasks"""
    
    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
    
    def create_task(
        self,
        task_func,
        task_name: str,
        **kwargs
    ) -> str:
        """Create and track a background task"""
        task_id = str(uuid4())
        
        # Create task info
        task_info = {
            "id": task_id,
            "name": task_name,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "completed_at": None,
            "result": None,
            "error": None
        }
        
        # Store task info
        self.tasks[task_id] = task_info
        
        # Create async task
        asyncio.create_task(
            self._run_task(task_id, task_func, **kwargs)
        )
        
        logger.info(f"Created task {task_id}: {task_name}")
        return task_id
    
    async def _run_task(
        self,
        task_id: str,
        task_func,
        **kwargs
    ):
        """Run task and update status"""
        try:
            # Update status
            self.tasks[task_id]["status"] = "running"
            
            # Run task
            result = await task_func(**kwargs)
            
            # Update on success
            self.tasks[task_id].update({
                "status": "completed",
                "completed_at": datetime.now().isoformat(),
                "result": result
            })
            
            logger.success(f"Task {task_id} completed")
            
        except Exception as e:
            # Update on error
            self.tasks[task_id].update({
                "status": "failed",
                "completed_at": datetime.now().isoformat(),
                "error": str(e)
            })
            
            logger.error(f"Task {task_id} failed: {e}")
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get task status"""
        return self.tasks.get(task_id)
    
    def list_tasks(self) -> List[Dict]:
        """List all tasks"""
        return list(self.tasks.values())
    
    def clear_completed(self):
        """Clear completed tasks"""
        self.tasks = {
            tid: info for tid, info in self.tasks.items()
            if info["status"] not in ["completed", "failed"]
        }


# Global task manager
task_manager = TaskManager()


# Add endpoints to routes
from api.routes import data_router

@data_router.post("/tasks/{task_type}")
async def create_background_task(task_type: str):
    """Create a background task"""
    
    async def sample_task():
        await asyncio.sleep(10)
        return {"result": "Task completed"}
    
    task_id = task_manager.create_task(
        sample_task,
        task_name=f"Task: {task_type}"
    )
    
    return {"task_id": task_id}

@data_router.get("/tasks/{task_id}/status")
async def get_task_status(task_id: str):
    """Get task status"""
    status = task_manager.get_task_status(task_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return status

@data_router.get("/tasks")
async def list_all_tasks():
    """List all tasks"""
    return {"tasks": task_manager.list_tasks()}