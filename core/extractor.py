"""
core/extractor.py
Extracts text content from PDF and PPTX files.
"""

import io
from typing import List


def extract_from_pdf(file_bytes: bytes) -> List[str]:
    """Extract text from a PDF file page by page."""
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(f"[Page {i+1}]\n{text.strip()}")
            else:
                pages.append(f"[Page {i+1}] (No text found)")
        return pages
    except Exception as e:
        raise RuntimeError(f"Failed to extract PDF: {e}")


def extract_from_pptx(file_bytes: bytes) -> List[str]:
    """Extract text from a PPTX file slide by slide."""
    try:
        from pptx import Presentation
        prs = Presentation(io.BytesIO(file_bytes))
        slides = []
        for i, slide in enumerate(prs.slides):
            texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    texts.append(shape.text.strip())
            
            slide_header = f"[Slide {i+1}]"
            if texts:
                slides.append(slide_header + "\n" + "\n".join(texts))
            else:
                slides.append(slide_header + " (No text found or image only)")
        return slides
    except Exception as e:
        raise RuntimeError(f"Failed to extract PPTX: {e}")


def extract_text(filename: str, file_bytes: bytes) -> List[str]:
    """Dispatch to the correct extractor based on file extension."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_from_pdf(file_bytes)
    elif lower.endswith(".pptx") or lower.endswith(".ppt"):
        return extract_from_pptx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {filename}")


def chunk_text(text: str, max_chars: int = 8000) -> List[str]:
    """Split large text into chunks for the AI context window."""
    paragraphs = text.split("\n\n")
    chunks: List[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 > max_chars:
            if current:
                chunks.append(current.strip())
            current = para
        else:
            current = current + "\n\n" + para if current else para
    if current.strip():
        chunks.append(current.strip())
    return chunks
