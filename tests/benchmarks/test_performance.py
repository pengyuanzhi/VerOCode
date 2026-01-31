"""
Performance benchmarks for VerOCode Analyzer

Uses pytest-benchmark to measure and track performance over time.
"""

import pytest
import time
from pathlib import Path
from io import StringIO
from unittest.mock import Mock, patch

from analyzer.parsers import CoverageParser, ListingParser
from analyzer.analyzer import MCDCAnalyzer, CoverageCalculator
from analyzer.reporters import XMLReporter, TXTReporter


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def large_coverage_data(tmp_path):
    """Generate large coverage dataset for benchmarking"""
    import struct

    coverage_file = tmp_path / "large_coverage.cov"

    with open(coverage_file, 'wb') as f:
        # Header
        f.write(struct.pack('<I', 0x56434F56))  # Magic
        f.write(struct.pack('<I', 1))           # Version
        f.write(struct.pack('<Q', 0))           # Timestamp
        f.write(struct.pack('<I', 10000))       # 10,000 entries

        # Entries
        for i in range(10000):
            f.write(struct.pack('<QIIII',
                0x1000 + (i * 4),  # address
                i % 100,            # hit count
                0x00000010,         # flags
                i,                  # data
                0))                 # reserved

    return str(coverage_file)


@pytest.fixture
def large_listing_file(tmp_path):
    """Generate large listing file for benchmarking"""
    listing_file = tmp_path / "large_listing.txt"

    with open(listing_file, 'w') as f:
        # Write 10,000 lines of assembly
        for i in range(10000):
            addr = 0x1000 + (i * 4)
            f.write(f"{addr:16x}:\tmov\t%eax, %ebx\n")
            f.write(f"{addr+3:16x}:\tadd\t$1, %eax\n")

            # Add source line references occasionally
            if i % 10 == 0:
                f.write(f"\t\t\t; source.c:{i}\n")

    return str(listing_file)


@pytest.fixture
def complex_decision_source():
    """Generate source code with many decisions"""
    return """
int complex_function(int a, int b, int c, int d, int e) {
    if ((a > 0 && b < 100) || (c == 5 && d > 10) || e) {
        return 1;
    }
    if ((a < 0 && b > 0) || (c != 0 && d < 5)) {
        return 2;
    }
    if ((a == 0 && b == 0) || c || d || e) {
        return 3;
    }
    return 0;
}

int another_function(int x, int y, int z) {
    if (x > 10 && y < 20 && z != 0) {
        return x + y + z;
    }
    if (x < 5 || y > 15 || z == 10) {
        return x * y * z;
    }
    return 0;
}
"""


# ============================================================================
# Parser Benchmarks
# ============================================================================

def test_coverage_parser_small(benchmark):
    """Benchmark parsing small coverage file (100 entries)"""
    import struct
    from io import BytesIO

    def parse_small():
        data = BytesIO()
        # Header
        data.write(struct.pack('<I', 0x56434F56))
        data.write(struct.pack('<I', 1))
        data.write(struct.pack('<Q', 0))
        data.write(struct.pack('<I', 100))

        # 100 entries
        for i in range(100):
            data.write(struct.pack('<QIIII', 0x1000 + i*4, i % 10, 0, 0, 0))

        data.seek(0)
        parser = CoverageParser(data)
        return parser.parse()

    result = benchmark(parse_small)
    assert len(result) == 100


def test_coverage_parser_large(benchmark, large_coverage_data):
    """Benchmark parsing large coverage file (10,000 entries)"""
    def parse_large():
        parser = CoverageParser(large_coverage_data)
        return parser.parse()

    result = benchmark(parse_large)
    assert len(result) == 10000


@pytest.mark.parametrize("size", [100, 1000, 5000, 10000])
def test_coverage_parser_scaling(benchmark, size, tmp_path):
    """Benchmark parser scaling with different file sizes"""
    import struct

    # Create coverage file with specified size
    coverage_file = tmp_path / f"coverage_{size}.cov"
    with open(coverage_file, 'wb') as f:
        f.write(struct.pack('<I', 0x56434F56))
        f.write(struct.pack('<I', 1))
        f.write(struct.pack('<Q', 0))
        f.write(struct.pack('<I', size))

        for i in range(size):
            f.write(struct.pack('<QIIII', 0x1000 + i*4, i % 100, 0, i, 0))

    def parse():
        parser = CoverageParser(str(coverage_file))
        return parser.parse()

    result = benchmark(parse)
    assert len(result) == size


# ============================================================================
# MC/DC Analyzer Benchmarks
# ============================================================================

def test_mcdc_extract_decisions_simple(benchmark, complex_decision_source):
    """Benchmark extracting simple decisions"""
    analyzer = MCDCAnalyzer()

    def extract():
        return analyzer.extract_decisions_from_source(complex_decision_source, "test.c")

    decisions = benchmark(extract)
    assert len(decisions) >= 5


def test_mcdc_extract_decisions_large(benchmark):
    """Benchmark extracting decisions from large source"""
    analyzer = MCDCAnalyzer()

    # Generate source with 100 decisions
    source = "\n".join([
        f"int func{i}(int a, int b, int c) {{ "
        f"if ((a > {i} && b < {i*2}) || c) {{ return 1; }} return 0; }}"
        for i in range(100)
    ])

    def extract():
        return analyzer.extract_decisions_from_source(source, "large.c")

    decisions = benchmark(extract)
    assert len(decisions) == 100


def test_mcdc_generate_test_vectors(benchmark):
    """Benchmark test vector generation"""
    analyzer = MCDCAnalyzer()
    from analyzer.models.mcdc_data import Decision, Condition

    # Create decision with 5 conditions
    decision = Decision(
        id=1,
        text="(A && B) || (C && D) || E",
        conditions=[
            Condition(id=1, text="A", variable="a"),
            Condition(id=2, text="B", variable="b"),
            Condition(id=3, text="C", variable="c"),
            Condition(id=4, text="D", variable="d"),
            Condition(id=5, text="E", variable="e"),
        ],
        line=10,
        file="test.c",
    )

    def generate():
        return analyzer.generate_test_vectors(decision)

    vectors = benchmark(generate)
    assert len(vectors) > 0


# ============================================================================
# Reporter Benchmarks
# ============================================================================

def test_xml_reporter_small(benchmark, tmp_path):
    """Benchmark XML report generation (small dataset)"""
    from analyzer.models.coverage_data import CoverageStats
    from analyzer.models.statistics import ProjectStatistics

    # Create mock statistics
    stats = ProjectStatistics(
        name="Test Project",
        line_coverage=CoverageStats(total=100, covered=95),
        branch_coverage=CoverageStats(total=20, covered=18),
        function_coverage=CoverageStats(total=10, covered=10),
    )

    output_file = tmp_path / "report.xml"

    def generate():
        reporter = XMLReporter(str(output_file), data=stats)
        reporter.add_metadata("test", "value")
        reporter.generate()

    benchmark(generate)
    assert output_file.exists()


def test_txt_reporter_large(benchmark, tmp_path):
    """Benchmark text report generation (large dataset)"""
    from analyzer.models.coverage_data import CoverageStats
    from analyzer.models.statistics import ProjectStatistics, ModuleStatistics

    # Create large statistics
    modules = []
    for i in range(100):
        modules.append(ModuleStatistics(
            name=f"module_{i}",
            file=f"module_{i}.c",
            line_coverage=CoverageStats(total=1000, covered=800 + i % 200),
            branch_coverage=CoverageStats(total=100, covered=80 + i % 20),
            function_coverage=CoverageStats(total=50, covered=45 + i % 10),
        ))

    stats = ProjectStatistics(
        name="Large Project",
        line_coverage=CoverageStats(total=100000, covered=90000),
        branch_coverage=CoverageStats(total=10000, covered=8500),
        function_coverage=CoverageStats(total=5000, covered=4800),
        modules=modules,
    )

    output_file = tmp_path / "report.txt"

    def generate():
        reporter = TXTReporter(str(output_file), data=stats)
        reporter.generate()

    benchmark(generate)
    assert output_file.exists()


# ============================================================================
# Integration Benchmarks
# ============================================================================

def test_full_analysis_workflow(benchmark, large_coverage_data, large_listing_file):
    """Benchmark complete analysis workflow"""
    def workflow():
        # Parse coverage
        coverage_parser = CoverageParser(large_coverage_data)
        coverage_entries = coverage_parser.parse()

        # Parse listing
        listing_parser = ListingParser(large_listing_file)
        listing_entries = listing_parser.parse()

        # Build mapping (simplified)
        mapping_size = min(len(coverage_entries), len(listing_entries))

        # Calculate coverage (simplified)
        coverage = len(coverage_entries) / 10000.0 * 100.0

        return {
            "coverage_entries": len(coverage_entries),
            "listing_entries": len(listing_entries),
            "mapping_size": mapping_size,
            "coverage": coverage,
        }

    result = benchmark(workflow)
    assert result["coverage_entries"] == 10000


def test_mcdc_analysis_workflow(benchmark):
    """Benchmark MC/DC analysis workflow"""
    from analyzer.models.mcdc_data import Decision, Condition, TestVector
    from analyzer.models.mcdc_data import ConditionOutcome, DecisionOutcome

    analyzer = MCDCAnalyzer()

    # Create source with 10 decisions
    source = "\n".join([
        f"int func{i}(int a, int b, int c) {{ "
        f"if ((a > {i} && b < {i*2}) || c) {{ return 1; }} return 0; }}"
        for i in range(10)
    ])

    def workflow():
        # Extract decisions
        decisions = analyzer.extract_decisions_from_source(source, "test.c")

        # Generate test vectors for each decision
        total_vectors = 0
        for decision in decisions:
            vectors = analyzer.generate_test_vectors(decision)
            total_vectors += len(vectors)

        # Verify MC/DC coverage
        mcdc_entries = []
        for decision in decisions:
            vectors = analyzer.generate_test_vectors(decision)
            entry = analyzer.verify_mcdc_coverage(decision, vectors)
            mcdc_entries.append(entry)

        # Calculate statistics
        stats = analyzer.calculate_mcdc_statistics()

        return {
            "decisions": len(decisions),
            "test_vectors": total_vectors,
            "coverage": stats.mcdc_coverage_percentage,
        }

    result = benchmark(workflow)
    assert result["decisions"] == 10


# ============================================================================
# Memory Benchmarks
# ============================================================================

def test_memory_usage_small(benchmark, tmp_path):
    """Benchmark memory usage for small analysis"""
    import tracemalloc

    def analyze_small():
        tracemalloc.start()

        from analyzer.parsers import CoverageParser
        import struct

        # Create small coverage file
        cov_file = tmp_path / "small.cov"
        with open(cov_file, 'wb') as f:
            f.write(struct.pack('<I', 0x56434F56))
            f.write(struct.pack('<I', 1))
            f.write(struct.pack('<Q', 0))
            f.write(struct.pack('<I', 100))
            for i in range(100):
                f.write(struct.pack('<QIIII', 0x1000 + i*4, i % 10, 0, 0, 0))

        parser = CoverageParser(str(cov_file))
        entries = parser.parse()

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        return {
            "entries": len(entries),
            "current_mb": current / 1024 / 1024,
            "peak_mb": peak / 1024 / 1024,
        }

    result = benchmark(analyze_small)
    assert result["entries"] == 100
    assert result["peak_mb"] < 10  # Should use less than 10MB


# ============================================================================
# Parallel Processing Benchmarks
# ============================================================================

def test_parallel_parsing(benchmark, tmp_path):
    """Benchmark parallel coverage parsing"""
    from concurrent.futures import ProcessPoolExecutor
    import struct

    # Create multiple coverage files
    files = []
    for i in range(4):
        cov_file = tmp_path / f"coverage_{i}.cov"
        with open(cov_file, 'wb') as f:
            f.write(struct.pack('<I', 0x56434F56))
            f.write(struct.pack('<I', 1))
            f.write(struct.pack('<Q', 0))
            f.write(struct.pack('<I', 1000))
            for j in range(1000):
                f.write(struct.pack('<QIIII', 0x1000 + j*4, j % 100, 0, i, 0))
        files.append(str(cov_file))

    def parse_parallel():
        with ProcessPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(
                lambda f: CoverageParser(f).parse(),
                files
            ))
        return sum(len(r) for r in results)

    total_entries = benchmark(parse_parallel)
    assert total_entries == 4000


# ============================================================================
# Run configuration
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--benchmark-only", "--benchmark-json=benchmark_results.json"])
