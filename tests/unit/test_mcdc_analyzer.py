"""
Unit tests for MC/DC analyzer
"""

import pytest

from analyzer.analyzer import MCDCAnalyzer
from analyzer.models.mcdc_data import (
    Decision,
    Condition,
    TestVector,
    ConditionOutcome,
    DecisionOutcome,
    MCDCEntry,
    MCDCCoverageStats,
)


@pytest.mark.unit
def test_extract_simple_decision():
    """Test extracting a simple decision from source code"""
    analyzer = MCDCAnalyzer()

    source = """
    int x = 5;
    if (x > 0 && x < 10) {
        return 1;
    }
    """

    decisions = analyzer.extract_decisions_from_source(source, "test.c")

    assert len(decisions) == 1
    assert "x > 0 && x < 10" in decisions[0].text
    assert decisions[0].num_conditions == 2


@pytest.mark.unit
def test_extract_multiple_decisions():
    """Test extracting multiple decisions"""
    analyzer = MCDCAnalyzer()

    source = """
    int x = 5;
    if (x > 0 && x < 10) {
        return 1;
    }
    if (y > 0 || y < 100) {
        return 2;
    }
    """

    decisions = analyzer.extract_decisions_from_source(source, "test.c")

    assert len(decisions) >= 2


@pytest.mark.unit
def test_parse_conditions():
    """Test parsing conditions from decision"""
    analyzer = MCDCAnalyzer()

    decision_text = "A && B && C"
    conditions = analyzer._parse_conditions(decision_text, 10)

    assert len(conditions) == 3
    assert conditions[0].text == "A"
    assert conditions[1].text == "B"
    assert conditions[2].text == "C"


@pytest.mark.unit
def test_generate_test_vectors():
    """Test generating MC/DC test vectors"""
    analyzer = MCDCAnalyzer()

    decision = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A"),
            Condition(id=2, text="B"),
        ],
    )

    vectors = analyzer.generate_test_vectors(decision)

    # For 2 conditions, need 3 vectors
    assert len(vectors) == 3

    # Check first vector: A=true, B=false
    assert vectors[0].condition_values[0] == ConditionOutcome.TRUE
    assert vectors[0].condition_values[1] == ConditionOutcome.FALSE

    # Check last vector: all true
    assert vectors[2].condition_values[0] == ConditionOutcome.TRUE
    assert vectors[2].condition_values[1] == ConditionOutcome.TRUE


@pytest.mark.unit
def test_verify_mcdc_coverage_full():
    """Test MC/DC verification with full coverage"""
    analyzer = MCDCAnalyzer()

    decision = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A"),
            Condition(id=2, text="B"),
        ],
    )

    # Create test vectors with full coverage
    vectors = [
        TestVector(0, [ConditionOutcome.TRUE, ConditionOutcome.FALSE], DecisionOutcome.FALSE),
        TestVector(1, [ConditionOutcome.FALSE, ConditionOutcome.TRUE], DecisionOutcome.FALSE),
        TestVector(2, [ConditionOutcome.TRUE, ConditionOutcome.TRUE], DecisionOutcome.TRUE),
    ]

    entry = analyzer.verify_mcdc_coverage(decision, vectors)

    assert entry.covered == True
    assert entry.coverage_percentage == 100.0


@pytest.mark.unit
def test_verify_mcdc_coverage_partial():
    """Test MC/DC verification with partial coverage"""
    analyzer = MCDCAnalyzer()

    decision = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A"),
            Condition(id=2, text="B"),
        ],
    )

    # Create test vectors with only one independence pair
    vectors = [
        TestVector(0, [ConditionOutcome.TRUE, ConditionOutcome.FALSE], DecisionOutcome.FALSE),
        TestVector(1, [ConditionOutcome.TRUE, ConditionOutcome.TRUE], DecisionOutcome.TRUE),
    ]

    entry = analyzer.verify_mcdc_coverage(decision, vectors)

    assert entry.covered == False
    assert entry.coverage_percentage == 50.0


@pytest.mark.unit
def test_analyze_coverage_from_execution():
    """Test analyzing coverage from execution data"""
    analyzer = MCDCAnalyzer()

    decision = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A", variable="x"),
            Condition(id=2, text="B", variable="y"),
        ],
    )

    # Simulate execution data
    execution_data = [
        {
            "condition_values": {1: ConditionOutcome.TRUE, 2: ConditionOutcome.TRUE},
            "decision_outcome": DecisionOutcome.TRUE,
        },
        {
            "condition_values": {1: ConditionOutcome.FALSE, 2: ConditionOutcome.TRUE},
            "decision_outcome": DecisionOutcome.FALSE,
        },
        {
            "condition_values": {1: ConditionOutcome.TRUE, 2: ConditionOutcome.FALSE},
            "decision_outcome": DecisionOutcome.FALSE,
        },
    ]

    coverage = analyzer.analyze_coverage_from_execution(decision, execution_data)

    assert coverage.true_count == 1
    assert coverage.false_count == 2
    assert coverage.decision_coverage_percentage > 0
    assert len(coverage.conditions) == 2


@pytest.mark.unit
def test_calculate_mcdc_statistics():
    """Test calculating MC/DC statistics"""
    analyzer = MCDCAnalyzer()

    # Create test decisions
    decision1 = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A"),
            Condition(id=2, text="B"),
        ],
    )

    decision2 = Decision(
        id=2,
        text="C || D",
        conditions=[
            Condition(id=3, text="C"),
            Condition(id=4, text="D"),
        ],
    )

    analyzer.decisions = [decision1, decision2]

    # Add coverage data
    from analyzer.models.mcdc_data import ConditionCoverage, DecisionCoverage

    cov1 = DecisionCoverage(
        decision=decision1,
        true_count=2,
        false_count=2,
        conditions=[
            ConditionCoverage(
                condition=decision1.conditions[0],
                true_count=2,
                false_count=2,
                independent=True,
            ),
            ConditionCoverage(
                condition=decision1.conditions[1],
                true_count=2,
                false_count=2,
                independent=True,
            ),
        ],
    )

    cov2 = DecisionCoverage(
        decision=decision2,
        true_count=1,
        false_count=0,
        conditions=[
            ConditionCoverage(
                condition=decision2.conditions[0],
                true_count=1,
                false_count=0,
                independent=False,
            ),
            ConditionCoverage(
                condition=decision2.conditions[1],
                true_count=1,
                false_count=0,
                independent=False,
            ),
        ],
    )

    analyzer.decision_coverage = {
        1: cov1,
        2: cov2,
    }

    stats = analyzer.calculate_mcdc_statistics()

    assert stats.total_decisions == 2
    assert stats.total_conditions == 4
    assert stats.covered_decisions == 1  # Only decision1 is fully covered
    assert stats.mcdc_coverage_percentage == 50.0  # 2 out of 4 conditions


@pytest.mark.unit
def test_get_uncovered_conditions():
    """Test getting uncovered conditions"""
    analyzer = MCDCAnalyzer()

    decision = Decision(
        id=1,
        text="A && B",
        conditions=[
            Condition(id=1, text="A"),
            Condition(id=2, text="B"),
        ],
    )

    analyzer.decisions = [decision]

    # Add partial coverage
    from analyzer.models.mcdc_data import ConditionCoverage, DecisionCoverage

    cov = DecisionCoverage(
        decision=decision,
        true_count=1,
        false_count=1,
        conditions=[
            ConditionCoverage(
                condition=decision.conditions[0],
                true_count=2,
                false_count=0,
                independent=False,
            ),
            ConditionCoverage(
                condition=decision.conditions[1],
                true_count=2,
                false_count=2,
                independent=True,
            ),
        ],
    )

    analyzer.decision_coverage = {1: cov}

    uncovered = analyzer.get_uncovered_conditions()

    # Should return condition A (not independent)
    assert len(uncovered) == 1
    assert uncovered[0][1].id == 1
