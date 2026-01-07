"""
Pydantic models for API requests/responses
"""
from pydantic import BaseModel, Field, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class BrowserType(str, Enum):
    chrome = "chrome"
    firefox = "firefox"
    edge = "edge"


class TestRequest(BaseModel):
    """Request model for running a test"""
    test_description: str = Field(..., description="Natural language test description")
    website_url: str = Field(..., description="Target website URL")
    browser: BrowserType = Field(default=BrowserType.chrome, description="Browser to use")
    headless: bool = Field(default=True, description="Run browser in headless mode")
    feature_name: Optional[str] = Field(default=None, description="Optional feature file name")


class TestStatus(str, Enum):
    pending = "pending"
    generating_feature = "generating_feature"
    generating_steps = "generating_steps"
    executing = "executing"
    generating_report = "generating_report"
    completed = "completed"
    failed = "failed"


class TestResponse(BaseModel):
    """Response model for test execution"""
    task_id: str = Field(..., description="Unique task identifier")
    status: TestStatus = Field(..., description="Current test status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(default_factory=datetime.now)


class TestProgress(BaseModel):
    """Progress update model"""
    task_id: str
    status: TestStatus
    progress_percent: int = Field(..., ge=0, le=100)
    current_step: str
    message: str
    elapsed_time: Optional[float] = None


class TestResult(BaseModel):
    """Final test result model"""
    task_id: str
    status: str  # "passed", "failed", "error"
    feature_file: Optional[str] = None
    steps_generated: Optional[int] = None
    execution_result: Optional[Dict[str, Any]] = None
    report_path: Optional[str] = None
    json_output_path: Optional[str] = None
    screenshots: Optional[List[str]] = None
    error_message: Optional[str] = None
    completed_at: datetime = Field(default_factory=datetime.now)


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.now)




