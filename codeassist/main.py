"""
CodeAssist CLI - The Free, Model-Agnostic AI Coding Assistant

Main entry point for the CodeAssist command-line interface.
"""

import logging
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from . import __version__
from .commands.ask import ask_command
from .commands.generate import generate_command
from .commands.refactor import refactor_command
from .config import get_config
from .utils.logging_config import setup_logging

# Initialize Typer app
app = typer.Typer(
    name="codeassist",
    help="The Free, Model-Agnostic AI Coding CLI",
    add_completion=True,
)

console = Console()


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        console.print(f"[bold blue]CodeAssist[/bold blue] v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
    config_file: Optional[str] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to config file (default: ./config.yaml)",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Enable verbose logging",
    ),
) -> None:
    """
    CodeAssist - Your AI coding assistant.

    A free, privacy-first, model-agnostic CLI tool for code generation,
    refactoring, and conversational programming assistance.
    """
    # Load configuration
    config = get_config(config_file)

    # Set up logging
    log_level = "DEBUG" if verbose else config.log_level
    setup_logging(
        log_level=log_level,
        log_file=config.log_file,
        console_output=False,  # We handle console output via Rich
    )


@app.command("ask")
def ask(
    directory: Optional[str] = typer.Argument(
        None,
        help="Directory to index for context",
    ),
    no_context: bool = typer.Option(
        False,
        "--no-context",
        "-n",
        help="Disable context retrieval",
    ),
) -> None:
    """
    Start an interactive chat session with CodeAssist.

    Engage in conversation about code, ask questions, and get
    context-aware coding assistance.
    """
    from pathlib import Path

    dir_path = Path(directory) if directory else None
    ask_command(directory=dir_path, no_context=no_context)


@app.command("generate")
def generate(
    description: str = typer.Argument(
        ...,
        help="Description of the code to generate",
    ),
    output: Optional[str] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path",
    ),
    context_path: Optional[str] = typer.Option(
        None,
        "--context",
        "-c",
        help="File or directory to use as context",
    ),
    no_stream: bool = typer.Option(
        False,
        "--no-stream",
        help="Disable streaming output",
    ),
) -> None:
    """
    Generate code from a natural language description.

    Provide a description and get production-ready code output.
    """
    from pathlib import Path

    output_path = Path(output) if output else None
    context_p = Path(context_path) if context_path else None
    generate_command(
        description=description,
        output=output_path,
        context_path=context_p,
        no_stream=no_stream,
    )


@app.command("refactor")
def refactor(
    file_path: str = typer.Argument(
        ...,
        help="Path to the file to refactor",
    ),
    instruction: str = typer.Option(
        ...,
        "--instruction",
        "-i",
        help="Refactoring instruction",
    ),
    apply: bool = typer.Option(
        False,
        "--apply",
        "-a",
        help="Apply changes directly",
    ),
    no_diff: bool = typer.Option(
        False,
        "--no-diff",
        help="Show full output instead of diff",
    ),
) -> None:
    """
    Refactor code based on natural language instructions.

    Read a file, apply changes while preserving functionality,
    and show the proposed changes as a diff.
    """
    from pathlib import Path

    refactor_command(
        file_path=Path(file_path),
        instruction=instruction,
        apply=apply,
        no_diff=no_diff,
    )


@app.command("info")
def info() -> None:
    """
    Show current configuration and system information.
    """
    config = get_config()

    console.print(
        Panel.fit(
            "[bold blue]CodeAssist Configuration[/bold blue]",
            border_style="blue",
        )
    )

    console.print("\n[bold]Provider:[/bold]")
    console.print(f"  • Provider: {config.provider}")
    console.print(f"  • Model: {config.model_name}")
    console.print(f"  • Base URL: {config.base_url or 'default'}")
    console.print(f"  • API Key: {'set' if config.api_key else 'not set'}")

    console.print("\n[bold]Context:[/bold]")
    console.print(f"  • Max Tokens: {config.context_max_tokens}")
    console.print(f"  • ChromaDB Path: {config.chroma_db_path}")
    console.print(f"  • Exclude Patterns: {len(config.exclude_patterns)} patterns")

    console.print("\n[bold]Logging:[/bold]")
    console.print(f"  • Level: {config.log_level}")
    console.print(f"  • File: {config.log_file}")

    console.print(f"\n[dim]Version: {__version__}[/dim]")


@app.command("index")
def index(
    directory: str = typer.Argument(
        ".",
        help="Directory to index",
    ),
    clear: bool = typer.Option(
        False,
        "--clear",
        help="Clear existing index before indexing",
    ),
) -> None:
    """
    Index a directory for context retrieval.

    Pre-index your codebase for faster context retrieval during chats.
    """
    from .context.indexer import Indexer

    config = get_config()

    console.print(f"[dim]Indexing {directory}...[/dim]")

    try:
        indexer = Indexer(exclude_patterns=config.exclude_patterns)

        if clear:
            console.print("[yellow]Clearing existing index...[/yellow]")
            indexer.clear_index()

        chunks = indexer.index_directory(directory)
        console.print(f"[green]✓ Indexed {chunks} code chunks[/green]")
        console.print(f"[dim]Total in store: {indexer.get_indexed_count()} chunks[/dim]")

    except Exception as e:
        console.print(f"[red]Error indexing: {e}[/red]")
        logging.exception("Index error")
        raise typer.Exit(code=1)


def main_entry() -> None:
    """Entry point for the CLI script."""
    app()


if __name__ == "__main__":
    main_entry()
