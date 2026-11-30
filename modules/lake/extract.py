"""Text extraction for the lake's upload path.

Same formats ARKIV handles: text, markdown, PDF and DOCX. Everything runs
locally; no document is ever sent anywhere to be read.
"""
from pathlib import Path

import re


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
    """Document-order ODT text, ported from the fixed ARKIV extractor.

    Walking by paragraph type breaks tables: a cell holds paragraphs like
    anywhere else, so every cell becomes its own line and a row loses the
    label-to-value pairing. A table is therefore emitted one line per row with
    cells separated, in the position the table occupies in the document.
    """
    from odf.opendocument import load
    from odf import text as odf_text, teletype, table as odf_table
    from odf.namespaces import TEXTNS

    doc = load(str(path))
    parts = []
    table_q = odf_table.Table().qname
    para_q = odf_text.P().qname
    head_q = (TEXTNS, "h")

    def walk(node, out):
        for child in node.childNodes:
            qname = getattr(child, "qname", None)
            if qname is None:
                # Bare text nodes have no qname; a heading keeps its text in
                # one, so skipping them silently dropped headings.
                value = str(getattr(child, "data", "") or "").strip()
                if value:
                    out.append(value)
                continue
            if qname == table_q:
                for row in child.getElementsByType(odf_table.TableRow):
                    cells = []
                    for cell in row.getElementsByType(odf_table.TableCell):
                        value = teletype.extractText(cell).strip()
                        if value:
                            cells.append(" ".join(value.split()))
                    if cells:
                        out.append(" | ".join(cells))
                continue
            if qname in (para_q, head_q):
                value = teletype.extractText(child).strip()
                if value:
                    out.append(value)
                continue
            walk(child, out)

    walk(doc.text, parts)
    return "\n\n".join(parts)


def _rtf(path):
    from striprtf.striprtf import rtf_to_text
    raw = Path(path).read_text(encoding="utf-8", errors="ignore")
    return rtf_to_text(raw)


def _soffice_text(path, target="txt:Text"):
    """Convert via LibreOffice headless. Handles .doc and other legacy formats."""
    import shutil
    import subprocess
    import tempfile
    outdir = tempfile.mkdtemp()
    profile = tempfile.mkdtemp()
    try:
        subprocess.run(
            ["soffice", "--headless", f"-env:UserInstallation=file://{profile}",
             "--convert-to", target, "--outdir", outdir, str(path)],
            timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        base = Path(path).stem
        out = Path(outdir) / f"{base}.txt"
        if not out.exists():
            raise ValueError("LibreOffice produced no text; the file may be corrupt")
        return out.read_text(encoding="utf-8", errors="ignore")
    finally:
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(outdir, ignore_errors=True)


def _doc(path):
    return _soffice_text(path)


def _html(path):
    raw = _txt(path)
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = raw.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"[ \t]{2,}", " ", raw)


EXTRACTORS = {
    ".txt": _txt,
    ".text": _txt,
    ".md": _txt,
    ".markdown": _txt,
    ".csv": _txt,
    ".json": _txt,
    ".log": _txt,
    ".html": _html,
    ".htm": _html,
    ".pdf": _pdf,
    ".docx": _docx,
    ".odt": _odt,
    ".rtf": _rtf,
    ".doc": _doc,
}

SUPPORTED = " ".join(sorted(EXTRACTORS))


def extract(path):
    """Return text from a file, or raise ValueError with a readable message."""
    suffix = Path(path).suffix.lower()
    fn = EXTRACTORS.get(suffix)
    if fn is None:
        raise ValueError(f"unsupported type '{suffix}'; supported: {SUPPORTED}")
    return fn(path)
