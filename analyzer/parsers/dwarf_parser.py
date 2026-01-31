"""
DWARF debug information parser using pyelftools

This parser extracts DWARF debugging information from ELF files,
including line number programs and compile units.

Note: This module requires pyelftools to be installed.
If pyelftools is not available, DWARFParser will not be available.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from analyzer.exceptions import ParseError, ValidationError
from analyzer.parsers.base_parser import BaseParser
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)

# Try to import pyelftools
try:
    from elftools.elf.elffile import ELFFile
    from elftools.dwarf.descriptions import describe_form_class
    from elftools.dwarf.dwarfinfo import DWARFInfo
    PYELFTOOLS_AVAILABLE = True
except ImportError:
    PYELFTOOLS_AVAILABLE = False
    logger.warning("pyelftools not available - DWARF parsing will be disabled")


@dataclass
class LineInfoEntry:
    """DWARF line information entry"""

    address: int
    file: str
    line: int
    column: int = 0
    is_stmt: bool = False
    basic_block: bool = False
    end_sequence: bool = False

    def __str__(self) -> str:
        return f"{self.address:#x}: {self.file}:{self.line}"


@dataclass
class CompileUnit:
    """DWARF compilation unit"""

    offset: int
    die_offset: int
    language: str
    name: Optional[str] = None
    comp_dir: Optional[str] = None
    low_pc: Optional[int] = None
    high_pc: Optional[int] = None
    line_info: List[LineInfoEntry] = field(default_factory=list)

    def __str__(self) -> str:
        return f"CU @{self.offset:#x}: {self.name or '(unknown)'} ({self.language})"


class DWARFParser(BaseParser):
    """
    Parser for DWARF debug information in ELF files

    Extracts:
    - Compile units
    - Line number programs
    - Source-to-address mappings

    Note: Requires pyelftools to be installed
    """

    def __init__(self, file_path: str):
        """
        Initialize the DWARF parser

        Args:
            file_path: Path to the ELF file

        Raises:
            ImportError: If pyelftools is not available
        """
        if not PYELFTOOLS_AVAILABLE:
            raise ImportError(
                "DWARF parsing requires pyelftools. "
                "Install it with: pip install pyelftools"
            )

        super().__init__(file_path, encoding=None)  # Binary file
        self.elf_file: Optional[ELFFile] = None
        self.dwarf_info: Optional[DWARFInfo] = None
        self.compile_units: List[CompileUnit] = []
        self.line_entries: List[LineInfoEntry] = []
        self._address_to_line: Dict[int, LineInfoEntry] = {}
        self._source_to_addresses: Dict[Tuple[str, int], List[int]] = {}

    def parse(self) -> List[CompileUnit]:
        """
        Parse DWARF debug information

        Returns:
            List of compile units

        Raises:
            ParseError: If parsing fails
        """
        self.validate_file_exists()

        logger.info(f"Parsing DWARF info from {self.file_path}")

        try:
            with open(self.file_path, "rb") as f:
                self.elf_file = ELFFile(f)

                # Check if DWARF info exists
                if not self.elf_file.has_dwarf_info():
                    raise ParseError(f"No DWARF debug information found in {self.file_path}")

                self.dwarf_info = self.elf_file.get_dwarf_info()

                # Parse compile units
                self._parse_compile_units()

                # Parse line info
                self._parse_line_info()

                # Build indices
                self._build_indices()

                self._data = self.compile_units
                logger.info(f"Parsed {len(self.compile_units)} compile units")
                logger.info(f"Parsed {len(self.line_entries)} line entries")

                return self.compile_units

        except ParseError:
            raise
        except Exception as e:
            raise ParseError(f"Failed to parse DWARF info: {e}")

    def _parse_compile_units(self) -> None:
        """Parse DWARF compile units"""
        for cu in self.dwarf_info.iter_CUs():
            cu_die = cu.get_top_DIE()

            # Extract CU info
            cu_offset = cu.cu_offset
            die_offset = cu_die.offset
            language = describe_form_class(cu_die.get('DW_AT_language', 'unknown'))

            # Get compilation directory and file name
            comp_dir = cu_die.get('DW_AT_comp_dir', None)
            if comp_dir:
                comp_dir = str(comp_dir)

            name = cu_die.get('DW_AT_name', None)
            if name:
                name = str(name)

            # Get address range
            low_pc = None
            high_pc = None

            if 'DW_AT_low_pc' in cu_die.attributes:
                low_pc = cu_die.attributes['DW_AT_low_pc'].value

            if 'DW_AT_high_pc' in cu_die.attributes:
                high_pc_attr = cu_die.attributes['DW_AT_high_pc']
                high_pc = high_pc_attr.value
                if isinstance(high_pc, int):
                    high_pc = low_pc + high_pc  # high_pc might be size

            compile_unit = CompileUnit(
                offset=cu_offset,
                die_offset=die_offset,
                language=language,
                name=name,
                comp_dir=comp_dir,
                low_pc=low_pc,
                high_pc=high_pc,
            )

            self.compile_units.append(compile_unit)
            logger.debug(f"Compile unit: {compile_unit}")

    def _parse_line_info(self) -> None:
        """Parse DWARF line number programs"""
        for cu in self.compile_units:
            # Get the compilation unit
            cu_entry = self._get_cu_by_offset(cu.offset)
            if not cu_entry:
                continue

            # Get line program from DWARF info
            for cu_info in self.dwarf_info.iter_CUs():
                if cu_info.cu_offset == cu.offset:
                    line_program = cu_info.get_line_program()
                    if line_program:
                        entries = self._parse_line_program(line_program, cu)
                        cu.line_info = entries
                        self.line_entries.extend(entries)
                    break

    def _parse_line_program(self, line_program, compile_unit: CompileUnit) -> List[LineInfoEntry]:
        """Parse a DWARF line program"""
        entries = []
        current_file = None
        files = line_program['header']['file_entry']

        # Build file name lookup
        def get_file_name(index):
            if index == 0:
                return None
            if index - 1 >= len(files):
                return None
            file_entry = files[index - 1]
            name = file_entry.name.decode() if hasattr(file_entry.name, 'decode') else str(file_entry.name)
            if file_entry.dir_index and file_entry.dir_index > 0:
                # TODO: Look up directory name
                pass
            return name

        # Parse line program entries
        for entry in line_program:
            if entry.state is None:
                continue

            # Skip end_sequence entries
            if entry.end_sequence:
                continue

            # Get file name
            file_index = entry.file
            file_name = get_file_name(file_index)

            if not file_name:
                continue

            line_info = LineInfoEntry(
                address=entry.address,
                file=file_name,
                line=entry.line,
                column=entry.column,
                is_stmt=entry.is_stmt,
                basic_block=entry.basic_block,
                end_sequence=entry.end_sequence,
            )

            entries.append(line_info)

        return entries

    def _build_indices(self) -> None:
        """Build lookup indices for fast queries"""
        self._address_to_line.clear()
        self._source_to_addresses.clear()

        for entry in self.line_entries:
            # Address to line mapping
            if entry.address not in self._address_to_line:
                self._address_to_line[entry.address] = entry

            # Source to addresses mapping
            key = (entry.file, entry.line)
            if key not in self._source_to_addresses:
                self._source_to_addresses[key] = []
            self._source_to_addresses[key].append(entry.address)

    def _get_cu_by_offset(self, offset: int) -> Optional[CompileUnit]:
        """Get compile unit by offset"""
        for cu in self.compile_units:
            if cu.offset == offset:
                return cu
        return None

    def get_line_for_address(self, address: int) -> Optional[LineInfoEntry]:
        """
        Get line info for an address

        Args:
            address: Instruction address

        Returns:
            Line info entry or None
        """
        # Exact match
        if address in self._address_to_line:
            return self._address_to_line[address]

        # Find closest address (approximate match)
        sorted_addresses = sorted(self._address_to_line.keys())
        for addr in sorted_addresses:
            if addr <= address:
                # Check if we're still in the same sequence
                line_entry = self._address_to_line[addr]
                # Simple check: assume within same function
                return line_entry

        return None

    def get_addresses_for_line(self, file: str, line: int) -> List[int]:
        """
        Get all addresses for a source line

        Args:
            file: Source file path
            line: Line number

        Returns:
            List of addresses
        """
        return self._source_to_addresses.get((file, line), [])

    def get_compile_unit_for_address(self, address: int) -> Optional[CompileUnit]:
        """
        Get the compile unit containing an address

        Args:
            address: Instruction address

        Returns:
            Compile unit or None
        """
        for cu in self.compile_units:
            if cu.low_pc is not None and cu.high_pc is not None:
                if cu.low_pc <= address < cu.high_pc:
                    return cu
        return None

    def get_all_files(self) -> List[str]:
        """Get all source files referenced in DWARF info"""
        files = set()
        for entry in self.line_entries:
            files.add(entry.file)
        return sorted(files)

    @property
    def num_compile_units(self) -> int:
        """Get number of compile units"""
        return len(self.compile_units)

    @property
    def num_line_entries(self) -> int:
        """Get number of line entries"""
        return len(self.line_entries)

    def get_statistics(self) -> Dict[str, any]:
        """Get parsing statistics"""
        return {
            "compile_units": self.num_compile_units,
            "line_entries": self.num_line_entries,
            "unique_files": len(self.get_all_files()),
            "has_debug_info": self.dwarf_info is not None,
        }
