"""
Coverage data models
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum


class CoverageType(Enum):
    """Coverage type enumeration"""
    STATEMENT = "statement"
    BRANCH = "branch"
    CONDITION = "condition"
    FUNCTION = "function"
    CALL = "call"
    LINE = "line"
    MCDC = "mcdc"


@dataclass
class CoverageStats:
    """Coverage statistics for a granularity level"""

    total: int = 0
    covered: int = 0
    uncovered: int = 0
    percentage: float = 0.0

    def __post_init__(self):
        """Calculate derived values"""
        self.uncovered = self.total - self.covered
        if self.total > 0:
            self.percentage = (self.covered * 100.0) / self.total
        else:
            self.percentage = 0.0

    def merge(self, other: 'CoverageStats') -> 'CoverageStats':
        """Merge two statistics"""
        return CoverageStats(
            total=self.total + other.total,
            covered=self.covered + other.covered,
        )

    def is_above_threshold(self, threshold: float) -> bool:
        """Check if coverage is above threshold"""
        return self.percentage >= threshold

    def __str__(self) -> str:
        return f"{self.covered}/{self.total} ({self.percentage:.1f}%)"


@dataclass
class LineCoverage:
    """Coverage information for a single line"""

    number: int
    count: int
    checksum: Optional[str] = None
    conditions: List[bool] = field(default_factory=list)

    @property
    def is_covered(self) -> bool:
        """Check if line is covered"""
        return self.count > 0

    @property
    def is_partial(self) -> bool:
        """Check if line has partial coverage"""
        return self.count > 0 and any(not c for c in self.conditions)

    @property
    def coverage_type(self) -> str:
        """Get coverage classification"""
        if not self.conditions:
            return "line" if self.is_covered else "uncovered"

        covered_conditions = sum(1 for c in self.conditions if c)
        if covered_conditions == len(self.conditions):
            return "full"
        elif covered_conditions > 0:
            return "partial"
        else:
            return "none"


@dataclass
class BranchCoverage:
    """Branch coverage information"""

    line: int
    total: int
    covered: int
    outcomes: List[bool] = field(default_factory=list)

    @property
    def percentage(self) -> float:
        """Get branch coverage percentage"""
        if self.total == 0:
            return 100.0
        return (self.covered * 100.0) / self.total

    @property
    def is_fully_covered(self) -> bool:
        """Check if all branches are covered"""
        return self.covered == self.total

    def __str__(self) -> str:
        return f"{self.covered}/{self.total} ({self.percentage:.1f}%)"


@dataclass
class FunctionCoverage:
    """Coverage information for a function"""

    name: str
    start_line: int
    end_line: int
    execution_count: int = 0
    line_coverage: Optional[CoverageStats] = None
    branch_coverage: Optional[BranchCoverage] = None

    @property
    def is_covered(self) -> bool:
        """Check if function is covered"""
        return self.execution_count > 0

    @property
    def coverage(self) -> float:
        """Get function coverage percentage"""
        if self.line_coverage:
            return self.line_coverage.percentage
        return 100.0 if self.execution_count > 0 else 0.0

    def __str__(self) -> str:
        return f"{self.name} ({self.execution_count} executions, {self.coverage:.1f}%)"


@dataclass
class FileCoverage:
    """Coverage information for a source file"""

    path: str
    name: str
    line_coverage: CoverageStats = field(default_factory=CoverageStats)
    branch_coverage: CoverageStats = field(default_factory=CoverageStats)
    function_coverage: CoverageStats = field(default_factory=CoverageStats)
    lines: List[LineCoverage] = field(default_factory=list)
    branches: List[BranchCoverage] = field(default_factory=list)
    functions: List[FunctionCoverage] = field(default_factory=list)

    @property
    def has_coverage(self) -> bool:
        """Check if file has any coverage"""
        return self.line_coverage.total > 0

    @property
    def coverage_percentage(self) -> float:
        """Get primary coverage metric (line coverage)"""
        return self.line_coverage.percentage

    def get_line(self, number: int) -> Optional[LineCoverage]:
        """Get coverage for a specific line"""
        for line in self.lines:
            if line.number == number:
                return line
        return None

    def __str__(self) -> str:
        return f"{self.name}: {self.line_coverage}"


@dataclass
class ModuleCoverage:
    """Coverage information for a module (collection of files)"""

    name: str
    files: List[FileCoverage] = field(default_factory=list)
    stats: CoverageStats = field(default_factory=CoverageStats)

    @property
    def num_files(self) -> int:
        """Get number of files in module"""
        return len(self.files)

    @property
    def coverage_percentage(self) -> float:
        """Get module coverage percentage"""
        return self.stats.percentage

    def add_file(self, file_cov: FileCoverage) -> None:
        """Add a file to the module"""
        self.files.append(file_cov)
        self._recalculate_stats()

    def _recalculate_stats(self) -> None:
        """Recalculate module statistics from files"""
        total = sum(f.line_coverage.total for f in self.files)
        covered = sum(f.line_coverage.covered for f in self.files)
        self.stats = CoverageStats(total=total, covered=covered)

    def __str__(self) -> str:
        return f"{self.name}: {self.stats} ({len(self.files)} files)"
