"""
Command-line interface for VerOCode Analyzer
"""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from analyzer import __version__
from analyzer.config import VerOCodeConfig
from analyzer.exceptions import VerOCodeError, ParseError
from analyzer.utils.logger import get_logger, set_log_level
from analyzer.parsers import (
    CoverageParser,
    ListingParser,
    DWARFParser,
)
from analyzer.analyzer import (
    MappingBuilder,
    CoverageCalculator,
    MCDCAnalyzer,
    TestGenerator,
    MCDCVisualizer,
)
from analyzer.reporters import (
    XMLReporter,
    TXTReporter,
    JSONReporter,
    HTMLReporter,
    ComplianceReporter,
)
from analyzer.reporters.compliance_reporter import (
    DO178C_DAL_A,
    DO178C_DAL_C,
    ISO26262_ASIL_A,
    ISO26262_ASIL_B,
    ISO26262_ASIL_C,
    ISO26262_ASIL_D,
)

# Rich console for output
console = Console()
logger = get_logger(__name__)


@click.command()
@click.argument("listing_file", type=click.Path(exists=True, dir_okay=False))
@click.argument("coverage_data", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-f",
    "--format",
    type=click.Choice(["xml", "txt", "html", "json"], case_sensitive=False),
    default="xml",
    help="Output format (default: xml)",
)
@click.option(
    "-o",
    "--output",
    required=True,
    type=click.Path(),
    help="Output file or directory",
)
@click.option(
    "-s",
    "--source-dir",
    type=click.Path(exists=True),
    default=".",
    help="Source code root directory",
)
@click.option(
    "-d",
    "--debug-info",
    type=click.Path(exists=True, dir_okay=False),
    help="Debug info file path (ELF file)",
)
@click.option(
    "-v",
    "--verbose",
    count=True,
    help="Increase verbosity (-v, -vv, -vvv)",
)
@click.option("-q", "--quiet", is_flag=True, help="Suppress normal output")
@click.option(
    "--config", type=click.Path(exists=True, dir_okay=False), help="Configuration file path"
)
@click.option(
    "--project-name",
    default="Unknown",
    help="Project name for reports",
)
@click.option(
    "--mcdc",
    is_flag=True,
    help="Enable MC/DC analysis mode",
)
@click.option(
    "--generate-tests",
    is_flag=True,
    help="Auto-generate MC/DC test suite",
)
@click.option(
    "--compliance-report",
    type=click.Choice(["DO-178C-DAL-A", "DO-178C-DAL-B", "DO-178C-DAL-C", "DO-178C-DAL-D",
                       "ISO-26262-ASIL-A", "ISO-26262-ASIL-B", "ISO-26262-ASIL-C", "ISO-26262-ASIL-D"],
                      case_sensitive=False),
    help="Generate compliance report for safety standards",
)
@click.option(
    "--visualize",
    is_flag=True,
    help="Generate MC/DC visualization (heatmap)",
)
@click.option(
    "--source-language",
    type=click.Choice(["C", "C++", "Python"], case_sensitive=False),
    default="C",
    help="Source language for test generation (default: C)",
)
@click.version_option(version=__version__)
def verocode_analyzer(
    listing_file: str,
    coverage_data: str,
    output: str,
    format: str,
    source_dir: str,
    debug_info: Optional[str],
    verbose: int,
    quiet: bool,
    config: Optional[str],
    project_name: str,
    mcdc: bool,
    generate_tests: bool,
    compliance_report: Optional[str],
    visualize: bool,
    source_language: str,
):
    """
    Analyze coverage data for embedded systems.

    \b
    LISTING_FILE: Assembly-level listing file from objdump
    COVERAGE_DATA: Binary coverage data table (.cov file)

    \b
    Example usage:
        verocode-analyzer listing.txt coverage.cov -o result.xml
        verocode-analyzer -f html listing.txt coverage.cov -o report/
        verocode-analyzer -v -s ./src listing.txt coverage.cov -o result.xml

    \b
    MC/DC Analysis:
        verocode-analyzer --mcdc listing.txt coverage.cov -o result.xml
        verocode-analyzer --mcdc --generate-tests --source-language C listing.txt coverage.cov -o tests/
        verocode-analyzer --mcdc --compliance-report DO-178C-DAL-A listing.txt coverage.cov -o compliance.txt
        verocode-analyzer --mcdc --visualize listing.txt coverage.cov -o heatmap.html

    \b
    For more information, see the documentation.
    """
    try:
        # Load configuration if provided
        cfg = None
        if config:
            try:
                cfg = VerOCodeConfig.from_yaml(config)
                logger.debug(f"Loaded configuration from {config}")
            except Exception as e:
                logger.warning(f"Failed to load config: {e}")

        # Set log level based on verbosity
        if quiet:
            set_log_level(40)  # ERROR
        elif verbose == 1:
            set_log_level(20)  # INFO
        elif verbose == 2:
            set_log_level(10)  # DEBUG
        elif verbose >= 3:
            set_log_level(5)  # TRACE/NOTSET

        # Print header
        if not quiet:
            console.print(f"[bold blue]VerOCode Analyzer[/bold blue] v{__version__}")
            console.print(f"Listing file: {listing_file}")
            console.print(f"Coverage data: {coverage_data}")
            console.print(f"Output format: {format}")
            console.print(f"Output: {output}")
            if mcdc:
                console.print(f"[yellow]MC/DC Mode: Enabled[/yellow]")
            if generate_tests:
                console.print(f"[cyan]Test Generation: Enabled ({source_language})[/cyan]")
            if compliance_report:
                console.print(f"[magenta]Compliance Report: {compliance_report}[/magenta]")
            if visualize:
                console.print(f"[cyan]Visualization: Enabled[/cyan]")
            console.print()

        # Execute analysis workflow
        with console.status("[bold green]Analyzing coverage data...") as status:
            try:
                result = run_analysis(
                    listing_file=listing_file,
                    coverage_data=coverage_data,
                    output=output,
                    format=format,
                    source_dir=source_dir,
                    debug_info=debug_info,
                    project_name=project_name,
                    quiet=quiet,
                    mcdc=mcdc,
                    generate_tests=generate_tests,
                    compliance_report=compliance_report,
                    visualize=visualize,
                    source_language=source_language,
                )
            except Exception as e:
                console.print(f"[bold red]Analysis failed:[/bold red] {e}")
                logger.exception("Analysis failed")
                sys.exit(1)

        # Print summary
        if not quiet and result:
            console.print()
            console.print("[bold green]✓ Analysis completed successfully![/bold green]")
            console.print(f"  Report: {output}")

            if "statistics" in result:
                stats = result["statistics"]
                console.print(f"  Coverage: {stats.get('coverage_percentage', 0):.1f}%")
                console.print(f"  Files: {stats.get('total_files', 0)}")

    except KeyboardInterrupt:
        console.print("\n[yellow]Analysis interrupted by user[/yellow]")
        sys.exit(130)
    except VerOCodeError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        logger.error(f"VerOCode error: {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}")
        logger.exception("Unexpected error")
        sys.exit(1)


def run_analysis(
    listing_file: str,
    coverage_data: str,
    output: str,
    format: str,
    source_dir: str,
    debug_info: Optional[str],
    project_name: str,
    quiet: bool,
    mcdc: bool = False,
    generate_tests: bool = False,
    compliance_report: Optional[str] = None,
    visualize: bool = False,
    source_language: str = "C",
) -> dict:
    """
    Run the complete analysis workflow

    Args:
        listing_file: Path to listing file
        coverage_data: Path to coverage data
        output: Output path
        format: Output format
        source_dir: Source directory
        debug_info: Optional DWARF debug info file
        project_name: Project name
        quiet: Suppress output
        mcdc: Enable MC/DC analysis
        generate_tests: Generate test suite
        compliance_report: Generate compliance report
        visualize: Generate visualizations
        source_language: Source language for tests

    Returns:
        Dictionary with analysis results
    """
    result = {}

    # Step 1: Parse coverage data
    logger.info("Step 1: Parsing coverage data...")
    coverage_parser = CoverageParser(coverage_data)
    coverage_entries = coverage_parser.parse()
    logger.info(f"  Parsed {len(coverage_entries)} coverage entries")

    # Step 2: Parse listing file
    logger.info("Step 2: Parsing listing file...")
    listing_parser = ListingParser(listing_file)
    listing_entries = listing_parser.parse()
    logger.info(f"  Parsed {len(listing_entries)} listing entries")

    # Step 3: Parse DWARF debug info (if provided)
    dwarf_parser = None
    if debug_info:
        logger.info("Step 3: Parsing DWARF debug info...")
        try:
            dwarf_parser = DWARFParser(debug_info)
            dwarf_parser.parse()
            logger.info(f"  Parsed {dwarf_parser.num_compile_units} compile units")
        except ParseError as e:
            logger.warning(f"  Failed to parse DWARF info: {e}")

    # Step 4: Build source-to-object mapping
    logger.info("Step 4: Building source-to-object mapping...")
    mapping_builder = MappingBuilder(
        listing_parser=listing_parser,
        dwarf_parser=dwarf_parser,
        coverage_parser=coverage_parser,
    )
    mapping = mapping_builder.build_mapping()
    logger.info(f"  Built {len(mapping.mappings)} mappings")

    # Step 5: Calculate coverage statistics
    logger.info("Step 5: Calculating coverage statistics...")
    coverage_calculator = CoverageCalculator(
        mapping=mapping,
        coverage_parser=coverage_parser,
    )

    project_stats = coverage_calculator.calculate_project_statistics(
        project_name=project_name
    )
    logger.info(f"  Line coverage: {project_stats.line_coverage}")

    # MC/DC Analysis
    mcdc_stats = None
    if mcdc:
        logger.info("Step 5b: Running MC/DC analysis...")
        mcdc_analyzer = MCDCAnalyzer()

        # Try to extract decisions from source files
        source_files = set()
        for m in mapping.mappings:
            if m.source_file:
                source_files.add(m.source_file)

        decisions = []
        for source_file in source_files:
            source_path = Path(source_dir) / source_file
            if source_path.exists():
                try:
                    with open(source_path, 'r', encoding='utf-8') as f:
                        source_code = f.read()
                    extracted = mcdc_analyzer.extract_decisions_from_source(
                        source_code, source_file
                    )
                    decisions.extend(extracted)
                except Exception as e:
                    logger.warning(f"  Failed to extract decisions from {source_file}: {e}")

        logger.info(f"  Extracted {len(decisions)} decisions")

        if decisions:
            # Generate test vectors
            test_vectors = []
            for decision in decisions:
                vectors = mcdc_analyzer.generate_test_vectors(decision)
                test_vectors.extend(vectors)

            logger.info(f"  Generated {len(test_vectors)} test vectors")

            # Verify MC/DC coverage
            mcdc_entries = []
            for decision in decisions:
                # Find test vectors for this decision
                decision_vectors = [v for v in test_vectors if v.decision_id == decision.id]
                if decision_vectors:
                    entry = mcdc_analyzer.verify_mcdc_coverage(decision, decision_vectors)
                    mcdc_entries.append(entry)

            # Calculate MC/DC statistics
            if mcdc_entries:
                mcdc_stats = mcdc_analyzer.calculate_mcdc_statistics()
                logger.info(f"  MC/DC Coverage: {mcdc_stats.mcdc_coverage_percentage:.1f}%")
                result["mcdc_stats"] = mcdc_stats
                result["decisions"] = decisions
                result["mcdc_entries"] = mcdc_entries

            # Generate test suite if requested
            if generate_tests and decisions:
                logger.info("Step 5c: Generating test suite...")
                test_gen = TestGenerator(source_language=source_language)
                test_suite = test_gen.generate_tests_for_decisions(decisions)

                # Export test suite
                test_output_dir = Path(output) if Path(output).is_dir() else Path(output).parent
                test_gen.export_test_suite(test_suite, str(test_output_dir))
                logger.info(f"  Test suite exported to: {test_output_dir}")
                result["test_suite"] = test_suite

            # Generate visualization if requested
            if visualize and decisions:
                logger.info("Step 5d: Generating MC/DC visualizations...")

                # Build coverage data for visualization (mock if not available)
                coverage_data = {}
                for entry in mcdc_entries:
                    decision_coverage = entry.to_coverage_dict()
                    coverage_data[entry.decision.id] = decision_coverage

                # Generate heatmap
                visualizer = MCDCVisualizer()
                viz_output = Path(output)
                if viz_output.suffix != '.html':
                    viz_output = viz_output.parent / 'mcdc_heatmap.html'

                visualizer.generate_html_heatmap(
                    decisions=decisions,
                    coverage=coverage_data,
                    output_path=str(viz_output)
                )
                logger.info(f"  MC/DC Heatmap: {viz_output}")
                result["visualization"] = str(viz_output)

            # Generate compliance report if requested
            if compliance_report and mcdc_stats:
                logger.info(f"Step 5e: Generating {compliance_report} compliance report...")

                # Map compliance report to standard
                standard_map = {
                    "DO-178C-DAL-A": DO178C_DAL_A,
                    "DO-178C-DAL-B": DO178C_DAL_C,  # Use DAL C for now
                    "DO-178C-DAL-C": DO178C_DAL_C,
                    "DO-178C-DAL-D": DO178C_DAL_C,
                    "ISO-26262-ASIL-A": ISO26262_ASIL_A,
                    "ISO-26262-ASIL-B": ISO26262_ASIL_B,
                    "ISO-26262-ASIL-C": ISO26262_ASIL_C,
                    "ISO-26262-ASIL-D": ISO26262_ASIL_D,
                }
                standard = standard_map.get(compliance_report, DO178C_DAL_A)
                level = compliance_report.split("-")[-1]

                compliance_output = Path(output)
                if compliance_output.suffix not in ['.txt', '.html', '.json']:
                    compliance_output = compliance_output.parent / f'compliance_{compliance_report}.txt'

                compliance_reporter = ComplianceReporter(
                    output_path=str(compliance_output),
                    standard=standard,
                    level=level,
                    data=project_stats,
                )
                compliance_reporter.generate()
                logger.info(f"  Compliance Report: {compliance_output}")
                result["compliance_report"] = str(compliance_output)

    # Step 6: Generate report
    logger.info(f"Step 6: Generating {format.upper()} report...")
    generate_report(
        output_path=output,
        format=format,
        data=project_stats,
        project_name=project_name,
        mcdc_stats=mcdc_stats,
    )

    # Prepare result
    result["statistics"] = coverage_calculator.get_coverage_summary()

    return result


def generate_report(
    output_path: str,
    format: str,
    data,
    project_name: str,
    mcdc_stats=None,
) -> None:
    """
    Generate coverage report in specified format

    Args:
        output_path: Path to output file
        format: Output format (xml, txt, html, json)
        data: Coverage data
        project_name: Name of the project
        mcdc_stats: Optional MC/DC statistics
    """
    if format == "xml":
        reporter = XMLReporter(output_path, data=data)
    elif format == "txt":
        reporter = TXTReporter(output_path, data=data)
    elif format == "json":
        reporter = JSONReporter(output_path, data=data)
    elif format == "html":
        reporter = HTMLReporter(output_path, data=data)
    else:
        raise ValueError(f"Unsupported format: {format}")

    reporter.add_metadata("project_name", project_name)

    # Add MC/DC statistics if available
    if mcdc_stats:
        reporter.add_metadata("mcdc_stats", mcdc_stats)

    reporter.generate()


def main():
    """Entry point for the CLI"""
    verocode_analyzer()


if __name__ == "__main__":
    main()
