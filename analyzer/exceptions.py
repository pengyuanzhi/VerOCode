"""
Custom exceptions for VerOCode Analyzer
"""


class VerOCodeError(Exception):
    """Base exception for all VerOCode errors"""

    pass


class ParseError(VerOCodeError):
    """Raised when parsing of input files fails"""

    def __init__(self, message: str, file_path: str = None, line_number: int = None):
        self.file_path = file_path
        self.line_number = line_number
        if file_path:
            message = f"{file_path}: {message}"
        if line_number is not None:
            message = f"Line {line_number}: {message}"
        super().__init__(message)


class ValidationError(VerOCodeError):
    """Raised when data validation fails"""

    def __init__(self, message: str, field: str = None):
        self.field = field
        if field:
            message = f"Validation failed for '{field}': {message}"
        super().__init__(message)


class MappingError(VerOCodeError):
    """Raised when source-object code mapping fails"""

    pass


class CoverageDataError(VerOCodeError):
    """Raised when coverage data is invalid or corrupted"""

    pass


class ConfigError(VerOCodeError):
    """Raised when configuration is invalid"""

    pass
