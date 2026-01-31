"""
VerOCode Web API - FastAPI REST Service

Provides REST API for coverage analysis, database persistence,
and WebSocket real-time monitoring.
"""

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import json
import logging

# Local imports
from .database import get_db, engine, Base
from .models import CoverageProject, CoverageReport, CoverageSnapshot, TrendAnalysis
from .schemas import (
    ProjectCreate, ProjectResponse, ReportCreate, ReportResponse,
    AnalysisRequest, AnalysisResponse, SnapshotResponse, TrendResponse
)
from .websocket import ConnectionManager
from ..analyzer import MCDCAnalyzer, TestGenerator, MCDCVisualizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================================================
# Application Factory
# =============================================================================

def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    app = FastAPI(
        title="VerOCode API",
        description="REST API for VerOCode Coverage Analysis",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(projects.router, prefix="/api/v1/projects", tags=["projects"])
    app.include_router(analysis.router, prefix="/api/v1/analysis", tags=["analysis"])
    app.include_router(reports.router, prefix="/api/v1/reports", tags=["reports"])
    app.include_router(monitoring.router, prefix="/api/v1/monitoring", tags=["monitoring"])
    app.include_router(websocket.router, prefix="/api/v1/ws", tags=["websocket"])

    # Static files for frontend
    app.mount("/static", StaticFiles(directory="web/frontend/dist"), name="static")

    # Root endpoint
    @app.get("/")
    async def root():
        return {
            "name": "VerOCode API",
            "version": "0.1.0",
            "status": "running",
            "docs": "/docs",
            "websocket": "/api/v1/ws/monitor"
        }

    # Health check
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}

    return app

# Create app instance
app = create_app()

# =============================================================================
# WebSocket Manager
# =============================================================================

manager = ConnectionManager()

# =============================================================================
# API Routes - Projects
# =============================================================================

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

projects = APIRouter()

@projects.get("/", response_model=List[ProjectResponse])
def list_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all projects"""
    projects = db.query(CoverageProject).offset(skip).limit(limit).all()
    return projects

@projects.post("/", response_model=ProjectResponse)
def create_project(project: ProjectCreate, db: Session = Depends(get_db)):
    """Create new project"""
    db_project = CoverageProject(**project.dict())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

@projects.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Get project by ID"""
    project = db.query(CoverageProject).filter(CoverageProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@projects.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    """Delete project"""
    project = db.query(CoverageProject).filter(CoverageProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"message": "Project deleted"}

# =============================================================================
# API Routes - Analysis
# =============================================================================

analysis = APIRouter()

@analysis.post("/analyze", response_model=AnalysisResponse)
async def analyze_coverage(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Analyze coverage data

    This endpoint:
    1. Parses coverage data
    2. Extracts decisions and MC/DC info
    3. Calculates statistics
    4. Stores snapshot in database
    5. Broadcasts update via WebSocket
    """
    try:
        # Parse listing and coverage files
        from ..parsers import CoverageParser, ListingParser

        coverage_parser = CoverageParser(request.coverage_data_path)
        coverage_entries = coverage_parser.parse()

        listing_parser = ListingParser(request.listing_file_path)
        listing_entries = listing_parser.parse()

        # Run MC/DC analysis if enabled
        mcdc_stats = None
        if request.enable_mcdc:
            analyzer = MCDCAnalyzer()
            # TODO: Extract decisions from source
            mcdc_stats = analyzer.calculate_mcdc_statistics()

        # Calculate statistics
        total_entries = len(coverage_entries)
        covered_entries = sum(1 for e in coverage_entries if e.hit_count > 0)
        coverage_percentage = (covered_entries / total_entries * 100) if total_entries > 0 else 0

        # Create snapshot
        snapshot = CoverageSnapshot(
            project_id=request.project_id,
            timestamp=datetime.now(),
            total_entries=total_entries,
            covered_entries=covered_entries,
            coverage_percentage=coverage_percentage,
            mcdc_coverage=mcdc_stats.mcdc_coverage_percentage if mcdc_stats else 0
        )
        db.add(snapshot)
        db.commit()

        # Broadcast update via WebSocket
        await manager.broadcast({
            "type": "coverage_update",
            "project_id": request.project_id,
            "snapshot": SnapshotResponse.from_orm(snapshot).dict(),
            "timestamp": datetime.now().isoformat()
        })

        return AnalysisResponse(
            snapshot_id=snapshot.id,
            total_entries=total_entries,
            covered_entries=covered_entries,
            coverage_percentage=coverage_percentage,
            mcdc_coverage=mcdc_stats.mcdc_coverage_percentage if mcdc_stats else None
        )

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@analysis.post("/generate-tests")
async def generate_tests(request: AnalysisRequest, db: Session = Depends(get_db)):
    """Generate MC/DC test suite"""
    try:
        analyzer = MCDCAnalyzer()
        test_gen = TestGenerator(source_language=request.source_language)

        # TODO: Extract decisions from source
        # decisions = analyzer.extract_decisions_from_source(source_code, filename)

        # Generate test suite
        # test_suite = test_gen.generate_tests_for_decisions(decisions)

        return {
            "message": "Test generation started",
            "status": "processing",
            # "test_suite_id": test_suite.id
        }

    except Exception as e:
        logger.error(f"Test generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# =============================================================================
# API Routes - Reports
# =============================================================================

reports = APIRouter()

@reports.get("/trends/{project_id}", response_model=TrendResponse)
def get_trends(
    project_id: int,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get coverage trends for project"""
    start_date = datetime.now() - timedelta(days=days)

    snapshots = db.query(CoverageSnapshot).filter(
        CoverageSnapshot.project_id == project_id,
        CoverageSnapshot.timestamp >= start_date
    ).order_by(CoverageSnapshot.timestamp).all()

    if not snapshots:
        raise HTTPException(status_code=404, detail="No snapshots found")

    # Calculate trend data
    trend_data = [
        {
            "timestamp": s.timestamp.isoformat(),
            "coverage": s.coverage_percentage,
            "mcdc_coverage": s.mcdc_coverage
        }
        for s in snapshots
    ]

    # Calculate trend direction
    if len(trend_data) >= 2:
        first_cov = trend_data[0]["coverage"]
        last_cov = trend_data[-1]["coverage"]
        trend_direction = "up" if last_cov > first_cov else "down" if last_cov < first_cov else "stable"
    else:
        trend_direction = "unknown"

    return TrendResponse(
        project_id=project_id,
        period_days=days,
        trend_data=trend_data,
        trend_direction=trend_direction
    )

@reports.get("/export/{project_id}")
def export_report(
    project_id: int,
    format: str = "html",
    db: Session = Depends(get_db)
):
    """Export coverage report in specified format"""
    project = db.query(CoverageProject).filter(CoverageProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # TODO: Generate report in requested format
    return {"message": f"Export {format} report for project {project_id}"}

# =============================================================================
# API Routes - Monitoring (WebSocket)
# =============================================================================

monitoring = APIRouter()

@monitoring.websocket("/monitor")
async def websocket_monitor(websocket: WebSocket, db: Session = Depends(get_db)):
    """WebSocket endpoint for real-time coverage monitoring"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message["type"] == "subscribe":
                # Subscribe to project updates
                project_id = message.get("project_id")
                await websocket.send_json({
                    "type": "subscribed",
                    "project_id": project_id,
                    "message": f"Subscribed to project {project_id}"
                })

            elif message["type"] == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(websocket)

# =============================================================================
# WebSocket Router
# =============================================================================

websocket = APIRouter()

@websocket.get("/monitor")
async def websocket_endpoint(websocket: WebSocket):
    """Alternative WebSocket endpoint"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(json.loads(data))
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# =============================================================================
# Startup/Shutdown Events
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database and services"""
    logger.info("Starting VerOCode API...")
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup resources"""
    logger.info("Shutting down VerOCode API...")

# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info"
    )
