"""
Parser for binary coverage data tables

Coverage data table format:
- Header: magic (4), version (4), table_id (4), timestamp (4), num_entries (4), checksum (4), reserved (8)
- Entries: address (4), hit_count (4), flags (4), data (4)
"""

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from analyzer.exceptions import ParseError, ValidationError
from analyzer.parsers.base_parser import BaseParser
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)

# Constants
COV_MAGIC = 0x56434F56  # "VCOV"
COV_VERSION = 0x00010000  # v1.0
HEADER_SIZE = 32  # bytes
ENTRY_SIZE = 16  # bytes

# Flag definitions
COV_FLAG_NONE = 0x00000000
COV_FLAG_BRANCH = 0x00000001
COV_FLAG_FUNCTION = 0x00000002
COV_FLAG_CALL = 0x00000004
COV_FLAG_CONDITION = 0x00000008
COV_FLAG_MCDC = 0x00000010  # MC/DC coverage entry


@dataclass
class CoverageTableHeader:
    """Coverage data table header"""

    magic: int
    version: int
    table_id: int
    timestamp: int
    num_entries: int
    checksum: int
    reserved: List[int]

    def is_valid(self) -> bool:
        """Check if the header is valid"""
        return self.magic == COV_MAGIC and self.version == COV_VERSION


@dataclass
class CoverageEntry:
    """Coverage data entry"""

    address: int
    hit_count: int
    flags: int
    data: int

    @property
    def is_branch(self) -> bool:
        """Check if this is a branch point"""
        return bool(self.flags & COV_FLAG_BRANCH)

    @property
    def is_function(self) -> bool:
        """Check if this is a function entry"""
        return bool(self.flags & COV_FLAG_FUNCTION)

    @property
    def is_call(self) -> bool:
        """Check if this is a function call"""
        return bool(self.flags & COV_FLAG_CALL)

    @property
    def is_condition(self) -> bool:
        """Check if this is a condition"""
        return bool(self.flags & COV_FLAG_CONDITION)

    @property
    def is_mcdc(self) -> bool:
        """Check if this is an MC/DC entry"""
        return bool(self.flags & COV_FLAG_MCDC)

    @property
    def is_covered(self) -> bool:
        """Check if this entry is covered (hit_count > 0)"""
        return self.hit_count > 0


class CoverageParser(BaseParser):
    """
    Parser for binary coverage data tables

    Format:
    - Header: 32 bytes
    - Entries: 16 bytes each
    """

    def __init__(self, file_path: str):
        """
        Initialize the coverage parser

        Args:
            file_path: Path to the .cov file
        """
        super().__init__(file_path)
        self.header: Optional[CoverageTableHeader] = None
        self.entries: List[CoverageEntry] = []

    def parse(self) -> List[CoverageEntry]:
        """
        Parse the coverage data file

        Returns:
            List of coverage entries

        Raises:
            ParseError: If parsing fails
            ValidationError: If data validation fails
        """
        self.validate_file_exists()

        logger.info(f"Parsing coverage data from {self.file_path}")
        logger.debug(f"File size: {self.get_file_size()} bytes")

        try:
            data = self.read_bytes()
            self._parse_header(data)
            self._parse_entries(data)
            self._validate_data()

            self._data = self.entries
            logger.info(f"Parsed {len(self.entries)} coverage entries")
            return self.entries

        except struct.error as e:
            raise ParseError(f"Failed to parse binary data: {e}")
        except Exception as e:
            raise ParseError(f"Failed to parse coverage data: {e}")

    def _parse_header(self, data: bytes) -> None:
        """Parse the coverage table header"""
        if len(data) < HEADER_SIZE:
            raise ParseError(
                f"File too small for header: {len(data)} bytes (expected at least {HEADER_SIZE})"
            )

        # Unpack header: 8 x uint32 = 32 bytes
        header_fields = struct.unpack("<8I", data[:HEADER_SIZE])

        self.header = CoverageTableHeader(
            magic=header_fields[0],
            version=header_fields[1],
            table_id=header_fields[2],
            timestamp=header_fields[3],
            num_entries=header_fields[4],
            checksum=header_fields[5],
            reserved=list(header_fields[6:8]),
        )

        logger.debug(f"Header: magic=0x{self.header.magic:08X}, "
                     f"version=0x{self.header.version:08X}, "
                     f"entries={self.header.num_entries}")

        if not self.header.is_valid():
            raise ValidationError(
                f"Invalid header: magic=0x{self.header.magic:08X} "
                f"(expected 0x{COV_MAGIC:08X}), "
                f"version=0x{self.header.version:08X} "
                f"(expected 0x{COV_VERSION:08X})"
            )

    def _parse_entries(self, data: bytes) -> None:
        """Parse coverage entries"""
        expected_size = HEADER_SIZE + (self.header.num_entries * ENTRY_SIZE)

        if len(data) < expected_size:
            logger.warning(
                f"File smaller than expected: {len(data)} bytes "
                f"(expected {expected_size} bytes)"
            )
            # Adjust num_entries based on actual data
            self.header.num_entries = (len(data) - HEADER_SIZE) // ENTRY_SIZE

        offset = HEADER_SIZE
        self.entries = []

        for i in range(self.header.num_entries):
            entry_data = data[offset:offset + ENTRY_SIZE]

            if len(entry_data) < ENTRY_SIZE:
                logger.warning(f"Incomplete entry at index {i}")
                break

            # Unpack entry: 4 x uint32 = 16 bytes
            entry_fields = struct.unpack("<4I", entry_data)

            entry = CoverageEntry(
                address=entry_fields[0],
                hit_count=entry_fields[1],
                flags=entry_fields[2],
                data=entry_fields[3],
            )

            self.entries.append(entry)
            offset += ENTRY_SIZE

    def _validate_data(self) -> None:
        """Validate the parsed data"""
        # Verify checksum (placeholder - actual implementation depends on checksum algorithm)
        # For now, just log it
        if self.header.checksum != 0:
            logger.debug(f"Checksum: 0x{self.header.checksum:08X}")

        # Check for duplicate addresses
        addresses = [entry.address for entry in self.entries]
        duplicates = [addr for addr in set(addresses) if addresses.count(addr) > 1]

        if duplicates:
            logger.warning(f"Found {len(duplicates)} duplicate addresses")

        # Calculate coverage statistics
        covered = sum(1 for entry in self.entries if entry.is_covered)
        total = len(self.entries)
        coverage_pct = (covered * 100.0 / total) if total > 0 else 0.0

        logger.info(f"Coverage: {covered}/{total} ({coverage_pct:.1f}%)")

    @property
    def num_entries(self) -> int:
        """Get the number of entries"""
        return len(self.entries)

    @property
    def covered_entries(self) -> List[CoverageEntry]:
        """Get all covered entries"""
        return [entry for entry in self.entries if entry.is_covered]

    @property
    def uncovered_entries(self) -> List[CoverageEntry]:
        """Get all uncovered entries"""
        return [entry for entry in self.entries if not entry.is_covered]

    def get_entry_by_address(self, address: int) -> Optional[CoverageEntry]:
        """Find an entry by its address"""
        for entry in self.entries:
            if entry.address == address:
                return entry
        return None
