"""
Database Models for VerOCode Web API

SQLAlchemy models for storing projects, coverage reports,
snapshots, and trend analysis.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class CoverageProject(Base):
    """Represents a coverage analysis project"""
    __tablename__ = "coverage_projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    description = Column(Text)
    repository_url = Column(String(512))
    language = Column(String(50))
    standard = Column(String(50))  # DO-178C, ISO 26262, etc.
    level = Column(String(50))  # DAL A, ASIL D, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    reports = relationship("CoverageReport", back_populates="project", cascade="all, delete-orphan")
    snapshots = relationship("CoverageSnapshot", back_populates="project", cascade="all, delete-orphan")


class CoverageReport(Base):
    """Stores generated coverage reports"""
    __tablename__ = "coverage_reports"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("coverage_projects.id"), nullable=False)
    report_type = Column(String(50))  # xml, txt, html, json, compliance
    file_path = Column(String(512))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Report data (JSON)
    data = Column(JSON)

    # Coverage metrics
    line_coverage = Column(Float)
    branch_coverage = Column(Float)
    function_coverage = Column(Float)
    mcdc_coverage = Column(Float)

    # Relationships
    project = relationship("CoverageProject", back_populates="reports")


class CoverageSnapshot(Base):
    """Stores coverage snapshots for trend analysis"""
    __tablename__ = "coverage_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("coverage_projects.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Coverage metrics
    total_entries = Column(Integer)
    covered_entries = Column(Integer)
    coverage_percentage = Column(Float)

    # MC/DC metrics
    mcdc_coverage = Column(Float)
    independence_pairs = Column(Integer)
    total_conditions = Column(Integer)

    # Additional data
    branch_coverage = Column(Float)
    function_coverage = Column(Float)

    # Metadata
    commit_hash = Column(String(64))
    branch_name = Column(String(255))
    build_number = Column(String(64))

    # Relationships
    project = relationship("CoverageProject", back_populates="snapshots")


class TrendAnalysis(Base):
    """Cached trend analysis results"""
    __tablename__ = "trend_analysis"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("coverage_projects.id"), nullable=False)

    # Analysis period
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    period_days = Column(Integer)

    # Trend metrics
    initial_coverage = Column(Float)
    final_coverage = Column(Float)
    coverage_change = Column(Float)
    trend_direction = Column(String(20))  # up, down, stable

    # MC/DC trend
    initial_mcdc = Column(Float)
    final_mcdc = Column(Float)
    mcdc_change = Column(Float)

    # Statistical analysis
    average_coverage = Column(Float)
    min_coverage = Column(Float)
    max_coverage = Column(Float)
    std_deviation = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)


class TestSuite(Base):
    """Generated test suites"""
    __tablename__ = "test_suites"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("coverage_projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    language = Column(String(50))  # C, C++, Python

    # Test metadata
    total_tests = Column(Integer)
    test_vectors = Column(Integer)

    # Test suite data (JSON)
    data = Column(JSON)

    # File paths
    source_dir = Column(String(512))
    makefile_path = Column(String(512))

    created_at = Column(DateTime, default=datetime.utcnow)


class AnalysisJob(Base):
    """Background analysis jobs"""
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("coverage_projects.id"), nullable=False)

    # Job details
    job_type = Column(String(50))  # analyze, generate_tests, export
    status = Column(String(50))  # pending, running, completed, failed

    # Input parameters
    parameters = Column(JSON)

    # Results
    result = Column(JSON)
    error_message = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
