"""
Compliance Report Example for DO-178C and ISO 26262

This example demonstrates generating compliance reports and evidence packages
for safety-critical systems according to DO-178C (avionics) and ISO 26262 (automotive).
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.analyzer import MCDCAnalyzer, TestGenerator
from analyzer.models.mcdc_data import Decision, Condition, DecisionOutcome, ConditionOutcome
from analyzer.models.statistics import ProjectStatistics
from analyzer.reporters import ComplianceReporter
from analyzer.reporters.compliance_reporter import DO178C_DAL_A, DO178C_DAL_C
from analyzer.analyzer.visualizer import MCDCVisualizer
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


def create_safety_critical_code() -> str:
    """Create safety-critical code example"""
    return """
// Flight Control System - Altitude Alert
// DO-178C DAL A / ISO 26262 ASIL D

// Decision 1: Altitude warning check
bool should_alert_altitude(float altitude, float max_alt, bool override_ok, bool sensor_valid) {
    // DAL A requirement: Must have MC/DC coverage
    if ((altitude > max_alt && sensor_valid) || override_ok) {
        return true;  // Activate alert
    }
    return false;  // No alert needed
}

// Decision 2: Engine shutdown
bool should_shutdown_engine(int temp, int pressure, bool fire_detected, bool emergency) {
    // DAL C requirement: High safety impact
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
    // DAL A requirement: Critical safety function
    if ((airspeed_safe && altitude_safe && !override) || override) {
        return true;
    }
    return false;
}
"""


def create_sample_coverage_data():
    """Create sample coverage data"""
    from analyzer.models.mcdc_data import Decision, ConditionCoverage, DecisionCoverage

    # Create decisions
    decisions = [
        Decision(
            id=1,
            text="altitude > max_alt && sensor_valid || override_ok",
            conditions=[
                Condition(id=1, text="altitude > max_alt", variable="altitude_check"),
                Condition(id=2, text="sensor_valid", variable="sensor_status"),
                Condition(id=3, text="override_ok", variable="override_switch"),
            ],
            line=8,
            file="flight_control.c",
        ),
        Decision(
            id=2,
            text="(temp > 100 || pressure < 50) && !emergency",
            conditions=[
                Condition(id=1, text="temp > 100", variable="high_temp"),
                Condition(id=2, text="pressure < 50", variable="low_pressure"),
                Condition(id=3, text="!emergency", variable="emergency_status"),
            ],
            line=17,
            file="engine_control.c",
        ),
        Decision(
            id=3,
            text="airspeed_safe && altitude_safe && !override",
            conditions=[
                Condition(id=1, text="airspeed_safe", variable="airspeed"),
                Condition(id=2, text="altitude_safe", variable="altitude"),
                Condition(id=3, text="!override", variable="override"),
            ],
            line=25,
            file="landing_gear.c",
        ),
    ]

    # Create coverage data with good MC/DC coverage
    coverage_data = {
        1: DecisionCoverage(
            decision=decisions[0],
            true_count=2,
            false_count=2,
            conditions=[
                ConditionCoverage(
                    condition=decisions[0].conditions[0],
                    true_count=2,
                    false_count=2,
                    independent=True,  # Has independence pair
                ),
                ConditionCoverage(
                    condition=decisions[0].conditions[1],
                    true_count=2,
                    false_count=2,
                    independent=True,
                ),
                ConditionCoverage(
                    condition=decisions[0].conditions[2],
                    true_count=2,
                    false_count=2,
                    independent=True,
                ),
            ],
        ),
        2: DecisionCoverage(
            decision=decisions[1],
            true_count=1,
            false_count=1,
            conditions=[
                ConditionCoverage(
                    condition=decisions[1].conditions[0],
                    true_count=1,
                    false_count=1,
                    independent=True,
                ),
                ConditionCoverage(
                    condition=decisions[1].conditions[1],
                    true_count=1,
                    false_count=1,
                    independent=True,
                ),
                ConditionCoverage(
                    condition=decisions[1].conditions[2],
                    true_count=2,
                    false_count=0,
                    independent=False,  # No independence pair
                ),
            ],
        ),
        3: DecisionCoverage(
            decision=decisions[2],
            true_count=1,
            false_count=1,
            conditions=[
                ConditionCoverage(
                    condition=decisions[2].conditions[0],
                    true_count=1,
                    false_count=1,
                    independent=True,
                ),
                ConditionCoverage(
                    condition=decisions[2].conditions[1],
                    true_count=1,
                    false_count=1,
                    independent=True,
                ),
                ConditionCoverage(
                    condition=decisions[2].conditions[2],
                    true_count=2,
                    false_count=0,
                    independent=False,  # No independence pair
                ),
            ],
        ),
    }

    return decisions, coverage_data


def main():
    """Main compliance example function"""
    print("=" * 80)
    print("DO-178C / ISO 26262 Compliance Report Example")
    print("=" * 80)
    print()

    # Step 1: Create and analyze code
    print("Step 1: Analyzing safety-critical code")
    print("-" * 80)

    source_code = create_safety_critical_code()

    analyzer = MCDCAnalyzer()
    decisions = analyzer.extract_decisions_from_source(source_code, "flight_control.c")

    print(f"Found {len(decisions)} safety-critical decisions:")
    for d in decisions:
        print(f"  Decision {d.id}: {d.text}")
        print(f"    File: {d.file}:{d.line}")
        print(f"    Conditions: {d.num_conditions}")
    print()

    # Step 2: Create coverage data
    print("\nStep 2: Simulating coverage analysis")
    print("-" * 80)

    decisions, coverage_data = create_sample_coverage_data()

    for decision_id, cov in coverage_data.items():
        print(f"Decision {decision_id}: {decisions[decision_id - 1].text}")
        print(f"  Decision Coverage: {cov.decision_coverage_percentage:.1f}%")
        print(f"  MC/DC Coverage: {cov.mcdc_coverage_percentage:.1f}%")

        for cond_cov in cov.conditions:
            indep = "✓" if cond_cov.independent else "✗"
            covered = "✓" if cond_cov.is_covered else "✗"
            print(f"    {indep} {covered} {cond_cov.condition.text}: "
                  f"T={cond_cov.true_count}, F={cond_cov.false_count}")
    print()

    # Step 3: Calculate statistics
    print("\nStep 3: Calculating MC/DC statistics")
    print("-" * 80)

    analyzer.decisions = decisions
    analyzer.decision_coverage = coverage_data
    stats = analyzer.calculate_mcdc_statistics()

    print(f"Overall MC/DC Coverage: {stats.mcdc_coverage_percentage:.1f}%")
    print(f"  Independence Pairs: {stats.covered_independence_pairs}/{stats.total_conditions}")
    print(f"  Decision Coverage: {stats.decision_coverage_percentage:.1f}%")
    print(f"  Condition Coverage: {stats.condition_coverage_percentage:.1f}%")
    print()

    # Step 4: Generate test suite
    print("\nStep 4: Auto-generating test suite")
    print("-" * 80)

    test_gen = TestGenerator(source_language="C")
    test_suite = test_gen.generate_tests_for_decisions(decisions)

    print(f"Generated {len(test_suite.test_cases)} test cases")

    # Export test suite
    output_dir = Path("/tmp/verocode_tests")
    test_gen.export_test_suite(test_suite, str(output_dir))

    print(f"Test suite exported to: {output_dir}")
    print(f"  - C source files")
    print(f"  - Makefile")
    print(f"  - Test plan (TEST_PLAN.md)")
    print()

    # Step 5: Generate DO-178C DAL A compliance report
    print("\nStep 5: Generating DO-178C DAL A Compliance Report")
    print("-" * 80)

    # Create mock project statistics
    class MockProjectStats:
        def __init__(self):
            self.name = "Flight Control System"
            from analyzer.models.coverage_data import CoverageStats
            self.line_coverage = CoverageStats(total=1000, covered=950)
            self.branch_coverage = CoverageStats(total=200, covered=190)
            self.function_coverage = CoverageStats(total=50, covered=50)
            self.modules = []
            self.mcdc_stats = stats

    project_stats = MockProjectStats()

    reporter = ComplianceReporter(
        output_path="/tmp/compliance_do178c_dala.txt",
        standard=DO178C_DAL_A,
        level="DAL_A",
        data=project_stats,
    )

    reporter.generate()
    print(f"DO-178C DAL A report: /tmp/compliance_do178c_dala.txt")

    # Step 6: Generate HTML compliance report
    print("\nStep 6: Generating HTML Compliance Report")
    print("-" * 80)

    html_reporter = ComplianceReporter(
        output_path="/tmp/compliance_do178c_dala.html",
        standard=DO178C_DAL_A,
        level="DAL_A",
        data=project_stats,
    )

    html_reporter.generate()
    print(f"HTML compliance report: /tmp/compliance_do178c_dala.html")

    # Step 7: Generate MC/DC visualizations
    print("\nStep 7: Generating MC/DC Visualizations")
    print("-" * 80)

    visualizer = MCDCVisualizer()

    # Generate heatmap
    heatmap_data = visualizer.generate_heatmap_data(
        decisions=[d for d in decisions if d.id in coverage_data.keys()],
        coverage=coverage_data,
    )

    heatmap_html = visualizer.generate_html_heatmap(
        decisions=[d for d in decisions if d.id in coverage_data.keys()],
        coverage=coverage_data,
        output_path="/tmp/mcdc_heatmap.html",
    )

    print(f"MC/DC Heatmap: /tmp/mcdc_heatmap.html")

    # Print heatmap info
    print(f"\n  Heatmap Dimensions:")
    print(f"    Decisions: {len(heatmap_data.decisions)}")
    print(f"    Total Conditions: {sum(len(c) for c in heatmap_data.conditions)}")
    print()

    # Step 8: Display compliance summary
    print("\nStep 8: Compliance Summary")
    print("=" * 80)

    # Check DO-178C DAL A requirements
    dal_a_requirements = [
        "MC/DC coverage for all decisions",
        "Structural coverage analysis",
        "Complete traceability",
    ]

    print("DO-178C DAL A Requirements Status:")
    for req in dal_a_requirements:
        status = "✓ PASS" if stats.mcdc_coverage_percentage >= 100 else "✗ FAIL"
        print(f"  {status} {req}")
    print()

    # Compliance recommendation
    if stats.mcdc_coverage_percentage >= 100:
        print("✓ PROJECT MEETS DO-178C DAL A REQUIREMENTS")
    elif stats.mcdc_coverage_percentage >= 75:
        print("⚠ PROJECT PARTIALLY MEETS DO-178C DAL A REQUIREMENTS")
        print("  Recommend: Add missing independence pairs")
    else:
        print("✗ PROJECT DOES NOT MEET DO-178C DAL A REQUIREMENTS")
        print("  Action: Achieve 100% MC/DC coverage")

    print()
    print("=" * 80)
    print("Compliance Report Generation Complete")
    print("=" * 80)
    print()

    # Print generated files
    print("Generated Files:")
    print("  1. /tmp/verocode_tests/ - Auto-generated test suite")
    print("  2. /tmp/compliance_do178c_dala.txt - DO-178C DAL A text report")
    print("  3. /tmp/compliance_do178c_dala.html - DO-178C DAL A HTML report")
    print("  4. /tmp/mcdc_heatmap.html - MC/DC coverage heatmap")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
