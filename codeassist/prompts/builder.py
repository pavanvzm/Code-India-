"""
Prompt builder for CodeAssist.

Constructs complete prompts with system messages, context, and conversation history.
"""

import logging
from typing import Optional

from .history import ConversationHistory
from .templates import PromptTemplates

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Build complete prompts for LLM requests.

    Combines system prompts, retrieved context, conversation history,
    and user input into properly formatted message lists.
    """

    def __init__(
        self,
        task_type: str = "ask",
        custom_system_prompt: Optional[str] = None,
    ):
        """
        Initialize the prompt builder.

        Args:
            task_type: Type of task ('ask', 'generate', or 'refactor').
            custom_system_prompt: Optional custom system prompt.
        """
        self.task_type = task_type
        self.system_prompt = PromptTemplates.get_system_prompt(
            task_type, custom_system_prompt
        )
        self.history = ConversationHistory()

        # Add system message to history
        self.history.add_system_message(self.system_prompt)

    def build_messages(
        self,
        user_input: str,
        context: Optional[str] = None,
        include_context: bool = True,
    ) -> list[dict]:
        """
        Build a complete message list for the LLM.

        Args:
            user_input: The user's current input.
            context: Optional retrieved context from vector store.
            include_context: Whether to include context in the message.

        Returns:
            List of message dicts ready for LLM API.
        """
        # Build user message with optional context
        user_message = PromptTemplates.build_user_message(
            user_input=user_input,
            context=context,
            include_context=include_context,
        )

        # Add to history
        self.history.add_user_message(user_message)

        # Return full conversation history
        return self.history.get_messages()

    def add_response(self, response: str) -> None:
        """
        Add an assistant response to the conversation history.

        Args:
            response: The LLM's response text.
        """
        self.history.add_assistant_message(response)

    def build_single_turn(
        self,
        user_input: str,
        context: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> list[dict]:
        """
        Build a single-turn prompt (no conversation history).

        Useful for generate/refactor commands that don't need history.

        Args:
            user_input: The user's request.
            context: Optional retrieved context.
            system_prompt: Optional override system prompt.

        Returns:
            List of message dicts for single-turn request.
        """
        messages = []

        # System message
        sys_prompt = system_prompt or PromptTemplates.get_system_prompt(self.task_type)
        messages.append({"role": "system", "content": sys_prompt})

        # User message with optional context
        user_message = PromptTemplates.build_user_message(
            user_input=user_input,
            context=context,
            include_context=context is not None,
        )
        messages.append({"role": "user", "content": user_message})

        return messages

    def clear_history(self) -> None:
        """Clear conversation history and reset to initial state."""
        self.history.clear()
        self.history.add_system_message(self.system_prompt)

    def get_token_count(self) -> int:
        """Estimate total tokens in current conversation."""
        return self.history.estimate_tokens()
