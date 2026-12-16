#!/usr/bin/env bash

# Stop the build if any command fails.
set -e

# Upgrade the Python package installer.
python -m pip install --upgrade pip

# Install CPU-only PyTorch.
python -m pip install torch \
    --index-url https://download.pytorch.org/whl/cpu

# Install application dependencies.
python -m pip install -r requirements.txt

# Verify dependency compatibility.
python -m pip check