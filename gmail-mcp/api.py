from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import asyncio
import json
from datetime import datetime
import sys
import os

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from GmailSupervisor import GmailSupervisor
from oauth_handler import OAuthHandler
from config import Config

app = FastAPI(
    title="Gmail Agent System API",
    description="Automated Gmail thread classification and summarization",
    version="1.0.0"
)

# Request/Response Models
class ProcessRequest(BaseModel):
    topic: str
    max_results: Optional[int] = 10
    force_reprocess: Optional[bool] = False
    output_mode: Optional[str] = "json"

class SummaryResponse(BaseModel):
    thread_id: str
    subject: str
    summary: str
    relevance_score: float
    processed_at: str

class ProcessResponse(BaseModel):
    status: str
    topic: str
    timestamp: str
    processed_count: int
    relevant_count: int
    summaries: List[SummaryResponse]
    metrics: Dict[str, Any]

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    oauth_status: str
    database_status: str
    mcp_status: str

class MetricsResponse(BaseModel):
    threads_scanned_total: int
    threads_matched_total: int
    summaries_created_total: int
    model_tokens_total: int
    processing_time_seconds: float

# Global instances
oauth_handler = OAuthHandler()
active_jobs: Dict[str, Dict] = {}

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    print("🚀 Starting Gmail Agent System API")
    Config.ensure_directories()
    
    # Validate configuration
    if not Config.validate_config():
        print("⚠️ Configuration validation failed")

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Gmail Agent System",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint - Section 5 Observability"""
    try:
        # Check OAuth status
        oauth_info = oauth_handler.get_token_info()
        oauth_status = oauth_info.get("status", "unknown")
        
        # Check database (simple connection test)
        db_status = "unknown"
        try:
            supervisor = GmailSupervisor("test")
            supervisor.close()
            db_status = "healthy"
        except Exception as e:
            db_status = f"error: {str(e)[:50]}"
        
        # Check MCP gateway
        mcp_status = "unknown"
        try:
            from GmailTool import GmailTool
            tool = GmailTool()
            health = tool.health_check()
            mcp_status = health.get("gateway", "unknown")
        except Exception as e:
            mcp_status = f"error: {str(e)[:50]}"
        
        overall_status = "healthy" if all([
            oauth_status == "valid",
            db_status == "healthy", 
            mcp_status == "healthy"
        ]) else "degraded"
        
        return HealthResponse(
            status=overall_status,
            timestamp=datetime.now().isoformat(),
            oauth_status=oauth_status,
            database_status=db_status,
            mcp_status=mcp_status
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/process", response_model=ProcessResponse)
async def process_threads(request: ProcessRequest, background_tasks: BackgroundTasks):
    """
    Main processing endpoint - FR-6: JSON API
    Process Gmail threads for given topic
    """
    try:
        # Validate OAuth first
        if not oauth_handler.test_credentials():
            raise HTTPException(
                status_code=401, 
                detail="OAuth credentials invalid. Please re-authenticate."
            )
        
        print(f"📝 Processing request: {request.topic} (max: {request.max_results})")
        
        # Create supervisor and process
        supervisor = GmailSupervisor(
            topic=request.topic,
            output_mode=request.output_mode
        )
        
        try:
            results = supervisor.process_threads(
                max_results=request.max_results,
                force_reprocess=request.force_reprocess
            )
            
            # Convert to response format
            if results["status"] == "success":
                response = ProcessResponse(
                    status=results["status"],
                    topic=results["topic"],
                    timestamp=results["timestamp"],
                    processed_count=results.get("processed_count", 0),
                    relevant_count=results.get("relevant_count", 0),
                    summaries=[
                        SummaryResponse(**summary) 
                        for summary in results.get("summaries", [])
                    ],
                    metrics=results.get("metrics", {})
                )
                
                return response
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Processing failed: {results.get('error', 'Unknown error')}"
                )
                
        finally:
            supervisor.close()
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/process/async")
async def process_threads_async(request: ProcessRequest):
    """
    Asynchronous processing endpoint for large jobs
    Returns job_id for tracking
    """
    try:
        import uuid
        job_id = str(uuid.uuid4())
        
        # Store job info
        active_jobs[job_id] = {
            "status": "started",
            "topic": request.topic,
            "started_at": datetime.now().isoformat(),
            "progress": 0
        }
        
        # TODO: Implement actual async processing with background task
        # For now, just return job info
        
        return {
            "job_id": job_id,
            "status": "started",
            "message": "Processing started. Use GET /job/{job_id} to check status."
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/job/{job_id}")
async def get_job_status(job_id: str):
    """Get status of async processing job"""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return active_jobs[job_id]

@app.get("/summaries", response_model=Dict[str, Any])
async def get_summaries(limit: int = 10, topic: Optional[str] = None):
    """
    Get recent summaries from database
    """
    try:
        # Use a temporary supervisor to access database
        supervisor = GmailSupervisor("temp")
        
        try:
            summaries_data = supervisor.get_summaries_json(limit=limit)
            return summaries_data
        finally:
            supervisor.close()
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/summaries/export")
async def export_summaries(format: str = "json", limit: int = 100):
    """
    Export summaries in different formats
    """
    try:
        if format not in ["json", "csv"]:
            raise HTTPException(status_code=400, detail="Format must be 'json' or 'csv'")
        
        supervisor = GmailSupervisor("temp")
        
        try:
            export_data = supervisor.export_summaries(format)
            
            if format == "json":
                return JSONResponse(
                    content=json.loads(export_data),
                    media_type="application/json"
                )
            else:  # CSV
                from fastapi.responses import Response
                return Response(
                    content=export_data,
                    media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=summaries.csv"}
                )
                
        finally:
            supervisor.close()
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """
    Get Prometheus-style metrics - Section 5 Observability
    """
    try:
        # This would ideally aggregate metrics from multiple runs
        # For now, return default/empty metrics
        return MetricsResponse(
            threads_scanned_total=0,
            threads_matched_total=0,
            summaries_created_total=0,
            model_tokens_total=0,
            processing_time_seconds=0.0
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/auth/refresh")
async def refresh_oauth():
    """
    Refresh OAuth credentials
    """
    try:
        success = oauth_handler.test_credentials()
        if success:
            return {"status": "success", "message": "Credentials refreshed"}
        else:
            return {"status": "failed", "message": "Failed to refresh credentials"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/auth/status")
async def get_auth_status():
    """
    Get current OAuth authentication status
    """
    try:
        info = oauth_handler.get_token_info()
        return info
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/summaries")
async def clear_summaries():
    """
    Clear all summaries from database (admin function)
    """
    try:
        supervisor = GmailSupervisor("temp")
        
        try:
            supervisor.clear_summaries()
            return {"status": "success", "message": "All summaries cleared"}
        finally:
            supervisor.close()
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/config")
async def get_config():
    """
    Get current configuration (non-sensitive data only)
    """
    try:
        return {
            "model_id": Config.QWEN_MODEL_ID,
            "max_threads": Config.DEFAULT_MAX_THREADS,
            "batch_size": Config.BATCH_SIZE,
            "metrics_enabled": Config.ENABLE_METRICS,
            "classification_config": Config.CLASSIFICATION_CONFIG,
            "summarization_config": Config.SUMMARIZATION_CONFIG
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    
    print("🌟 Gmail Agent System API Server")
    print("=" * 40)
    Config.print_config()
    
    # Run the server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )