"""
Code chunking utilities for CodeAssist.

Splits code files into manageable chunks for vector indexing.
Uses simple character-based chunking with overlap for MVP.
"""

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Represents a chunk of code."""

    content: str
    file_path: str
    start_line: int
    end_line: int
    language: Optional[str] = None

    def __hash__(self) -> int:
        return hash((self.file_path, self.start_line, self.end_line))

    def to_metadata(self) -> dict:
        """Convert chunk to metadata dict for vector store."""
        return {
            "file_path": self.file_path,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "language": self.language or "unknown",
        }


class Chunker:
    """
    Split code files into chunks for indexing.

    Uses character-based chunking with configurable overlap.
    Future enhancement: AST-aware chunking with tree-sitter.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        """
        Initialize the chunker.

        Args:
            chunk_size: Maximum characters per chunk.
            chunk_overlap: Characters of overlap between chunks.
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _detect_language(self, file_path: str) -> Optional[str]:
        """
        Detect programming language from file extension.

        Args:
            file_path: Path to the file.

        Returns:
            Language name or None if unknown.
        """
        ext_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".java": "java",
            ".cpp": "cpp",
            ".c": "c",
            ".h": "cpp",
            ".hpp": "cpp",
            ".rs": "rust",
            ".go": "go",
            ".rb": "ruby",
            ".php": "php",
            ".swift": "swift",
            ".kt": "kotlin",
            ".scala": "scala",
            ".cs": "csharp",
            ".sh": "bash",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".json": "json",
            ".xml": "xml",
            ".html": "html",
            ".css": "css",
            ".sql": "sql",
            ".md": "markdown",
        }

        suffix = file_path.lower()
        for ext, lang in ext_map.items():
            if suffix.endswith(ext):
                return lang
        return None

    def chunk_file(self, file_path: str, content: str) -> list[Chunk]:
        """
        Split a file's content into chunks.

        Args:
            file_path: Path to the file (for metadata).
            content: File content as string.

        Returns:
            List of Chunk objects.
        """
        if not content.strip():
            return []

        language = self._detect_language(file_path)
        lines = content.split("\n")
        chunks = []

        # Simple character-based chunking with line awareness
        current_chunk_lines = []
        current_chars = 0
        start_line = 1

        for i, line in enumerate(lines, start=1):
            line_with_newline = line + "\n"
            line_chars = len(line_with_newline)

            if current_chars + line_chars > self.chunk_size and current_chunk_lines:
                # Create chunk from accumulated lines
                chunk_content = "".join(current_chunk_lines)
                chunks.append(
                    Chunk(
                        content=chunk_content,
                        file_path=file_path,
                        start_line=start_line,
                        end_line=i - 1,
                        language=language,
                    )
                )

                # Handle overlap - keep some lines for next chunk
                overlap_lines = []
                overlap_chars = 0
                for prev_line in reversed(current_chunk_lines):
                    if overlap_chars + len(prev_line) <= self.chunk_overlap:
                        overlap_lines.insert(0, prev_line)
                        overlap_chars += len(prev_line)
                    else:
                        break

                current_chunk_lines = overlap_lines
                current_chars = overlap_chars
                start_line = i - len(overlap_lines)

            current_chunk_lines.append(line_with_newline)
            current_chars += line_chars

        # Add final chunk
        if current_chunk_lines:
            chunk_content = "".join(current_chunk_lines)
            chunks.append(
                Chunk(
                    content=chunk_content,
                    file_path=file_path,
                    start_line=start_line,
                    end_line=len(lines),
                    language=language,
                )
            )

        logger.debug(f"Chunked {file_path} into {len(chunks)} chunks")
        return chunks

    def chunk_files(
        self, files: dict[str, str]
    ) -> list[Chunk]:
        """
        Chunk multiple files.

        Args:
            files: Dict mapping file paths to their contents.

        Returns:
            List of all chunks from all files.
        """
        all_chunks = []
        for file_path, content in files.items():
            chunks = self.chunk_file(file_path, content)
            all_chunks.extend(chunks)
        return all_chunks
