"""
Base parser class for all parsers in VerOCode Analyzer
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional

from analyzer.exceptions import ParseError
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class BaseParser(ABC):
    """
    Abstract base class for all parsers

    Attributes:
        file_path: Path to the file being parsed
        encoding: File encoding (default: utf-8)
    """

    def __init__(self, file_path: str, encoding: str = "utf-8"):
        """
        Initialize the parser

        Args:
            file_path: Path to the file to parse
            encoding: File encoding (default: utf-8)
        """
        self.file_path = Path(file_path)
        self.encoding = encoding
        self._data: Optional[Any] = None

    @abstractmethod
    def parse(self) -> Any:
        """
        Parse the file and return the parsed data

        Returns:
            Parsed data structure

        Raises:
            ParseError: If parsing fails
        """
        pass

    def validate_file_exists(self) -> None:
        """Validate that the file exists and is readable"""
        if not self.file_path.exists():
            raise ParseError(f"File not found: {self.file_path}")

        if not self.file_path.is_file():
            raise ParseError(f"Not a file: {self.file_path}")

    def get_file_size(self) -> int:
        """Get the size of the file in bytes"""
        return self.file_path.stat().st_size

    def read_text(self) -> str:
        """Read the entire file as text"""
        try:
            return self.file_path.read_text(encoding=self.encoding)
        except UnicodeDecodeError as e:
            raise ParseError(f"Failed to decode file: {e}")
        except Exception as e:
            raise ParseError(f"Failed to read file: {e}")

    def read_bytes(self) -> bytes:
        """Read the entire file as bytes"""
        try:
            return self.file_path.read_bytes()
        except Exception as e:
            raise ParseError(f"Failed to read file: {e}")

    @property
    def data(self) -> Any:
        """Get the parsed data (parse() must be called first)"""
        if self._data is None:
            raise RuntimeError("Data not available. Call parse() first.")
        return self._data

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        return False
