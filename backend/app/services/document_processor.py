from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import fitz
from pptx import Presentation


class DocumentProcessingError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExtractionResult:
    text: str
    page_count: int
    word_count: int
    language_hint: str


def extract_document_text(path: Path) -> ExtractionResult:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text, page_count = _extract_pdf(path)
    elif suffix in {".ppt", ".pptx"}:
        text, page_count = _extract_pptx(path)
    else:
        raise DocumentProcessingError(f"Unsupported document type: {suffix}")

    cleaned = _clean_text(text)
    if not cleaned:
        raise DocumentProcessingError("No readable text was found. OCR support can be enabled for scanned files.")

    words = re.findall(r"\S+", cleaned)
    return ExtractionResult(
        text=cleaned,
        page_count=page_count,
        word_count=len(words),
        language_hint=_detect_language(cleaned),
    )


def _extract_pdf(path: Path) -> tuple[str, int]:
    try:
        document = fitz.open(path)
    except Exception as exc:
        raise DocumentProcessingError("Could not open PDF file.") from exc

    chunks: list[str] = []
    try:
        for page in document:
            chunks.append(page.get_text("text"))
        return "\n".join(chunks), document.page_count
    finally:
        document.close()


def _extract_pptx(path: Path) -> tuple[str, int]:
    if path.suffix.lower() == ".ppt":
        raise DocumentProcessingError("Legacy .ppt files need conversion to .pptx before extraction.")

    try:
        presentation = Presentation(path)
    except Exception as exc:
        raise DocumentProcessingError("Could not open PowerPoint file.") from exc

    chunks: list[str] = []
    for index, slide in enumerate(presentation.slides, start=1):
        slide_text: list[str] = [f"Slide {index}"]
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text:
                slide_text.append(shape.text)
        chunks.append("\n".join(slide_text))
    return "\n\n".join(chunks), len(presentation.slides)


def _clean_text(text: str) -> str:
    normalized = re.sub(r"[ \t]+", " ", text)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _detect_language(text: str) -> str:
    arabic_chars = len(re.findall(r"[\u0600-\u06ff]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if arabic_chars and latin_chars:
        ratio = arabic_chars / max(latin_chars, 1)
        return "mixed" if 0.2 <= ratio <= 5 else ("arabic" if ratio > 5 else "english")
    if arabic_chars:
        return "arabic"
    if latin_chars:
        return "english"
    return "unknown"
