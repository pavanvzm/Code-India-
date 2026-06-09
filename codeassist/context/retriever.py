"""
Context retriever for CodeAssist.

Queries the vector store to find relevant code chunks for a given query.
"""

import logging
from typing import Optional

from .store import VectorStore

logger = logging.getLogger(__name__)


class Retriever:
    """
    Retrieve relevant code context from the vector store.

    Uses similarity search to find code chunks related to a query.
    """

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        top_k: int = 5,
    ):
        """
        Initialize the retriever.

        Args:
            vector_store: Vector store instance. Creates default if None.
            top_k: Number of results to retrieve.
        """
        self.vector_store = vector_store or VectorStore()
        self.top_k = top_k

    def retrieve(
        self,
        query: str,
        k: Optional[int] = None,
        filter_metadata: Optional[dict] = None,
    ) -> list[dict]:
        """
        Retrieve relevant code chunks for a query.

        Args:
            query: The search query.
            k: Number of results (overrides default top_k).
            filter_metadata: Optional metadata filter.

        Returns:
            List of relevant chunks with content and metadata.
        """
        k = k or self.top_k
        results = self.vector_store.query(
            query=query,
            k=k,
            filter_metadata=filter_metadata,
        )

        logger.debug(f"Retrieved {len(results)} chunks for query: {query[:50]}...")
        return results

    def retrieve_by_file(
        self,
        query: str,
        file_path: str,
        k: Optional[int] = None,
    ) -> list[dict]:
        """
        Retrieve relevant chunks from a specific file.

        Args:
            query: The search query.
            file_path: File path to filter by.
            k: Number of results (overrides default top_k).

        Returns:
            List of relevant chunks from the specified file.
        """
        # Filter by file path in metadata
        filter_metadata = {"file_path": file_path}
        return self.retrieve(query, k=k, filter_metadata=filter_metadata)

    def get_relevant_context(
        self,
        query: str,
        max_tokens: int = 4000,
    ) -> str:
        """
        Get formatted context string for prompt injection.

        Retrieves relevant chunks and formats them into a context string
        that can be injected into prompts.

        Args:
            query: The search query.
            max_tokens: Maximum tokens for context (rough estimate).

        Returns:
            Formatted context string.
        """
        results = self.retrieve(query)

        if not results:
            return ""

        context_parts = []
        current_tokens = 0
        estimated_token_limit = max_tokens

        for result in results:
            content = result.get("content", "")
            metadata = result.get("metadata", {})
            file_path = metadata.get("file_path", "unknown")
            start_line = metadata.get("start_line", 0)
            end_line = metadata.get("end_line", 0)

            # Rough token estimation (4 chars ≈ 1 token)
            content_tokens = len(content) // 4

            if current_tokens + content_tokens > estimated_token_limit:
                break

            context_parts.append(
                f"### File: {file_path} (lines {start_line}-{end_line})\n"
                f"```\n{content}\n```\n"
            )
            current_tokens += content_tokens

        if not context_parts:
            return ""

        return "\n".join(context_parts)

    def count_indexed_chunks(self) -> int:
        """Get total number of indexed chunks."""
        return self.vector_store.count()
