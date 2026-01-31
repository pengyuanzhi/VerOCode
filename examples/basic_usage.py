"""
Basic usage example for VerOCode Analyzer

This example demonstrates how to use the coverage parser and XML reporter.
"""

import sys
import struct
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.parsers import CoverageParser, CoverageEntry
from analyzer.reporters import XMLReporter
from analyzer.exceptions import ParseError


def create_sample_coverage_file(path: str) -> None:
    """Create a sample coverage data file for testing"""
    # Create header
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

    # Create sample entries
    entries = [
        struct.pack("<4I", 0x1000, 10, 0x01, 0),  # branch, covered
        struct.pack("<4I", 0x1004, 0, 0x01, 0),   # branch, not covered
        struct.pack("<4I", 0x1008, 5, 0x02, 0),   # function, covered
        struct.pack("<4I", 0x100C, 1, 0x00, 0),   # simple, covered
        struct.pack("<4I", 0x1010, 0, 0x04, 0),   # call, not covered
    ]

    data = header + b"".join(entries)
    Path(path).write_bytes(data)
    print(f"✓ Created sample coverage file: {path}")


def main():
    """Main example function"""
    print("VerOCode Analyzer - Basic Usage Example")
    print("=" * 50)

    # Step 1: Create sample coverage data
    sample_file = "/tmp/sample_coverage.cov"
    create_sample_coverage_file(sample_file)

    # Step 2: Parse coverage data
    print("\n1. Parsing coverage data...")
    try:
        parser = CoverageParser(sample_file)
        entries = parser.parse()

        print(f"✓ Parsed {len(entries)} coverage entries")
        print(f"  - Header: magic=0x{parser.header.magic:08X}, "
              f"version=0x{parser.header.version:08X}")

    except ParseError as e:
        print(f"✗ Parse error: {e}")
        return 1

    # Step 3: Display coverage statistics
    print("\n2. Coverage statistics:")
    covered = len(parser.covered_entries)
    uncovered = len(parser.uncovered_entries)
    total = len(entries)
    coverage_pct = (covered * 100.0 / total) if total > 0 else 0.0

    print(f"  - Total entries: {total}")
    print(f"  - Covered: {covered}")
    print(f"  - Uncovered: {uncovered}")
    print(f"  - Coverage: {coverage_pct:.1f}%")

    # Step 4: Display individual entries
    print("\n3. Coverage entries:")
    for entry in entries:
        status = "✓" if entry.is_covered else "✗"
        flags = []
        if entry.is_branch:
            flags.append("branch")
        if entry.is_function:
            flags.append("function")
        if entry.is_call:
            flags.append("call")

        flag_str = ", ".join(flags) if flags else "simple"
        print(f"  {status} 0x{entry.address:04X}: "
              f"hits={entry.hit_count}, flags={flag_str}")

    # Step 5: Generate XML report (placeholder)
    print("\n4. Generating XML report...")
    try:
        reporter = XMLReporter("/tmp/coverage_report.xml")
        reporter.generate()
        print("✓ XML report generated: /tmp/coverage_report.xml")
    except Exception as e:
        print(f"✗ Report generation error: {e}")

    print("\n" + "=" * 50)
    print("Example completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
