"""
Code generation command for CodeAssist.

Generates code from natural language descriptions.
"""

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from ..config import get_config
from ..context.indexer import Indexer
from ..context.retriever import Retriever
from ..llm.client import CodeAssistClient, LLMError
from ..prompts.builder import PromptBuilder

logger = logging.getLogger(__name__)
console = Console()


def generate_command(
    description: str = typer.Argument(
        ...,
        help="Description of the code to generate",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (defaults to stdout)",
    ),
    context_path: Optional[Path] = typer.Option(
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

    Provide a description of what you want to create, and CodeAssist will
    generate the corresponding code. Optionally provide context files to
    inform the generation.

    Examples:

        codeassist generate "Create a FastAPI endpoint for user login"

        codeassist generate "Add a delete method" --context ./repository.py

        codeassist generate "Create a Pydantic model" --output models.py
    """
    config = get_config()

    console.print(
        Panel.fit(
            f"[bold blue]Generating code for:[/bold blue]\n{description}",
            border_style="blue",
        )
    )

    # Initialize components
    client = CodeAssistClient(config)
    prompt_builder = PromptBuilder(task_type="generate")

    # Gather context
    context = None
    if context_path:
        console.print(f"[dim]Loading context from {context_path}...[/dim]")
        try:
            indexer = Indexer(exclude_patterns=config.exclude_patterns)
            if context_path.is_file():
                indexer.index_file(str(context_path))
            elif context_path.is_dir():
                indexer.index_directory(str(context_path))
            retriever = Retriever(indexer.vector_store)
            context = retriever.get_relevant_context(description)
            if context:
                console.print(f"[green]✓ Context loaded[/green]")
            else:
                console.print("[yellow]⚠ No relevant context found[/yellow]")
        except Exception as e:
            console.print(f"[yellow]⚠ Context loading failed: {e}[/yellow]")

    # Build messages
    messages = prompt_builder.build_single_turn(
        user_input=description,
        context=context,
    )

    # Generate code
    generated_code = ""

    try:
        if no_stream:
            generated_code = client.complete(messages)
            console.print()  # Add newline
        else:
            console.print("\n[bold blue]Generated Code:[/bold blue]\n")
            for chunk in client.complete_stream(messages):
                generated_code += chunk
                console.print(chunk, end="", markup=False)
            console.print()  # Final newline

    except LLMError as e:
        console.print(f"\n[red]Error generating code: {e}[/red]")
        logger.error(f"LLM error: {e}")
        raise typer.Exit(code=1)

    # Write to file if specified
    if output:
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(generated_code)
            console.print(f"\n[green]✓ Code written to {output}[/green]")
        except OSError as e:
            console.print(f"\n[red]Error writing to file: {e}[/red]")
            raise typer.Exit(code=1)
    elif not no_stream:
        # Already streamed to console
        pass
    else:
        # Print full output if not streamed
        console.print(Markdown(f"```\n{generated_code}\n```"))
