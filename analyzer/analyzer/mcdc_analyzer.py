"""
MC/DC (Modified Condition/Decision Coverage) Analyzer

This module analyzes code to determine MC/DC coverage according to
standards like DO-178C and ISO 26262.

MC/DC requires that:
1. Each decision takes every possible outcome
2. Each condition takes every possible outcome
3. Each condition is shown to independently affect the decision outcome
"""

import re
from typing import List, Dict, Optional, Set, Tuple

from analyzer.models.mcdc_data import (
    MCDCEntry,
    TestVector,
    Condition,
    Decision,
    ConditionCoverage,
    DecisionCoverage,
    MCDCCoverageStats,
    ConditionOutcome,
    DecisionOutcome,
)
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class MCDCAnalyzer:
    """
    Analyze and calculate MC/DC coverage

    Supports:
    - Decision/condition extraction from source code
    - Test vector generation
    - Independence pair verification
    - MC/DC coverage calculation
    """

    def __init__(self):
        """Initialize the MC/DC analyzer"""
        self.decisions: List[Decision] = []
        self.mcdc_entries: List[MCDCEntry] = []
        self.decision_coverage: Dict[int, DecisionCoverage] = {}

    def extract_decisions_from_source(
        self,
        source_code: str,
        file_path: str = "",
    ) -> List[Decision]:
        """
        Extract decisions from source code

        Identifies:
        - if statements
        - while loops
        - for loops
        - ternary operators
        - logical expressions (&&, ||)

        Args:
            source_code: Source code to analyze
            file_path: Path to the source file

        Returns:
            List of extracted decisions
        """
        logger.info(f"Extracting decisions from {file_path or 'source'}")

        decisions = []
        lines = source_code.splitlines()
        decision_id = 0

        for line_num, line in enumerate(lines, start=1):
            # Skip empty lines and comments
            stripped = line.strip()
            if not stripped or stripped.startswith("//") or stripped.startswith("/*"):
                continue

            # Look for decision patterns
            # Pattern 1: if (condition)
            if_match = re.search(r'\bif\s*\((.+?)\)', line)
            if if_match:
                decision_id += 1
                condition_text = if_match.group(1).strip()
                conditions = self._parse_conditions(condition_text, line_num)

                decision = Decision(
                    id=decision_id,
                    text=condition_text,
                    conditions=conditions,
                    line=line_num,
                    file=file_path,
                )
                decisions.append(decision)
                logger.debug(f"Found if decision at line {line_num}: {condition_text}")

            # Pattern 2: while (condition)
            while_match = re.search(r'\bwhile\s*\((.+?)\)', line)
            if while_match:
                decision_id += 1
                condition_text = while_match.group(1).strip()
                conditions = self._parse_conditions(condition_text, line_num)

                decision = Decision(
                    id=decision_id,
                    text=condition_text,
                    conditions=conditions,
                    line=line_num,
                    file=file_path,
                )
                decisions.append(decision)
                logger.debug(f"Found while decision at line {line_num}: {condition_text}")

            # Pattern 3: ternary operator: condition ? true_expr : false_expr
            ternary_match = re.search(r'(.+?)\s*\?\s*(.+?)\s*:\s*(.+)', line)
            if ternary_match:
                condition_text = ternary_match.group(1).strip()
                # Only treat as decision if it contains logical operators
                if "&&" in condition_text or "||" in condition_text:
                    decision_id += 1
                    conditions = self._parse_conditions(condition_text, line_num)

                    decision = Decision(
                        id=decision_id,
                        text=condition_text,
                        conditions=conditions,
                        line=line_num,
                        file=file_path,
                    )
                    decisions.append(decision)
                    logger.debug(f"Found ternary decision at line {line_num}: {condition_text}")

        self.decisions.extend(decisions)
        logger.info(f"Extracted {len(decisions)} decisions")
        return decisions

    def _parse_conditions(self, decision_text: str, line_num: int) -> List[Condition]:
        """
        Parse conditions from a decision expression

        Args:
            decision_text: Decision expression text
            line_num: Line number in source

        Returns:
            List of conditions
        """
        conditions = []
        condition_id = 0

        # Simple approach: split by && and ||
        # TODO: More sophisticated parsing for nested expressions
        parts = re.split(r'&&|\|\|', decision_text)

        for part in parts:
            part = part.strip()
            if part:
                condition_id += 1

                # Extract variable name if possible
                var_match = re.match(r'(\w+)', part)
                variable = var_match.group(1) if var_match else None

                condition = Condition(
                    id=condition_id,
                    text=part,
                    variable=variable,
                    line=line_num,
                )
                conditions.append(condition)

        return conditions

    def generate_test_vectors(
        self,
        decision: Decision,
    ) -> List[TestVector]:
        """
        Generate minimal test vectors for MC/DC coverage

        For n conditions, we need at least n+1 test vectors to satisfy MC/DC.

        Args:
            decision: Decision to generate vectors for

        Returns:
            List of test vectors
        """
        n = decision.num_conditions
        if n == 0:
            return []

        vectors = []
        vector_id = 0

        # Generate n+1 test vectors using the "unique pair" strategy
        # Each vector focuses on one condition while keeping others constant

        # Base vector: all conditions false
        base_values = [ConditionOutcome.FALSE] * n

        for i in range(n):
            # Create vector where condition i is true, others are false
            values = list(base_values)
            values[i] = ConditionOutcome.TRUE

            # For non-short-circuit evaluation, decision would be false
            # This is a simplification - real analysis would evaluate the expression
            # We assume AND for now, so decision is false unless all are true
            decision_outcome = DecisionOutcome.FALSE

            vector = TestVector(
                vector_id=vector_id,
                condition_values=values,
                decision_outcome=decision_outcome,
                description=f"Condition {i+1} true, others false",
            )
            vectors.append(vector)
            vector_id += 1

        # Final vector: all conditions true
        all_true_values = [ConditionOutcome.TRUE] * n
        final_vector = TestVector(
            vector_id=vector_id,
            condition_values=all_true_values,
            decision_outcome=DecisionOutcome.TRUE,
            description="All conditions true",
        )
        vectors.append(final_vector)

        logger.debug(f"Generated {len(vectors)} test vectors for decision {decision.id}")
        return vectors

    def verify_mcdc_coverage(
        self,
        decision: Decision,
        test_vectors: List[TestVector],
    ) -> MCDCEntry:
        """
        Verify MC/DC coverage for a decision

        Args:
            decision: Decision to verify
            test_vectors: Test vectors to check

        Returns:
            MCDCEntry with coverage information
        """
        entry = MCDCEntry(decision=decision)

        for vector in test_vectors:
            entry.add_test_vector(vector)

        logger.info(
            f"Decision {decision.id}: MC/DC coverage = {entry.coverage_percentage:.1f}%"
        )

        return entry

    def analyze_coverage_from_execution(
        self,
        decision: Decision,
        execution_data: List[Dict[str, any]],
    ) -> DecisionCoverage:
        """
        Analyze coverage from execution data

        Args:
            decision: Decision to analyze
            execution_data: List of execution records with condition values and outcomes

        Returns:
            DecisionCoverage with coverage information
        """
        condition_coverage = []

        for condition in decision.conditions:
            cov = ConditionCoverage(condition=condition)

            for record in execution_data:
                condition_values = record.get("condition_values", {})
                condition_value = condition_values.get(condition.id)

                if condition_value == ConditionOutcome.TRUE:
                    cov.true_count += 1
                elif condition_value == ConditionOutcome.FALSE:
                    cov.false_count += 1

            # Check for independence pair
            cov.independent = self._check_independence_from_data(
                condition, execution_data
            )

            condition_coverage.append(cov)

        # Count decision outcomes
        true_count = sum(1 for r in execution_data
                        if r.get("decision_outcome") == DecisionOutcome.TRUE)
        false_count = sum(1 for r in execution_data
                         if r.get("decision_outcome") == DecisionOutcome.FALSE)

        decision_cov = DecisionCoverage(
            decision=decision,
            true_count=true_count,
            false_count=false_count,
            conditions=condition_coverage,
        )

        self.decision_coverage[decision.id] = decision_cov
        return decision_cov

    def _check_independence_from_data(
        self,
        condition: Condition,
        execution_data: List[Dict[str, any]],
    ) -> bool:
        """
        Check if condition has independence pair in execution data

        Args:
            condition: Condition to check
            execution_data: Execution records

        Returns:
            True if independence pair exists
        """
        # Look for pairs of executions that satisfy independence criteria
        for i, record1 in enumerate(execution_data):
            for j, record2 in enumerate(execution_data):
                if i >= j:
                    continue

                values1 = record1.get("condition_values", {})
                values2 = record2.get("condition_values", {})

                # Check condition values differ
                if values1.get(condition.id) != values2.get(condition.id):
                    # Check decision outcomes differ
                    outcome1 = record1.get("decision_outcome")
                    outcome2 = record2.get("decision_outcome")

                    if outcome1 != outcome2:
                        # Check other conditions are the same
                        other_same = True
                        for cid in values1.keys():
                            if cid == condition.id:
                                continue
                            if values1.get(cid) != values2.get(cid):
                                other_same = False
                                break

                        if other_same:
                            return True

        return False

    def calculate_mcdc_statistics(
        self,
        decisions: Optional[List[Decision]] = None,
    ) -> MCDCCoverageStats:
        """
        Calculate overall MC/DC statistics

        Args:
            decisions: List of decisions (uses self.decisions if None)

        Returns:
            MC/DC coverage statistics
        """
        if decisions is None:
            decisions = self.decisions

        stats = MCDCCoverageStats()

        for decision in decisions:
            stats.total_decisions += 1
            stats.total_conditions += decision.num_conditions

            # Get coverage info if available
            if decision.id in self.decision_coverage:
                cov = self.decision_coverage[decision.id]

                if cov.is_covered:
                    stats.covered_decisions += 1

                for cond_cov in cov.conditions:
                    if cond_cov.is_covered:
                        stats.covered_conditions += 1
                    if cond_cov.independent and cond_cov.is_covered:
                        stats.covered_independence_pairs += 1

                stats.total_independence_pairs += decision.num_conditions

        logger.info(f"MC/DC Statistics: {stats.mcdc_coverage_percentage:.1f}%")
        return stats

    def generate_mcdc_report(self) -> Dict[str, any]:
        """
        Generate comprehensive MC/DC report

        Returns:
            Dictionary with MC/DC coverage information
        """
        stats = self.calculate_mcdc_statistics()

        report = {
            "summary": {
                "total_decisions": stats.total_decisions,
                "total_conditions": stats.total_conditions,
                "decision_coverage": f"{stats.decision_coverage_percentage:.1f}%",
                "condition_coverage": f"{stats.condition_coverage_percentage:.1f}%",
                "mcdc_coverage": f"{stats.mcdc_coverage_percentage:.1f}%",
            },
            "decisions": [],
        }

        for decision in self.decisions:
            decision_info = {
                "id": decision.id,
                "text": decision.text,
                "line": decision.line,
                "file": decision.file,
                "num_conditions": decision.num_conditions,
            }

            # Add coverage info if available
            if decision.id in self.decision_coverage:
                cov = self.decision_coverage[decision.id]
                decision_info["coverage"] = {
                    "decision": f"{cov.decision_coverage_percentage:.1f}%",
                    "condition": f"{cov.condition_coverage_percentage:.1f}%",
                    "mcdc": f"{cov.mcdc_coverage_percentage:.1f}%",
                }
                decision_info["conditions"] = [
                    {
                        "id": c.condition.id,
                        "text": c.condition.text,
                        "true_count": c.true_count,
                        "false_count": c.false_count,
                        "covered": c.is_covered,
                        "independent": c.independent,
                    }
                    for c in cov.conditions
                ]

            report["decisions"].append(decision_info)

        return report

    def get_uncovered_conditions(self) -> List[Tuple[Decision, Condition]]:
        """
        Get list of conditions not covered by independence pairs

        Returns:
            List of (decision, condition) tuples
        """
        uncovered = []

        for decision in self.decisions:
            if decision.id in self.decision_coverage:
                cov = self.decision_coverage[decision.id]
                for cond_cov in cov.conditions:
                    if not cond_cov.independent or not cond_cov.is_covered:
                        uncovered.append((decision, cond_cov.condition))

        return uncovered

    def suggest_additional_tests(
        self,
        decision: Decision,
    ) -> List[str]:
        """
        Suggest additional test cases to achieve MC/DC coverage

        Args:
            decision: Decision to analyze

        Returns:
            List of test case suggestions
        """
        suggestions = []

        if decision.id in self.decision_coverage:
            cov = self.decision_coverage[decision.id]

            for cond_cov in cov.conditions:
                if not cond_cov.is_covered:
                    if cond_cov.true_count == 0:
                        suggestions.append(
                            f"Create test where {cond_cov.condition.text} is TRUE"
                        )
                    if cond_cov.false_count == 0:
                        suggestions.append(
                            f"Create test where {cond_cov.condition.text} is FALSE"
                        )

                if cond_cov.is_covered and not cond_cov.independent:
                    suggestions.append(
                        f"Create independence pair for {cond_cov.condition.text}"
                    )

        return suggestions
