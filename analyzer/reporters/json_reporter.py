"""
JSON reporter for VerOCode Analyzer

Generates machine-readable JSON coverage reports
"""

import json
from typing import Any, Optional
from datetime import datetime

from analyzer.reporters.base_reporter import BaseReporter
from analyzer.models.statistics import ProjectStatistics
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class JSONReporter(BaseReporter):
    """
    Generate JSON format coverage reports

    Output format:
    Structured JSON with all coverage data
    """

    def __init__(
        self,
        output_path: str,
        data: Optional[Any] = None,
        pretty: bool = True,
    ):
        """
        Initialize the JSON reporter

        Args:
            output_path: Path to the output JSON file
            data: Coverage data
            pretty: Pretty-print JSON (default: True)
        """
        super().__init__(output_path, data)
        self.pretty = pretty

    def generate(self) -> None:
        """Generate the JSON report"""
        self.validate_output_path()

        logger.info(f"Generating JSON report: {self.output_path}")

        # Build JSON structure
        json_data = self._build_json()

        # Convert to JSON string
        if self.pretty:
            json_str = json.dumps(json_data, indent=2, ensure_ascii=False)
        else:
            json_str = json.dumps(json_data, ensure_ascii=False)

        self.write_output(json_str)

    def _build_json(self) -> dict:
        """Build JSON data structure"""
        # Start with metadata
        json_data = {
            "metadata": self.metadata,
        }

        # Add coverage data
        if isinstance(self.data, ProjectStatistics):
            json_data["coverage"] = self.data.to_dict()
        elif self.data is not None:
            # Generic data - try to serialize
            json_data["data"] = self._serialize_data(self.data)

        return json_data

    def _serialize_data(self, data: Any) -> Any:
        """
        Recursively serialize data to JSON-compatible format

        Args:
            data: Data to serialize

        Returns:
            JSON-serializable data
        """
        if isinstance(data, (str, int, float, bool)) or data is None:
            return data
        elif isinstance(data, dict):
            return {k: self._serialize_data(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [self._serialize_data(item) for item in data]
        elif hasattr(data, "to_dict"):
            # Object with to_dict method
            return self._serialize_data(data.to_dict())
        elif hasattr(data, "__dict__"):
            # Generic object - serialize attributes
            return self._serialize_data(data.__dict__)
        else:
            # Fallback to string representation
            return str(data)


def format_coverage_json(
    project_name: str,
    timestamp: str,
    line_coverage: dict,
    branch_coverage: dict = None,
    function_coverage: dict = None,
) -> dict:
    """
    Helper function to format coverage data as JSON

    Args:
        project_name: Name of the project
        timestamp: ISO timestamp string
        line_coverage: Line coverage dict with total, covered, percentage
        branch_coverage: Branch coverage dict (optional)
        function_coverage: Function coverage dict (optional)

    Returns:
        JSON-compatible dictionary
    """
    data = {
        "project": project_name,
        "timestamp": timestamp,
        "line_coverage": line_coverage,
    }

    if branch_coverage:
        data["branch_coverage"] = branch_coverage

    if function_coverage:
        data["function_coverage"] = function_coverage

    return data
