"""
MC/DC Visualization Components

Generates interactive visualizations for MC/DC coverage including:
- Heatmaps
- Decision trees
- Independence pair matrices
- Truth tables
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass

from analyzer.models.mcdc_data import (
    MCDCEntry,
    Decision,
    Condition,
    TestVector,
    DecisionCoverage,
    MCDCCoverageStats,
)
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class HeatmapData:
    """Data for MC/DC coverage heatmap"""

    decisions: List[str]  # Decision names
    conditions: List[List[str]]  # Condition names per decision
    coverage: List[List[float]]  # Coverage percentages
    independent: List[List[bool]]  # Independence pairs

    def to_echarts(self) -> Dict[str, Any]:
        """Convert to ECharts heatmap format"""
        # Build x-axis (conditions)
        all_conditions = []
        for cond_list in self.conditions:
            all_conditions.extend(cond_list)
        x_axis = list(set(all_conditions))

        # Build y-axis (decisions)
        y_axis = self.decisions

        # Build data for heatmap
        data = []
        for i, decision in enumerate(self.decisions):
            for j, cond in enumerate(self.conditions[i]):
                data.append([j, i, self.coverage[i][j]])

        return {
            "xAxis": {"type": "category", "data": x_axis},
            "yAxis": {"type": "category", "data": y_axis},
            "data": data,
            "visualMap": {
                "min": 0,
                "max": 100,
                "calculable": True,
                "orient": "horizontal",
                "left": 0,
                "top": "bottom",
                "inRange": {
                    "from": 0,
                    "to": 100,
                },
                "splitNumber": 10,
                "inRange": {
                    "from": 0,
                    "to": 100,
                },
                "text": ["MC/DC Coverage (%)"],
            },
        }


@dataclass
class DecisionTreeNode:
    """Node in a decision tree"""

    id: int
    text: str
    type: str  # "decision", "condition", "branch"
    children: List['DecisionTreeNode'] = None
    coverage: float = 0.0
    true_count: int = 0
    false_count: int = 0

    def __post_init__(self):
        if self.children is None:
            self.children = []

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "name": self.text,
            "type": self.type,
            "coverage": self.coverage,
            "true_count": self.true_count,
            "false_count": self.false_count,
            "children": [child.to_dict() for child in self.children],
        }


class MCDCVisualizer:
    """
    Generate visualizations for MC/DC coverage

    Creates:
    - Interactive heatmaps
    - Decision tree diagrams
    - Independence pair matrices
    - Truth tables
    """

    def __init__(self):
        """Initialize the MC/DC visualizer"""
        self.decisions: List[Decision] = []
        self.entries: List[MCDCEntry] = []
        self.coverage: Dict[int, DecisionCoverage] = {}

    def generate_heatmap_data(
        self,
        decisions: List[Decision],
        coverage: Dict[int, DecisionCoverage],
    ) -> HeatmapData:
        """
        Generate heatmap data for MC/DC coverage

        Args:
            decisions: List of decisions
            coverage: Decision coverage data

        Returns:
            HeatmapData ready for ECharts
        """
        decision_names = [d.text for d in decisions]
        condition_names = []
        coverage_data = []
        independent_data = []

        for decision in decisions:
            names = [c.text for c in decision.conditions]
            condition_names.append(names)

            cov = coverage.get(decision.id)
            if cov:
                cov_data = [c.coverage_percentage for c in cov.conditions]
                indep_data = [c.independent for c in cov.conditions]
            else:
                cov_data = [0.0] * decision.num_conditions
                indep_data = [False] * decision.num_conditions

            coverage_data.append(cov_data)
            independent_data.append(indep_data)

        return HeatmapData(
            decisions=decision_names,
            conditions=condition_names,
            coverage=coverage_data,
            independent=independent_data,
        )

    def generate_decision_tree(
        self,
        decision: Decision,
        coverage: Optional[DecisionCoverage] = None,
    ) -> DecisionTreeNode:
        """
        Generate decision tree structure

        Args:
            decision: Decision to visualize
            coverage: Optional coverage data

        Returns:
            Root node of decision tree
        """
        # Create root node
        root = DecisionTreeNode(
            id=decision.id,
            text=f"Decision: {decision.text}",
            type="decision",
            coverage=coverage.coverage_percentage if coverage else 0.0,
        )

        # Add condition nodes
        for i, condition in enumerate(decision.conditions):
            cov = coverage.conditions[i] if coverage else None
            coverage_pct = cov.coverage_percentage if cov else 0.0

            cond_node = DecisionTreeNode(
                id=f"{decision.id}_cond_{i}",
                text=f"{condition.text}",
                type="condition",
                coverage=coverage_pct,
                true_count=cov.true_count if cov else 0,
                false_count=cov.false_count if cov else 0,
            )
            root.children.append(cond_node)

        return root

    def generate_independence_matrix(
        self,
        decision: Decision,
        vectors: List[TestVector],
    ) -> Dict[str, Any]:
        """
        Generate independence pair matrix visualization

        Shows which condition pairs demonstrate independence

        Args:
            decision: Decision to analyze
            vectors: Test vectors

        Returns:
            Dictionary with matrix data
        """
        n = decision.num_conditions
        matrix = [[0] * n for _ in range(n)]

        # Find independence pairs
        for i, condition in enumerate(decision.conditions):
            for j in range(i + 1, n):
                # Check if pair (i, j) has independence
                has_independence = self._check_pair_independence(
                    condition, decision.conditions[j], vectors
                )
                matrix[i][j] = 1 if has_independence else 0
                matrix[j][i] = 1 if has_independence else 0  # Symmetric

        # Build condition names
        condition_names = [c.text for c in decision.conditions]

        return {
            "matrix": matrix,
            "condition_names": condition_names,
            "num_conditions": n,
            "num_pairs": sum(sum(row) for row in matrix) // 2,  # Each pair counted twice
        }

    def _check_pair_independence(
        self,
        cond1: Condition,
        cond2: Condition,
        vectors: List[TestVector],
    ) -> bool:
        """Check if two conditions have an independence pair"""
        cond1_idx = cond1.id - 1
        cond2_idx = cond2.id - 1

        for i, vec1 in enumerate(vectors):
            for j, vec2 in enumerate(vectors):
                if i >= j:
                    continue

                # Check conditions have different values
                if (vec1.condition_values[cond1_idx] !=
                    vec2.condition_values[cond1_idx] and
                    vec1.condition_values[cond2_idx] !=
                    vec2.condition_values[cond2_idx]):

                    # Check other conditions are the same
                    other_same = True
                    for k in range(len(vec1.condition_values)):
                        if k not in [cond1_idx, cond2_idx]:
                            if vec1.condition_values[k] != vec2.condition_values[k]:
                                other_same = False
                                break

                    # Check outcomes differ
                    if other_same and (vec1.decision_outcome != vec2.decision_outcome):
                        return True

        return False

    def generate_truth_table(
        self,
        decision: Decision,
        vectors: List[TestVector],
    ) -> Dict[str, Any]:
        """
        Generate truth table for decision

        Args:
            decision: Decision to analyze
            vectors: Test vectors

        Returns:
            Dictionary with truth table data
        """
        n = decision.num_conditions
        num_rows = len(vectors)

        # Headers
        headers = [f"Condition {i+1}" for i in range(n)] + ["Outcome"]

        # Build table data
        table_data = []
        for vector in vectors:
            row = []
            for val in vector.condition_values:
                row.append("T" if val.value == "true" else "F")
            row.append("T" if vector.decision_outcome.value == "true" else "F")
            table_data.append(row)

        # Calculate coverage statistics
        true_count = sum(1 for v in vectors
                       if v.decision_outcome == DecisionOutcome.TRUE)
        false_count = num_rows - true_count

        return {
            "headers": headers,
            "data": table_data,
            "num_rows": num_rows,
            "true_count": true_count,
            "false_count": false_count,
            "decision_text": decision.text,
            "num_conditions": n,
        }

    def generate_echarts_option(
        self,
        heatmap_data: HeatmapData,
    ) -> Dict[str, Any]:
        """
        Generate ECharts option configuration for heatmap

        Args:
            heatmap_data: Heatmap data

        Returns:
            ECharts option dictionary
        """
        # Convert heatmap data to ECharts format
        echarts_data = heatmap_data.to_echarts()

        return {
            "title": {
                "text": "MC/DC Coverage Heatmap",
                "left": "center",
                "textStyle": {
                    "fontSize": 16,
                },
            },
            "tooltip": {
                "position": "top",
                "formatter": "{b}: {c}%",
            },
            "grid": {
                "height": "50%",
                "right": "10%",
                "bottom": "15%",
            },
            "xAxis": echarts_data["xAxis"],
            "yAxis": echarts_data["yAxis"],
            "visualMap": echarts_data["visualMap"],
            "series": [{
                "type": "heatmap",
                "data": echarts_data["data"],
                "label": {
                    "show": True,
                },
                "emphasis": {
                    "itemStyle": {
                        "shadowBlur": 10,
                        "shadowColor": "rgba(0, 0, 0, 0.5)",
                    },
                },
                "emphasis": {
                    "itemStyle": {
                        "shadowBlur": 20,
                        "shadowColor": "rgba(0, 0, 0, 1)",
                    },
                },
            }],
            "animation": False,
        }

    def generate_html_heatmap(
        self,
        decisions: List[Decision],
        coverage: Dict[int, DecisionCoverage],
        output_path: str,
    ) -> str:
        """
        Generate standalone HTML heatmap

        Args:
            decisions: List of decisions
            coverage: Coverage data
            output_path: Path to output HTML file

        Returns:
            Generated HTML content
        """
        # Generate heatmap data
        heatmap_data = self.generate_heatmap_data(decisions, coverage)

        # Generate ECharts config
        option = self.generate_echarts_option(heatmap_data)

        # Create HTML
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>MC/DC Coverage Heatmap</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
        }}
        #chart {{
            width: 100%;
            height: 600px;
        }}
    </style>
</head>
<body>
    <h1>MC/DC Coverage Heatmap</h1>
    <div id="chart"></div>
    <script type="text/javascript">
        var chart = echarts.init(document.getElementById('chart'));
        var option = {self._dict_to_js(option)};
        chart.setOption(option);
    </script>
</body>
</html>"""

        return html

    def _dict_to_js(self, data: Dict, indent: int = 0) -> str:
        """Convert Python dict to JavaScript object (simplified)"""
        if isinstance(data, dict):
            items = []
            for key, value in data.items():
                items.append(f"{self._indent(indent)}'{key}': {self._dict_to_js(value, indent + 2)}")
            return "{\\n" + ",\\n".join(items) + "\\n" + self._indent(indent) + "}"
        elif isinstance(data, list):
            items = [self._dict_to_js(item, indent + 2) for item in data]
            return "[" + ", ".join(items) + "]"
        elif isinstance(data, str):
            return f'"{data}"'
        elif isinstance(data, (bool, int, float)):
            return str(data).lower()
        else:
            return str(data)

    def _indent(self, level: int) -> str:
        """Generate indentation string"""
        return "  " * level
