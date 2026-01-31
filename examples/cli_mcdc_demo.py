"""
CLI MC/DC Analysis Demonstration

This script demonstrates how to use the VerOCode Analyzer CLI with MC/DC features.
It creates sample data and shows various CLI command examples.
"""

import sys
import subprocess
from pathlib import Path
import tempfile
import shutil

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.analyzer import MCDCAnalyzer, TestGenerator
from analyzer.models.mcdc_data import Decision, Condition, DecisionOutcome, ConditionOutcome


def create_sample_source_code(output_dir: Path):
    """Create sample source code file for analysis"""
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    source_code = """
// Flight Control System - Safety Critical Example
// DO-178C DAL A / ISO 26262 ASIL D

#include <stdbool.h>
#include <stdio.h>

// Decision 1: Altitude alert system
bool should_alert_altitude(float altitude, float max_alt, bool override_ok, bool sensor_valid) {
    // MC/DC required: Each condition must independently affect outcome
    if ((altitude > max_alt && sensor_valid) || override_ok) {
        return true;  // Activate alert
    }
    return false;  // No alert needed
}

// Decision 2: Engine shutdown decision
bool should_shutdown_engine(int temp, int pressure, bool fire_detected, bool emergency) {
    // High safety impact decision
    if ((temp > 100 || pressure < 50) && !emergency) {
        return false;
    }
    if (fire_detected || emergency) {
        return true;  // Immediate shutdown
    }
    return false;
}

// Decision 3: Landing gear deployment
bool can_deploy_landing_gear(bool airspeed_safe, bool altitude_safe, bool override) {
    // Critical safety function
    if ((airspeed_safe && altitude_safe && !override) || override) {
        return true;
    }
    return false;
}

int main() {
    // Test cases
    printf("Altitude alert: %d\\n", should_alert_altitude(1000, 800, false, true));
    printf("Engine shutdown: %d\\n", should_shutdown_engine(95, 60, false, false));
    printf("Landing gear: %d\\n", can_deploy_landing_gear(true, true, false));
    return 0;
}
"""

    source_file = output_dir / "flight_control.c"
    with open(source_file, 'w') as f:
        f.write(source_code)

    return source_file


def create_sample_listing_file(output_dir: Path):
    """Create sample objdump listing file"""
    listing_content = """
flight_control.o:     file format elf64-x86-64


Disassembly of section .text:

0000000000000000 <should_alert_altitude>:
   0:	55                   	push   %rbp
   1:	48 89 e5             	mov    %rsp,%rbp
   4:	f3 0f 10 4d 08       	movss  0x8(%rbp),%xmm0
   9:	f3 0f 10 45 0c       	movss  0xc(%rbp),%xmm1
   e:	0f 2f c1             	ucomiss %xmm1,%xmm0
  11:	0f 97 c0             	seta   %al
  14:	84 c0                	test   %al,%al
  16:	74 0a                	je     22 <should_alert_altitude+0x22>
  18:	8b 45 10             	mov    0x10(%rbp),%eax
  1b:	84 c0                	test   %al,%al
  1d:	74 05                	je     24 <should_alert_altitude+0x24>
  1f:	b8 01 00 00 00       	mov    $0x1,%eax
  24:	5d                   	pop    %rbp
  25:	c3                   	retq

0000000000000026 <should_shutdown_engine>:
  26:	55                   	push   %rbp
  27:	48 89 e5             	mov    %rsp,%rbp
  2a:	83 7d 08 64          	cmpl   $0x64,0x8(%rbp)
  2e:	7f 05                	jg     35 <should_shutdown_engine+0xf>
  30:	83 7d 0c 32          	cmpl   $0x32,0xc(%rbp)
  34:	7e 05                	jle    3b <should_shutdown_engine+0x15>
  36:	b8 00 00 00 00       	mov    $0x0,%eax
  3b:	5d                   	pop    %rbp
  3c:	c3                   	retq

000000000000003d <can_deploy_landing_gear>:
  3d:	55                   	push   %rbp
  3e:	48 89 e5             	mov    %rsp,%rbp
  41:	80 7d 08 00          	cmpb   $0x0,0x8(%rbp)
  45:	74 05                	je     4c <can_deploy_landing_gear+0xf>
  47:	b8 01 00 00 00       	mov    $0x1,%eax
  4c:	5d                   	pop   %rbp
  4d:	c3                   	retq

000000000000004e <main>:
  4e:	55                   	push   %rbp
  4f:	48 89 e5             	mov    %rsp,%rbp
  52:	48 83 ec 10          	sub    $0x10,%rsp
  56:	c7 45 fc 00 00 00 00 	movl   $0x0,-0x4(%rbp)
  5d:	eb 05                	jmp    64 <main+0x16>
  5f:	b8 00 00 00 00       	mov    $0x0,%eax
  64:	89 c6                	mov    %eax,%esi
  66:	48 8d 3d 00 00 00 00 	lea    0x0(%rip),%rdi        # 6d <main+0x1f>
  69:	b8 00 00 00 00       	mov    $0x0,%eax
  6e:	e8 00 00 00 00       	callq  73 <main+0x25>
  73:	5d                   	pop    %rbp
  74:	c3                   	retq
"""

    listing_file = output_dir / "listing.txt"
    with open(listing_file, 'w') as f:
        f.write(listing_content)

    return listing_file


def create_sample_coverage_data(output_dir: Path):
    """Create sample binary coverage data file"""
    import struct

    coverage_file = output_dir / "coverage.cov"

    # Create coverage data with MC/DC flag
    with open(coverage_file, 'wb') as f:
        # Header
        f.write(struct.pack('<I', 0x56434F56))  # Magic: "VCOV"
        f.write(struct.pack('<I', 1))           # Version: 1
        f.write(struct.pack('<Q', 0))           # Timestamp: 0
        f.write(struct.pack('<I', 6))           # Entry count: 6

        # Entries (address, hit_count, flags, data)
        # With MC/DC flag (0x00000010)
        entries = [
            (0x0000, 5, 0x00000010, 0),  # should_alert_altitude
            (0x0026, 3, 0x00000010, 0),  # should_shutdown_engine
            (0x003d, 4, 0x00000010, 0),  # can_deploy_landing_gear
            (0x004e, 2, 0x00000000, 0),  # main
            (0x0056, 1, 0x00000000, 0),
            (0x005d, 1, 0x00000000, 0),
        ]

        for addr, hits, flags, data in entries:
            f.write(struct.pack('<QIIII', addr, hits, flags, data, 0))

    return coverage_file


def print_section(title: str):
    """Print a section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def print_command(cmd: list, description: str):
    """Print a command with description"""
    print(f"Command: {' '.join(cmd)}")
    print(f"Description: {description}")
    print()


def main():
    """Main demo function"""
    print_section("VerOCode Analyzer CLI - MC/DC Analysis Demonstration")

    # Create temporary directory for demo files
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        output_dir = tmpdir / "verocode_demo"

        print("Creating sample files in temporary directory...")

        # Create sample files
        source_file = create_sample_source_code(output_dir)
        listing_file = create_sample_listing_file(output_dir)
        coverage_file = create_sample_coverage_data(output_dir)

        print(f"  Source: {source_file}")
        print(f"  Listing: {listing_file}")
        print(f"  Coverage: {coverage_file}")
        print()

        # Demo 1: Basic MC/DC analysis
        print_section("Demo 1: Basic MC/DC Analysis")
        cmd = [
            "verocode-analyzer",
            "--mcdc",
            str(listing_file),
            str(coverage_file),
            "-o", str(output_dir / "result.xml"),
            "-f", "xml"
        ]
        print_command(cmd, "Run MC/DC analysis and generate XML report")

        # Demo 2: MC/DC with test generation
        print_section("Demo 2: MC/DC Analysis with Test Generation")
        cmd = [
            "verocode-analyzer",
            "--mcdc",
            "--generate-tests",
            "--source-language", "C",
            str(listing_file),
            str(coverage_file),
            "-o", str(output_dir / "tests"),
        ]
        print_command(cmd, "Auto-generate C test suite for MC/DC coverage")

        # Demo 3: MC/DC with compliance report
        print_section("Demo 3: MC/DC Compliance Report (DO-178C DAL A)")
        cmd = [
            "verocode-analyzer",
            "--mcdc",
            "--compliance-report", "DO-178C-DAL-A",
            str(listing_file),
            str(coverage_file),
            "-o", str(output_dir / "compliance_do178c.txt"),
        ]
        print_command(cmd, "Generate DO-178C DAL A compliance report")

        # Demo 4: MC/DC with visualization
        print_section("Demo 4: MC/DC Visualization")
        cmd = [
            "verocode-analyzer",
            "--mcdc",
            "--visualize",
            str(listing_file),
            str(coverage_file),
            "-o", str(output_dir / "heatmap.html"),
        ]
        print_command(cmd, "Generate MC/DC coverage heatmap")

        # Demo 5: All features combined
        print_section("Demo 5: All MC/DC Features Combined")
        cmd = [
            "verocode-analyzer",
            "--mcdc",
            "--generate-tests",
            "--source-language", "C",
            "--compliance-report", "ISO-26262-ASIL-D",
            "--visualize",
            "-f", "html",
            str(listing_file),
            str(coverage_file),
            "-o", str(output_dir / "full_report"),
        ]
        print_command(cmd, "Enable all MC/DC features with ISO 26262 ASIL D compliance")

        # Demo 6: Different compliance standards
        print_section("Demo 6: Different Compliance Standards")

        standards = [
            "DO-178C-DAL-A",
            "DO-178C-DAL-C",
            "ISO-26262-ASIL-D",
            "ISO-26262-ASIL-B",
        ]

        for standard in standards:
            cmd = [
                "verocode-analyzer",
                "--mcdc",
                "--compliance-report", standard,
                str(listing_file),
                str(coverage_file),
                "-o", str(output_dir / f"compliance_{standard.replace('-', '_').lower()}.txt"),
            ]
            print(f"• {standard}")
            print(f"  Command: {' '.join(cmd)}")

        # Demo 7: Source language options
        print_section("Demo 7: Test Generation for Different Languages")

        languages = ["C", "C++", "Python"]

        for lang in languages:
            cmd = [
                "verocode-analyzer",
                "--mcdc",
                "--generate-tests",
                "--source-language", lang,
                str(listing_file),
                str(coverage_file),
                "-o", str(output_dir / f"tests_{lang.lower()}"),
            ]
            print(f"• {lang}")
            print(f"  Command: {' '.join(cmd)}")

        # Summary
        print_section("Summary")
        print("""
The VerOCode Analyzer CLI now supports comprehensive MC/DC analysis:

MC/DC Options:
  --mcdc                    Enable MC/DC analysis mode
  --generate-tests          Auto-generate MC/DC test suite
  --source-language         Language for test generation (C/C++/Python)
  --compliance-report       Generate compliance report (DO-178C/ISO-26262)
  --visualize               Generate MC/DC visualization (heatmap)

Compliance Standards:
  DO-178C-DAL-A through D   Aviation safety levels (DAL A = Catastrophic)
  ISO-26262-ASIL-A through D Automotive safety levels (ASIL D = Highest)

Output Formats:
  -f xml                    XML report format
  -f txt                    Text report format
  -f html                   HTML report format
  -f json                   JSON report format

Example Workflow:
  1. Run with --mcdc to extract decisions and analyze coverage
  2. Use --generate-tests to auto-generate test cases
  3. Run tests against your system
  4. Use --compliance-report for certification evidence
  5. Use --visualize for interactive coverage heatmaps
        """)

        print("\n" + "=" * 70)
        print("Demo complete. Files are in temporary directory.")
        print("=" * 70 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
