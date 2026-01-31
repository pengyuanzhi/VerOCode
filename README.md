# VerOCode Analyzer

VerOCode Analyzer is an object code coverage analysis tool for embedded systems. It analyzes coverage data collected from embedded targets and generates detailed reports with source-to-object code mapping.

## Features

### Core Coverage Analysis
- **Multiple Coverage Types**: Statement, branch, condition, and function coverage
- **Source Mapping**: DWARF-based source-to-object code mapping
- **Multiple Output Formats**: XML, TXT, HTML, JSON
- **Cross-platform**: Works on Windows, Linux, and macOS
- **Embedded-optimized**: Designed for embedded systems with resource constraints

### MC/DC Support (DO-178C & ISO 26262)
- **MC/DC Analysis**: Modified Condition/Decision Coverage verification
- **Decision Extraction**: Automatic identification of decisions from source code
- **Test Vector Generation**: Generate minimal test sets for MC/DC compliance
- **Independence Pair Verification**: Prove each condition independently affects outcomes
- **Safety-Critical Compliance**: Support for DO-178C (avionics) and ISO 26262 (automotive) standards

## Installation

### From source

```bash
git clone https://github.com/verocode/verocode-analyzer.git
cd verocode-analyzer
pip install -e .
```

### Dependencies

**Core dependencies:**
- click>=8.1.0 - CLI framework
- pyelftools>=0.32 - ELF/DWARF parsing (optional, for DWARF support)
- lxml>=5.0.0 - XML processing
- pydantic>=2.0.0 - Configuration validation

**MC/DC requires no additional dependencies** - the MC/DC analyzer is built with pure Python.

### Development installation

```bash
pip install -e ".[dev]"
```

## Usage

### Basic usage

```bash
verocode-analyzer listing.txt coverage.cov -o result.xml
```

### With options

```bash
verocode-analyzer \
  --format html \
  --source-dir ./src \
  --verbose \
  listing.txt coverage.cov -o report/
```

### Command-line options

```
Usage: verocode-analyzer [OPTIONS] LISTING_FILE COVERAGE_DATA

  Analyze coverage data for embedded systems.

  LISTING_FILE: Assembly-level listing file from objdump
  COVERAGE_DATA: Binary coverage data table (.cov file)

Options:
  -f, --format [xml|txt|html|json]  Output format (default: xml)
  -o, --output PATH                 Output file or directory (required)
  -s, --source-dir PATH             Source code root directory (default: .)
  -d, --debug-info PATH             Debug info file path (ELF file)
  -v, --verbose                     Increase verbosity (-v, -vv, -vvv)
  -q, --quiet                       Suppress normal output
  --config PATH                     Configuration file path
  -h, --help                        Show help message
  -V, --version                     Show version
```

## Project Structure

```
analyzer/                 # Main package
├── cli.py               # CLI entry point
├── config.py            # Configuration management
├── parsers/             # Input parsers
├── analyzer/            # Core analysis logic
├── reporters/           # Output generators
├── models/              # Data models
└── utils/               # Utilities
tests/                   # Test suite
examples/                # Example usage
docs/                    # Documentation
```

## Requirements

- Python 3.10 or higher
- See `requirements.txt` for full dependencies

## Development

### Running tests

```bash
pytest
```

### Code formatting

```bash
black analyzer/ tests/
```

### Type checking

```bash
mypy analyzer/
```

## License

Proprietary - All rights reserved

## Contributing

This is an internal project. For questions or issues, please contact the VerOCode development team.

## Version

Current version: 0.1.0 (Alpha)

---

For more information, see the [full documentation](docs/).
