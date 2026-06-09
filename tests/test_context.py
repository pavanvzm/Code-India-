"""Tests for context chunking."""

import pytest

from codeassist.context.chunker import Chunk, Chunker


class TestChunk:
    """Test cases for Chunk dataclass."""

    def test_chunk_creation(self):
        """Test creating a chunk."""
        chunk = Chunk(
            content="print('hello')",
            file_path="test.py",
            start_line=1,
            end_line=1,
            language="python",
        )
        
        assert chunk.content == "print('hello')"
        assert chunk.file_path == "test.py"
        assert chunk.start_line == 1
        assert chunk.end_line == 1
        assert chunk.language == "python"

    def test_chunk_to_metadata(self):
        """Test converting chunk to metadata."""
        chunk = Chunk(
            content="test",
            file_path="test.py",
            start_line=1,
            end_line=5,
            language="python",
        )
        metadata = chunk.to_metadata()
        
        assert metadata["file_path"] == "test.py"
        assert metadata["start_line"] == 1
        assert metadata["end_line"] == 5
        assert metadata["language"] == "python"

    def test_chunk_hash(self):
        """Test chunk hashing for deduplication."""
        chunk1 = Chunk(content="a", file_path="test.py", start_line=1, end_line=1)
        chunk2 = Chunk(content="b", file_path="test.py", start_line=1, end_line=1)
        
        # Same file and lines should have same hash
        assert hash(chunk1) == hash(chunk2)


class TestChunker:
    """Test cases for Chunker class."""

    def test_chunker_default_init(self):
        """Test chunker initialization with defaults."""
        chunker = Chunker()
        assert chunker.chunk_size == 1000
        assert chunker.chunk_overlap == 200

    def test_chunker_custom_init(self):
        """Test chunker initialization with custom values."""
        chunker = Chunker(chunk_size=500, chunk_overlap=100)
        assert chunker.chunk_size == 500
        assert chunker.chunk_overlap == 100

    def test_detect_language_python(self):
        """Test language detection for Python files."""
        chunker = Chunker()
        assert chunker._detect_language("test.py") == "python"
        assert chunker._detect_language("/path/to/script.PY") == "python"

    def test_detect_language_javascript(self):
        """Test language detection for JavaScript files."""
        chunker = Chunker()
        assert chunker._detect_language("app.js") == "javascript"
        assert chunker._detect_language("component.jsx") == "javascript"

    def test_detect_language_unknown(self):
        """Test language detection for unknown extensions."""
        chunker = Chunker()
        assert chunker._detect_language("file.xyz") is None

    def test_chunk_empty_file(self):
        """Test chunking an empty file."""
        chunker = Chunker()
        chunks = chunker.chunk_file("empty.py", "")
        assert len(chunks) == 0

    def test_chunk_whitespace_only(self):
        """Test chunking a file with only whitespace."""
        chunker = Chunker()
        chunks = chunker.chunk_file("whitespace.py", "   \n\n  ")
        assert len(chunks) == 0

    def test_chunk_small_file(self):
        """Test chunking a small file that fits in one chunk."""
        chunker = Chunker(chunk_size=1000, chunk_overlap=200)
        content = "def hello():\n    print('world')\n"
        chunks = chunker.chunk_file("small.py", content)
        
        assert len(chunks) == 1
        assert chunks[0].content == content
        assert chunks[0].language == "python"

    def test_chunk_large_file(self):
        """Test chunking a file that requires multiple chunks."""
        chunker = Chunker(chunk_size=100, chunk_overlap=20)
        
        # Create content larger than chunk_size
        content = "\n".join([f"line_{i}" for i in range(50)])
        chunks = chunker.chunk_file("large.py", content)
        
        assert len(chunks) > 1
        
        # Verify all chunks have correct metadata
        for chunk in chunks:
            assert chunk.file_path == "large.py"
            assert chunk.language == "python"

    def test_chunk_files_multiple(self):
        """Test chunking multiple files at once."""
        chunker = Chunker()
        files = {
            "file1.py": "print('one')",
            "file2.js": "console.log('two')",
        }
        chunks = chunker.chunk_files(files)
        
        assert len(chunks) == 2
        
        # Check each file was chunked
        file_paths = {chunk.file_path for chunk in chunks}
        assert "file1.py" in file_paths
        assert "file2.js" in file_paths
