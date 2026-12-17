"""Load and chunk PDF, DOCX, and TXT course syllabi."""

from pathlib import Path
from typing import List
from pypdf import PdfReader

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None


def extract_text(file_path: str) -> str:
    """Extract raw text from a PDF, DOCX, or TXT syllabus file."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if ext == ".docx":
        if DocxDocument is None:
            raise RuntimeError("python-docx is required to read .docx files.")
        doc = DocxDocument(str(path))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")

    raise ValueError(f"Unsupported syllabus format: {ext}")


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
    """Split syllabus text into overlapping chunks for RAG retrieval."""
    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        start += max(chunk_size - overlap, 1)
    return chunks
