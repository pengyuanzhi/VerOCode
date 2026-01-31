"""
XML reporter for VerOCode Analyzer with MC/DC support

Generates XML coverage reports in a format similar to Cobertura
with additional MC/DC information.
"""

from typing import Any, Optional, Dict
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

from analyzer.reporters.base_reporter import BaseReporter
from analyzer.models.statistics import ProjectStatistics
from analyzer.models.mcdc_data import MCDCCoverageStats
from analyzer.utils.logger import get_logger

logger = get_logger(__name__)


class XMLReporter(BaseReporter):
    """
    Generate XML coverage reports with MC/DC support

    Output format:
    <coverage version="1.0" timestamp="...">
      <project name="..." coverage="85.5%">
        <module name="..." coverage="90.0%">
          <file name="..." path="..." coverage="95.0%">
            <line number="10" hits="1" branch="false">...</line>
            <decision id="1" text="A && B" mcdc="100%">
              <condition id="1" text="A" true="5" false="3" independent="true"/>
              <condition id="2" text="B" true="5" false="3" independent="true"/>
            </decision>
          </file>
        </module>
      </project>
    </coverage>
    """

    def __init__(self, output_path: str, data: Optional[Any] = None, pretty: bool = True):
        """
        Initialize the XML reporter

        Args:
            output_path: Path to the output XML file
            data: Coverage data
            pretty: Pretty-print the XML (default: True)
        """
        super().__init__(output_path, data)
        self.pretty = pretty

    def generate(self) -> None:
        """Generate the XML report"""
        self.validate_output_path()

        logger.info(f"Generating XML report: {self.output_path}")

        # Create root element
        root = Element("coverage")
        root.set("version", "1.0")
        root.set("timestamp", self.metadata.get("generated_at", ""))

        # Create project element
        project = SubElement(root, "project")
        project.set("name", self.metadata.get("project_name", "Unknown"))

        # Add MC/DC summary if available
        if hasattr(self.data, "mcdc_stats"):
            self._add_mcdc_summary(project, self.data.mcdc_stats)

        # Set coverage percentage
        if isinstance(self.data, ProjectStatistics):
            project.set("coverage", f"{self.data.line_coverage.percentage:.1f}%")

        # TODO: Add detailed coverage data
        # This is a placeholder structure
        # Real implementation will populate with actual coverage data

        # Convert to string
        xml_str = tostring(root, encoding="unicode")

        if self.pretty:
            xml_str = self._prettify_xml(xml_str)

        self.write_output(xml_str)

    def _add_mcdc_summary(self, parent: Element, mcdc_stats: MCDCCoverageStats) -> None:
        """Add MC/DC summary information to XML"""
        mcdc_elem = SubElement(parent, "mcdc_summary")
        mcdc_elem.set("coverage", f"{mcdc_stats.mcdc_coverage_percentage:.1f}%")
        mcdc_elem.set("decisions", str(mcdc_stats.total_decisions))
        mcdc_elem.set("conditions", str(mcdc_stats.total_conditions))

        # Add detail breakdown
        SubElement(mcdc_elem, "decision_coverage").text = \
            f"{mcdc_stats.decision_coverage_percentage:.1f}%"
        SubElement(mcdc_elem, "condition_coverage").text = \
            f"{mcdc_stats.condition_coverage_percentage:.1f}%"

    def _prettify_xml(self, xml_str: str) -> str:
        """Pretty-print XML string"""
        try:
            parsed = minidom.parseString(xml_str)
            return parsed.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")
        except Exception as e:
            logger.warning(f"Failed to prettify XML: {e}")
            return xml_str

    def _create_line_element(
        self, parent: Element, line_number: int, hits: int, branch: bool = False
    ) -> Element:
        """Create a line element"""
        line = SubElement(parent, "line")
        line.set("number", str(line_number))
        line.set("hits", str(hits))
        line.set("branch", "true" if branch else "false")
        return line

    def _create_decision_element(
        self,
        parent: Element,
        decision_id: int,
        text: str,
        mcdc_coverage: float,
    ) -> Element:
        """Create a decision element with MC/DC info"""
        decision = SubElement(parent, "decision")
        decision.set("id", str(decision_id))
        decision.set("text", text)
        decision.set("mcdc", f"{mcdc_coverage:.1f}%")
        return decision

    def _create_condition_element(
        self,
        parent: Element,
        condition_id: int,
        text: str,
        true_count: int,
        false_count: int,
        independent: bool,
    ) -> Element:
        """Create a condition element"""
        condition = SubElement(parent, "condition")
        condition.set("id", str(condition_id))
        condition.set("text", text)
        condition.set("true", str(true_count))
        condition.set("false", str(false_count))
        condition.set("independent", "true" if independent else "false")
        return condition
