"""
Source-to-object code mapping builder

Combines information from listing files, DWARF debug info,
and coverage data to build comprehensive mappings.
"""

from typing import List, Dict, Optional, Tuple

from analyzer.models.mapping_entry import (
    SourceObjectMapping,
    MappingEntry,
    SourceLocation,
    AddressRange,
    MappingType,
)
from analyzer.parsers.listing_parser import ListingParser, Instruction
from analyzer.parsers.dwarf_parser import DWARFParser, LineInfoEntry
from analyzer.parsers.coverage_parser import CoverageParser, CoverageEntry
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class MappingBuilder:
    """
    Build source-to-object code mappings

    Combines data from multiple sources:
    - Listing file (assembly instructions)
    - DWARF debug info (source line mappings)
    - Coverage data (execution counts)
    """

    def __init__(
        self,
        listing_parser: Optional[ListingParser] = None,
        dwarf_parser: Optional[DWARFParser] = None,
        coverage_parser: Optional[CoverageParser] = None,
    ):
        """
        Initialize the mapping builder

        Args:
            listing_parser: Parsed listing file
            dwarf_parser: Parsed DWARF info
            coverage_parser: Parsed coverage data
        """
        self.listing_parser = listing_parser
        self.dwarf_parser = dwarf_parser
        self.coverage_parser = coverage_parser
        self.mapping = SourceObjectMapping()

    def build_mapping(self) -> SourceObjectMapping:
        """
        Build the complete source-to-object mapping

        Returns:
            SourceObjectMapping with all mappings
        """
        logger.info("Building source-to-object mapping")

        # Step 1: Build from DWARF if available (most accurate)
        if self.dwarf_parser:
            self._build_from_dwarf()

        # Step 2: Augment with listing file info
        if self.listing_parser:
            self._build_from_listing()

        # Step 3: Add coverage counts
        if self.coverage_parser:
            self._add_coverage_data()

        # Step 4: Optimize the mapping
        self.mapping.optimize()

        stats = self.mapping.get_statistics()
        logger.info(f"Mapping built: {stats['total_mappings']} mappings, "
                   f"{stats['unique_files']} files, {stats['unique_addresses']} addresses")

        return self.mapping

    def _build_from_dwarf(self) -> None:
        """Build mappings from DWARF line info"""
        logger.info("Building mappings from DWARF debug info")

        for line_entry in self.dwarf_parser.line_entries:
            source = SourceLocation(
                file=line_entry.file,
                line=line_entry.line,
                column=line_entry.column,
            )

            # Create address range (single address for now)
            # TODO: Merge consecutive addresses into ranges
            address_range = AddressRange(
                start=line_entry.address,
                end=line_entry.address + 4,  # Assume 4-byte instruction
            )

            mapping = MappingEntry(
                source=source,
                address_range=address_range,
                mapping_type=MappingType.ONE_TO_ONE,
            )

            self.mapping.add_mapping(mapping)

        logger.debug(f"Added {len(self.dwarf_parser.line_entries)} DWARF mappings")

    def _build_from_listing(self) -> None:
        """Augment mappings with listing file info"""
        logger.info("Augmenting with listing file information")

        if not self.listing_parser:
            return

        for instruction in self.listing_parser.instructions:
            # Check if instruction already has mapping
            if instruction.address in self.mapping.address_to_source:
                # Already mapped by DWARF, skip
                continue

            # Check if instruction has source line info
            if instruction.source_line:
                source = SourceLocation(
                    file=instruction.source_line.file,
                    line=instruction.source_line.line_number,
                )

                address_range = AddressRange(
                    start=instruction.address,
                    end=instruction.address + 4,  # Assume 4-byte instruction
                )

                mapping = MappingEntry(
                    source=source,
                    address_range=address_range,
                    mapping_type=MappingType.ONE_TO_ONE,
                )

                self.mapping.add_mapping(mapping)

        logger.debug(f"Added mappings for {len(self.listing_parser.instructions)} instructions")

    def _add_coverage_data(self) -> None:
        """Add coverage counts to mappings"""
        logger.info("Adding coverage data to mappings")

        if not self.coverage_parser:
            return

        for coverage_entry in self.coverage_parser.entries:
            address = coverage_entry.address

            # Find mapping for this address
            source = self.mapping.get_source_for_address(address)

            if source:
                # Update coverage count in existing mappings
                key = source.to_tuple()
                if key in self.mapping.source_to_addresses:
                    ranges = self.mapping.source_to_addresses[key]
                    for r in ranges:
                        if r.contains(address):
                            # Find corresponding mapping entry and update count
                            for mapping in self.mapping.mappings:
                                if mapping.source == source and mapping.address_range == r:
                                    mapping.coverage_count += coverage_entry.hit_count
                                    break

        logger.debug(f"Updated coverage counts for mappings")

    def get_unmapped_addresses(self) -> List[int]:
        """Get addresses that don't have source mappings"""
        unmapped = []

        if self.coverage_parser:
            for entry in self.coverage_parser.entries:
                if entry.address not in self.mapping.address_to_source:
                    unmapped.append(entry.address)

        return unmapped

    def get_uncovered_sources(self) -> List[SourceLocation]:
        """Get source locations with no coverage"""
        uncovered = []

        for mapping in self.mapping.mappings:
            if mapping.coverage_count == 0:
                uncovered.append(mapping.source)

        return uncovered

    def get_coverage_by_file(self) -> Dict[str, int]:
        """
        Get coverage statistics by file

        Returns:
            Dictionary mapping file path to covered line count
        """
        file_coverage: Dict[str, int] = {}

        for mapping in self.mapping.mappings:
            file = mapping.source.file
            if file not in file_coverage:
                file_coverage[file] = 0
            if mapping.is_covered:
                file_coverage[file] += 1

        return file_coverage

    def get_coverage_percentage(self) -> float:
        """
        Calculate overall coverage percentage

        Returns:
            Coverage percentage (0-100)
        """
        total = len(self.mapping.mappings)
        if total == 0:
            return 0.0

        covered = sum(1 for m in self.mapping.mappings if m.is_covered)
        return (covered * 100.0) / total
