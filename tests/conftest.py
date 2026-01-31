"""
Pytest configuration and fixtures for VerOCode Analyzer tests
"""

import os
import tempfile
from pathlib import Path
from typing import Generator

import pytest


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """
    Create a temporary directory for test files

    Yields:
        Path to temporary directory
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_coverage_data() -> bytes:
    """
    Create sample coverage data for testing

    Returns:
        Binary coverage data
    """
    import struct

    # Create header
    header = struct.pack(
        "<8I",
        0x56434F56,  # magic: "VCOV"
        0x00010000,  # version: v1.0
        1,  # table_id
        1706643200,  # timestamp
        3,  # num_entries
        0,  # checksum
        0,  # reserved[0]
        0,  # reserved[1]
    )

    # Create entries
    entry1 = struct.pack("<4I", 0x1000, 10, 0x01, 0)  # address, hit_count, flags, data
    entry2 = struct.pack("<4I", 0x1004, 0, 0x00, 0)
    entry3 = struct.pack("<4I", 0x1008, 5, 0x02, 0)

    return header + entry1 + entry2 + entry3


@pytest.fixture
def sample_listing_file(temp_dir: Path) -> Path:
    """
    Create a sample listing file for testing

    Args:
        temp_dir: Temporary directory fixture

    Returns:
        Path to sample listing file
    """
    listing_content = """
; sample.c:5
main:
; sample.c:6
    push    rbp
    mov     rbp, rsp
; sample.c:7
    mov     eax, DWORD PTR [rbp-4]
    cmp     eax, 0
    jle     .L2
; sample.c:8
    mov     eax, 1
    pop     rbp
    ret
.L2:
; sample.c:10
    mov     eax, 0
    pop     rbp
    ret
"""

    listing_file = temp_dir / "sample_listing.txt"
    listing_file.write_text(listing_content.strip())
    return listing_file


@pytest.fixture
def sample_config_file(temp_dir: Path) -> Path:
    """
    Create a sample configuration file for testing

    Args:
        temp_dir: Temporary directory fixture

    Returns:
        Path to sample config file
    """
    config_content = """
analysis:
  source_dirs:
    - ./src
  exclude_patterns:
    - "*/test/*"
  enable_branch_coverage: true

output:
  format: xml
  directory: ./coverage_output

thresholds:
  project_minimum: 80.0
"""

    config_file = temp_dir / "verocode.yml"
    config_file.write_text(config_content.strip())
    return config_file


def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "slow: Slow-running tests")
