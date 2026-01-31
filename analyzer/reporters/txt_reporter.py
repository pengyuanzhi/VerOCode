"""
Text reporter for VerOCode Analyzer with MC/DC support

Generates human-readable text coverage reports with MC/DC information.
"""

from typing import Any, Optional
from pathlib import Path

from analyzer.reporters.base_reporter import BaseReporter
from analyzer.models.statistics import ProjectStatistics
from analyzer.models.mcdc_data import MCDCCoverageStats
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class TXTReporter(BaseReporter):
    """
    Generate text format coverage reports with MC/DC

    Output format:
    Plain text with tables and statistics including MC/DC info
    """

    def __init__(
        self,
        output_path: str,
        data: Optional[Any] = None,
        detail_level: str = "normal",
        show_mcdc: bool = True,
    ):
        """
        Initialize the text reporter

        Args:
            output_path: Path to the output file
            data: Coverage data (ProjectStatistics or similar)
            detail_level: Level of detail (brief, normal, detailed)
            show_mcdc: Include MC/DC information (default: True)
        """
        super().__init__(output_path, data)
        self.detail_level = detail_level
        self.show_mcdc = show_mcdc

    def generate(self) -> None:
        """Generate the text report"""
        self.validate_output_path()

        logger.info(f"Generating text report: {self.output_path}")

        lines = self._generate_report()

        content = "\n".join(lines)
        self.write_output(content)

    def _generate_report(self) -> list[str]:
        """Generate report lines"""
        lines = []

        # Header
        lines.append("=" * 80)
        lines.append("VerOCode Coverage Report")
        if self.show_mcdc:
            lines.append("With MC/DC (Modified Condition/Decision Coverage)")
        lines.append("=" * 80)
        lines.append("")

        # Metadata
        if self.metadata:
            lines.append(f"Generated: {self.metadata.get('generated_at', 'Unknown')}")
            lines.append(f"Tool: {self.metadata.get('tool', 'VerOCode Analyzer')}")
            lines.append("")

        # Check if we have project statistics
        if isinstance(self.data, ProjectStatistics):
            lines.extend(self._format_project_stats(self.data))
        else:
            lines.append("# No coverage data available")
            lines.append("")

        # Footer
        lines.append("")
        lines.append("=" * 80)
        lines.append("End of Report")
        lines.append("=" * 80)

        return lines

    def _format_project_stats(self, stats: ProjectStatistics) -> list[str]:
        """Format project statistics"""
        lines = []

        # Summary section
        lines.append("## Summary")
        lines.append("")
        lines.append(f"Project: {stats.name}")
        lines.append(f"Line Coverage:    {stats.line_coverage}")
        lines.append(f"Branch Coverage:  {stats.branch_coverage}")
        lines.append(f"Function Coverage: {stats.function_coverage}")

        # Add MC/DC if available
        if self.show_mcdc and hasattr(stats, "mcdc_stats"):
            lines.append("")
            lines.extend(self._format_mcdc_stats(stats.mcdc_stats))

        lines.append("")

        # Module breakdown
        if stats.modules and self.detail_level != "brief":
            lines.append("## Module Breakdown")
            lines.append("")

            headers = ["Module", "Files", "Line %"]
            if self.show_mcdc:
                headers.append("MC/DC %")

            rows = []
            for module in stats.modules:
                row = [
                    module.name,
                    str(len(module.files)),
                    f"{module.line_coverage.percentage:.1f}",
                ]
                if self.show_mcdc:
                    row.append("N/A")  # TODO: Add per-module MC/DC
                rows.append(row)

            lines.append(self._format_table(headers, rows))
            lines.append("")

        return lines

    def _format_mcdc_stats(self, mcdc_stats: MCDCCoverageStats) -> list[str]:
        """Format MC/DC statistics"""
        lines = []

        lines.append("## MC/DC Coverage")
        lines.append("")
        lines.append(f"MC/DC Coverage:      {mcdc_stats.mcdc_coverage_percentage:.1f}% "
                   f"({mcdc_stats.covered_independence_pairs}/{mcdc_stats.total_conditions} "
                   f"independence pairs)")
        lines.append(f"Decision Coverage:  {mcdc_stats.decision_coverage_percentage:.1f}% "
                   f"({mcdc_stats.covered_decisions}/{mcdc_stats.total_decisions})")
        lines.append(f"Condition Coverage: {mcdc_stats.condition_coverage_percentage:.1f}% "
                   f"({mcdc_stats.covered_conditions}/{mcdc_stats.total_conditions})")

        return lines

    def _format_table(self, headers: list[str], rows: list[list[str]]) -> str:
        """Format a text table"""
        # Calculate column widths
        num_cols = len(headers)
        widths = [0] * num_cols

        # Check headers
        for i, header in enumerate(headers):
            widths[i] = max(widths[i], len(header))

        # Check rows
        for row in rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(str(cell)))

        # Build table
        table_lines = []

        # Header row
        header_parts = []
        for i, header in enumerate(headers):
            header_parts.append(str(header).ljust(widths[i]))
        table_lines.append("  ".join(header_parts))

        # Separator
        separator_parts = []
        for width in widths:
            separator_parts.append("-" * width)
        table_lines.append("  ".join(separator_parts))

        # Data rows
        for row in rows:
            row_parts = []
            for i, cell in enumerate(row):
                row_parts.append(str(cell).ljust(widths[i]))
            table_lines.append("  ".join(row_parts))

        return "\n".join(table_lines)
