"""
Minimal workflow example for VerOCode Analyzer (without external dependencies)

This example demonstrates the core workflow without DWARF parsing.
"""

import sys
import struct
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.parsers import CoverageParser, ListingParser
from analyzer.models.coverage_data import CoverageStats
from analyzer.exceptions import ParseError


def main():
    """Main example function"""
    print("=" * 70)
    print("VerOCode Analyzer - Minimal Workflow Example")
    print("=" * 70)
    print()

    # Create sample coverage data
    print("Creating sample coverage data...")
    header = struct.pack(
        "<8I",
        0x56434F56,  # magic: "VCOV"
        0x00010000,  # version: v1.0
        1,  # table_id
        1706643200,  # timestamp
        5,  # num_entries
        0,  # checksum
        0,  # reserved[0]
        0,  # reserved[1]
    )

    entries = [
        struct.pack("<4I", 0x1000, 10, 0x01, 0),  # covered
        struct.pack("<4I", 0x1004, 0, 0x01, 0),   # not covered
        struct.pack("<4I", 0x1008, 5, 0x02, 0),   # covered
        struct.pack("<4I", 0x100C, 1, 0x00, 0),   # covered
        struct.pack("<4I", 0x1010, 0, 0x04, 0),   # not covered
    ]

    coverage_data = header + b"".join(entries)
    coverage_file = Path("/tmp/sample_minimal.cov")
    coverage_file.write_bytes(coverage_data)
    print(f"✓ Created {coverage_file}")
    print()

    # Parse coverage data
    print("Parsing coverage data...")
    try:
        parser = CoverageParser(str(coverage_file))
        entries = parser.parse()

        print(f"✓ Parsed {len(entries)} entries")
        print(f"  Header: magic=0x{parser.header.magic:08X}")
        print(f"  Covered: {len(parser.covered_entries)}")
        print(f"  Uncovered: {len(parser.uncovered_entries)}")

        # Calculate statistics
        total = len(entries)
        covered = len(parser.covered_entries)
        coverage_pct = (covered * 100.0 / total) if total > 0 else 0.0

        print(f"\nCoverage Statistics:")
        print(f"  Total: {total}")
        print(f"  Covered: {covered}")
        print(f"  Coverage: {coverage_pct:.1f}%")

        # Show individual entries
        print(f"\nIndividual Entries:")
        for entry in entries:
            status = "✓" if entry.is_covered else "✗"
            print(f"  {status} 0x{entry.address:04X}: hits={entry.hit_count}, flags=0x{entry.flags:02X}")

        # Find entry by address
        print(f"\nLookup Examples:")
        entry = parser.get_entry_by_address(0x1000)
        if entry:
            print(f"  0x1000: {entry.hit_count} hits")

        entry = parser.get_entry_by_address(0xFFFF)
        if entry is None:
            print(f"  0xFFFF: not found (expected)")

    except ParseError as e:
        print(f"✗ Parse error: {e}")
        return 1

    print()
    print("=" * 70)
    print("✓ Example completed successfully!")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
