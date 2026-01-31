"""
Complete end-to-end workflow example for VerOCode Analyzer

This example demonstrates the full analysis workflow:
1. Create sample coverage data
2. Create sample listing file
3. Parse all inputs
4. Build mappings
5. Calculate statistics
6. Generate reports in multiple formats
"""

import sys
import struct
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.parsers import CoverageParser, ListingParser
from analyzer.analyzer import MappingBuilder, CoverageCalculator
from analyzer.reporters import XMLReporter, TXTReporter, JSONReporter, HTMLReporter
from analyzer.models.statistics import ProjectStatistics
from analyzer.exceptions import ParseError


def create_sample_coverage_file(path: str) -> None:
    """Create a sample coverage data file"""
    # Create header with multiple entries
    header = struct.pack(
        "<8I",
        0x56434F56,  # magic: "VCOV"
        0x00010000,  # version: v1.0
        1,  # table_id
        1706643200,  # timestamp
        10,  # num_entries
        0,  # checksum
        0,  # reserved[0]
        0,  # reserved[1]
    )

    # Create sample entries with various coverage patterns
    entries = [
        # main.c entries
        struct.pack("<4I", 0x1000, 10, 0x01, 0),  # branch, covered
        struct.pack("<4I", 0x1004, 0, 0x01, 0),   # branch, not covered
        struct.pack("<4I", 0x1008, 5, 0x02, 0),   # function entry, covered
        struct.pack("<4I", 0x100C, 8, 0x00, 0),   # simple, covered
        struct.pack("<4I", 0x1010, 0, 0x04, 0),   # call, not covered
        struct.pack("<4I", 0x1014, 3, 0x00, 0),   # simple, covered
        # utils.c entries
        struct.pack("<4I", 0x2000, 15, 0x02, 0),  # function entry, covered
        struct.pack("<4I", 0x2004, 15, 0x00, 0),  # simple, covered
        struct.pack("<4I", 0x2008, 2, 0x01, 0),   # branch, covered
        struct.pack("<4I", 0x200C, 0, 0x01, 0),   # branch, not covered
    ]

    data = header + b"".join(entries)
    Path(path).write_bytes(data)
    print(f"✓ Created sample coverage file: {path}")


def create_sample_listing_file(path: str) -> None:
    """Create a sample listing file"""
    listing_content = """
; main.c:5
main:
; main.c:6
    push    rbp
    mov     rbp, rsp
; main.c:7
    mov     eax, DWORD PTR [rbp-4]
    cmp     eax, 0
    jle     .L2
; main.c:8
    mov     eax, 1
    call    utils_func
.L2:
; main.c:10
    mov     eax, 0
    pop     rbp
    ret

; utils.c:3
utils_func:
; utils.c:4
    push    rbp
    mov     rbp, rsp
; utils.c:5
    mov     eax, DWORD PTR [rbp-4]
    test    eax, eax
    je      .L4
; utils.c:6
    mov     eax, 1
    jmp     .L5
.L4:
; utils.c:8
    mov     eax, 0
.L5:
; utils.c:9
    pop     rbp
    ret
"""

    Path(path).write_text(listing_content.strip())
    print(f"✓ Created sample listing file: {path}")


def main():
    """Main example function"""
    print("=" * 70)
    print("VerOCode Analyzer - Complete End-to-End Workflow Example")
    print("=" * 70)
    print()

    # Step 1: Create sample data files
    print("Step 1: Creating sample data files")
    print("-" * 70)

    coverage_file = "/tmp/sample_coverage.cov"
    listing_file = "/tmp/sample_listing.txt"

    create_sample_coverage_file(coverage_file)
    create_sample_listing_file(listing_file)
    print()

    # Step 2: Parse coverage data
    print("Step 2: Parsing coverage data")
    print("-" * 70)

    try:
        coverage_parser = CoverageParser(coverage_file)
        coverage_entries = coverage_parser.parse()

        print(f"✓ Parsed {len(coverage_entries)} coverage entries")
        print(f"  Covered: {len(coverage_parser.covered_entries)}")
        print(f"  Uncovered: {len(coverage_parser.uncovered_entries)}")
        print(f"  Coverage: {coverage_parser.covered_entries[0].is_covered}")
    except ParseError as e:
        print(f"✗ Parse error: {e}")
        return 1

    print()

    # Step 3: Parse listing file
    print("Step 3: Parsing listing file")
    print("-" * 70)

    try:
        listing_parser = ListingParser(listing_file)
        listing_entries = listing_parser.parse()

        print(f"✓ Parsed {len(listing_entries)} listing entries")
        print(f"  Instructions: {listing_parser.num_instructions}")
        print(f"  Source lines: {listing_parser.num_source_lines}")
        print(f"  Files: {', '.join(listing_parser.get_files())}")
    except ParseError as e:
        print(f"✗ Parse error: {e}")
        return 1

    print()

    # Step 4: Build source-to-object mapping
    print("Step 4: Building source-to-object mapping")
    print("-" * 70)

    mapping_builder = MappingBuilder(
        listing_parser=listing_parser,
        dwarf_parser=None,  # No DWARF info in this example
        coverage_parser=coverage_parser,
    )

    mapping = mapping_builder.build_mapping()

    print(f"✓ Built mapping:")
    print(f"  Total mappings: {len(mapping.mappings)}")
    print(f"  Unique files: {len(mapping.get_files())}")
    print(f"  Unique addresses: {mapping.get_statistics()['unique_addresses']}")
    print(f"  Coverage percentage: {mapping_builder.get_coverage_percentage():.1f}%")
    print()

    # Step 5: Calculate coverage statistics
    print("Step 5: Calculating coverage statistics")
    print("-" * 70)

    coverage_calculator = CoverageCalculator(
        mapping=mapping,
        coverage_parser=coverage_parser,
    )

    project_stats = coverage_calculator.calculate_project_statistics(
        project_name="SampleProject"
    )

    print(f"✓ Project statistics:")
    print(f"  Name: {project_stats.name}")
    print(f"  Line coverage: {project_stats.line_coverage}")
    print(f"  Branch coverage: {project_stats.branch_coverage}")
    print(f"  Function coverage: {project_stats.function_coverage}")
    print(f"  Modules: {len(project_stats.modules)}")

    for module in project_stats.modules:
        print(f"    - {module.name}: {module.line_coverage.percentage:.1f}%")

    print()

    # Step 6: Generate reports
    print("Step 6: Generating reports")
    print("-" * 70)

    report_formats = [
        ("xml", "/tmp/coverage_report.xml"),
        ("txt", "/tmp/coverage_report.txt"),
        ("json", "/tmp/coverage_report.json"),
        ("html", "/tmp/coverage_report.html"),
    ]

    for format_name, output_path in report_formats:
        try:
            if format_name == "xml":
                reporter = XMLReporter(output_path, data=project_stats)
            elif format_name == "txt":
                reporter = TXTReporter(output_path, data=project_stats)
            elif format_name == "json":
                reporter = JSONReporter(output_path, data=project_stats)
            elif format_name == "html":
                reporter = HTMLReporter(output_path, data=project_stats)

            reporter.add_metadata("project_name", "SampleProject")
            reporter.generate()

            print(f"✓ Generated {format_name.upper()} report: {output_path}")
        except Exception as e:
            print(f"✗ Failed to generate {format_name.upper()} report: {e}")

    print()
    print("=" * 70)
    print("✓ Complete workflow executed successfully!")
    print("=" * 70)
    print()
    print("Generated files:")
    print("  - Coverage data: /tmp/sample_coverage.cov")
    print("  - Listing file: /tmp/sample_listing.txt")
    print("  - XML report: /tmp/coverage_report.xml")
    print("  - TXT report: /tmp/coverage_report.txt")
    print("  - JSON report: /tmp/coverage_report.json")
    print("  - HTML report: /tmp/coverage_report.html")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
