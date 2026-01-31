"""Parser modules for VerOCode Analyzer"""

from .base_parser import BaseParser
from .coverage_parser import CoverageParser, CoverageTableHeader, CoverageEntry
from .listing_parser import ListingParser, SourceLine, Instruction, ListingEntry

# Try to import DWARF parser (requires pyelftools)
try:
    from .dwarf_parser import DWARFParser, LineInfoEntry, CompileUnit
    _dwarf_available = True
except ImportError:
    _dwarf_available = False
    # Create placeholder classes for type hints
    class DWARFParser:
        """Placeholder when pyelftools is not available"""
        pass
    class LineInfoEntry:
        """Placeholder when pyelftools is not available"""
        pass
    class CompileUnit:
        """Placeholder when pyelftools is not available"""
        pass

__all__ = [
    "BaseParser",
    "CoverageParser",
    "CoverageTableHeader",
    "CoverageEntry",
    "ListingParser",
    "SourceLine",
    "Instruction",
    "ListingEntry",
    "DWARFParser",
    "LineInfoEntry",
    "CompileUnit",
]
