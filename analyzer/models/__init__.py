"""Data models for VerOCode Analyzer"""

from .coverage_data import (
    FileCoverage,
    FunctionCoverage,
    CoverageStats,
    LineCoverage,
    BranchCoverage,
    ModuleCoverage,
)
from .statistics import ProjectStatistics, ModuleStatistics
from .mapping_entry import SourceObjectMapping, MappingEntry
from .mcdc_data import (
    MCDCEntry,
    TestVector,
    Condition,
    Decision,
    ConditionCoverage,
    DecisionCoverage,
    MCDCCoverageStats,
    ConditionOutcome,
    DecisionOutcome,
)

__all__ = [
    "FileCoverage",
    "FunctionCoverage",
    "CoverageStats",
    "LineCoverage",
    "BranchCoverage",
    "ModuleCoverage",
    "ProjectStatistics",
    "ModuleStatistics",
    "SourceObjectMapping",
    "MappingEntry",
    "MCDCEntry",
    "TestVector",
    "Condition",
    "Decision",
    "ConditionCoverage",
    "DecisionCoverage",
    "MCDCCoverageStats",
    "ConditionOutcome",
    "DecisionOutcome",
]
