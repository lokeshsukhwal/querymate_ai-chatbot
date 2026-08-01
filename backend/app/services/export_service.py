"""Exportable output: render a conversation or single answer to PDF / Word."""
from __future__ import annotations

import uuid
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from app.core.config import get_settings


class ExportService:
    def __init__(self):
        self.settings = get_settings()

    def export_conversation_pdf(self, title: str, messages: list[tuple[str, str]]) -> Path:
        out_dir = Path(self.settings.EXPORT_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{uuid.uuid4().hex}.pdf"

        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(str(path), pagesize=LETTER, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
        story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
        for role, content in messages:
            label = "You" if role == "user" else "Assistant"
            story.append(Paragraph(f"<b>{label}:</b> {self._escape(content)}", styles["BodyText"]))
            story.append(Spacer(1, 8))
        doc.build(story)
        return path

    def export_conversation_docx(self, title: str, messages: list[tuple[str, str]]) -> Path:
        out_dir = Path(self.settings.EXPORT_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{uuid.uuid4().hex}.docx"

        doc = Document()
        doc.add_heading(title, level=1)
        for role, content in messages:
            label = "You" if role == "user" else "Assistant"
            p = doc.add_paragraph()
            p.add_run(f"{label}: ").bold = True
            p.add_run(content)
        doc.save(str(path))
        return path

    @staticmethod
    def _escape(text: str) -> str:
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
