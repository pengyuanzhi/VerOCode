"""
Compliance Report Generator for DO-178C and ISO 26262

Generates certification evidence packages and compliance reports
for safety-critical systems.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
import json

from analyzer.reporters.base_reporter import BaseReporter
from analyzer.models.mcdc_data import MCDCCoverageStats, DecisionCoverage
from analyzer.models.statistics import ProjectStatistics
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ComplianceStandard:
    """Compliance standard information"""
    name: str
    version: str
    organization: str
    requirements: List[str] = field(default_factory=list)


# DO-178C standards
DO178C_DAL_A = ComplianceStandard(
    name="DO-178C",
    version="ED-12C / 31.12.2011",
    organization="RTCA / EUROCAE",
    requirements=[
        "DAL A: Catastrophic - Failure prevents continued safe flight and landing",
        "MC/DC coverage required for all decisions",
        "Structural coverage analysis required",
        "Complete traceability between requirements and code",
        "Verification of all safety requirements",
    ],
)

DO178C_DAL_B = ComplianceStandard(
    name="DO-178C",
    version="ED-12C / 31.12.2011",
    organization="RTCA / EUROCAE",
    requirements=[
        "DAL B: Hazardous - Failure reduces safety margin",
        "MC/DC coverage required for all decisions",
        "Structural coverage analysis required",
    ],
)

DO178C_DAL_C = ComplianceStandard(
    name="DO-178C",
    version="ED-12C / 31.12.2011",
    organization="RTCA / EUROCAE",
    requirements=[
        "DAL C: Major - Failure significantly reduces safety margin",
        "MC/DC coverage recommended for critical decisions",
    ],
)

DO178C_DAL_D = ComplianceStandard(
    name="DO-178C",
    version="ED-12C / 31.12.2011",
    organization="RTCA / EUROCAE",
    requirements=[
        "DAL D: Minor - Failure slightly reduces safety margin",
        "Decision coverage required",
    ],
)

# ISO 26262 standards
ISO26262_ASIL_A = ComplianceStandard(
    name="ISO 26262",
    version="2018",
    organization="ISO",
    requirements=[
        "ASIL A:QM - Automotive Safety Integrity Level A",
        "Structural coverage analysis required",
        "Verification and validation required",
    ],
)

ISO26262_ASIL_B = ComplianceStandard(
    name="ISO 26262",
    version="2018",
    organization="ISO",
    requirements=[
        "ASIL B: PRM - High impact on safety",
        "High coverage requirements",
    ],
)

ISO26262_ASIL_C = ComplianceStandard(
    name="ISO 26262",
    version="2018",
    organization="ISO",
    requirements=[
        "ASIL C: PM - Medium impact on safety",
        "Moderate coverage requirements",
    ],
)

ISO26262_ASIL_D = ComplianceStandard(
    name="ISO 26262",
    version="2018",
    organization="ISO",
    requirements=[
        "ASIL D: CM - Low impact on safety",
        "Basic coverage requirements",
    ],
)


@dataclass
class EvidencePackage:
    """
    Evidence package for compliance certification

    Contains all documentation and artifacts needed for certification.
    """

    project_name: str
    standard: ComplianceStandard
    level: str  # DAL A/B/C/D or ASIL A/B/C/D
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    version: str = "1.0"

    # Evidence items
    coverage_data: Dict[str, Any] = field(default_factory=dict)
    mcdc_analysis: Dict[str, Any] = field(default_factory=dict)
    traceability: Dict[str, Any] = field(default_factory=dict)
    test_results: List[Dict[str, Any]] = field(default_factory=list)
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)

    def add_coverage_evidence(self, file_path: str, coverage_percent: float) -> None:
        """Add coverage data evidence"""
        if "coverage_data" not in self.coverage_data:
            self.coverage_data["coverage_data"] = []
        self.coverage_data["coverage_data"].append({
            "file": file_path,
            "coverage_percent": coverage_percent,
            "timestamp": datetime.now().isoformat(),
        })

    def add_mcdc_evidence(self, decision_id: int, coverage_percent: float) -> None:
        """Add MC/DC analysis evidence"""
        if "decisions" not in self.mcdc_analysis:
            self.mcdc_analysis["decisions"] = []

        self.mcdc_analysis["decisions"].append({
            "decision_id": decision_id,
            "mcdc_coverage": coverage_percent,
            "timestamp": datetime.now().isoformat(),
        })

    def add_traceability(self, requirement_id: str, component_id: str,
                         verification_method: str) -> None:
        """Add traceability evidence"""
        if "traceability_matrix" not in self.traceability:
            self.traceability["traceability_matrix"] = []

        self.traceability["traceability_matrix"].append({
            "requirement_id": requirement_id,
            "component_id": component_id,
            "verification_method": verification_method,
        })

    def add_audit_entry(self, action: str, user: str, timestamp: str = None) -> None:
        """Add audit trail entry"""
        if timestamp is None:
            timestamp = datetime.now().isoformat()

        self.audit_trail.append({
            "timestamp": timestamp,
            "action": action,
            "user": user,
        })


class ComplianceReporter(BaseReporter):
    """
    Generate compliance reports for DO-178C and ISO 26262

    Supports:
    - DO-178C DAL A/B/C/D reporting
    - ISO 26262 ASIL A/B/C/D reporting
    - Evidence package generation
    - MC/DC tracking tables
    - Audit trails
    """

    def __init__(
        self,
        output_path: str,
        standard: ComplianceStandard,
        level: str,
        data: Optional[Any] = None,
    ):
        """
        Initialize compliance reporter

        Args:
            output_path: Path to output file
            standard: Compliance standard (DO-178C or ISO 26262)
            level: Safety level (DAL A/B/C/D or ASIL A/B/C/D)
            data: Coverage/project data
        """
        super().__init__(output_path, data)
        self.standard = standard
        self.level = level
        self.evidence_package = EvidencePackage(
            project_name=getattr(data, "name", "Unknown"),
            standard=standard,
            level=level,
        )

    def generate(self) -> None:
        """Generate compliance report"""
        self.validate_output_path()

        logger.info(f"Generating {self.standard.name} compliance report: {self.output_path}")

        # Generate report based on format
        if self.output_path.suffix == ".html":
            self._generate_html_report()
        elif self.output_path.suffix == ".json":
            self._generate_json_report()
        else:
            self._generate_text_report()

    def _generate_text_report(self) -> None:
        """Generate text format compliance report"""
        lines = []

        # Header
        lines.append("=" * 80)
        lines.append(f"{self.standard.name} Compliance Report")
        lines.append(f"Safety Level: {self.level}")
        lines.append("=" * 80)
        lines.append("")

        # Standard information
        lines.append("Standard Information")
        lines.append("-" * 40)
        lines.append(f"Name: {self.standard.name}")
        lines.append(f"Version: {self.standard.version}")
        lines.append(f"Organization: {self.standard.organization}")
        lines.append(f"Safety Level: {self.level}")
        lines.append("")

        # Requirements
        lines.append("Requirements")
        lines.append("-" * 40)
        for i, req in enumerate(self.standard.requirements, 1):
            lines.append(f"{i}. {req}")
        lines.append("")

        # Coverage Summary
        if isinstance(self.data, ProjectStatistics):
            lines.extend(self._format_coverage_summary(self.data))

        # MC/DC Analysis
        if hasattr(self.data, "mcdc_stats"):
            lines.extend(self._format_mcdc_analysis(self.data.mcdc_stats))

        # Evidence Package
        lines.append("Evidence Package")
        lines.append("-" * 40)
        lines.append(f"Project: {self.evidence_package.project_name}")
        lines.append(f"Generated: {self.evidence_package.generated_at}")
        lines.append(f"Version: {self.evidence_package.version}")
        lines.append("")

        # Traceability
        if self.evidence_package.traceability.get("traceability_matrix"):
            lines.append("Traceability Matrix")
            lines.append("-" * 40)
            for entry in self.evidence_package.traceability["traceability_matrix"]:
                lines.append(f"  {entry['requirement_id']} -> {entry['component_id']}")
                lines.append(f"    Method: {entry['verification_method']}")

        content = "\n".join(lines)
        self.write_output(content)

    def _generate_html_report(self) -> None:
        """Generate HTML compliance report"""
        template = self._get_compliance_html_template()
        context = self._prepare_html_context()
        from jinja2 import Template
        tmpl = Template(template)
        html_content = tmpl.render(**context)
        self.write_output(html_content)

    def _generate_json_report(self) -> None:
        """Generate JSON evidence package"""
        import json

        # Build evidence package
        self._populate_evidence_package()

        # Convert to JSON
        json_data = {
            "compliance_info": {
                "standard": self.standard.name,
                "version": self.standard.version,
                "organization": self.standard.organization,
                "safety_level": self.level,
            },
            "evidence_package": {
                "project_name": self.evidence_package.project_name,
                "generated_at": self.evidence_package.generated_at,
                "version": self.evidence_package.version,
                "coverage_data": self.evidence_package.coverage_data,
                "mcdc_analysis": self.evidence_package.mcdc_analysis,
                "traceability": self.evidence_package.traceability,
                "audit_trail": self.evidence_package.audit_trail,
            },
        }

        json_str = json.dumps(json_data, indent=2, ensure_ascii=False)
        self.write_output(json_str)

    def _format_coverage_summary(self, stats: ProjectStatistics) -> list[str]:
        """Format coverage summary for compliance report"""
        lines = []

        lines.append("Coverage Summary")
        lines.append("-" * 40)
        lines.append(f"Line Coverage: {stats.line_coverage.percentage:.1f}%")
        lines.append(f"Branch Coverage: {stats.branch_coverage.percentage:.1f}%")
        lines.append(f"Function Coverage: {stats.function_coverage.percentage:.1f}%")

        # Add MC/DC if available
        if hasattr(stats, "mcdc_stats"):
            mcdc = stats.mcdc_stats
            lines.append(f"MC/DC Coverage: {mcdc.mcdc_coverage_percentage:.1f}%")
            lines.append(f"  Independence Pairs: {mcdc.covered_independence_pairs}/{mcdc.total_conditions}")
            lines.append(f"  Decisions: {mcdc.covered_decisions}/{mcdc.total_decisions}")

        # Compliance check
        lines.append("")
        lines.append("Compliance Status")
        lines.append("-" * 40)

        if stats.line_coverage.percentage >= 100:
            lines.append("✓ Line Coverage: PASS")
        else:
            lines.append(f"✗ Line Coverage: FAIL ({stats.line_coverage.percentage:.1f}%)")

        if stats.branch_coverage.percentage >= 100:
            lines.append("✓ Branch Coverage: PASS")
        else:
            lines.append(f"✗ Branch Coverage: FAIL ({stats.branch_coverage.percentage:.1f}%)")

        if hasattr(stats, "mcdc_stats"):
            if stats.mcdc_stats.mcdc_coverage_percentage >= 100:
                lines.append("✓ MC/DC Coverage: PASS")
            else:
                lines.append(f"✗ MC/DC Coverage: FAIL ({stats.mcdc_stats.mcdc_coverage_percentage:.1f}%)")

        lines.append("")

        return lines

    def _format_mcdc_analysis(self, mcdc_stats: MCDCCoverageStats) -> list[str]:
        """Format MC/DC analysis for compliance report"""
        lines = []

        lines.append("MC/DC Analysis")
        lines.append("-" * 40)
        lines.append(f"Overall MC/DC Coverage: {mcdc_stats.mcdc_coverage_percentage:.2f}%")
        lines.append(f"  Independence Pairs Covered: {mcdc_stats.covered_independence_pairs}/{mcdc_stats.total_conditions}")
        lines.append("")
        lines.append("Decision Breakdown:")
        lines.append(f"  Total Decisions: {mcdc_stats.total_decisions}")
        lines.append(f"  Fully Covered: {mcdc_stats.covered_decisions}")
        lines.append("")
        lines.append("Condition Breakdown:")
        lines.append(f"  Total Conditions: {mcdc_stats.total_conditions}")
        lines.append(f"  With Independence Pairs: {mcdc_stats.covered_independence_pairs}")
        lines.append("")

        return lines

    def _populate_evidence_package(self) -> None:
        """Populate evidence package with data from self.data"""
        if isinstance(self.data, ProjectStatistics):
            stats = self.data

            # Add line coverage evidence
            for module in stats.modules:
                self.evidence_package.add_coverage_evidence(
                    f"Module: {module.name}",
                    module.line_coverage.percentage,
                )

            # Add MC/DC evidence if available
            if hasattr(stats, "mcdc_stats"):
                mcdc = stats.mcdc_stats
                # Add per-decision evidence (simplified)
                for i in range(mcdc.total_conditions):
                    self.evidence_package.add_mcdc_evidence(
                        decision_id=i + 1,
                        coverage_percent=mcdc.mcdc_coverage_percentage,
                    )

    def _prepare_html_context(self) -> Dict[str, Any]:
        """Prepare template context for HTML generation"""
        # Include both the evidence package data and the raw stats object for template access
        context = {
            "title": f"{self.standard.name} Compliance Report - {self.level}",
            "standard_name": self.standard.name,
            "standard_version": self.standard.version,
            "organization": self.standard.organization,
            "safety_level": self.level,
            "requirements": self.standard.requirements,
            "project_name": self.evidence_package.project_name,
            "generated_at": self.evidence_package.generated_at,
            "version": self.evidence_package.version,
            "coverage_evidence": self.evidence_package.coverage_data,
            "mcdc_analysis": self.evidence_package.mcdc_analysis,
            "traceability": self.evidence_package.traceability,
        }

        # Add raw stats object if available for direct attribute access in template
        if self.data and hasattr(self.data, 'line_coverage'):
            context["stats"] = self.data

        return context

    def _get_compliance_html_template(self) -> str:
        """Get HTML template for compliance report"""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            margin: 0;
            padding: 40px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header {
            border-bottom: 3px solid #0066cc;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }
        .header h1 {
            color: #0066cc;
            margin: 0;
        }
        .header .subtitle {
            color: #666;
            margin-top: 10px;
        }
        .section {
            margin-bottom: 30px;
        }
        .section h2 {
            color: #333;
            border-bottom: 2px solid #eee;
            padding-bottom: 10px;
        }
        .standard-info {
            background-color: #f9f9f9;
            padding: 15px;
            border-radius: 4px;
            margin-bottom: 20px;
        }
        .requirements {
            margin-top: 20px;
        }
        .requirement {
            padding: 10px;
            margin-bottom: 10px;
            border-left: 4px solid #0066cc;
            background-color: #f0f7ff;
        }
        .coverage-summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .metric {
            padding: 15px;
            border-radius: 4px;
            background-color: #f9f9f9;
        }
        .metric.pass {
            background-color: #d4edda;
            border-left: 4px solid #28a745;
        }
        .metric.fail {
            background-color: #f8d7da;
            border-left: 4px solid #dc3545;
        }
        .metric-label {
            font-size: 14px;
            color: #666;
            margin-bottom: 5px;
        }
        .metric-value {
            font-size: 24px;
            font-weight: bold;
        }
        .pass { color: #28a745; }
        .fail { color: #dc3545; }
        .mcdc-table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        .mcdc-table th, .mcdc-table td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }
        .mcdc-table th {
            background-color: #0066cc;
            color: white;
        }
        .status-pass {
            color: #28a745;
            font-weight: bold;
        }
        .status-fail {
            color: #dc3545;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ title }}</h1>
            <div class="subtitle">{{ standard_name }} {{ standard_version }}</div>
        </div>

        <div class="section">
            <h2>Standard Information</h2>
            <div class="standard-info">
                <p><strong>Standard:</strong> {{ standard_name }}</p>
                <p><strong>Version:</strong> {{ standard_version }}</p>
                <p><strong>Organization:</strong> {{ organization }}</p>
                <p><strong>Safety Level:</strong> {{ safety_level }}</p>
            </div>
        </div>

        <div class="section">
            <h2>Compliance Requirements</h2>
            <div class="requirements">
                {% for req in requirements %}
                <div class="requirement">{{ req }}</div>
                {% endfor %}
            </div>
        </div>

        <div class="section">
            <h2>Coverage Summary</h2>
            <div class="coverage-summary">
                <div class="metric">
                    <div class="metric-label">Project</div>
                    <div class="metric-value">{{ project_name }}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Line Coverage</div>
                    <div class="metric-value">{{ stats.line_coverage.percentage|default(0) }}%</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Branch Coverage</div>
                    <div class="metric-value">{{ stats.branch_coverage.percentage|default(0) }}%</div>
                </div>
                <div class="metric">
                    <div class="metric-label">MC/DC Coverage</div>
                    <div class="metric-value">{{ mcdc_analysis.mcdc_coverage_percentage|default(0) }}%</div>
                </div>
            </div>
        </div>

        <div class="section">
            <h2>MC/DC Analysis</h2>
            {% if mcdc_analysis %}
            <table class="mcdc-table">
                <thead>
                    <tr>
                        <th>Metric</th>
                        <th>Total</th>
                        <th>Covered</th>
                        <th>Coverage</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Decisions</td>
                        <td>{{ mcdc_analysis.total_decisions }}</td>
                        <td>{{ mcdc_analysis.covered_decisions }}</td>
                        <td>{{ mcdc_analysis.decision_coverage_percentage|default(0) }}%</td>
                        <td class="{% if mcdc_analysis.decision_coverage_percentage >= 100 %}status-pass{% else %}status-fail{% endif %}">
                            {% if mcdc_analysis.decision_coverage_percentage >= 100 %}✓{% else %}✗{% endif %}
                        </td>
                    </tr>
                    <tr>
                        <td>Conditions</td>
                        <td>{{ mcdc_analysis.total_conditions }}</td>
                        <td>{{ mcdc_analysis.covered_conditions }}</td>
                        <td>{{ mcdc_analysis.condition_coverage_percentage|default(0) }}%</td>
                        <td class="{% if mcdc_analysis.condition_coverage_percentage >= 100 %}status-pass{% else %}status-fail{% endif %}">
                            {% if mcdc_analysis.condition_coverage_percentage >= 100 %}✓{% else %}✗{% endif %}
                        </td>
                    </tr>
                    <tr>
                        <td>MC/DC</td>
                        <td>{{ mcdc_analysis.total_conditions }}</td>
                        <td>{{ mcdc_analysis.covered_independence_pairs }}</td>
                        <td>{{ mcdc_analysis.mcdc_coverage_percentage|default(0) }}%</td>
                        <td class="{% if mcdc_analysis.mcdc_coverage_percentage >= 100 %}status-pass{% else %}status-fail{% endif %}">
                            {% if mcdc_analysis.mcdc_coverage_percentage >= 100 %}✓{% else %}✗{% endif %}
                        </td>
                    </tr>
                </tbody>
            </table>
            {% else %}
            <p>No MC/DC analysis data available.</p>
            {% endif %}
        </div>

        <div class="section">
            <h2>Evidence Package</h2>
            <p><strong>Project:</strong> {{ project_name }}</p>
            <p><strong>Generated:</strong> {{ generated_at }}</p>
            <p><strong>Version:</strong> {{ version }}</p>
        </div>
    </div>
</body>
</html>"""


def generate_compliance_report(
    output_path: str,
    standard: str = "DO-178C",
    level: str = "DAL_A",
    project_stats: ProjectStatistics = None,
) -> None:
    """
    Convenience function to generate a compliance report

    Args:
        output_path: Path to output report
        standard: Standard name (DO-178C, ISO_26262)
        level: Safety level (DAL_A, DAL_B, etc.)
        project_stats: Project statistics
    """
    # Select standard
    standards_map = {
        "DO-178C": {
            "DAL_A": DO178C_DAL_A,
            "DAL_B": DO178C_DAL_B,
            "DAL_C": DO178C_DAL_C,
            "DAL_D": DO178C_DAL_D,
        },
        "ISO-26262": {
            "ASIL_A": ISO26262_ASIL_A,
            "ASIL_B": ISO26262_ASIL_B,
            "ASIL_C": ISO26262_ASIL_C,
            "ASIL_D": ISO26262_ASIL_D,
        },
    }

    if standard not in standards_map:
        raise ValueError(f"Unknown standard: {standard}")

    if level not in standards_map[standard]:
        raise ValueError(f"Unknown level for {standard}: {level}")

    compliance_standard = standards_map[standard][level]

    # Generate report
    reporter = ComplianceReporter(
        output_path=output_path,
        standard=compliance_standard,
        level=level,
        data=project_stats,
    )

    reporter.generate()
    logger.info(f"Compliance report generated: {output_path}")
