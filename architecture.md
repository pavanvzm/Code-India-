# CodeAssist Architecture

## Overview

CodeAssist is designed with a clean, modular 4-layer architecture that separates concerns and enables easy extension. This document explains each layer, their responsibilities, and how data flows through the system.

## The 4-Layer Architecture

### 1. Interface Layer (Typer CLI)

**Location:** `src/commands/`

**Responsibility:** Handle user input, parse CLI arguments, and orchestrate commands.

**Components:**
- `ask.py` - Interactive REPL chat session
- `generate.py` - Code generation from descriptions
- `refactor.py` - Code refactoring with diff output
- `main.py` - Entry point and Typer app configuration

**Key Features:**
- Rich terminal output with syntax highlighting
- Streaming responses for real-time feedback
- Context-aware help messages
- Exit code management for CI/CD integration

### 2. Context Layer (Indexer/Retriever)

**Location:** `src/context/`

**Responsibility:** Manage codebase context through indexing and retrieval.

**Components:**
- `indexer.py` - Scan directories, parse code, create chunks
- `retriever.py` - Query vector store for relevant context
- `store.py` - ChromaDB wrapper for vector operations
- `chunker.py` - Split code into manageable chunks

**Key Features:**
- Tree-sitter based code parsing (for AST-aware chunking)
- Configurable exclude patterns
- Character-based chunking with overlap
- Local ChromaDB persistence

**Design Decisions:**
- For MVP, we use simple character-based chunking with placeholder embeddings
- Future enhancement: Integrate actual embedding models (sentence-transformers, etc.)
- ChromaDB chosen for its simplicity and local-first approach

### 3. Prompt Layer (Template Management)

**Location:** `src/prompts/`

**Responsibility:** Construct effective prompts for LLMs with proper context injection.

**Components:**
- `templates.py` - Prompt template definitions
- `builder.py` - Dynamic prompt construction
- `history.py` - Conversation history management

**Key Features:**
- Jinja2-style template rendering
- Token counting and truncation
- System prompt customization per task type
- Conversation state management

**Prompt Templates:**
- `system_ask.txt` - For interactive chat
- `system_generate.txt` - For code generation
- `system_refactor.txt` - For refactoring tasks

### 4. Model Layer (LiteLLM Abstraction)

**Location:** `src/llm/`

**Responsibility:** Provide unified interface to any LLM provider.

**Components:**
- `client.py` - CodeAssistClient wrapper around LiteLLM
- `config.py` - Configuration management
- `retry.py` - Rate limit handling and retry logic

**Key Features:**
- Provider-agnostic API via LiteLLM
- Automatic retry on rate limits (429 errors)
- Streaming response support
- Token usage tracking

**Supported Providers:**
- Ollama (local, default)
- OpenAI / Azure OpenAI
- Anthropic
- Together AI
- OpenRouter
- Any OpenAI-compatible endpoint
- Local GGUF (via llama-cpp-python)

## Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           USER INPUT                                      │
│                    (CLI Command + Arguments)                              │
└─────────────────────────────────┬────────────────────────────────────────┘
                                  │
                                  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      INTERFACE LAYER (Typer)                              │
│                                                                          │
│  ┌─────────────┐    ┌──────────────┐    ┌──────────────┐                │
│  │    ask      │    │   generate   │    │   refactor   │                │
│  │  command    │    │   command    │    │   command    │                │
│  └──────┬──────┘    └──────┬───────┘    └──────┬───────┘                │
│         │                  │                   │                         │
│         └──────────────────┼───────────────────┘                         │
│                            │                                            │
│                            ▼                                            │
│              ┌─────────────────────────┐                                │
│              │   Command Handler       │                                │
│              │   (orchestrates flow)   │                                │
│              └────────────┬────────────┘                                │
└───────────────────────────┼─────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      CONTEXT LAYER                                        │
│                                                                          │
│         ┌─────────────────┐              ┌─────────────────┐             │
│         │    Indexer      │              │   Retriever     │             │
│         │                 │              │                 │             │
│         │ 1. Scan files   │              │ 1. Embed query  │             │
│         │ 2. Filter excl. │              │ 2. Search DB    │             │
│         │ 3. Chunk code   │              │ 3. Return top-k │             │
│         │ 4. Store in DB  │              │    results      │             │
│         └────────┬────────┘              └────────┬────────┘             │
│                  │                                │                      │
│                  └───────────────┬────────────────┘                      │
│                                  │                                      │
│                                  ▼                                      │
│                    ┌─────────────────────────┐                          │
│                    │   ChromaDB Vector Store │                          │
│                    └────────────┬────────────┘                          │
└─────────────────────────────────┼────────────────────────────────────────┘
                                  │
                                  │ (relevant code chunks)
                                  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      PROMPT LAYER                                         │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │                   Prompt Builder                             │        │
│  │                                                              │        │
│  │  1. Load system template (based on command type)            │        │
│  │  2. Inject retrieved context                                │        │
│  │  3. Add conversation history (for 'ask' command)            │        │
│  │  4. Append user message                                     │        │
│  │  5. Count tokens & truncate if needed                       │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                  │                                      │
│                                  ▼                                      │
│                    ┌─────────────────────────┐                          │
│                    │   Final Prompt Messages │                          │
│                    │   [{role, content},...] │                          │
│                    └────────────┬────────────┘                          │
└─────────────────────────────────┼────────────────────────────────────────┘
                                  │
                                  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      MODEL LAYER                                          │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │               CodeAssistClient                               │        │
│  │                                                              │        │
│  │  ┌─────────────────────────────────────────────────────┐    │        │
│  │  │              LiteLLM Wrapper                        │    │        │
│  │  │                                                     │    │        │
│  │  │  • litellm.completion() call                        │    │        │
│  │  │  • Provider routing (ollama/, openai/, etc.)        │    │        │
│  │  │  • Streaming support                                │    │        │
│  │  │  • Retry logic (exponential backoff)                │    │        │
│  │  │  • Error handling                                   │    │        │
│  │  └─────────────────────────────────────────────────────┘    │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                  │                                      │
│                                  ▼                                      │
│                    ┌─────────────────────────┐                          │
│                    │   External LLM API      │                          │
│                    │   (Ollama/OpenAI/etc.)  │                          │
│                    └────────────┬────────────┘                          │
└─────────────────────────────────┼────────────────────────────────────────┘
                                  │
                                  │ (streamed tokens)
                                  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                           OUTPUT                                          │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  • Stream to terminal (with syntax highlighting)            │        │
│  │  • Write to file (for generate command)                     │        │
│  │  • Show diff (for refactor command)                         │        │
│  │  • Update conversation history (for ask command)            │        │
│  └─────────────────────────────────────────────────────────────┘        │
└──────────────────────────────────────────────────────────────────────────┘
```

## Module Dependencies

```
codeassist/
├── __init__.py          # Package metadata
├── main.py              # CLI entry point (depends on: commands)
│
├── config.py            # Configuration (depends on: pydantic, pyyaml)
│
├── llm/
│   ├── __init__.py
│   ├── client.py        # CodeAssistClient (depends on: litellm, config)
│   └── retry.py         # Retry logic (depends on: tenacity)
│
├── context/
│   ├── __init__.py
│   ├── indexer.py       # File scanning (depends on: pathlib, fnmatch)
│   ├── retriever.py     # Vector search (depends on: chromadb)
│   ├── store.py         # DB wrapper (depends on: chromadb)
│   └── chunker.py       # Code splitting (depends on: tree_sitter)
│
├── commands/
│   ├── __init__.py
│   ├── ask.py           # Interactive chat (depends on: llm, context, prompts)
│   ├── generate.py      # Code gen (depends on: llm, context, prompts)
│   └── refactor.py      # Refactoring (depends on: llm, context, prompts)
│
├── prompts/
│   ├── __init__.py
│   ├── templates.py     # Template definitions (depends on: jinja2)
│   ├── builder.py       # Prompt construction (depends on: templates)
│   └── history.py       # Conversation state (pure Python)
│
└── utils/
    ├── __init__.py
    ├── logging.py       # Logging setup (depends on: logging)
    └── tokens.py        # Token counting (depends on: tiktoken)
```

## Configuration Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   config.yaml   │     │  Environment    │     │   CLI Flags     │
│   (defaults)    │     │   Variables     │     │   (overrides)   │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │   Pydantic Settings     │
                    │   (CodeAssistConfig)    │
                    │                         │
                    │  Priority:              │
                    │  1. CLI flags           │
                    │  2. Env vars            │
                    │  3. config.yaml         │
                    │  4. defaults            │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │   Application-wide      │
                    │   Configuration Object  │
                    └─────────────────────────┘
```

## Error Handling Strategy

```
User Action → Command Handler → Validate Input → Execute → Handle Errors
                                                      │
                    ┌─────────────────────────────────┼──────────────────┐
                    │                                 │                  │
                    ▼                                 ▼                  ▼
            ┌───────────────┐              ┌───────────────┐   ┌───────────────┐
            │ ConfigError   │              │  ContextError │   │   LLMError    │
            │ (missing cfg) │              │ (no files)    │   │ (rate limit)  │
            └───────────────┘              └───────────────┘   └───────────────┘
                    │                                 │                  │
                    ▼                                 ▼                  ▼
            User-friendly                     User-friendly         Auto-retry
            error message                     error message         then error
```

## Extension Points

### Adding a New Provider
Simply configure LiteLLM provider string in config:
```yaml
provider: ollama  # or openai, anthropic, together, etc.
```

### Adding a New Command
1. Create `src/commands/new_command.py`
2. Define Typer command function
3. Import and add to `main.py` app

### Custom Prompt Templates
1. Add template to `src/prompts/templates.py`
2. Reference in command handler
3. Use `PromptBuilder` to construct

### Alternative Vector Stores
Implement the `VectorStore` interface in `src/context/store.py`:
```python
class VectorStore(Protocol):
    def add(self, documents: List[str], metadatas: List[dict]) -> None: ...
    def query(self, query: str, k: int) -> List[Document]: ...
```

## Performance Considerations

1. **Context Retrieval**: ChromaDB queries are O(log n) with HNSW index
2. **Token Limits**: Automatic truncation prevents context window overflow
3. **Streaming**: Responses stream in real-time, no waiting for full completion
4. **Caching**: Future enhancement: cache LLM responses for identical prompts

## Security Considerations

1. **API Keys**: Stored in config.yaml (add to .gitignore) or environment variables
2. **Local Execution**: Default Ollama provider keeps all data local
3. **File Access**: Only reads files in specified directories
4. **No Telemetry**: No analytics or phone-home functionality

## Testing Strategy

- **Unit Tests**: Test individual functions (chunker, prompt builder, etc.)
- **Integration Tests**: Test command handlers with mocked LLM
- **E2E Tests**: Full CLI workflow with test LLM server

See `tests/` directory for implementation.
