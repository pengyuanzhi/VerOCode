"""
Base reporter class for all output formatters
"""

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from analyzer.exceptions import VerOCodeError
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class BaseReporter(ABC):
    """
    Abstract base class for all reporters

    Attributes:
        output_path: Path to the output file
        data: Coverage data to report
    """

    def __init__(self, output_path: str, data: Optional[Any] = None):
        """
        Initialize the reporter

        Args:
            output_path: Path to the output file
            data: Coverage data (can be set later)
        """
        self.output_path = Path(output_path)
        self.data = data
        self.metadata: Dict[str, Any] = {
            "generated_at": datetime.now().isoformat(),
            "tool": "VerOCode Analyzer",
            "version": "0.1.0",
        }

    @abstractmethod
    def generate(self) -> None:
        """
        Generate the report

        Raises:
            VerOCodeError: If report generation fails
        """
        pass

    def set_data(self, data: Any) -> None:
        """Set the coverage data"""
        self.data = data

    def add_metadata(self, key: str, value: Any) -> None:
        """Add metadata to the report"""
        self.metadata[key] = value

    def ensure_output_dir(self) -> None:
        """Ensure the output directory exists"""
        if self.output_path.parent != Path("."):
            self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def validate_output_path(self) -> None:
        """Validate the output path"""
        if not self.output_path:
            raise VerOCodeError("Output path not specified")

    def write_output(self, content: str) -> None:
        """
        Write content to the output file

        Args:
            content: Content to write
        """
        self.ensure_output_dir()

        try:
            self.output_path.write_text(content, encoding="utf-8")
            logger.info(f"Report written to {self.output_path}")
        except Exception as e:
            raise VerOCodeError(f"Failed to write output: {e}")
