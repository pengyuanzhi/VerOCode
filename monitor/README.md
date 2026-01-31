# VerOCode Monitor

Runtime coverage collection library for embedded systems.

## Overview

VerOCode Monitor is a lightweight C library for collecting code coverage data in embedded systems. It provides:

- **Statement Coverage**: Track which code addresses were executed
- **Branch Coverage**: Track which branches were taken
- **Function Coverage**: Track which functions were called
- **MC/DC Coverage**: Modified Condition/Decision Coverage for safety-critical systems

## Features

- ✅ Minimal memory footprint (configurable buffer pool)
- ✅ No dynamic allocation after initialization
- ✅ Thread-safe operation (optional)
- ✅ Multiple export formats (Binary, Text, XML)
- ✅ MC/DC support for DO-178C and ISO 26262 compliance
- ✅ Easy to integrate with existing codebase
- ✅ Compatible with VerOCode Analyzer (Python)

## Quick Start

### Building with CMake

```bash
# Configure and build
mkdir build && cd build
cmake ..
make

# Run examples
./example_usage

# Run tests
make test
```

### Building with Makefile (Alternative)

```bash
# Build library
make

# Build and run tests
make test

# Build with MC/DC support
make ENABLE_MCDC=1

# Install to /usr/local
sudo make install

# Install to custom prefix
make install PREFIX=/opt/verocode
```

### Basic Usage

```c
#include "verocode_monitor.h"

int main(void) {
    // Initialize monitor
    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    // Record coverage
    monitor_record_coverage(0x1000);

    // Export data
    monitor_export("coverage.cov");

    // Cleanup
    monitor_shutdown();
    return 0;
}
```

### Using Convenience Macros

```c
void my_function(int x) {
    MONITOR_FUNCTION_ENTRY();  // Track function call

    if (x > 10) {
        MONITOR_BRANCH(0x2000, 1);  // Branch taken
    } else {
        MONITOR_BRANCH(0x2000, 0);  // Branch not taken
    }
}
```

### MC/DC Coverage

```c
#include "verocode_monitor.h"

// Decision: (A && B) || C
int decision(int a, int b, int c) {
    int cond1 = (a > 0);
    int cond2 = (b < 100);
    int cond3 = (c == 5);

    // Record conditions
    MONITOR_MCDC_CONDITION(1, 0, cond1);
    MONITOR_MCDC_CONDITION(1, 1, cond2);
    MONITOR_MCDC_CONDITION(1, 2, cond3);

    // Evaluate and record decision
    int result = (cond1 && cond2) || cond3;
    MONITOR_MCDC_DECISION(1, result);

    return result;
}
```

## API Reference

### Initialization

| Function | Description |
|----------|-------------|
| `monitor_init(config)` | Initialize monitor with configuration |
| `monitor_shutdown()` | Flush data and cleanup |
| `monitor_is_initialized()` | Check if monitor is initialized |

### Coverage Recording

| Function | Description |
|----------|-------------|
| `monitor_record_coverage(addr)` | Record coverage at address |
| `monitor_record_branch(addr, taken)` | Record branch outcome |
| `monitor_record_function(addr, id)` | Record function call |
| `monitor_record_mcdc_condition(dec_id, cond_id, value)` | Record MC/DC condition |
| `monitor_record_mcdc_decision(dec_id, outcome)` | Record MC/DC decision |

### Data Export

| Function | Description |
|----------|-------------|
| `monitor_export(path)` | Export to file |
| `monitor_export_callback(cb, data)` | Export via callback |
| `monitor_flush()` | Flush buffer |

### Statistics

| Function | Description |
|----------|-------------|
| `monitor_get_statistics(stats)` | Get coverage statistics |
| `monitor_get_entry_count()` | Get number of entries |
| `monitor_is_covered(addr)` | Check if address covered |

## Configuration

```c
monitor_config_t config = monitor_get_default_config();

// Buffer configuration
config.buffer.pool_size = 64 * 1024;  // 64KB buffer

// Feature flags
config.flags |= MONITOR_FLAG_AUTOFLUSH;   // Auto-flush on full
config.flags |= MONITOR_FLAG_MCDC;        // Enable MC/DC
config.flags |= MONITOR_FLAG_THREAD_SAFE; // Thread-safe

// Export format
config.export_format = EXPORT_FORMAT_BINARY;
config.export_path = "coverage.cov";

// Callbacks
config.on_buffer_full = my_buffer_full_handler;
config.on_error = my_error_handler;
```

## Integration with VerOCode Analyzer

1. **Collect coverage data** using VerOCode Monitor
2. **Export to binary format** (.cov file)
3. **Analyze with VerOCode Analyzer** (Python):

```bash
verocode-analyzer listing.txt coverage.cov -o report.xml
```

For MC/DC analysis:

```bash
verocode-analyzer --mcdc listing.txt coverage.cov -o report.xml
```

## Memory Requirements

Default configuration uses 64KB buffer pool:

- ~16,000 coverage entries (assuming 4 bytes per entry)
- Configurable from 1KB to several MB
- No runtime heap allocation required

## Safety Compliance

VerOCode Monitor supports safety standards:

- **DO-178C**: Aviation software (DAL A-D)
- **ISO 26262**: Automotive functional safety (ASIL A-D)

MC/DC coverage helps meet:
- DO-178C DAL A requirements
- ISO 26262 ASIL D requirements

## Examples

See `examples/example_usage.c` for complete examples:

1. Basic coverage recording
2. Function coverage
3. Branch coverage
4. MC/DC coverage
5. Custom export callbacks
6. Error handling

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Support

- Documentation: [VerOCode Docs](../../doc)
- Issues: [GitHub Issues](../../issues)
- Discussions: [GitHub Discussions](../../discussions)
