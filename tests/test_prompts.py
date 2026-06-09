"""Tests for prompt templates and builder."""

import pytest

from codeassist.prompts.builder import PromptBuilder
from codeassist.prompts.history import ConversationHistory, Message
from codeassist.prompts.templates import PromptTemplates


class TestPromptTemplates:
    """Test cases for PromptTemplates class."""

    def test_system_ask_not_empty(self):
        """Test that SYSTEM_ASK template is not empty."""
        assert len(PromptTemplates.SYSTEM_ASK) > 0
        assert "CodeAssist" in PromptTemplates.SYSTEM_ASK

    def test_system_generate_not_empty(self):
        """Test that SYSTEM_GENERATE template is not empty."""
        assert len(PromptTemplates.SYSTEM_GENERATE) > 0
        assert "code" in PromptTemplates.SYSTEM_GENERATE.lower()

    def test_system_refactor_not_empty(self):
        """Test that SYSTEM_REFACTOR template is not empty."""
        assert len(PromptTemplates.SYSTEM_REFACTOR) > 0
        assert "refactor" in PromptTemplates.SYSTEM_REFACTOR.lower()

    def test_get_system_prompt_ask(self):
        """Test getting system prompt for ask task."""
        prompt = PromptTemplates.get_system_prompt("ask")
        assert prompt == PromptTemplates.SYSTEM_ASK

    def test_get_system_prompt_generate(self):
        """Test getting system prompt for generate task."""
        prompt = PromptTemplates.get_system_prompt("generate")
        assert prompt == PromptTemplates.SYSTEM_GENERATE

    def test_get_system_prompt_refactor(self):
        """Test getting system prompt for refactor task."""
        prompt = PromptTemplates.get_system_prompt("refactor")
        assert prompt == PromptTemplates.SYSTEM_REFACTOR

    def test_get_system_prompt_custom(self):
        """Test getting custom system prompt."""
        custom = "Custom system prompt"
        prompt = PromptTemplates.get_system_prompt("ask", custom_system_prompt=custom)
        assert prompt == custom

    def test_get_system_prompt_default(self):
        """Test getting default prompt for unknown task type."""
        prompt = PromptTemplates.get_system_prompt("unknown")
        assert prompt == PromptTemplates.SYSTEM_ASK

    def test_build_context_section_empty(self):
        """Test building context section with empty context."""
        result = PromptTemplates.build_context_section("")
        assert result == ""

    def test_build_context_section_with_content(self):
        """Test building context section with content."""
        context = "Some code here"
        result = PromptTemplates.build_context_section(context)
        
        assert "Relevant Context" in result
        assert "Some code here" in result

    def test_build_user_message_no_context(self):
        """Test building user message without context."""
        result = PromptTemplates.build_user_message(
            "What is Python?",
            context=None,
            include_context=False,
        )
        assert result == "What is Python?"

    def test_build_user_message_with_context(self):
        """Test building user message with context."""
        result = PromptTemplates.build_user_message(
            "Explain this code",
            context="print('hello')",
            include_context=True,
        )
        
        assert "Relevant Context" in result
        assert "print('hello')" in result
        assert "Explain this code" in result


class TestConversationHistory:
    """Test cases for ConversationHistory class."""

    def test_initial_history_empty(self):
        """Test that initial history is empty."""
        history = ConversationHistory()
        assert len(history) == 0
        assert not history

    def test_add_user_message(self):
        """Test adding user message."""
        history = ConversationHistory()
        history.add_user_message("Hello")
        
        assert len(history) == 1
        msg = history.get_last_message()
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_add_assistant_message(self):
        """Test adding assistant message."""
        history = ConversationHistory()
        history.add_assistant_message("Hi there!")
        
        assert len(history) == 1
        msg = history.get_last_message()
        assert msg.role == "assistant"

    def test_add_system_message(self):
        """Test adding system message."""
        history = ConversationHistory()
        history.add_system_message("System init")
        
        assert len(history) == 1
        msg = history.get_last_message()
        assert msg.role == "system"

    def test_add_invalid_role(self):
        """Test adding message with invalid role."""
        history = ConversationHistory()
        history.add_message("invalid", "content")
        
        # Should not add the message
        assert len(history) == 0

    def test_get_messages(self):
        """Test getting messages as dict list."""
        history = ConversationHistory()
        history.add_user_message("Hello")
        history.add_assistant_message("Hi")
        
        messages = history.get_messages()
        
        assert len(messages) == 2
        assert messages[0] == {"role": "user", "content": "Hello"}
        assert messages[1] == {"role": "assistant", "content": "Hi"}

    def test_clear_history(self):
        """Test clearing history."""
        history = ConversationHistory()
        history.add_user_message("Hello")
        history.clear()
        
        assert len(history) == 0

    def test_estimate_tokens(self):
        """Test token estimation."""
        history = ConversationHistory()
        history.add_user_message("Hello world")  # ~3 tokens
        
        tokens = history.estimate_tokens()
        assert tokens > 0


class TestPromptBuilder:
    """Test cases for PromptBuilder class."""

    def test_builder_init_ask(self):
        """Test builder initialization for ask task."""
        builder = PromptBuilder(task_type="ask")
        assert builder.task_type == "ask"
        assert builder.system_prompt == PromptTemplates.SYSTEM_ASK

    def test_builder_init_generate(self):
        """Test builder initialization for generate task."""
        builder = PromptBuilder(task_type="generate")
        assert builder.task_type == "generate"

    def test_builder_init_custom_prompt(self):
        """Test builder with custom system prompt."""
        custom = "Custom prompt"
        builder = PromptBuilder(task_type="ask", custom_system_prompt=custom)
        assert builder.system_prompt == custom

    def test_build_messages(self):
        """Test building messages with user input."""
        builder = PromptBuilder(task_type="ask")
        messages = builder.build_messages("Hello")
        
        # Should have system + user message
        assert len(messages) >= 2
        assert messages[-1]["role"] == "user"

    def test_build_messages_with_context(self):
        """Test building messages with context."""
        builder = PromptBuilder(task_type="ask")
        messages = builder.build_messages(
            "Explain this",
            context="Some code",
            include_context=True,
        )
        
        # Check context is included
        last_msg = messages[-1]["content"]
        assert "Some code" in last_msg

    def test_add_response(self):
        """Test adding response to history."""
        builder = PromptBuilder(task_type="ask")
        builder.build_messages("Hello")
        builder.add_response("Hi there!")
        
        # Should have system + user + assistant
        assert len(builder.history) >= 3

    def test_build_single_turn(self):
        """Test building single-turn prompt."""
        builder = PromptBuilder(task_type="generate")
        messages = builder.build_single_turn("Create a function")
        
        # System + user only
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

    def test_clear_history(self):
        """Test clearing builder history."""
        builder = PromptBuilder(task_type="ask")
        builder.build_messages("Hello")
        builder.add_response("Hi")
        builder.clear_history()
        
        # Should only have system message
        assert len(builder.history) == 1
        assert builder.history.messages[0].role == "system"
