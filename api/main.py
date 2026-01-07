"""
FastAPI Main Application
"""
import os
import asyncio
from pathlib import Path
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from dotenv import load_dotenv

from api.models import (
    TestRequest, TestResponse, TestProgress, TestResult, 
    HealthResponse, TestStatus
)
from api.services import test_service
from api.background_tasks import task_manager

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="AI Test Automation API",
    description="REST API for AI-powered test automation platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check"""
    return HealthResponse()


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse()


@app.post("/api/tests/run", response_model=TestResponse, status_code=202)
async def run_test(
    request: TestRequest,
    background_tasks: BackgroundTasks
):
    """
    Start a new test execution
    
    - **test_description**: Natural language test description
    - **website_url**: Target website URL to test
    - **browser**: Browser to use (chrome, firefox, edge)
    - **headless**: Run browser in headless mode (default: true)
    """
    # Validate AWS credentials
    aws_key = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
    
    if not aws_key or not aws_secret:
        raise HTTPException(
            status_code=500,
            detail="AWS credentials not configured. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY in .env file"
        )
    
    # Create task
    task_id = task_manager.create_task()
    message = "Test execution started"
    
    # Start background execution
    background_tasks.add_task(
        execute_test_background,
        task_id,
        request
    )
    
    return TestResponse(
        task_id=task_id,
        status=TestStatus.pending,
        message=message
    )


async def execute_test_background(task_id: str, request: TestRequest):
    """Background task executor"""
    result = await test_service.execute_test_async(task_id, request)
    task_manager.save_result(task_id, result)


@app.get("/api/tests/status/{task_id}", response_model=TestProgress)
async def get_test_status(task_id: str):
    """
    Get current status of a test execution
    
    - **task_id**: Task identifier returned from /api/tests/run
    """
    task_status = task_manager.get_task_status(task_id)
    
    if not task_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TestProgress(
        task_id=task_id,
        status=task_status['status'],
        progress_percent=task_status.get('progress', 0),
        current_step=task_status.get('current_step', ''),
        message=task_status.get('message', '')
    )


@app.get("/api/tests/{task_id}/result", response_model=TestResult)
async def get_test_result(task_id: str):
    """
    Get final result of a test execution
    
    - **task_id**: Task identifier returned from /api/tests/run
    """
    result = task_manager.get_result(task_id)
    
    if not result:
        # Check if task exists but not completed
        task_status = task_manager.get_task_status(task_id)
        if not task_status:
            raise HTTPException(status_code=404, detail="Task not found")
        if task_status['status'] != TestStatus.completed:
            raise HTTPException(
                status_code=202, 
                detail=f"Test still running. Status: {task_status['status']}"
            )
        raise HTTPException(status_code=404, detail="Result not found")
    
    return result


@app.get("/api/tests/{task_id}/report")
async def get_test_report(task_id: str):
    """
    Download test report HTML file
    
    - **task_id**: Task identifier returned from /api/tests/run
    """
    result = task_manager.get_result(task_id)
    
    if not result or not result.report_path:
        raise HTTPException(status_code=404, detail="Report not found")
    
    report_path = Path(result.report_path)
    
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    
    return FileResponse(
        report_path,
        media_type="text/html",
        filename=report_path.name
    )


@app.get("/api/tests/{task_id}/screenshots")
async def get_test_screenshots(task_id: str):
    """
    Get list of screenshot paths for a test
    
    - **task_id**: Task identifier returned from /api/tests/run
    """
    result = task_manager.get_result(task_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return {
        "task_id": task_id,
        "screenshots": result.screenshots or [],
        "count": len(result.screenshots) if result.screenshots else 0
    }


@app.get("/api/tests")
async def list_tests():
    """List all test tasks"""
    tasks = []
    for task_id, task_data in task_manager.tasks.items():
        tasks.append({
            "task_id": task_id,
            "status": task_data['status'],
            "created_at": task_data['created_at'].isoformat(),
            "progress": task_data.get('progress', 0)
        })
    
    return {
        "total": len(tasks),
        "tasks": tasks
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)




