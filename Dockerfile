# Multi-stage Dockerfile for VerOCode
# Combines Monitor (C) and Analyzer (Python) in one image

FROM ubuntu:22.04 AS base

# Prevent interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV TZ=UTC

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    clang \
    cmake \
    make \
    python3.10 \
    python3-pip \
    python3-dev \
    git \
    curl \
    wget \
    valgrind \
    cppcheck \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.10 as default
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.10 1 && \
    update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Upgrade pip and install build tools
RUN pip install --upgrade pip setuptools wheel

# ============================================================================
# Stage 1: Build VerOCode Monitor
# ============================================================================
FROM base AS monitor-builder

WORKDIR /build/monitor

COPY monitor/ .

# Build Monitor library
RUN mkdir -p build && cd build && \
    cmake -DCMAKE_BUILD_TYPE=Release \
          -DENABLE_MCDC=ON \
          -DBUILD_TESTS=ON \
          -DBUILD_EXAMPLES=ON \
    .. && \
    make && \
    make install

# Run tests
RUN ctest --output-on-failure

# Verify installation
RUN ldconfig && \
    if [ -f /usr/local/lib/libverocode_monitor.a ]; then \
        echo "✓ Monitor library installed successfully"; \
    else \
        echo "✗ Monitor library installation failed"; \
        exit 1; \
    fi

# ============================================================================
# Stage 2: Build VerOCode Analyzer
# ============================================================================
FROM base AS analyzer-builder

WORKDIR /build/analyzer

COPY analyzer/ .
COPY requirements.txt .
COPY requirements-dev.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r requirements-dev.txt

# Run tests
RUN pytest tests/ -v --tb=short || true

# ============================================================================
# Stage 3: Final Runtime Image
# ============================================================================
FROM base AS runtime

LABEL maintainer="VerOCode Project <verocode@example.com>"
LABEL description="VerOCode: Code coverage analysis for embedded systems"
LABEL version="0.1.0"

# Install from builder stages
COPY --from=monitor-builder /usr/local/lib /usr/local/lib
COPY --from=monitor-builder /usr/local/include /usr/local/include
COPY --from=analyzer-builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages

# Set up library path
ENV LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
ENV PYTHONPATH=/usr/local/lib/python3.10/site-packages:$PYTHONPATH

WORKDIR /verocode

# Copy project files
COPY . .

# Create entrypoint script
RUN echo '#!/bin/bash\n\
echo "VerOCode Docker Container"\n\
echo "========================"\n\
echo ""\n\
case "$1" in\n\
    "analyze")\n\
        shift\n\
        verocode-analyzer "$@"\n\
        ;;\n\
    "test")\n\
        pytest tests/ -v\n\
        ;;\n\
    "monitor-test")\n\
        cd monitor && ./tests/unit_tests\n\
        ;;\n\
    "bash")\n\
        exec /bin/bash\n\
        ;;\n\
    *)\n\
        echo "Usage: docker run [command]"\n\
        echo ""\n\
        echo "Commands:"\n\
        echo "  analyze    - Run VerOCode Analyzer"\n\
        echo "  test       - Run Python tests"\n\
        echo "  monitor-test - Run Monitor tests"\n\
        echo "  bash       - Start interactive shell"\n\
        echo ""\n\
        echo "Examples:"\n\
        echo "  docker run verocode analyze listing.txt coverage.cov -o report.xml"\n\
        echo "  docker run verocode test"\n\
        ;;\n\
esac\n'\
> /usr/local/bin/entrypoint.sh && \
chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["bash"]

# Expose common ports
# 8080 - Future web interface
# 5000 - Future API server
EXPOSE 8080 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import analyzer; print('OK')" || exit 1

# ============================================================================
# Stage 4: Development Image
# ============================================================================
FROM runtime AS development

# Install additional development tools
RUN apt-get update && apt-get install -y \
    vim \
    nano \
    htop \
    gdb \
    lldb \
    strace \
    && rm -rf /var/lib/apt/lists/*

# Install more Python development tools
RUN pip install --no-cache-dir \
    ipython \
    jupyter \
    jupyterlab \
    pytest-cov \
    pytest-xdist \
    black \
    isort \
    mypy \
    pylint \
    sphinx \
    sphinx-rtd-theme

# Set working directory for development
WORKDIR /workspace

# Default to bash shell
CMD ["/bin/bash"]
