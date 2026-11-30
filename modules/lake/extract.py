"""Text extraction for the lake's upload path.

Same formats ARKIV handles: text, markdown, PDF and DOCX. Everything runs
locally; no document is ever sent anywhere to be read.
"""
from pathlib import Path


def _txt(path):
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def _pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if text.strip():
            pages.append(text)
    return "\n\n".join(pages)


def _docx(path):
    from docx import Document
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)


def _odt(path):
    from odf.opendocument import load
    from odf import text as odf_text, teletype, table as odf_table
    doc = load(str(path))
    parts = []
    for para in doc.getElementsByType(odf_text.P):
        text = teletype.extractText(para).strip()
        if text:
            parts.append(text)
    for tbl in doc.getElementsByType(odf_table.Table):
        for row in tbl.getElementsByType(odf_table.TableRow):
            cells = [teletype.extractText(c).strip() for c in row.getElementsByType(odf_table.TableCell)]
            cells = [c for c in cells if c]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)


EXTRACTORS = {
    ".txt": _txt,
    ".md": _txt,
    ".markdown": _txt,
    ".csv": _txt,
    ".pdf": _pdf,
    ".docx": _docx,
    ".odt": _odt,
}

SUPPORTED = ", ".join(sorted(EXTRACTORS))


def extract(path):
    """Return text from a file, or raise ValueError with a readable message."""
    suffix = Path(path).suffix.lower()
    fn = EXTRACTORS.get(suffix)
    if fn is None:
        raise ValueError(f"unsupported type '{suffix}'; supported: {SUPPORTED}")
    return fn(path)
