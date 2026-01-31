"""
Statistics data models for coverage analysis
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

from analyzer.models.coverage_data import CoverageStats, FileCoverage, ModuleCoverage


@dataclass
class ModuleStatistics:
    """Statistics for a single module"""

    name: str
    line_coverage: CoverageStats
    branch_coverage: CoverageStats
    function_coverage: CoverageStats
    files: List[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"{self.name}:\n"
            f"  Line: {self.line_coverage}\n"
            f"  Branch: {self.branch_coverage}\n"
            f"  Function: {self.function_coverage}"
        )


@dataclass
class ProjectStatistics:
    """Overall project coverage statistics"""

    name: str
        #: Overall line coverage
        #: Overall branch coverage
        #: Overall function coverage
        #: Module-level statistics
        #: Generation timestamp

    def get_module(self, name: str) -> Optional[ModuleStatistics]:
        """Get statistics for a specific module"""
        for mod in self.modules:
            if mod.name == name:
                return mod
        return None

    def add_module(self, module: ModuleStatistics) -> None:
        """Add a module's statistics"""
        # Check if module already exists
        for i, mod in enumerate(self.modules):
            if mod.name == module.name:
                # Merge statistics
                self.modules[i] = module
                return

        self.modules.append(module)

    def get_summary(self) -> Dict[str, CoverageStats]:
        """Get summary of all coverage types"""
        return {
            "line": self.line_coverage,
            "branch": self.branch_coverage,
            "function": self.function_coverage,
        }

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "project": self.name,
            "timestamp": self.timestamp,
            "line_coverage": {
                "total": self.line_coverage.total,
                "covered": self.line_coverage.covered,
                "uncovered": self.line_coverage.uncovered,
                "percentage": round(self.line_coverage.percentage, 2),
            },
            "branch_coverage": {
                "total": self.branch_coverage.total,
                "covered": self.branch_coverage.covered,
                "uncovered": self.branch_coverage.uncovered,
                "percentage": round(self.branch_coverage.percentage, 2),
            },
            "function_coverage": {
                "total": self.function_coverage.total,
                "covered": self.function_coverage.covered,
                "uncovered": self.function_coverage.uncovered,
                "percentage": round(self.function_coverage.percentage, 2),
            },
            "modules": [
                {
                    "name": mod.name,
                    "line_coverage": mod.line_coverage.percentage,
                    "branch_coverage": mod.branch_coverage.percentage,
                    "function_coverage": mod.function_coverage.percentage,
                    "files": mod.files,
                }
                for mod in self.modules
            ],
        }

    def __str__(self) -> str:
        output = [
            f"Project: {self.name}",
            f"Generated: {self.timestamp}",
            f"Line Coverage: {self.line_coverage}",
            f"Branch Coverage: {self.branch_coverage}",
            f"Function Coverage: {self.function_coverage}",
            f"Modules: {len(self.modules)}",
        ]
        return "\n".join(output)
