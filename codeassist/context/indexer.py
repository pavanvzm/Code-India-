"""
File indexer for CodeAssist.

Scans directories, filters files, and indexes code chunks.
"""

import fnmatch
import logging
from pathlib import Path
from typing import Optional

from .chunker import Chunk, Chunker
from .store import VectorStore

logger = logging.getLogger(__name__)


class Indexer:
    """
    Index code files for context retrieval.

    Scans directories, applies exclude patterns, chunks files,
    and stores them in the vector database.
    """

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        chunker: Optional[Chunker] = None,
        exclude_patterns: Optional[list[str]] = None,
    ):
        """
        Initialize the indexer.

        Args:
            vector_store: Vector store instance. Creates default if None.
            chunker: Chunker instance. Creates default if None.
            exclude_patterns: Patterns to exclude from indexing.
        """
        self.vector_store = vector_store or VectorStore()
        self.chunker = chunker or Chunker()
        self.exclude_patterns = exclude_patterns or [
            "__pycache__",
            "*.pyc",
            ".git",
            "node_modules",
            "venv",
            "*.md",
            ".env",
            "*.log",
            "*.txt",
            "*.yaml",
            "*.yml",
            "*.json",
        ]

    def _should_exclude(self, file_path: Path) -> bool:
        """
        Check if a file should be excluded based on patterns.

        Args:
            file_path: Path to check.

        Returns:
            True if file should be excluded.
        """
        path_str = str(file_path)
        name = file_path.name

        for pattern in self.exclude_patterns:
            # Check if pattern matches any part of the path
            if fnmatch.fnmatch(path_str, f"*{pattern}*"):
                return True
            if fnmatch.fnmatch(name, pattern):
                return True

        return False

    def _is_code_file(self, file_path: Path) -> bool:
        """
        Check if a file is likely a code file worth indexing.

        Args:
            file_path: Path to check.

        Returns:
            True if file appears to be code.
        """
        code_extensions = {
            ".py", ".js", ".ts", ".jsx", ".tsx",
            ".java", ".cpp", ".c", ".h", ".hpp",
            ".rs", ".go", ".rb", ".php", ".swift",
            ".kt", ".scala", ".cs", ".sh",
            ".sql", ".html", ".css", ".xml",
        }
        return file_path.suffix.lower() in code_extensions

    def scan_directory(self, directory: str) -> list[Path]:
        """
        Scan a directory for indexable files.

        Args:
            directory: Directory path to scan.

        Returns:
            List of file paths to index.
        """
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.warning(f"Directory does not exist: {directory}")
            return []

        if not dir_path.is_dir():
            logger.warning(f"Not a directory: {directory}")
            return []

        files = []
        for file_path in dir_path.rglob("*"):
            if file_path.is_file():
                if not self._should_exclude(file_path) and self._is_code_file(file_path):
                    files.append(file_path)

        logger.info(f"Found {len(files)} indexable files in {directory}")
        return files

    def read_file(self, file_path: Path) -> Optional[str]:
        """
        Read a file's content.

        Args:
            file_path: Path to read.

        Returns:
            File content or None if unreadable.
        """
        try:
            return file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError, OSError) as e:
            logger.warning(f"Could not read {file_path}: {e}")
            return None

    def index_directory(self, directory: str) -> int:
        """
        Index all code files in a directory.

        Args:
            directory: Directory path to index.

        Returns:
            Number of chunks indexed.
        """
        files = self.scan_directory(directory)
        if not files:
            return 0

        file_contents = {}
        for file_path in files:
            content = self.read_file(file_path)
            if content:
                file_contents[str(file_path)] = content

        chunks = self.chunker.chunk_files(file_contents)
        
        if chunks:
            self.vector_store.add_chunks(chunks)

        return len(chunks)

    def index_file(self, file_path: str) -> int:
        """
        Index a single file.

        Args:
            file_path: Path to the file.

        Returns:
            Number of chunks indexed.
        """
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            logger.warning(f"File does not exist: {file_path}")
            return 0

        content = self.read_file(path)
        if not content:
            return 0

        chunks = self.chunker.chunk_file(str(path), content)
        
        if chunks:
            self.vector_store.add_chunks(chunks)

        return len(chunks)

    def get_indexed_count(self) -> int:
        """Get total number of indexed chunks."""
        return self.vector_store.count()

    def clear_index(self) -> None:
        """Clear all indexed data."""
        self.vector_store.reset()
