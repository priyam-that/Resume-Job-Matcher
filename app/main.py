"""
FastAPI Application Entry Point
Resume-Job Matcher AI System
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
from typing import Optional, Dict
from pydantic import BaseModel
from app.core.cleaner import clean_text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Resume-Job Matcher AI",
    description="Production-grade ATS system for resume analysis and job matching",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "service": "Resume-Job Matcher AI",
        "version": "0.1.0",
        "phase": "1 - Document Ingestion"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "components": {
            "parser": "active",
            "api": "active"
        }
    }


# ========= Simple JSON Endpoints for Frontend Snapshots =========

LATEST_RESUME: Optional[Dict] = None
LATEST_REQUIREMENTS: Optional[Dict] = None


class TextPayload(BaseModel):
    text: str
    source: Optional[str] = None
    filename: Optional[str] = None
    file_type: Optional[str] = None


@app.post("/resume")
async def post_resume(payload: TextPayload) -> Dict:
    """Receive resume text snapshot and store for GET access."""
    cleaned = clean_text(payload.text or "")
    result = {
        "status": "success",
        "source": payload.source or "unknown",
        "filename": payload.filename,
        "file_type": payload.file_type,
        "input_length": len(payload.text or ""),
        "cleaned_length": len(cleaned),
        "metadata": {
            "word_count": len(cleaned.split()),
            "line_count": len(cleaned.splitlines()),
        },
        "text": cleaned,
    }
    global LATEST_RESUME
    LATEST_RESUME = result
    return result


@app.get("/resume")
async def get_resume() -> Dict:
    if not LATEST_RESUME:
        raise HTTPException(status_code=404, detail="No resume posted yet")
    return LATEST_RESUME


@app.post("/requirements")
async def post_requirements(payload: TextPayload) -> Dict:
    """Receive job requirements text snapshot and store for GET access."""
    cleaned = clean_text(payload.text or "")
    result = {
        "status": "success",
        "source": payload.source or "unknown",
        "filename": payload.filename,
        "file_type": payload.file_type,
        "input_length": len(payload.text or ""),
        "cleaned_length": len(cleaned),
        "metadata": {
            "word_count": len(cleaned.split()),
            "line_count": len(cleaned.splitlines()),
        },
        "text": cleaned,
    }
    global LATEST_REQUIREMENTS
    LATEST_REQUIREMENTS = result
    return result


@app.get("/requirements")
async def get_requirements() -> Dict:
    if not LATEST_REQUIREMENTS:
        raise HTTPException(status_code=404, detail="No requirements posted yet")
    return LATEST_REQUIREMENTS


# Import and include API routes
from app.api import router
app.include_router(router, prefix="/api/v1", tags=["parsing"])


if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting Resume-Job Matcher AI System...")
    logger.info("Access API docs at: http://localhost:8000/docs")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload during development
        log_level="info"
    )
