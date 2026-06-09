"""
Code refactoring command for CodeAssist.

Refactors existing code based on natural language instructions.
"""

import difflib
import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from ..config import get_config
from ..context.indexer import Indexer
from ..context.retriever import Retriever
from ..llm.client import CodeAssistClient, LLMError
from ..prompts.builder import PromptBuilder

logger = logging.getLogger(__name__)
console = Console()


def create_diff(original: str, modified: str, filepath: str = "file") -> str:
    """
    Create a unified diff between two strings.

    Args:
        original: Original file content.
        modified: Modified file content.
        filepath: Name to show in diff header.

    Returns:
        Unified diff string.
    """
    original_lines = original.splitlines(keepends=True)
    modified_lines = modified.splitlines(keepends=True)

    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile=f"a/{filepath}",
        tofile=f"b/{filepath}",
        n=3,
    )

    return "".join(diff)


def refactor_command(
    file_path: Path = typer.Argument(
        ...,
        help="Path to the file to refactor",
    ),
    instruction: str = typer.Option(
        ...,
        "--instruction",
        "-i",
        help="Refactoring instruction (what changes to make)",
    ),
    apply: bool = typer.Option(
        False,
        "--apply",
        "-a",
        help="Apply changes directly to the file",
    ),
    no_diff: bool = typer.Option(
        False,
        "--no-diff",
        help="Show full output instead of diff",
    ),
) -> None:
    """
    Refactor code based on natural language instructions.

    Read a file, apply refactoring changes while preserving functionality,
    and show the proposed changes as a diff.

    Examples:

        codeassist refactor ./main.py -i "Add type hints to all functions"

        codeassist refactor ./utils.py -i "Extract duplicate code into helper function"

        codeassist refactor ./api.py -i "Add error handling" --apply
    """
    config = get_config()

    # Validate file exists
    if not file_path.exists():
        console.print(f"[red]Error: File not found: {file_path}[/red]")
        raise typer.Exit(code=1)

    if not file_path.is_file():
        console.print(f"[red]Error: Not a file: {file_path}[/red]")
        raise typer.Exit(code=1)

    # Read original file
    try:
        original_code = file_path.read_text(encoding="utf-8")
    except OSError as e:
        console.print(f"[red]Error reading file: {e}[/red]")
        raise typer.Exit(code=1)

    console.print(
        Panel.fit(
            f"[bold blue]Refactoring:[/bold blue] {file_path}\n"
            f"[bold]Instruction:[/bold] {instruction}",
            border_style="blue",
        )
    )

    # Initialize components
    client = CodeAssistClient(config)
    
    # Build custom system prompt for this refactoring task
    custom_system_prompt = f"""You are CodeAssist, an expert code refactoring assistant.
Your task is to refactor the provided code according to this instruction:

**INSTRUCTION**: {instruction}

Guidelines:
- Maintain the original functionality unless explicitly asked to change it
- Improve code quality, readability, and maintainability
- Follow DRY (Don't Repeat Yourself) principles
- Ensure type safety and proper error handling
- Output ONLY the complete refactored code, no explanations

The user will provide the current code. Return the complete refactored version."""

    prompt_builder = PromptBuilder(
        task_type="refactor",
        custom_system_prompt=custom_system_prompt,
    )

    # Load file context
    context = None
    try:
        indexer = Indexer(exclude_patterns=config.exclude_patterns)
        indexer.index_file(str(file_path))
        retriever = Retriever(indexer.vector_store)
        context = retriever.get_relevant_context(instruction)
    except Exception as e:
        logger.warning(f"Context loading failed: {e}")
        # Continue without context

    # Build messages with the file content
    user_message = f"Here is the code to refactor:\n\n```{file_path.suffix.lstrip('.')}\n{original_code}\n```\n\nPlease refactor it according to your instruction."

    messages = prompt_builder.build_single_turn(
        user_input=user_message,
        context=context,
    )

    # Get refactored code
    refactored_code = ""

    try:
        console.print("\n[dim]Generating refactored code...[/dim]\n")
        
        # Use non-streaming for cleaner diff output
        refactored_code = client.complete(messages, temperature=0.3)

    except LLMError as e:
        console.print(f"\n[red]Error during refactoring: {e}[/red]")
        logger.error(f"LLM error: {e}")
        raise typer.Exit(code=1)

    # Clean up the response (remove markdown code blocks if present)
    refactored_code = refactored_code.strip()
    if refactored_code.startswith("```"):
        # Remove opening ```language
        lines = refactored_code.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        refactored_code = "\n".join(lines)

    # Show results
    if no_diff:
        console.print("\n[bold blue]Refactored Code:[/bold blue]\n")
        syntax = Syntax(refactored_code, lexer=file_path.suffix.lstrip("."), line_numbers=True)
        console.print(syntax)
    else:
        # Show diff
        diff = create_diff(original_code, refactored_code, str(file_path))
        
        if not diff.strip():
            console.print("[green]✓ No changes needed (code already matches instruction)[/green]")
        else:
            console.print("\n[bold blue]Proposed Changes:[/bold blue]\n")
            # Colorize diff output
            for line in diff.split("\n"):
                if line.startswith("+") and not line.startswith("+++"):
                    console.print(f"[green]{line}[/green]")
                elif line.startswith("-") and not line.startswith("---"):
                    console.print(f"[red]{line}[/red]")
                elif line.startswith("@"):
                    console.print(f"[cyan]{line}[/cyan]")
                else:
                    console.print(f"[dim]{line}[/dim]")

    # Apply changes if requested
    if apply:
        if diff.strip():
            confirm = typer.confirm("Apply these changes?")
            if confirm:
                try:
                    file_path.write_text(refactored_code, encoding="utf-8")
                    console.print(f"\n[green]✓ Changes applied to {file_path}[/green]")
                except OSError as e:
                    console.print(f"\n[red]Error writing file: {e}[/red]")
                    raise typer.Exit(code=1)
        else:
            console.print("\n[yellow]No changes to apply[/yellow]")
