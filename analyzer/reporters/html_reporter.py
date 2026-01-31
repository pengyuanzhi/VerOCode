"""
HTML reporter for VerOCode Analyzer

Generates interactive HTML coverage reports using Jinja2 templates
"""

from typing import Any, Optional
from pathlib import Path

from jinja2 import Template, Environment, BaseLoader

from analyzer.reporters.base_reporter import BaseReporter
from analyzer.models.statistics import ProjectStatistics
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class HTMLReporter(BaseReporter):
    """
    Generate HTML format coverage reports

    Output format:
    Interactive HTML with syntax highlighting and navigation
    """

    def __init__(
        self,
        output_path: str,
        data: Optional[Any] = None,
        theme: str = "light",
        include_source: bool = True,
    ):
        """
        Initialize the HTML reporter

        Args:
            output_path: Path to the output HTML file
            data: Coverage data
            theme: Theme name (light, dark)
            include_source: Include source code in report
        """
        super().__init__(output_path, data)
        self.theme = theme
        self.include_source = include_source

    def generate(self) -> None:
        """Generate the HTML report"""
        self.validate_output_path()

        logger.info(f"Generating HTML report: {self.output_path}")

        # Get template
        template = self._get_template()

        # Prepare template context
        context = self._prepare_context()

        # Render template
        html_content = template.render(**context)

        self.write_output(html_content)

    def _get_template(self) -> Template:
        """Get the Jinja2 template for HTML generation"""
        # For now, use an embedded template
        # TODO: Load from external template files
        template_str = self._get_default_template()
        return Template(template_str)

    def _prepare_context(self) -> dict:
        """Prepare template context"""
        context = {
            "title": "VerOCode Coverage Report",
            "metadata": self.metadata,
            "theme": self.theme,
        }

        # Add coverage data if available
        if isinstance(self.data, ProjectStatistics):
            context["project"] = self.data.name
            context["line_coverage"] = self.data.line_coverage
            context["branch_coverage"] = self.data.branch_coverage
            context["function_coverage"] = self.data.function_coverage
            context["modules"] = self.data.modules
            context["timestamp"] = self.data.timestamp

        return context

    def _get_default_template(self) -> str:
        """Get the default HTML template"""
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
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            border-bottom: 2px solid #4CAF50;
            padding-bottom: 10px;
        }
        .summary {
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
        .metric-label {
            font-size: 14px;
            color: #666;
            margin-bottom: 5px;
        }
        .metric-value {
            font-size: 32px;
            font-weight: bold;
            color: #4CAF50;
        }
        .modules {
            margin-top: 30px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th, td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #4CAF50;
            color: white;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .coverage-bar {
            width: 100px;
            height: 20px;
            background-color: #e0e0e0;
            border-radius: 10px;
            overflow: hidden;
        }
        .coverage-fill {
            height: 100%;
            background-color: #4CAF50;
            transition: width 0.3s ease;
        }
        .timestamp {
            color: #666;
            font-size: 14px;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>{{ title }}</h1>

        {% if project %}
        <div class="summary">
            <div class="metric">
                <div class="metric-label">Line Coverage</div>
                <div class="metric-value">{{ "%.1f"|format(line_coverage.percentage) }}%</div>
                <div>{{ line_coverage.covered }} / {{ line_coverage.total }}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Branch Coverage</div>
                <div class="metric-value">{{ "%.1f"|format(branch_coverage.percentage) }}%</div>
                <div>{{ branch_coverage.covered }} / {{ branch_coverage.total }}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Function Coverage</div>
                <div class="metric-value">{{ "%.1f"|format(function_coverage.percentage) }}%</div>
                <div>{{ function_coverage.covered }} / {{ function_coverage.total }}</div>
            </div>
        </div>

        {% if modules %}
        <div class="modules">
            <h2>Module Breakdown</h2>
            <table>
                <thead>
                    <tr>
                        <th>Module</th>
                        <th>Files</th>
                        <th>Line Coverage</th>
                        <th>Percentage</th>
                    </tr>
                </thead>
                <tbody>
                    {% for module in modules %}
                    <tr>
                        <td>{{ module.name }}</td>
                        <td>{{ module.files|length }}</td>
                        <td>{{ module.line_coverage.covered }} / {{ module.line_coverage.total }}</td>
                        <td>
                            <div class="coverage-bar">
                                <div class="coverage-fill" style="width: {{ module.line_coverage.percentage }}%"></div>
                            </div>
                            {{ "%.1f"|format(module.line_coverage.percentage) }}%
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% endif %}
        {% endif %}

        <div class="timestamp">
            Generated: {{ timestamp or metadata.get('generated_at', 'Unknown') }}
        </div>
    </div>
</body>
</html>"""


def generate_html_report(
    output_path: str,
    project_name: str,
    line_coverage: dict,
    metadata: dict = None,
) -> None:
    """
    Helper function to generate a basic HTML report

    Args:
        output_path: Path to output HTML file
        project_name: Name of the project
        line_coverage: Line coverage dict
        metadata: Optional metadata
    """
    reporter = HTMLReporter(output_path)
    reporter.add_metadata("project_name", project_name)

    if metadata:
        for key, value in metadata.items():
            reporter.add_metadata(key, value)

    # Create a simple data structure
    data = {
        "name": project_name,
        "line_coverage": line_coverage,
        "branch_coverage": {"total": 0, "covered": 0, "percentage": 0.0},
        "function_coverage": {"total": 0, "covered": 0, "percentage": 0.0},
    }

    reporter.set_data(data)
    reporter.generate()
