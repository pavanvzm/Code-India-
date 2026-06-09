"""
Vector store for CodeAssist context.

Wrapper around ChromaDB for storing and retrieving code chunks.
"""

import logging
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings

from .chunker import Chunk

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB-based vector store for code chunks.

    Provides methods to add chunks and query for similar content.
    Uses placeholder embeddings for MVP (will be enhanced later).
    """

    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        Initialize the vector store.

        Args:
            persist_directory: Directory to persist ChromaDB data.
        """
        self.persist_directory = persist_directory
        Path(persist_directory).mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Get or create collection for code chunks
        self.collection = self.client.get_or_create_collection(
            name="code_chunks",
            metadata={"description": "Code chunks for RAG"},
        )

        logger.info(f"Initialized vector store at {persist_directory}")

    def add_chunks(self, chunks: list[Chunk], embeddings: Optional[list[list[float]]] = None) -> None:
        """
        Add chunks to the vector store.

        Args:
            chunks: List of Chunk objects to add.
            embeddings: Optional pre-computed embeddings. If None, uses placeholder.
        """
        if not chunks:
            return

        ids = []
        documents = []
        metadatas = []
        embeds = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{chunk.file_path}:{chunk.start_line}-{chunk.end_line}"
            
            # Skip if already exists
            existing = self.collection.get(ids=[chunk_id])
            if existing["ids"]:
                logger.debug(f"Chunk already exists: {chunk_id}")
                continue

            ids.append(chunk_id)
            documents.append(chunk.content)
            metadatas.append(chunk.to_metadata())

            # Placeholder embedding (will be replaced with real embeddings)
            # For now, use a simple hash-based pseudo-embedding
            if embeddings is None:
                pseudo_embed = self._pseudo_embedding(chunk.content)
                embeds.append(pseudo_embed)
            else:
                embeds.append(embeddings[i])

        if ids:
            self.collection.add(
                ids=ids,
                embeddings=embeds,
                documents=documents,
                metadatas=metadatas,  # type: ignore[arg-type]
            )
            logger.info(f"Added {len(ids)} chunks to vector store")

    def _pseudo_embedding(self, text: str, dim: int = 384) -> list[float]:
        """
        Generate a pseudo-embedding for MVP.

        This is a placeholder until real embeddings are implemented.
        Uses a simple hash-based approach to generate consistent vectors.

        Args:
            text: Text to embed.
            dim: Embedding dimension.

        Returns:
            Pseudo-embedding vector.
        """
        # Simple deterministic pseudo-embedding based on character codes
        # This is NOT a real embedding - just for MVP testing
        embedding = [0.0] * dim
        for i, char in enumerate(text[:1000]):  # Limit text length
            idx = i % dim
            embedding[idx] += ord(char) / 1000.0

        # Normalize
        norm = sum(x * x for x in embedding) ** 0.5
        if norm > 0:
            embedding = [x / norm for x in embedding]

        return embedding

    def query(
        self,
        query: str,
        k: int = 5,
        filter_metadata: Optional[dict] = None,
    ) -> list[dict]:
        """
        Query for similar chunks.

        Args:
            query: Query text.
            k: Number of results to return.
            filter_metadata: Optional metadata filter.

        Returns:
            List of result dicts with 'content', 'metadata', and 'distance'.
        """
        # Generate pseudo-embedding for query
        query_embedding = self._pseudo_embedding(query)

        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"],
            )

            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    formatted_results.append({
                        "content": doc,
                        "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                        "distance": results["distances"][0][i] if results["distances"] else 0.0,
                    })

            return formatted_results

        except Exception as e:
            logger.error(f"Query error: {e}")
            return []

    def count(self) -> int:
        """Get total number of chunks in the store."""
        return self.collection.count()

    def reset(self) -> None:
        """Clear all chunks from the store."""
        self.client.delete_collection("code_chunks")
        self.collection = self.client.get_or_create_collection(
            name="code_chunks",
            metadata={"description": "Code chunks for RAG"},
        )
        logger.info("Reset vector store")

    def delete_by_file(self, file_path: str) -> int:
        """
        Delete all chunks from a specific file.

        Args:
            file_path: Path of the file to delete.

        Returns:
            Number of chunks deleted.
        """
        # Get all IDs matching the file path
        # Note: ChromaDB doesn't support wildcard filtering, so we need to get all
        # and filter manually, or use a different approach
        count = 0
        # For simplicity, we'll just log this limitation
        logger.warning(f"Delete by file not fully implemented: {file_path}")
        return count
