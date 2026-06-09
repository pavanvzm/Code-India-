"""
LLM Client for CodeAssist.

Provides a unified interface to any LLM provider via LiteLLM.
"""

import logging
from typing import AsyncGenerator, Callable, Generator, Optional

import litellm
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ..config import CodeAssistConfig

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Base exception for LLM-related errors."""

    pass


class RateLimitError(LLMError):
    """Raised when API rate limit is exceeded."""

    pass


class CodeAssistClient:
    """
    Unified LLM client using LiteLLM for provider abstraction.

    Supports streaming responses, automatic retries, and works with
    any LiteLLM-compatible provider (Ollama, OpenAI, Anthropic, etc.).
    """

    def __init__(self, config: Optional[CodeAssistConfig] = None):
        """
        Initialize the LLM client.

        Args:
            config: Configuration object. If None, uses default config.
        """
        from ..config import get_config

        self.config = config or get_config()
        self._model = self.config.get_model_string()
        self._completion_kwargs = self.config.get_completion_kwargs()

        # Configure litellm
        litellm.set_verbose = False

    @property
    def model(self) -> str:
        """Get the current model name."""
        return self._model

    @retry(
        retry=retry_if_exception_type(RateLimitError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _make_completion_request(
        self, messages: list[dict], stream: bool = False, **kwargs
    ):
        """
        Make a completion request with retry logic.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            stream: Whether to stream the response.
            **kwargs: Additional arguments for litellm.completion().

        Returns:
            Completion response from LiteLLM.

        Raises:
            RateLimitError: If rate limit is exceeded.
            LLMError: For other API errors.
        """
        try:
            combined_kwargs = {**self._completion_kwargs, **kwargs}
            response = litellm.completion(
                messages=messages,
                stream=stream,
                **combined_kwargs,
            )
            return response
        except Exception as e:
            error_str = str(e).lower()
            if "rate limit" in error_str or "429" in error_str:
                logger.warning("Rate limit exceeded, will retry...")
                raise RateLimitError(f"Rate limit exceeded: {e}") from e
            elif "connection" in error_str or "timeout" in error_str:
                logger.error(f"Connection error: {e}")
                raise LLMError(f"Connection error: {e}") from e
            else:
                logger.error(f"LLM API error: {e}")
                raise LLMError(f"API error: {e}") from e

    def complete(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> str:
        """
        Get a non-streaming completion response.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature (0.0-2.0).
            max_tokens: Maximum tokens to generate.
            **kwargs: Additional arguments for litellm.completion().

        Returns:
            The generated text content.

        Raises:
            LLMError: If the API call fails.
        """
        logger.debug(f"Sending completion request to {self.model}")

        response = self._make_completion_request(
            messages=messages,
            stream=False,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

        try:
            content = response.choices[0].message.content
            return content if content else ""
        except (AttributeError, IndexError) as e:
            raise LLMError("Invalid response format from LLM") from e

    def complete_stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> Generator[str, None, None]:
        """
        Get a streaming completion response.

        Yields chunks of text as they are generated.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature (0.0-2.0).
            max_tokens: Maximum tokens to generate.
            **kwargs: Additional arguments for litellm.completion().

        Yields:
            Text chunks as they are generated.

        Raises:
            LLMError: If the API call fails.
        """
        logger.debug(f"Sending streaming completion request to {self.model}")

        try:
            response = self._make_completion_request(
                messages=messages,
                stream=True,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            for chunk in response:
                try:
                    delta = chunk.choices[0].delta
                    content = delta.get("content", "") if delta else ""
                    if content:
                        yield content
                except (AttributeError, IndexError):
                    continue

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            raise

    async def complete_stream_async(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """
        Get an async streaming completion response.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature (0.0-2.0).
            max_tokens: Maximum tokens to generate.
            **kwargs: Additional arguments for litellm.completion().

        Yields:
            Text chunks as they are generated.
        """
        logger.debug(f"Sending async streaming completion request to {self.model}")

        try:
            combined_kwargs = {**self._completion_kwargs, **kwargs}
            response = await litellm.acompletion(
                model=self._model,
                messages=messages,
                stream=True,
                temperature=temperature,
                max_tokens=max_tokens,
                **combined_kwargs,
            )

            async for chunk in response:
                try:
                    delta = chunk.choices[0].delta
                    content = delta.get("content", "") if delta else ""
                    if content:
                        yield content
                except (AttributeError, IndexError):
                    continue

        except Exception as e:
            logger.error(f"Async streaming error: {e}")
            raise

    def count_tokens(self, messages: list[dict]) -> int:
        """
        Estimate the number of tokens in a message list.

        Uses LiteLLM's token counting utility.

        Args:
            messages: List of message dicts with 'role' and 'content'.

        Returns:
            Estimated token count.
        """
        try:
            return litellm.token_counter(model=self._model, messages=messages)
        except Exception:
            # Fallback: rough estimate (4 chars ≈ 1 token)
            total_chars = sum(len(msg.get("content", "")) for msg in messages)
            return total_chars // 4
