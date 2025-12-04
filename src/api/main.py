"""FastAPI application for sync automation."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import logging
from src.sync.sync_engine import SyncEngine
from src.utils.logger import setup_logger
from src.config import get_settings


# Setup logging
logger = setup_logger()

# Initialize FastAPI app
app = FastAPI(
    title="Two-Way Sync Automation API",
    description="API for syncing Airtable leads with Trello tasks",
    version="1.0.0"
)


class SyncRequest(BaseModel):
    """Request model for sync endpoint."""
    initial_sync: bool = False
    full_sync: bool = True


class SyncResponse(BaseModel):
    """Response model for sync endpoint."""
    status: str
    results: Dict[str, Any]


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status
    """
    try:
        # Verify configuration is loaded
        settings = get_settings()
        
        return {
            "status": "healthy",
            "service": "Two-Way Sync Automation",
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sync", response_model=SyncResponse)
async def trigger_sync(request: SyncRequest):
    """
    Trigger synchronization.
    
    Args:
        request: Sync request parameters
    
    Returns:
        Sync results
    """
    logger.info("Sync triggered via API", extra={'operation': 'api_sync'})
    
    try:
        engine = SyncEngine()
        
        if request.initial_sync:
            results = {'initial_sync': engine.initial_sync()}
        elif request.full_sync:
            results = engine.run_full_sync(include_initial=False)
        else:
            # Run only lead to task sync
            results = {'leads_to_tasks': engine.sync_leads_to_tasks()}
        
        logger.info("Sync completed via API", extra={'operation': 'api_sync'})
        
        return SyncResponse(
            status="success",
            results=results
        )
        
    except Exception as e:
        logger.error(f"Sync failed via API: {e}", extra={'operation': 'api_sync', 'error': str(e)})
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Two-Way Sync Automation API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "sync": "/sync (POST)",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
