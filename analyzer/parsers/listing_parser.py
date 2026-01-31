"""
Parser for assembly listing files from objdump

Objdump listing format example:
; main.c:10
main:
; main.c:11
    push    rbp
    mov     rbp, rsp
    1000:   e8 00 00 00 00  call    func
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from analyzer.exceptions import ParseError
from analyzer.parsers.base_parser import BaseParser
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SourceLine:
    """Source code line information"""

    file: str
    line_number: int
    code: str = ""

    def __str__(self) -> str:
        return f"{self.file}:{self.line_number}"


@dataclass
class Instruction:
    """Assembly instruction information"""

    address: int
    bytes: str
    mnemonic: str
    operands: str = ""
    source_line: Optional[SourceLine] = None

    def __str__(self) -> str:
        if self.operands:
            return f"{self.address:#x}:\t{self.mnemonic}\t{self.operands}"
        return f"{self.address:#x}:\t{self.mnemonic}"


@dataclass
class ListingEntry:
    """Combined listing entry with instruction and source info"""

    instruction: Instruction
    source_line: Optional[SourceLine] = None


class ListingParser(BaseParser):
    """
    Parser for objdump assembly listing files

    Supported formats:
    - GNU objdump -d -S -l output
    - Custom listing formats
    """

    def __init__(self, file_path: str, encoding: str = "utf-8"):
        """
        Initialize the listing parser

        Args:
            file_path: Path to the listing file
            encoding: File encoding (default: utf-8)
        """
        super().__init__(file_path, encoding)
        self.entries: List[ListingEntry] = []
        self.instructions: List[Instruction] = []
        self.source_lines: List[SourceLine] = []

        # Regex patterns
        self._source_line_pattern = re.compile(r";\s*(.+?):(\d+)\s*(?:.*)")
        self._address_pattern = re.compile(r"^\s*([0-9a-fA-F]+):\s+(.+)")
        self._instruction_pattern = re.compile(r"^\s+([0-9a-fA-F]+):\s+([0-9a-fA-F\s]+)?\s*(\w+)(?:\s+(.*))?$")
        self._label_pattern = re.compile(r"^(\w+):$")
        self._func_pattern = re.compile(r"^(\w+)\(.+\):$")

    def parse(self) -> List[ListingEntry]:
        """
        Parse the listing file

        Returns:
            List of listing entries

        Raises:
            ParseError: If parsing fails
        """
        self.validate_file_exists()

        logger.info(f"Parsing listing file: {self.file_path}")
        logger.debug(f"File size: {self.get_file_size()} bytes")

        try:
            content = self.read_text()
            lines = content.splitlines()

            current_source: Optional[SourceLine] = None

            for line_num, line in enumerate(lines, 1):
                line = line.rstrip()

                # Skip empty lines
                if not line:
                    continue

                # Check for source line reference
                source_match = self._source_line_pattern.match(line)
                if source_match:
                    file_path = source_match.group(1)
                    line_number = int(source_match.group(2))
                    current_source = SourceLine(file=file_path, line_number=line_number)
                    self.source_lines.append(current_source)
                    logger.debug(f"Line {line_num}: Source {current_source}")
                    continue

                # Check for label
                label_match = self._label_pattern.match(line)
                if label_match:
                    label_name = label_match.group(1)
                    logger.debug(f"Line {line_num}: Label '{label_name}'")
                    continue

                # Check for instruction with address
                inst_match = self._instruction_pattern.match(line)
                if inst_match:
                    address = int(inst_match.group(1), 16)
                    byte_str = inst_match.group(2) or ""
                    mnemonic = inst_match.group(3)
                    operands = inst_match.group(4) or ""

                    instruction = Instruction(
                        address=address,
                        bytes=byte_str.strip(),
                        mnemonic=mnemonic,
                        operands=operands.strip(),
                        source_line=current_source,
                    )

                    self.instructions.append(instruction)

                    entry = ListingEntry(instruction=instruction, source_line=current_source)
                    self.entries.append(entry)

                    logger.debug(f"Line {line_num}: {instruction}")

            self._data = self.entries
            logger.info(f"Parsed {len(self.entries)} listing entries")
            logger.info(f"  - Instructions: {len(self.instructions)}")
            logger.info(f"  - Source lines: {len(self.source_lines)}")

            return self.entries

        except Exception as e:
            raise ParseError(f"Failed to parse listing file: {e}")

    @property
    def num_instructions(self) -> int:
        """Get the number of instructions"""
        return len(self.instructions)

    @property
    def num_source_lines(self) -> int:
        """Get the number of source lines"""
        return len(self.source_lines)

    def get_instructions_by_address(self, start: int, end: Optional[int] = None) -> List[Instruction]:
        """
        Get instructions in an address range

        Args:
            start: Start address (inclusive)
            end: End address (inclusive), if None only return exact match

        Returns:
            List of instructions in the range
        """
        if end is None:
            return [inst for inst in self.instructions if inst.address == start]

        return [inst for inst in self.instructions if start <= inst.address <= end]

    def get_instruction_by_address(self, address: int) -> Optional[Instruction]:
        """Get a single instruction by address"""
        for inst in self.instructions:
            if inst.address == address:
                return inst
        return None

    def get_source_for_address(self, address: int) -> Optional[SourceLine]:
        """
        Get the source line for a given address

        Args:
            address: Instruction address

        Returns:
            Source line if found, None otherwise
        """
        instruction = self.get_instruction_by_address(address)
        if instruction:
            return instruction.source_line
        return None

    def get_address_range_for_source(self, file: str, line: int) -> Optional[Tuple[int, int]]:
        """
        Get the address range for a source line

        Args:
            file: Source file path
            line: Line number

        Returns:
            Tuple of (start_address, end_address) or None
        """
        instructions = [inst for inst in self.instructions
                       if inst.source_line and inst.source_line.file == file
                       and inst.source_line.line_number == line]

        if not instructions:
            return None

        start = min(inst.address for inst in instructions)
        end = max(inst.address for inst in instructions)
        return (start, end)

    def get_files(self) -> List[str]:
        """Get list of all source files referenced"""
        files = set()
        for src in self.source_lines:
            files.add(src.file)
        return sorted(files)

    def get_statistics(self) -> Dict[str, int]:
        """
        Get parsing statistics

        Returns:
            Dictionary with statistics
        """
        return {
            "total_entries": len(self.entries),
            "total_instructions": len(self.instructions),
            "total_source_lines": len(self.source_lines),
            "unique_files": len(self.get_files()),
            "min_address": min(inst.address for inst in self.instructions) if self.instructions else 0,
            "max_address": max(inst.address for inst in self.instructions) if self.instructions else 0,
        }
