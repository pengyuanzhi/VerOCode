"""
Coverage calculator - computes coverage statistics
"""

from typing import List, Dict, Optional

from analyzer.models.coverage_data import (
    CoverageStats,
    FileCoverage,
    FunctionCoverage,
    LineCoverage,
    BranchCoverage,
)
from analyzer.models.statistics import ProjectStatistics, ModuleStatistics
from analyzer.models.mapping_entry import SourceObjectMapping, MappingEntry, SourceLocation
from analyzer.parsers.coverage_parser import CoverageParser
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class CoverageCalculator:
    """
    Calculate coverage statistics from mapping and coverage data

    Computes coverage at multiple levels:
    - Project level
    - Module level
    - File level
    - Function level
    - Line level
    """

    def __init__(
        self,
        mapping: SourceObjectMapping,
        coverage_parser: Optional[CoverageParser] = None,
    ):
        """
        Initialize the coverage calculator

        Args:
            mapping: Source-to-object mapping
            coverage_parser: Parsed coverage data
        """
        self.mapping = mapping
        self.coverage_parser = coverage_parser

    def calculate_project_statistics(
        self, project_name: str = "Unknown"
    ) -> ProjectStatistics:
        """
        Calculate overall project coverage statistics

        Args:
            project_name: Name of the project

        Returns:
            ProjectStatistics with all coverage metrics
        """
        logger.info("Calculating project coverage statistics")

        from datetime import datetime

        # Calculate overall line coverage
        line_stats = self._calculate_line_stats_for_mappings(self.mapping.mappings)

        # Calculate branch coverage (placeholder for now)
        branch_stats = CoverageStats(total=0, covered=0)  # TODO: Implement

        # Calculate function coverage (placeholder for now)
        func_stats = CoverageStats(total=0, covered=0)  # TODO: Implement

        # Calculate per-module statistics
        modules = self._calculate_module_statistics()

        project_stats = ProjectStatistics(
            name=project_name,
            line_coverage=line_stats,
            branch_coverage=branch_stats,
            function_coverage=func_stats,
            modules=modules,
            timestamp=datetime.now().isoformat(),
        )

        logger.info(f"Project coverage: {line_stats}")
        return project_stats

    def calculate_file_coverage(self, file_path: str) -> Optional[FileCoverage]:
        """
        Calculate coverage for a specific file

        Args:
            file_path: Path to the source file

        Returns:
            FileCoverage or None if file not found
        """
        # Get all mappings for this file
        file_mappings = [m for m in self.mapping.mappings if m.source.file == file_path]

        if not file_mappings:
            logger.warning(f"No mappings found for file: {file_path}")
            return None

        # Calculate line coverage
        line_stats = self._calculate_line_stats_for_mappings(file_mappings)

        # Group by line numbers
        line_coverages = self._group_by_line(file_mappings)

        # Extract file name from path
        file_name = file_path.split("/")[-1].split("\\")[-1]

        file_coverage = FileCoverage(
            path=file_path,
            name=file_name,
            line_coverage=line_stats,
            lines=line_coverages,
        )

        return file_coverage

    def _calculate_line_stats_for_mappings(
        self, mappings: List[MappingEntry]
    ) -> CoverageStats:
        """Calculate line statistics for a list of mappings"""
        total = len(mappings)
        covered = sum(1 for m in mappings if m.is_covered)

        return CoverageStats(total=total, covered=covered)

    def _group_by_line(self, mappings: List[MappingEntry]) -> List[LineCoverage]:
        """Group mappings by line number"""
        line_dict: Dict[int, LineCoverage] = {}

        for mapping in mappings:
            line = mapping.source.line

            if line not in line_dict:
                line_dict[line] = LineCoverage(
                    number=line,
                    count=mapping.coverage_count,
                )
            else:
                # Sum up coverage counts
                line_dict[line].count += mapping.coverage_count

        return list(line_dict.values())

    def _calculate_module_statistics(self) -> List[ModuleStatistics]:
        """Calculate per-module statistics"""
        # Group files by module (directory)
        module_files: Dict[str, List[MappingEntry]] = {}

        for mapping in self.mapping.mappings:
            # Extract module name (parent directory)
            parts = mapping.source.file.split("/")
            if len(parts) > 1:
                module = parts[-2]
            else:
                module = "root"

            if module not in module_files:
                module_files[module] = []
            module_files[module].append(mapping)

        # Calculate statistics for each module
        modules = []

        for module_name, mappings in module_files.items():
            line_stats = self._calculate_line_stats_for_mappings(mappings)

            # Get file names
            files = sorted(set(m.source.file for m in mappings))

            mod_stats = ModuleStatistics(
                name=module_name,
                line_coverage=line_stats,
                branch_coverage=CoverageStats(total=0, covered=0),  # TODO
                function_coverage=CoverageStats(total=0, covered=0),  # TODO
                files=files,
            )

            modules.append(mod_stats)

        return sorted(modules, key=lambda m: m.name)

    def calculate_coverage_by_threshold(
        self, threshold: float
    ) -> Dict[str, bool]:
        """
        Check which files meet coverage threshold

        Args:
            threshold: Minimum coverage percentage (0-100)

        Returns:
            Dictionary mapping file path to whether it meets threshold
        """
        results = {}

        files = self.mapping.get_files()

        for file_path in files:
            file_coverage = self.calculate_file_coverage(file_path)

            if file_coverage:
                meets_threshold = file_coverage.line_coverage.is_above_threshold(threshold)
                results[file_path] = meets_threshold

        return results

    def get_low_coverage_files(
        self, threshold: float
    ) -> List[tuple[str, float]]:
        """
        Get files below coverage threshold

        Args:
            threshold: Minimum coverage percentage

        Returns:
            List of (file_path, coverage_percentage) tuples sorted by coverage
        """
        results = []

        files = self.mapping.get_files()

        for file_path in files:
            file_coverage = self.calculate_file_coverage(file_path)

            if file_coverage:
                coverage = file_coverage.line_coverage.percentage
                if coverage < threshold:
                    results.append((file_path, coverage))

        # Sort by coverage (lowest first)
        results.sort(key=lambda x: x[1])

        return results

    def get_coverage_summary(self) -> Dict[str, any]:
        """
        Get a summary of coverage statistics

        Returns:
            Dictionary with coverage summary
        """
        total_mappings = len(self.mapping.mappings)
        covered_mappings = sum(1 for m in self.mapping.mappings if m.is_covered)

        total_files = len(self.mapping.get_files())

        # Calculate per-file coverage
        file_coverages = {}
        for file_path in self.mapping.get_files():
            file_cov = self.calculate_file_coverage(file_path)
            if file_cov:
                file_coverages[file_path] = file_cov.line_coverage.percentage

        # Calculate average file coverage
        if file_coverages:
            avg_file_coverage = sum(file_coverages.values()) / len(file_coverages)
        else:
            avg_file_coverage = 0.0

        return {
            "total_mappings": total_mappings,
            "covered_mappings": covered_mappings,
            "coverage_percentage": (covered_mappings * 100.0 / total_mappings)
            if total_mappings > 0
            else 0.0,
            "total_files": total_files,
            "average_file_coverage": avg_file_coverage,
            "file_coverages": file_coverages,
        }
