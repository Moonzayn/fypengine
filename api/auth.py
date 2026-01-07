"""
Simple Authentication
Optional basic auth for API endpoints
"""

import secrets
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

security = HTTPBasic()

# Simple hardcoded credentials (in production, use proper auth)
USERS = {
    "admin": "tiktok2024",
    "user": "demo123"
}


def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    """Verify basic auth credentials"""
    correct_username = credentials.username in USERS
    correct_password = False
    
    if correct_username:
        correct_password = secrets.compare_digest(
            credentials.password,
            USERS[credentials.username]
        )
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    return credentials.username


# Optional: Add auth to specific endpoints
from api.routes import scheduler_router

@scheduler_router.post("/protected/schedule")
async def protected_schedule_post(
    username: str = Depends(verify_credentials)
):
    """Protected endpoint example"""
    return {"message": f"Hello {username}, you are authenticated"}