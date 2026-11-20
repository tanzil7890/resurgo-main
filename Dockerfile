ARG PYTORCH_VERSION=2.8.0
ARG CUDA_VERSION=12.8
ARG PYTHON_VERSION=3.11

# Use PyTorch base images for AMD64, minimal Python for ARM64
FROM --platform=linux/amd64 pytorch/pytorch:${PYTORCH_VERSION}-cuda${CUDA_VERSION}-cudnn9-runtime AS base-amd64
FROM --platform=linux/arm64 python:${PYTHON_VERSION}-slim-bookworm AS base-arm64

# Select base image based on build architecture
FROM base-${TARGETARCH} AS final

# ARG for resurgo version - defaults to empty string which will install latest
ARG RESURGO_VERSION=
ARG TARGETARCH
ARG CUDA_VERSION
ARG PYTHON_VERSION

WORKDIR /resurgo_workdir

# Create resurgo user
RUN groupadd -r resurgo && useradd -r -g resurgo -m -s /bin/bash resurgo
RUN chown -R resurgo:resurgo /resurgo_workdir

# Install system dependencies
# ARM64 needs build essentials for compiling some Python packages
ARG TARGETARCH
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        findutils \
        git \
        grep \
        htop \
        iputils-ping \
        less \
        nano \
        net-tools \
        openssh-client \
        procps \
        rsync \
        screen \
        tree \
        unzip \
        vim \
        wget \
        tmux \
        zip \
        $([ "$TARGETARCH" = "arm64" ] && echo "build-essential" || echo "") && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*


# Install Resurgo dependencies
# AMD64: Install with GPU support + CUDA-matched PyTorch wheels
# ARM64: Install CPU-only version
RUN pip install --no-cache-dir uv && \
    if [ "$TARGETARCH" = "arm64" ]; then \
        RESURGO_EXTRAS=""; \
    else \
        RESURGO_EXTRAS="[gpu]"; \
        # Extract CUDA version (e.g., 12.4 -> 124 for PyTorch index)
        CUDA_VERSION_SHORT=$(echo ${CUDA_VERSION} | cut -d. -f1,2 | tr -d .); \
        # Install torch and torchvision from PyTorch index first
        uv pip install --system --no-cache-dir \
            --index-url https://download.pytorch.org/whl/cu${CUDA_VERSION_SHORT} \
            torch torchvision; \
    fi && \
    # Install resurgo using regular pip (without PyTorch index)
    if [ -z "$RESURGO_VERSION" ]; then \
        uv pip install --system --no-cache-dir --prerelease=allow "resurgo${RESURGO_EXTRAS}"; \
    else \
        uv pip install --system --no-cache-dir --prerelease=allow "resurgo${RESURGO_EXTRAS}==$RESURGO_VERSION"; \
    fi

# Switch to resurgo user
USER resurgo

# Copy application code
COPY . /resurgo_workdir
