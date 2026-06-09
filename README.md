# CodeAssist

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Type checked: mypy](https://img.shields.io/badge/type%20checked-mypy-blue)](https://mypy.readthedocs.io/)

## 🚀 The Free, Model-Agnostic AI Coding CLI

**CodeAssist** is a production-ready CLI tool that replicates the core workflow of Claude Code (context-aware chat, code generation, refactoring) while remaining **100% free**, **privacy-first**, and compatible with **ANY LLM provider**.

### Why CodeAssist?

| Feature | Claude Code | CodeAssist |
|---------|-------------|------------|
| **Cost** | $20/month subscription | **Free** (use local models or cheap APIs) |
| **Privacy** | Code sent to Anthropic servers | **Privacy-first** (run locally with Ollama) |
| **Model Lock-in** | Only Claude models | **Any LLM** (Ollama, OpenRouter, Together AI, GGUF, etc.) |
| **Offline Support** | ❌ No | ✅ Yes (with local models) |
| **Open Source** | ❌ No | ✅ MIT Licensed |

### Quick Start

```bash
# Clone and install
git clone https://github.com/yourusername/codeassist.git
cd codeassist
./install.sh

# Configure your model (defaults to ollama/llama3)
cp examples/config.yaml .
# Edit config.yaml to change provider/model

# Start coding with AI
codeassist ask

# Generate code from description
codeassist generate "Create a FastAPI endpoint for user authentication" --output auth.py

# Refactor existing code
codeassist refactor ./main.py --instruction "Add type hints and docstrings"
```

## 📋 Supported Models & Providers

| Provider | Example Models | Setup Required |
|----------|---------------|----------------|
| **Ollama** | llama3, mistral, codellama, deepseek-coder | `ollama pull llama3` |
| **OpenRouter** | Any model on OpenRouter | API key in config |
| **Together AI** | Llama-3-70B, Mixtral, etc. | API key in config |
| **Local GGUF** | Any GGUF via llama-cpp-python | Install llama-cpp-python |
| **OpenAI Compatible** | GPT-4, GPT-3.5-turbo | API key in config |
| **Anthropic** | Claude 3 Opus/Sonnet/Haiku | API key in config |

## 🪟 Windows Installation

### Option 1: Using the Installer (Recommended)

Download the latest Windows installer from the [Releases page](https://github.com/yourusername/codeassist/releases):

1. Download `CodeAssist-1.0.0-Setup.exe`
2. Run the installer
3. Follow the installation wizard
4. CodeAssist will be added to your PATH automatically
5. Open Command Prompt or PowerShell and run `codeassist --help`

### Option 2: Manual Build from Source

If you prefer to build the Windows executable yourself:

```bash
# Clone the repository
git clone https://github.com/yourusername/codeassist.git
cd codeassist

# Install Python dependencies
pip install -e .
pip install pyinstaller

# Build the executable
python build/build_windows_installer.py --no-installer

# The executable will be in dist/CodeAssist/CodeAssist.exe
```

To create a full installer with NSIS:

1. Install NSIS from https://nsis.sourceforge.io/
2. Run: `python build/build_windows_installer.py`
3. The installer will be created at `dist/CodeAssist-1.0.0-Setup.exe`

### GitHub Actions CI/CD

The project includes a GitHub Actions workflow that automatically builds the Windows installer on release tags. When you push a tag like `v1.0.0`, the workflow will:

1. Build the executable using PyInstaller
2. Create an NSIS installer
3. Upload the installer as a release artifact

See `.github/workflows/build-windows.yml` for details.

## 🏗️ Architecture

CodeAssist uses a clean 4-layer architecture:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Interface Layer (Typer CLI)                   │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │    ask      │  │   generate   │  │   refactor   │            │
│  └─────────────┘  └──────────────┘  └──────────────┘            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Context Layer (Indexer/Retriever)             │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  ChromaDB Vector Store + Tree-Sitter Code Parsing       │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Prompt Layer (Template Management)            │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  System prompts, context injection, conversation history │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Model Layer (LiteLLM Abstraction)             │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  Unified interface for Ollama, OpenAI, Anthropic, etc.  │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User Input → Context Retrieval → Prompt Construction → LLM → Output
     │              │                    │               │         │
     │              │                    │               │         ▼
     │              │                    │               │    Stream to
     │              │                    │               │    Terminal
     │              │                    │               │
     ▼              ▼                    ▼               ▼
  Parse CLI     Search ChromaDB    Build messages   litellm.
  command       with embedding     with templates   completion()
```

## 📦 Installation

### Prerequisites

- Python 3.10 or higher
- Git

### Quick Install

```bash
./install.sh
```

### Manual Install

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in editable mode
pip install -e .

# Copy default config
cp examples/config.yaml .
```

## 🛠️ Usage

### Interactive Chat (`ask`)

Start an interactive REPL session with full context awareness:

```bash
codeassist ask
# or for a specific directory context
codeassist ask ./src
```

### Code Generation (`generate`)

Generate code from a natural language description:

```bash
# Output to stdout
codeassist generate "Create a Python class for managing SQLite connections"

# Write directly to file
codeassist generate "Create a Pydantic model for user data" --output models.py

# With specific context
codeassist generate "Add a delete method" --context ./repository.py
```

### Code Refactoring (`refactor`)

Refactor existing code with AI assistance:

```bash
# Show diff of proposed changes
codeassist refactor ./main.py --instruction "Optimize the database queries"

# Apply changes directly
codeassist refactor ./main.py --instruction "Add error handling" --apply
```

## ⚙️ Configuration

Create a `config.yaml` file in your project root:

```yaml
# LLM Provider Configuration
provider: ollama
model_name: llama3
base_url: http://localhost:11434
# api_key: your-api-key  # Optional for Ollama

# Context Settings
context_max_tokens: 8000
exclude_patterns:
  - "__pycache__"
  - "*.pyc"
  - ".git"
  - "node_modules"
  - "venv"
  - "*.md"
```

### Environment Variable Overrides

All config values can be overridden with environment variables:

```bash
export CODEASSIST_PROVIDER=openai
export CODEASSIST_MODEL_NAME=gpt-4-turbo
export CODEASSIST_API_KEY=sk-...
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

## 🤝 Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
