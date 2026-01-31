"""
MC/DC (Modified Condition/Decision Coverage) data models

MC/DC is a code coverage criterion that requires:
1. Each entry and exit point is invoked
2. Each condition takes all possible outcomes
3. Each decision takes all possible outcomes
4. Each condition in a decision is shown to independently affect the decision's outcome
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple
from enum import Enum


class ConditionOutcome(Enum):
    """Possible outcomes for a condition"""
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class DecisionOutcome(Enum):
    """Possible outcomes for a decision"""
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


@dataclass
class TestVector:
    """
    MC/DC test vector - represents a single test case

    A test vector shows the values of all conditions and the final decision outcome
    """

    vector_id: int
    condition_values: List[ConditionOutcome]  # Value of each condition
    decision_outcome: DecisionOutcome  # Final decision result
    description: str = ""

    @property
    def num_conditions(self) -> int:
        """Get number of conditions in this vector"""
        return len(self.condition_values)

    def __str__(self) -> str:
        values_str = ", ".join(c.value for c in self.condition_values)
        return f"Vector {self.vector_id}: [{values_str}] => {self.decision_outcome.value}"

    def to_tuple(self) -> Tuple:
        """Convert to tuple for hashing/comparison"""
        return tuple(c.value for c in self.condition_values) + (self.decision_outcome.value,)


@dataclass
class Condition:
    """
    A single condition in a decision

    A condition is a Boolean expression that cannot be broken down into
    smaller Boolean expressions.
    """

    id: int
    text: str  # Source code text
    variable: Optional[str] = None  # Variable name (if applicable)
    line: int = 0  # Source line number
    column: int = 0  # Source column

    def __str__(self) -> str:
        if self.variable:
            return f"Condition {self.id}: {self.variable} ({self.text})"
        return f"Condition {self.id}: {self.text}"

    def __hash__(self) -> int:
        return hash((self.id, self.text, self.line))


@dataclass
class Decision:
    """
    A decision is a Boolean expression composed of conditions

    Example: (A && B) || (C && D)
    """

    id: int
    text: str  # Full decision text
    conditions: List[Condition]  # Conditions in the decision
    line: int = 0  # Source line number
    file: str = ""  # Source file

    @property
    def num_conditions(self) -> int:
        """Get number of conditions"""
        return len(self.conditions)

    def __str__(self) -> str:
        return f"Decision {self.id}: {self.text} ({self.num_conditions} conditions)"


@dataclass
class MCDCEntry:
    """
    MC/DC coverage entry for a single decision

    Contains all information needed to verify MC/DC coverage
    """

    decision: Decision
    test_vectors: List[TestVector] = field(default_factory=list)
    covered: bool = False
    coverage_percentage: float = 0.0

    @property
    def num_conditions(self) -> int:
        """Get number of conditions in the decision"""
        return self.decision.num_conditions

    @property
    def num_test_vectors(self) -> int:
        """Get number of test vectors"""
        return len(self.test_vectors)

    def add_test_vector(self, vector: TestVector) -> None:
        """Add a test vector"""
        self.test_vectors.append(vector)
        self._recalculate_coverage()

    def _recalculate_coverage(self) -> None:
        """Recalculate MC/DC coverage percentage"""
        if self.num_conditions == 0:
            self.coverage_percentage = 100.0
            return

        # Count conditions with independence pairs
        covered_conditions = 0

        for i, condition in enumerate(self.decision.conditions):
            if self._has_independence_pair(i):
                covered_conditions += 1

        self.coverage_percentage = (covered_conditions * 100.0) / self.num_conditions
        self.covered = self.coverage_percentage >= 100.0

    def _has_independence_pair(self, condition_index: int) -> bool:
        """
        Check if a condition has an independence pair

        An independence pair consists of two test vectors that:
        1. Have the same values for all other conditions
        2. Have different values for this condition
        3. Produce different decision outcomes

        This demonstrates that the condition independently affects the decision.
        """
        if len(self.test_vectors) < 2:
            return False

        # Look for pairs of vectors that satisfy independence criteria
        for i, vec1 in enumerate(self.test_vectors):
            for j, vec2 in enumerate(self.test_vectors):
                if i >= j:
                    continue

                # Check condition values differ at target index
                if (vec1.condition_values[condition_index] !=
                    vec2.condition_values[condition_index]):

                    # Check all other conditions are the same
                    other_same = True
                    for k in range(len(vec1.condition_values)):
                        if k == condition_index:
                            continue
                        if vec1.condition_values[k] != vec2.condition_values[k]:
                            other_same = False
                            break

                    # Check decision outcomes differ
                    outcomes_differ = (vec1.decision_outcome != vec2.decision_outcome)

                    if other_same and outcomes_differ:
                        return True

        return False

    def get_coverage_details(self) -> Dict[str, any]:
        """Get detailed coverage information"""
        condition_coverage = []

        for i, condition in enumerate(self.decision.conditions):
            has_pair = self._has_independence_pair(i)
            condition_coverage.append({
                "condition_id": condition.id,
                "text": condition.text,
                "independent_pair": has_pair,
                "covered": has_pair,
            })

        return {
            "decision_id": self.decision.id,
            "text": self.decision.text,
            "num_conditions": self.num_conditions,
            "num_test_vectors": self.num_test_vectors,
            "coverage_percentage": self.coverage_percentage,
            "covered": self.covered,
            "condition_coverage": condition_coverage,
        }


@dataclass
class ConditionCoverage:
    """Coverage information for a single condition"""

    condition: Condition
    true_count: int = 0
    false_count: int = 0
    independent: bool = False  # Has independence pair

    @property
    def total_count(self) -> int:
        """Total evaluation count"""
        return self.true_count + self.false_count

    @property
    def is_covered(self) -> bool:
        """Check if condition has both true and false outcomes"""
        return self.true_count > 0 and self.false_count > 0

    @property
    def coverage_percentage(self) -> float:
        """Get coverage percentage"""
        if self.total_count == 0:
            return 0.0

        # Covered if both true and false
        if self.true_count > 0 and self.false_count > 0:
            return 100.0
        elif self.true_count > 0 or self.false_count > 0:
            return 50.0
        else:
            return 0.0

    def __str__(self) -> str:
        return f"{self.condition.text}: T={self.true_count}, F={self.false_count}, " \
               f"Covered={self.is_covered}, Independent={self.independent}"


@dataclass
class DecisionCoverage:
    """Coverage information for a decision"""

    decision: Decision
    true_count: int = 0
    false_count: int = 0
    conditions: List[ConditionCoverage] = field(default_factory=list)

    @property
    def is_covered(self) -> bool:
        """Check if decision has both true and false outcomes"""
        return self.true_count > 0 and self.false_count > 0

    @property
    def decision_coverage_percentage(self) -> float:
        """Decision coverage percentage"""
        if self.true_count > 0 and self.false_count > 0:
            return 100.0
        elif self.true_count > 0 or self.false_count > 0:
            return 50.0
        else:
            return 0.0

    @property
    def condition_coverage_percentage(self) -> float:
        """Average condition coverage percentage"""
        if not self.conditions:
            return 100.0

        total = sum(cov.total_count for cov in self.conditions)
        if total == 0:
            return 0.0

        covered = sum(1 for cov in self.conditions if cov.is_covered)
        return (covered * 100.0) / len(self.conditions)

    @property
    def mcdc_coverage_percentage(self) -> float:
        """
        MC/DC coverage percentage

        Requires:
        1. All conditions have independence pairs
        2. All conditions take both true and false values
        """
        if not self.conditions:
            return 100.0

        independent_count = sum(1 for cov in self.conditions if cov.independent and cov.is_covered)
        return (independent_count * 100.0) / len(self.conditions)

    def get_condition_coverage(self, condition_id: int) -> Optional[ConditionCoverage]:
        """Get coverage for a specific condition"""
        for cov in self.conditions:
            if cov.condition.id == condition_id:
                return cov
        return None

    def __str__(self) -> str:
        return (f"Decision '{self.decision.text}': "
                f"Decision={self.decision_coverage_percentage:.1f}%, "
                f"Condition={self.condition_coverage_percentage:.1f}%, "
                f"MC/DC={self.mcdc_coverage_percentage:.1f}%")


@dataclass
class MCDCCoverageStats:
    """
    Overall MC/DC coverage statistics

    Aggregates coverage at project/module/file level
    """

    total_decisions: int = 0
    covered_decisions: int = 0
    total_conditions: int = 0
    covered_conditions: int = 0
    total_independence_pairs: int = 0
    covered_independence_pairs: int = 0

    @property
    def decision_coverage_percentage(self) -> float:
        """Decision coverage percentage"""
        if self.total_decisions == 0:
            return 100.0
        return (self.covered_decisions * 100.0) / self.total_decisions

    @property
    def condition_coverage_percentage(self) -> float:
        """Condition coverage percentage"""
        if self.total_conditions == 0:
            return 100.0
        return (self.covered_conditions * 100.0) / self.total_conditions

    @property
    def mcdc_coverage_percentage(self) -> float:
        """MC/DC coverage percentage"""
        if self.total_conditions == 0:
            return 100.0
        return (self.covered_independence_pairs * 100.0) / self.total_conditions

    def merge(self, other: 'MCDCCoverageStats') -> 'MCDCCoverageStats':
        """Merge two statistics objects"""
        return MCDCCoverageStats(
            total_decisions=self.total_decisions + other.total_decisions,
            covered_decisions=self.covered_decisions + other.covered_decisions,
            total_conditions=self.total_conditions + other.total_conditions,
            covered_conditions=self.covered_conditions + other.covered_conditions,
            total_independence_pairs=self.total_independence_pairs + other.total_independence_pairs,
            covered_independence_pairs=self.covered_independence_pairs + other.covered_independence_pairs,
        )

    def __str__(self) -> str:
        return (f"MC/DC Coverage: {self.mcdc_coverage_percentage:.1f}% "
                f"({self.covered_independence_pairs}/{self.total_conditions} independence pairs)\n"
                f"  Decision Coverage: {self.decision_coverage_percentage:.1f}% "
                f"({self.covered_decisions}/{self.total_decisions})\n"
                f"  Condition Coverage: {self.condition_coverage_percentage:.1f}% "
                f"({self.covered_conditions}/{self.total_conditions})")
