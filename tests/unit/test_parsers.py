"""
Unit tests for coverage parser
"""

import pytest
from analyzer.parsers import CoverageParser, CoverageTableHeader, CoverageEntry


@pytest.mark.unit
def test_parse_valid_header(sample_coverage_data, temp_dir):
    """Test parsing valid coverage data header"""
    # Create test file
    cov_file = temp_dir / "test.cov"
    cov_file.write_bytes(sample_coverage_data)

    # Parse
    parser = CoverageParser(str(cov_file))
    parser.parse()

    # Verify header
    assert parser.header is not None
    assert parser.header.magic == 0x56434F56
    assert parser.header.version == 0x00010000
    assert parser.header.table_id == 1
    assert parser.header.num_entries == 3


@pytest.mark.unit
def test_parse_coverage_entries(sample_coverage_data, temp_dir):
    """Test parsing coverage entries"""
    # Create test file
    cov_file = temp_dir / "test.cov"
    cov_file.write_bytes(sample_coverage_data)

    # Parse
    parser = CoverageParser(str(cov_file))
    entries = parser.parse()

    # Verify entries
    assert len(entries) == 3
    assert entries[0].address == 0x1000
    assert entries[0].hit_count == 10
    assert entries[0].flags == 0x01

    assert entries[1].address == 0x1004
    assert entries[1].hit_count == 0

    assert entries[2].address == 0x1008
    assert entries[2].hit_count == 5
    assert entries[2].flags == 0x02


@pytest.mark.unit
def test_entry_coverage_check():
    """Test entry coverage status"""
    # Covered entry
    entry = CoverageEntry(address=0x1000, hit_count=10, flags=0, data=0)
    assert entry.is_covered is True

    # Uncovered entry
    entry = CoverageEntry(address=0x1000, hit_count=0, flags=0, data=0)
    assert entry.is_covered is False


@pytest.mark.unit
def test_entry_flags():
    """Test entry flag properties"""
    # Branch entry
    entry = CoverageEntry(address=0x1000, hit_count=1, flags=0x01, data=0)
    assert entry.is_branch is True

    # Function entry
    entry = CoverageEntry(address=0x1000, hit_count=1, flags=0x02, data=0)
    assert entry.is_function is True

    # Call entry
    entry = CoverageEntry(address=0x1000, hit_count=1, flags=0x04, data=0)
    assert entry.is_call is True

    # Condition entry
    entry = CoverageEntry(address=0x1000, hit_count=1, flags=0x08, data=0)
    assert entry.is_condition is True


@pytest.mark.unit
def test_get_entry_by_address(sample_coverage_data, temp_dir):
    """Test finding entry by address"""
    # Create test file
    cov_file = temp_dir / "test.cov"
    cov_file.write_bytes(sample_coverage_data)

    # Parse
    parser = CoverageParser(str(cov_file))
    parser.parse()

    # Find existing entry
    entry = parser.get_entry_by_address(0x1000)
    assert entry is not None
    assert entry.hit_count == 10

    # Find non-existing entry
    entry = parser.get_entry_by_address(0xFFFF)
    assert entry is None


@pytest.mark.unit
def test_covered_uncovered_entries(sample_coverage_data, temp_dir):
    """Test getting covered/uncovered entries"""
    # Create test file
    cov_file = temp_dir / "test.cov"
    cov_file.write_bytes(sample_coverage_data)

    # Parse
    parser = CoverageParser(str(cov_file))
    parser.parse()

    covered = parser.covered_entries
    uncovered = parser.uncovered_entries

    assert len(covered) == 2  # entries with hit_count > 0
    assert len(uncovered) == 1  # entry with hit_count = 0
