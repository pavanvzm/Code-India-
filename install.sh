#!/bin/bash
# CodeAssist Installation Script
# Installs CodeAssist in a virtual environment and sets up the configuration.

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     CodeAssist Installation Script     ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Check Python version
echo -e "${YELLOW}Checking Python version...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
    echo -e "${RED}Error: Python 3.10 or higher is required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python $PYTHON_VERSION detected${NC}"

# Check if venv exists
VENV_DIR="venv"
if [ -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}Virtual environment already exists at ./$VENV_DIR${NC}"
    read -p "Do you want to recreate it? (y/N) " RECREATE
    if [[ "$RECREATE" =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Removing existing virtual environment...${NC}"
        rm -rf "$VENV_DIR"
    fi
fi

# Create virtual environment
echo -e "${YELLOW}Creating virtual environment...${NC}"
python3 -m venv "$VENV_DIR"
echo -e "${GREEN}✓ Virtual environment created${NC}"

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source "$VENV_DIR/bin/activate"

# Upgrade pip
echo -e "${YELLOW}Upgrading pip...${NC}"
pip install --upgrade pip --quiet

# Install package in editable mode
echo -e "${YELLOW}Installing CodeAssist in editable mode...${NC}"
pip install -e . --quiet
echo -e "${GREEN}✓ CodeAssist installed${NC}"

# Copy default config if it doesn't exist
if [ ! -f "config.yaml" ]; then
    echo -e "${YELLOW}Creating default configuration...${NC}"
    cp examples/config.yaml config.yaml
    echo -e "${GREEN}✓ Configuration file created at ./config.yaml${NC}"
    echo -e "${BLUE}  Tip: Edit config.yaml to change provider/model settings${NC}"
else
    echo -e "${GREEN}✓ Configuration file already exists${NC}"
fi

# Create logs directory
mkdir -p logs

# Verify installation
echo -e "${YELLOW}Verifying installation...${NC}"
if command -v codeassist &> /dev/null; then
    CODEASSIST_VERSION=$(codeassist --version 2>&1 | head -1)
    echo -e "${GREEN}✓ CodeAssist CLI available: $CODEASSIST_VERSION${NC}"
else
    echo -e "${RED}Warning: codeassist command not found in PATH${NC}"
    echo -e "${BLUE}You can still use it by activating the virtual environment:${NC}"
    echo -e "${BLUE}  source $VENV_DIR/bin/activate${NC}"
fi

echo ""
echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║         Installation Complete!         ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "  1. If using Ollama, ensure it's running:"
echo -e "     ${YELLOW}ollama serve${NC}"
echo "  2. Pull a model if you haven't:"
echo -e "     ${YELLOW}ollama pull llama3${NC}"
echo "  3. Start using CodeAssist:"
echo -e "     ${YELLOW}codeassist ask${NC}"
echo ""
echo -e "${BLUE}For more information:${NC}"
echo -e "  ${YELLOW}codeassist --help${NC}"
echo -e "  ${YELLOW}codeassist info${NC}"
echo ""

# Deactivate if we're in a non-interactive shell
if [ -z "$PS1" ]; then
    deactivate
fi
