"""
Interactive chat command for CodeAssist.

Provides a REPL-style interface for conversational coding assistance.
"""

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from ..config import get_config
from ..context.indexer import Indexer
from ..context.retriever import Retriever
from ..llm.client import CodeAssistClient, LLMError
from ..prompts.builder import PromptBuilder

logger = logging.getLogger(__name__)
console = Console()


def ask_command(
    directory: Optional[Path] = typer.Argument(
        None,
        help="Directory to index for context (defaults to current directory)",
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

    Engage in a conversation about code, ask questions, get explanations,
    and receive coding assistance. The AI maintains conversation history
    and can reference your codebase context.
    """
    config = get_config()

    console.print(
        Panel.fit(
            "[bold blue]CodeAssist Interactive Chat[/bold blue]\n\n"
            "Type your questions or requests. Use [bold]/quit[/bold] to exit, "
            "[bold]/clear[/bold] to clear history.",
            border_style="blue",
        )
    )

    # Initialize components
    client = CodeAssistClient(config)
    prompt_builder = PromptBuilder(task_type="ask")

    # Set up context if enabled
    indexer = None
    retriever = None
    if not no_context:
        target_dir = str(directory) if directory else "."
        console.print(f"[dim]Indexing {target_dir} for context...[/dim]")
        try:
            indexer = Indexer(exclude_patterns=config.exclude_patterns)
            chunks_indexed = indexer.index_directory(target_dir)
            retriever = Retriever(indexer.vector_store)
            console.print(f"[green]✓ Indexed {chunks_indexed} code chunks[/green]")
        except Exception as e:
            console.print(f"[yellow]⚠ Context indexing failed: {e}[/yellow]")
            console.print("[dim]Continuing without context...[/dim]")

    # Interactive loop
    while True:
        try:
            # Get user input
            user_input = console.input("\n[bold green]You:[/bold green] ").strip()

            if not user_input:
                continue

            # Handle commands
            if user_input.lower() in ("/quit", "/exit", ":q"):
                console.print("[blue]Goodbye! 👋[/blue]")
                break

            if user_input.lower() in ("/clear", "/reset"):
                prompt_builder.clear_history()
                console.print("[dim]Conversation history cleared.[/dim]")
                continue

            # Retrieve context if available
            context = None
            if retriever and not no_context:
                context = retriever.get_relevant_context(user_input)

            # Build messages
            messages = prompt_builder.build_messages(
                user_input=user_input,
                context=context,
                include_context=context is not None,
            )

            # Stream response
            console.print("\n[bold blue]CodeAssist:[/bold blue]")
            full_response = ""

            try:
                for chunk in client.complete_stream(messages):
                    full_response += chunk
                    console.print(chunk, end="", markup=False)

                console.print()  # Newline after response

                # Add response to history
                prompt_builder.add_response(full_response)

            except LLMError as e:
                console.print(f"\n[red]Error: {e}[/red]")
                logger.error(f"LLM error: {e}")

        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Type /quit to exit.[/yellow]")
            continue
        except EOFError:
            console.print("\n[blue]Goodbye! 👋[/blue]")
            break
        except Exception as e:
            console.print(f"\n[red]Unexpected error: {e}[/red]")
            logger.exception("Unexpected error in ask command")
