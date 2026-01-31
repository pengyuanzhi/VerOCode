"""
Pydantic Schemas for VerOCode API

Request/Response models for API validation and serialization.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime


# =============================================================================
# Project Schemas
# =============================================================================

class ProjectCreate(BaseModel):
    """Schema for creating a project"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    repository_url: Optional[str] = None
    language: str = "C"
    standard: Optional[str] = None
    level: Optional[str] = None


class ProjectResponse(BaseModel):
    """Schema for project response"""
    id: int
    name: str
    description: Optional[str]
    repository_url: Optional[str]
    language: str
    standard: Optional[str]
    level: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


# =============================================================================
# Analysis Schemas
# =============================================================================

class AnalysisRequest(BaseModel):
    """Schema for analysis request"""
    project_id: int
    listing_file_path: str
    coverage_data_path: str
    source_dir: Optional[str] = "."
    enable_mcdc: bool = True
    source_language: str = "C"

    @validator('source_language')
    def validate_language(cls, v):
        valid = ['C', 'C++', 'Python', 'Java', 'Rust', 'Go']
        if v not in valid:
            raise ValueError(f'Language must be one of {valid}')
        return v


class AnalysisResponse(BaseModel):
    """Schema for analysis response"""
    snapshot_id: int
    total_entries: int
    covered_entries: int
    coverage_percentage: float
    mcdc_coverage: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# =============================================================================
# Report Schemas
# =============================================================================

class ReportCreate(BaseModel):
    """Schema for creating a report"""
    project_id: int
    report_type: str
    format: str = "html"


class ReportResponse(BaseModel):
    """Schema for report response"""
    id: int
    project_id: int
    report_type: str
    file_path: str
    line_coverage: Optional[float]
    branch_coverage: Optional[float]
    function_coverage: Optional[float]
    mcdc_coverage: Optional[float]
    created_at: datetime

    class Config:
        orm_mode = True


# =============================================================================
# Snapshot Schemas
# =============================================================================

class SnapshotResponse(BaseModel):
    """Schema for snapshot response"""
    id: int
    project_id: int
    timestamp: datetime
    total_entries: int
    covered_entries: int
    coverage_percentage: float
    mcdc_coverage: float
    independence_pairs: Optional[int]
    total_conditions: Optional[int]
    branch_coverage: Optional[float]
    function_coverage: Optional[float]
    commit_hash: Optional[str]
    branch_name: Optional[str]
    build_number: Optional[str]

    class Config:
        orm_mode = True


# =============================================================================
# Trend Schemas
# =============================================================================

class TrendDataPoint(BaseModel):
    """Single data point in trend"""
    timestamp: str
    coverage: float
    mcdc_coverage: Optional[float]


class TrendResponse(BaseModel):
    """Schema for trend response"""
    project_id: int
    period_days: int
    trend_data: List[TrendDataPoint]
    trend_direction: str  # up, down, stable


# =============================================================================
# Test Suite Schemas
# =============================================================================

class TestSuiteCreate(BaseModel):
    """Schema for creating test suite"""
    project_id: int
    name: str
    language: str = "C"
    decisions: List[int] = []


class TestSuiteResponse(BaseModel):
    """Schema for test suite response"""
    id: int
    project_id: int
    name: str
    language: str
    total_tests: int
    test_vectors: int
    source_dir: str
    makefile_path: str
    created_at: datetime

    class Config:
        orm_mode = True


# =============================================================================
# Job Schemas
# =============================================================================

class JobCreate(BaseModel):
    """Schema for creating analysis job"""
    project_id: int
    job_type: str
    parameters: Dict[str, Any]


class JobResponse(BaseModel):
    """Schema for job response"""
    id: int
    project_id: int
    job_type: str
    status: str
    result: Optional[Dict[str, Any]]
    error_message: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        orm_mode = True


# =============================================================================
# MC/DC Schemas
# =============================================================================

class MCDCCoverage(BaseModel):
    """MC/DC coverage data"""
    decision_id: int
    decision_text: str
    total_conditions: int
    covered_conditions: int
    coverage_percentage: float
    independence_pairs: int


class MCDCTestVector(BaseModel):
    """MC/DC test vector"""
    vector_id: int
    decision_id: int
    condition_values: List[int]
    decision_outcome: int


class MCDCAnalysisResponse(BaseModel):
    """MC/DC analysis response"""
    total_decisions: int
    covered_decisions: int
    mcdc_coverage_percentage: float
    decisions: List[MCDCCoverage]
    test_vectors: List[MCDCTestVector]


# =============================================================================
# Compliance Schemas
# =============================================================================

class ComplianceRequest(BaseModel):
    """Schema for compliance report request"""
    project_id: int
    standard: str  # DO-178C-DAL-A, ISO-26262-ASIL-D
    level: str


class ComplianceCheck(BaseModel):
    """Single compliance check"""
    requirement: str
    status: str  # pass, fail, warning
    message: str


class ComplianceResponse(BaseModel):
    """Compliance report response"""
    project_id: int
    standard: str
    level: str
    overall_status: str  # compliant, non_compliant, partial
    checks: List[ComplianceCheck]
    generated_at: datetime


# =============================================================================
# Visualization Schemas
# =============================================================================

class HeatmapRequest(BaseModel):
    """Schema for heatmap generation"""
    project_id: int
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class HeatmapData(BaseModel):
    """Heatmap data point"""
    x: str  # condition name
    y: str  # decision name
    value: float  # coverage percentage


class HeatmapResponse(BaseModel):
    """Heatmap response"""
    project_id: int
    data: List[HeatmapData]
    generated_at: datetime
