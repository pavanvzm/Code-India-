"""
Conversation history management for CodeAssist.

Maintains chat history for multi-turn conversations.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Represents a single message in the conversation."""

    role: str  # 'system', 'user', or 'assistant'
    content: str

    def to_dict(self) -> dict:
        """Convert to dict format for LLM API."""
        return {"role": self.role, "content": self.content}


@dataclass
class ConversationHistory:
    """
    Manages conversation history for multi-turn chats.

    Maintains a list of messages and provides methods to add,
    retrieve, and truncate the conversation.
    """

    messages: list[Message] = field(default_factory=list)
    max_messages: int = 50  # Maximum number of messages to keep
    max_tokens: int = 8000  # Approximate token limit

    def add_message(self, role: str, content: str) -> None:
        """
        Add a message to the conversation.

        Args:
            role: Message role ('user', 'assistant', or 'system').
            content: Message content.
        """
        if role not in ("user", "assistant", "system"):
            logger.warning(f"Invalid message role: {role}")
            return

        self.messages.append(Message(role=role, content=content))
        logger.debug(f"Added {role} message ({len(content)} chars)")

        # Trim if too many messages
        self._trim_if_needed()

    def add_user_message(self, content: str) -> None:
        """Add a user message."""
        self.add_message("user", content)

    def add_assistant_message(self, content: str) -> None:
        """Add an assistant (AI) message."""
        self.add_message("assistant", content)

    def add_system_message(self, content: str) -> None:
        """Add a system message."""
        self.add_message("system", content)

    def _trim_if_needed(self) -> None:
        """Trim history if it exceeds limits."""
        # Trim by message count first
        while len(self.messages) > self.max_messages:
            # Remove oldest non-system message
            for i, msg in enumerate(self.messages):
                if msg.role != "system":
                    self.messages.pop(i)
                    break

        # Estimate tokens and trim if needed
        estimated_tokens = self.estimate_tokens()
        while estimated_tokens > self.max_tokens and len(self.messages) > 1:
            # Remove oldest non-system message
            for i, msg in enumerate(self.messages):
                if msg.role != "system":
                    self.messages.pop(i)
                    break
            estimated_tokens = self.estimate_tokens()

    def estimate_tokens(self) -> int:
        """
        Estimate total tokens in conversation.

        Returns:
            Estimated token count.
        """
        # Rough estimate: 4 characters ≈ 1 token
        total_chars = sum(len(msg.content) for msg in self.messages)
        return total_chars // 4

    def get_messages(self) -> list[dict]:
        """
        Get all messages in API-compatible format.

        Returns:
            List of message dicts with 'role' and 'content'.
        """
        return [msg.to_dict() for msg in self.messages]

    def get_last_message(self) -> Optional[Message]:
        """Get the last message, or None if empty."""
        return self.messages[-1] if self.messages else None

    def clear(self) -> None:
        """Clear all messages."""
        self.messages.clear()
        logger.debug("Cleared conversation history")

    def __len__(self) -> int:
        """Get number of messages in history."""
        return len(self.messages)

    def __bool__(self) -> bool:
        """Check if history has any messages."""
        return len(self.messages) > 0
