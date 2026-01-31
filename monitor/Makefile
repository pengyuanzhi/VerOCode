# Makefile for VerOCode Monitor
# Alternative to CMake for simpler builds

# Compiler and flags
CC ?= gcc
AR ?= ar
CFLAGS ?= -Wall -Wextra -O2 -I./include
ARFLAGS ?= rcs

# Build options
ENABLE_MCDC ?= 0
BUILD_TESTS ?= 1
BUILD_EXAMPLES ?= 1

# Conditionally add MC/DC support
ifeq ($(ENABLE_MCDC),1)
    CFLAGS += -DVEROCODE_ENABLE_MCDC=1
endif

# Source files
SRCDIR = src
SOURCES = $(SRCDIR)/monitor_init.c \
          $(SRCDIR)/coverage_recorder.c \
          $(SRCDIR)/export.c \
          $(SRCDIR)/buffer_pool.c \
          $(SRCDIR)/mcdc_tracer.c

# Object files
OBJECTS = $(SOURCES:.c=.o)

# Library output
LIB = libverocode_monitor.a

# Example program
EXAMPLE_SRCDIR = examples
EXAMPLE_SRC = $(EXAMPLE_SRCDIR)/example_usage.c
EXAMPLE_BIN = example_usage

# Test program
TEST_SRCDIR = tests
TEST_SRC = $(TEST_SRCDIR)/unit_tests.c
TEST_BIN = unit_tests

# Installation prefix
PREFIX ?= /usr/local

# =============================================================================
# Targets
# =============================================================================

.PHONY: all clean lib tests examples install uninstall help

# Default target
all: lib

# Build library
lib: $(LIB)

$(LIB): $(OBJECTS)
	@echo "Archiving $@..."
	@$(AR) $(ARFLAGS) $@ $^
	@echo "Library built: $@"

# Compile source files
%.o: %.c
	@echo "Compiling $<..."
	@$(CC) $(CFLAGS) -c $< -o $@

# Build examples
examples: $(LIB)
ifeq ($(BUILD_EXAMPLES),1)
	@echo "Building examples..."
	@$(CC) $(CFLAGS) -DVEROCODE_ENABLE_MONITOR $(EXAMPLE_SRC) -L. -lverocode_monitor -o $(EXAMPLE_BIN)
	@echo "Example built: $(EXAMPLE_BIN)"
else
	@echo "Examples disabled (BUILD_EXAMPLES=0)"
endif

# Build tests
tests: $(LIB)
ifeq ($(BUILD_TESTS),1)
	@echo "Building tests..."
	@$(CC) $(CFLAGS) -DVEROCODE_ENABLE_MONITOR $(TEST_SRC) -L. -lverocode_monitor -o $(TEST_BIN)
	@echo "Test built: $(TEST_BIN)"
	@echo "Run tests with: ./$(TEST_BIN)"
else
	@echo "Tests disabled (BUILD_TESTS=0)"
endif

# Run tests
test: tests
ifeq ($(BUILD_TESTS),1)
	@echo "Running tests..."
	@./$(TEST_BIN)
endif

# Install library
install: $(LIB)
	@echo "Installing VerOCode Monitor..."
	@install -d $(DESTDIR)$(PREFIX)/lib
	@install -m 644 $(LIB) $(DESTDIR)$(PREFIX)/lib/
	@install -d $(DESTDIR)$(PREFIX)/include/verocode
	@install -m 644 include/*.h $(DESTDIR)$(PREFIX)/include/verocode/
	@echo "Installation complete"
	@echo "  Library: $(DESTDIR)$(PREFIX)/lib/$(LIB)"
	@echo "  Headers: $(DESTDIR)$(PREFIX)/include/verocode/"

# Uninstall library
uninstall:
	@echo "Uninstalling VerOCode Monitor..."
	@rm -f $(DESTDIR)$(PREFIX)/lib/$(LIB)
	@rm -rf $(DESTDIR)$(PREFIX)/include/verocode
	@echo "Uninstall complete"

# Clean build artifacts
clean:
	@echo "Cleaning..."
	@rm -f $(OBJECTS)
	@rm -f $(LIB)
	@rm -f $(EXAMPLE_BIN)
	@rm -f $(TEST_BIN)
	@echo "Clean complete"

# Help target
help:
	@echo "VerOCode Monitor Makefile"
	@echo ""
	@echo "Usage: make [target] [options]"
	@echo ""
	@echo "Targets:"
	@echo "  all        - Build library (default)"
	@echo "  lib        - Build static library"
	@echo "  examples   - Build example programs"
	@echo "  tests      - Build test programs"
	@echo "  test       - Build and run tests"
	@echo "  install    - Install library to $(PREFIX)"
	@echo "  uninstall  - Remove installed files"
	@echo "  clean      - Remove build artifacts"
	@echo "  help       - Show this help message"
	@echo ""
	@echo "Options:"
	@echo "  CC=compiler        - C compiler to use (default: gcc)"
	@echo "  AR=archiver        - Archiver to use (default: ar)"
	@echo "  CFLAGS='flags'     - Compiler flags"
	@echo "  PREFIX=path        - Installation prefix (default: /usr/local)"
	@echo "  ENABLE_MCDC=1      - Enable MC/DC support"
	@echo "  BUILD_TESTS=0      - Disable tests"
	@echo "  BUILD_EXAMPLES=0   - Disable examples"
	@echo ""
	@echo "Examples:"
	@echo "  make                    # Build library"
	@echo "  make test               # Build and run tests"
	@echo "  make ENABLE_MCDC=1      # Build with MC/DC support"
	@echo "  make install PREFIX=/usr # Install to /usr"
	@echo ""
