"""
PDF attachment processing.

Keeps things lightweight per the JD: extract text with pypdf, chunk it, and
persist the extracted text alongside the attachment record. No heavyweight
vector database is required for the expected document volume of a chat
attachment; if usage grows, `chunk_text` output can later be pushed into a
vector store without changing the public interface of this service.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from pypdf import PdfReader

from app.core.config import get_settings


class PdfService:
    def __init__(self):
        self.settings = get_settings()

    def save_upload(self, customer_id: str, filename: str, content: bytes) -> Path:
        safe_name = f"{uuid.uuid4().hex}_{Path(filename).name}"
        dest_dir = Path(self.settings.UPLOAD_DIR) / customer_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / safe_name
        dest.write_bytes(content)
        return dest

    def extract_text(self, path: Path) -> tuple[str, int]:
        reader = PdfReader(str(path))
        page_texts = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(page_texts), len(reader.pages)

    def chunk_text(self, text: str, chunk_size: int = 1200, overlap: int = 150) -> list[str]:
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start = end - overlap
        return chunks

    def build_relevant_context(self, texts: list[str], question: str, max_chars: int = 4000) -> str:
        """Very lightweight keyword-overlap relevance scoring (no external
        vector DB dependency). Good enough for chat-scale PDF attachments;
        swap for embeddings-based retrieval if document volume grows."""
        question_terms = {w.lower() for w in question.split() if len(w) > 3}
        scored: list[tuple[int, str]] = []
        for text in texts:
            for chunk in self.chunk_text(text):
                score = sum(1 for term in question_terms if term in chunk.lower())
                if score > 0:
                    scored.append((score, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        combined = "\n---\n".join(c for _, c in scored[:5])
        return combined[:max_chars]
