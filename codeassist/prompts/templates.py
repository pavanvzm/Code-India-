"""
Prompt templates for CodeAssist.

Defines system prompts and templates for different task types.
"""

from typing import Optional


class PromptTemplates:
    """
    Collection of prompt templates for different tasks.

    Each template can be rendered with context and user input.
    """

    # System prompt for interactive chat (ask command)
    SYSTEM_ASK = """You are CodeAssist, an expert AI coding assistant. You help developers with:
- Answering programming questions
- Explaining code concepts
- Debugging issues
- Suggesting best practices
- Providing code examples

You are knowledgeable about multiple programming languages and frameworks.
When providing code examples, ensure they are:
- Correct and follow best practices
- Include necessary imports and dependencies
- Have clear variable names
- Include comments when helpful

Be concise but thorough. If the user's question is ambiguous, ask clarifying questions."""

    # System prompt for code generation (generate command)
    SYSTEM_GENERATE = """You are CodeAssist, an expert code generation assistant.
Your task is to generate high-quality, production-ready code based on the user's description.

Guidelines:
- Write clean, well-structured code following best practices
- Include all necessary imports and dependencies
- Use meaningful variable and function names
- Add docstrings and comments where appropriate
- Handle errors and edge cases
- Follow language-specific conventions
- Make the code modular and maintainable

Output ONLY the code, no explanations unless specifically requested.
If additional context is provided, incorporate it appropriately."""

    # System prompt for refactoring (refactor command)
    SYSTEM_REFACTOR = """You are CodeAssist, an expert code refactoring assistant.
Your task is to refactor code according to the user's instructions while preserving functionality.

Guidelines:
- Maintain the original functionality unless explicitly asked to change it
- Improve code quality, readability, and maintainability
- Follow DRY (Don't Repeat Yourself) principles
- Apply appropriate design patterns when beneficial
- Ensure type safety and proper error handling
- Keep the refactored code well-documented

When refactoring:
1. First understand the current code structure
2. Apply the requested changes systematically
3. Ensure no functionality is lost
4. Output the complete refactored code

If the refactoring involves significant changes, briefly explain what was changed."""

    @classmethod
    def get_system_prompt(
        cls,
        task_type: str,
        custom_system_prompt: Optional[str] = None,
    ) -> str:
        """
        Get the system prompt for a task type.

        Args:
            task_type: One of 'ask', 'generate', or 'refactor'.
            custom_system_prompt: Optional custom system prompt to override default.

        Returns:
            System prompt string.
        """
        if custom_system_prompt:
            return custom_system_prompt

        prompts = {
            "ask": cls.SYSTEM_ASK,
            "generate": cls.SYSTEM_GENERATE,
            "refactor": cls.SYSTEM_REFACTOR,
        }

        return prompts.get(task_type, cls.SYSTEM_ASK)

    @classmethod
    def build_context_section(cls, context: str) -> str:
        """
        Build a formatted context section for the prompt.

        Args:
            context: Retrieved context from vector store.

        Returns:
            Formatted context section string.
        """
        if not context.strip():
            return ""

        return f"""
## Relevant Context

The following code snippets may be relevant to your task:

{context}

Use this context to inform your response, but do not simply repeat it.
Integrate the relevant information into a helpful answer.
"""

    @classmethod
    def build_user_message(
        cls,
        user_input: str,
        context: Optional[str] = None,
        include_context: bool = True,
    ) -> str:
        """
        Build a complete user message with optional context.

        Args:
            user_input: The user's question or request.
            context: Optional retrieved context.
            include_context: Whether to include context in the message.

        Returns:
            Complete user message string.
        """
        if include_context and context:
            context_section = cls.build_context_section(context)
            return f"{context_section}\n\n## User Request\n\n{user_input}"
        else:
            return user_input
