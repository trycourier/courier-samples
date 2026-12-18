#!/bin/bash

# Script to check if gum is installed, and install it if not

set -e

# Check if gum is installed
if command -v gum &> /dev/null; then
    echo "✓ gum is already installed"
    gum --version
    exit 0
fi

echo "gum is not installed. Installing..."

# Without Homebrew, explain the other ways to get gum instead of failing silently
if ! command -v brew &> /dev/null; then
    echo "Error: gum is required by the launch configurations, and Homebrew is not available to install it." >&2
    echo "Install gum one of these ways, then run the launch configuration again:" >&2
    echo "  go install github.com/charmbracelet/gum@latest   (needs Go; puts gum in \$(go env GOPATH)/bin)" >&2
    echo "  Linux and Windows packages: https://github.com/charmbracelet/gum#installation" >&2
    echo "  Homebrew: https://brew.sh, then: brew install gum" >&2
    exit 1
fi

# Install gum via Homebrew
echo "Installing gum via Homebrew..."
brew install gum

# Verify installation
if command -v gum &> /dev/null; then
    echo "✓ gum has been successfully installed"
    gum --version
else
    echo "Error: Failed to install gum"
    exit 1
fi

