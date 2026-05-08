import io
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class SlideChunk:
    page: int
    title: str
    body: str
    raw: str

    def as_context(self):
        header = f"[Slide {self.page}]"
        if self.title:
            header += f" {self.title}"
        return f"{header}\n{self.body}"

@dataclass
class ParsedSlides:
    filename: str
    num_pages: int
    chunks: list[SlideChunk] = field(default_factory=list)
    summary: str = ""

    def full_text(self, max_chars=40000):
        parts = []
        total = 0
        for chunk in self.chunks:
            ctx = chunk.as_context()
            if total + len(ctx) > max_chars:
                parts.append(ctx[:max_chars-total] + "\n...")
                break
            parts.append(ctx)
            total += len(ctx)
        return "\n\n".join(parts)

    def retrieve(self, query, top_k=5):
        query_tokens = set(re.findall(r"\w+", query.lower()))
        scored = []
        for chunk in self.chunks:
            text = (chunk.title + " " + chunk.body).lower()
            tokens = set(re.findall(r"\w+", text))
            overlap = len(query_tokens & tokens)
            scored.append((overlap, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:top_k]]

def _parse_pdf(data, filename):
    chunks = []
    try:
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        for i, page in enumerate(doc, 1):
            raw = page.get_text("text")
            lines = [l.strip() for l in raw.splitlines() if l.strip()]
            title = lines[0] if lines else ""
            body = "\n".join(lines[1:]) if len(lines) > 1 else ""
            chunks.append(SlideChunk(page=i, title=title, body=body, raw=raw))
        doc.close()
        return ParsedSlides(filename=filename, num_pages=len(chunks), chunks=chunks)
    except Exception:
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LTTextContainer
        pdf_file = io.BytesIO(data)
        for i, page_layout in enumerate(extract_pages(pdf_file), 1):
            raw_lines = []
            for el in page_layout:
                if isinstance(el, LTTextContainer):
                    raw_lines.append(el.get_text().strip())
            raw = "\n".join(raw_lines)
            lines = [l for l in raw.splitlines() if l.strip()]
            title = lines[0] if lines else ""
            body = "\n".join(lines[1:]) if len(lines) > 1 else ""
            chunks.append(SlideChunk(page=i, title=title, body=body, raw=raw))
        return ParsedSlides(filename=filename, num_pages=len(chunks), chunks=chunks)

def _parse_pptx(data, filename):
    from pptx import Presentation
    prs = Presentation(io.BytesIO(data))
    chunks = []
    for i, slide in enumerate(prs.slides, 1):
        texts = []
        title_text = ""
        for shape in slide.shapes:
            if not shape.has_text_frame: continue
            txt = shape.text_frame.text.strip()
            if not txt: continue
            if shape.is_placeholder and shape.placeholder_format.idx == 0:
                title_text = txt
                continue
            texts.append(txt)
        raw = "\n".join([title_text] + texts)
        chunks.append(SlideChunk(page=i, title=title_text, body="\n".join(texts), raw=raw))
    return ParsedSlides(filename=filename, num_pages=len(chunks), chunks=chunks)

def parse_file(file_path):
    path = Path(file_path)
    data = path.read_bytes()
    return parse_bytes(data, path.name)

def parse_bytes(data, filename):
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(data, filename)
    elif ext in (".pptx", ".ppt"):
        return _parse_pptx(data, filename)
    raise ValueError(f"Unsupported type: {ext}")
