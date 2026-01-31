"""
MC/DC (Modified Condition/Decision Coverage) Example

This example demonstrates MC/DC analysis for safety-critical systems
according to DO-178C and ISO 26262 standards.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer.analyzer import MCDCAnalyzer
from analyzer.models.mcdc_data import (
    Decision,
    Condition,
    TestVector,
    ConditionOutcome,
    DecisionOutcome,
)
from analyzer.reporters import TXTReporter


def create_sample_safety_critical_code() -> str:
    """Create sample safety-critical code with complex decisions"""
    return """
// Flight control system - altitude check
// This is a simplified example for demonstration

bool is_altitude_safe(float altitude, float max_alt, bool override, bool sensor_ok) {
    // Decision 1: Multi-condition check
    if (altitude < max_alt && sensor_ok) || override {
        return true;
    }
    return false;
}

// Engine control system
bool is_engine_safe(int temp, int pressure, bool warning, bool shutdown) {
    // Decision 2: Complex safety decision
    if ((temp < 100 && pressure > 50) || warning) && !shutdown {
        return true;
    }
    return false;
}

// Landing gear deployment
bool can_deploy_gear(bool airspeed_ok, bool altitude_ok, bool manual_override, bool gear_fail) {
    // Decision 3: Critical deployment decision
    if (airspeed_ok && altitude_ok && !gear_fail) || manual_override {
        return true;
    }
    return false;
}
"""


def main():
    """Main MC/DC example function"""
    print("=" * 80)
    print("MC/DC Coverage Analysis Example")
    print("DO-178C & ISO 26262 Compliance")
    print("=" * 80)
    print()

    # Get sample code
    source_code = create_sample_safety_critical_code()

    # Step 1: Extract decisions from source code
    print("Step 1: Extracting decisions from source code")
    print("-" * 80)

    analyzer = MCDCAnalyzer()
    decisions = analyzer.extract_decisions_from_source(source_code, "flight_control.c")

    print(f"Found {len(decisions)} decisions:\n")

    for decision in decisions:
        print(f"  Decision {decision.id}: {decision.text}")
        print(f"    Location: {decision.file}:{decision.line}")
        print(f"    Conditions: {decision.num_conditions}")
        for cond in decision.conditions:
            print(f"      - {cond}")
        print()

    # Step 2: Generate test vectors for each decision
    print("\nStep 2: Generating MC/DC test vectors")
    print("-" * 80)

    all_vectors = []

    for decision in decisions:
        print(f"\nDecision {decision.id}: {decision.text}")
        vectors = analyzer.generate_test_vectors(decision)

        print(f"  Generated {len(vectors)} test vectors:")

        for vector in vectors:
            print(f"    {vector}")
            all_vectors.append({
                "decision_id": decision.id,
                "vector": vector,
            })

    # Step 3: Verify MC/DC coverage
    print("\n\nStep 3: Verifying MC/DC coverage")
    print("-" * 80)

    for decision in decisions:
        # Generate test vectors
        vectors = analyzer.generate_test_vectors(decision)

        # Verify coverage
        entry = analyzer.verify_mcdc_coverage(decision, vectors)

        print(f"\nDecision {decision.id}: {decision.text}")
        print(f"  MC/DC Coverage: {entry.coverage_percentage:.1f}%")
        print(f"  Covered: {entry.covered}")
        print(f"  Test Vectors: {entry.num_test_vectors}")

        if entry.covered:
            print(f"  Status: ✓ MEETS MC/DC CRITERIA")
        else:
            print(f"  Status: ✗ DOES NOT MEET MC/DC CRITERIA")

            # Get detailed coverage
            details = entry.get_coverage_details()
            print(f"\n  Condition Coverage Details:")
            for cond_detail in details["condition_coverage"]:
                status = "✓" if cond_detail["covered"] else "✗"
                indep = "✓" if cond_detail["independent_pair"] else "✗"
                print(f"    {status} {indep} Condition {cond_detail['condition_id']}: "
                      f"{cond_detail['text']} - "
                      f"Independent: {cond_detail['independent_pair']}")

    # Step 4: Simulate execution and analyze coverage
    print("\n\nStep 4: Simulating test execution")
    print("-" * 80)

    for decision in decisions:
        print(f"\nDecision {decision.id}: {decision.text}")

        # Simulate execution data
        if decision.id == 1:  # (altitude < max_alt && sensor_ok) || override
            execution_data = [
                {
                    "condition_values": {
                        1: ConditionOutcome.TRUE,
                        2: ConditionOutcome.TRUE,
                        3: ConditionOutcome.FALSE,
                    },
                    "decision_outcome": DecisionOutcome.TRUE,
                },
                {
                    "condition_values": {
                        1: ConditionOutcome.FALSE,
                        2: ConditionOutcome.TRUE,
                        3: ConditionOutcome.FALSE,
                    },
                    "decision_outcome": DecisionOutcome.FALSE,
                },
                {
                    "condition_values": {
                        1: ConditionOutcome.TRUE,
                        2: ConditionOutcome.FALSE,
                        3: ConditionOutcome.FALSE,
                    },
                    "decision_outcome": DecisionOutcome.TRUE,
                },
            ]
        elif decision.id == 2:  # ((temp < 100 && pressure > 50) || warning) && !shutdown
            execution_data = [
                {
                    "condition_values": {
                        1: ConditionOutcome.TRUE,
                        2: ConditionOutcome.TRUE,
                        3: ConditionOutcome.FALSE,
                        4: ConditionOutcome.FALSE,
                    },
                    "decision_outcome": DecisionOutcome.TRUE,
                },
            ]
        else:
            execution_data = []

        if execution_data:
            coverage = analyzer.analyze_coverage_from_execution(decision, execution_data)

            print(f"  True outcomes: {coverage.true_count}")
            print(f"  False outcomes: {coverage.false_count}")
            print(f"  Decision coverage: {coverage.decision_coverage_percentage:.1f}%")
            print(f"  Condition coverage: {coverage.condition_coverage_percentage:.1f}%")
            print(f"  MC/DC coverage: {coverage.mcdc_coverage_percentage:.1f}%")

            for cond_cov in coverage.conditions:
                independent_str = "✓" if cond_cov.independent else "✗"
                covered_str = "✓" if cond_cov.is_covered else "✗"
                print(f"    {independent_str} {covered_str} {cond_cov.condition.text}: "
                      f"T={cond_cov.true_count}, F={cond_cov.false_count}")

    # Step 5: Calculate overall statistics
    print("\n\nStep 5: Overall MC/DC Statistics")
    print("-" * 80)

    stats = analyzer.calculate_mcdc_statistics()

    print(f"\nOverall MC/DC Coverage: {stats.mcdc_coverage_percentage:.1f}%")
    print(f"  ({stats.covered_independence_pairs}/{stats.total_conditions} "
          f"independence pairs covered)")
    print(f"\nDecision Coverage: {stats.decision_coverage_percentage:.1f}%")
    print(f"  ({stats.covered_decisions}/{stats.total_decisions} decisions)")
    print(f"\nCondition Coverage: {stats.condition_coverage_percentage:.1f}%")
    print(f"  ({stats.covered_conditions}/{stats.total_conditions} conditions)")

    # Step 6: Generate report
    print("\n\nStep 6: Generating MC/DC Report")
    print("-" * 80)

    # Create a simple data structure for the report
    class MockStats:
        def __init__(self):
            self.name = "Flight Control System"
            self.line_coverage = type('obj', (object,), {
                'total': 100, 'covered': 85, 'percentage': 85.0, '__str__': lambda: "85/100 (85.0%)"
            })()
            self.branch_coverage = type('obj', (object,), {
                'total': 20, 'covered': 15, 'percentage': 75.0, '__str__': lambda: "15/20 (75.0%)"
            })()
            self.function_coverage = type('obj', (object,), {
                'total': 5, 'covered': 5, 'percentage': 100.0, '__str__': lambda: "5/5 (100.0%)"
            })()
            self.modules = []
            self.mcdc_stats = stats

    mock_stats = MockStats()

    reporter = TXTReporter("/tmp/mcdc_report.txt", data=mock_stats, show_mcdc=True)
    reporter.add_metadata("project_name", "Flight Control System")
    reporter.generate()

    print("✓ MC/DC report generated: /tmp/mcdc_report.txt")

    # Step 7: Check for uncovered conditions
    print("\n\nStep 7: Coverage Analysis")
    print("-" * 80)

    uncovered = analyzer.get_uncovered_conditions()

    if uncovered:
        print(f"\nFound {len(uncovered)} uncovered conditions:")
        for decision, condition in uncovered:
            print(f"  - {condition.text} at {decision.file}:{decision.line}")

            # Get suggestions
            suggestions = analyzer.suggest_additional_tests(decision)
            if suggestions:
                print(f"    Suggestions:")
                for suggestion in suggestions:
                    print(f"      • {suggestion}")
    else:
        print("\n✓ All conditions covered!")

    print()
    print("=" * 80)
    print("MC/DC Analysis Complete")
    print("=" * 80)
    print()

    # Print DO-178C requirements
    print("DO-178C MC/DC Requirements:")
    print("-" * 80)
    print("• Each entry and exit point is invoked")
    print("• Each condition takes all possible outcomes")
    print("• Each decision takes all possible outcomes")
    print("• Each condition is shown to independently affect the decision outcome")
    print()
    print("✓ VerOCode Analyzer helps verify these requirements")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
