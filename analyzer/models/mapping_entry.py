"""
Source-to-object code mapping data models
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from enum import Enum


class MappingType(Enum):
    """Type of mapping"""
    ONE_TO_ONE = "one_to_one"  # One source line to one address
    ONE_TO_MANY = "one_to_many"  # One source line to multiple addresses
    MANY_TO_ONE = "many_to_one"  # Multiple source lines to one address
    MANY_TO_MANY = "many_to_many"  # Complex mapping


@dataclass
class SourceLocation:
    """Source code location"""

    file: str
    line: int
    column: int = 0

    def __hash__(self) -> int:
        return hash((self.file, self.line, self.column))

    def __eq__(self, other) -> bool:
        if not isinstance(other, SourceLocation):
            return False
        return (
            self.file == other.file
            and self.line == other.line
            and self.column == other.column
        )

    def __str__(self) -> str:
        if self.column > 0:
            return f"{self.file}:{self.line}:{self.column}"
        return f"{self.file}:{self.line}"

    def to_tuple(self) -> Tuple[str, int, int]:
        """Convert to tuple for dictionary keys"""
        return (self.file, self.line, self.column)


@dataclass
class AddressRange:
    """Object code address range"""

    start: int
    end: int

    @property
    def size(self) -> int:
        """Get size of the range"""
        return self.end - self.start

    def contains(self, address: int) -> bool:
        """Check if address is in range"""
        return self.start <= address < self.end

    def overlaps(self, other: 'AddressRange') -> bool:
        """Check if two ranges overlap"""
        return not (self.end <= other.start or self.start >= other.end)

    def merge(self, other: 'AddressRange') -> 'AddressRange':
        """Merge two overlapping ranges"""
        return AddressRange(
            start=min(self.start, other.start),
            end=max(self.end, other.end),
        )

    def __str__(self) -> str:
        return f"[{self.start:#x}, {self.end:#x})"

    def __contains__(self, address: int) -> bool:
        return self.contains(address)


@dataclass
class MappingEntry:
    """Single source-to-object mapping entry"""

    source: SourceLocation
    address_range: AddressRange
    mapping_type: MappingType = MappingType.ONE_TO_ONE
    coverage_count: int = 0
    flags: int = 0

    @property
    def is_covered(self) -> bool:
        """Check if this mapping is covered"""
        return self.coverage_count > 0

    @property
    def start_address(self) -> int:
        """Get start address"""
        return self.address_range.start

    @property
    def end_address(self) -> int:
        """Get end address"""
        return self.address_range.end

    def __str__(self) -> str:
        return f"{self.source} -> {self.address_range} ({self.coverage_count} hits)"


@dataclass
class SourceObjectMapping:
    """
    Bidirectional source-to-object code mapping

    Provides efficient lookups in both directions:
    - Source location -> Address ranges
    - Address -> Source location
    """

    source_to_addresses: Dict[Tuple[str, int, int], List[AddressRange]] = field(
        default_factory=dict
    )
    address_to_source: Dict[int, SourceLocation] = field(default_factory=dict)
    mappings: List[MappingEntry] = field(default_factory=list)

    def add_mapping(self, mapping: MappingEntry) -> None:
        """Add a mapping entry"""
        # Add to mappings list
        self.mappings.append(mapping)

        # Add to source->addresses index
        key = mapping.source.to_tuple()
        if key not in self.source_to_addresses:
            self.source_to_addresses[key] = []
        self.source_to_addresses[key].append(mapping.address_range)

        # Add to address->source index
        # For simplicity, use the start address
        self.address_to_source[mapping.start_address] = mapping.source

    def get_addresses_for_source(
        self, file: str, line: int, column: int = 0
    ) -> List[AddressRange]:
        """
        Get all address ranges for a source location

        Args:
            file: Source file path
            line: Line number
            column: Column number (optional)

        Returns:
            List of address ranges
        """
        key = (file, line, column)

        # Try exact match first
        if key in self.source_to_addresses:
            return self.source_to_addresses[key]

        # Try without column
        key_no_col = (file, line, 0)
        if key_no_col in self.source_to_addresses:
            return self.source_to_addresses[key_no_col]

        return []

    def get_source_for_address(self, address: int) -> Optional[SourceLocation]:
        """
        Get source location for an address

        Args:
            address: Instruction address

        Returns:
            Source location or None
        """
        # Exact match
        if address in self.address_to_source:
            return self.address_to_source[address]

        # Find closest address
        sorted_addresses = sorted(self.address_to_source.keys())
        for addr in sorted_addresses:
            if addr <= address:
                return self.address_to_source[addr]

        return None

    def get_files(self) -> List[str]:
        """Get all unique source files"""
        files = set()
        for key in self.source_to_addresses.keys():
            files.add(key[0])
        return sorted(files)

    def get_statistics(self) -> Dict[str, int]:
        """Get mapping statistics"""
        return {
            "total_mappings": len(self.mappings),
            "unique_files": len(self.get_files()),
            "unique_addresses": len(self.address_to_source),
            "unique_sources": len(self.source_to_addresses),
        }

    def optimize(self) -> None:
        """
        Optimize the mapping by merging adjacent/overlapping ranges

        This can significantly reduce memory usage for large mappings
        """
        for key, ranges in self.source_to_addresses.items():
            if len(ranges) <= 1:
                continue

            # Sort by start address
            sorted_ranges = sorted(ranges, key=lambda r: r.start)

            # Merge overlapping/adjacent ranges
            merged = [sorted_ranges[0]]
            for r in sorted_ranges[1:]:
                last = merged[-1]
                if r.start <= last.end or r.overlaps(last):
                    # Merge
                    merged[-1] = last.merge(r)
                else:
                    merged.append(r)

            self.source_to_addresses[key] = merged
