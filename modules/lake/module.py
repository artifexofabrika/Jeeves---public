"""Data lake module: what is stored, and how to put more in.

The inventory is read from Chroma itself on every call. Nothing here is
allowed to guess: an empty lake reports as empty.
"""
import datetime
import os

from flask import Blueprint, redirect, render_template_string, request

from modules import Module

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Data Lake</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
 body { background:#16161a; color:#e8e6e1; font-family:"Segoe UI",system-ui,sans-serif; margin:0; padding:28px; font-size:15px; }
 .card { max-width:820px; margin:0 auto 18px; background:#1e1e24; border:1px solid #2c2c34; border-radius:14px; padding:22px; }
 h1 { color:#c0a878; font-size:18px; margin:0 0 14px; font-weight:600; }
 h2 { font-size:14px; color:#8d8a84; margin:20px 0 8px; font-weight:600; text-transform:uppercase; letter-spacing:.4px; }
 table { width:100%; border-collapse:collapse; font-size:14px; }
 td, th { text-align:left; padding:6px 8px; border-bottom:1px solid #2a2a31; }
 th { color:#8d8a84; font-weight:500; }
 input, textarea { width:100%; box-sizing:border-box; background:#232329; border:1px solid #33333c; color:#e8e6e1;
        border-radius:9px; padding:10px 12px; font-size:14px; font-family:inherit; margin-bottom:10px; }
 textarea { min-height:150px; resize:vertical; }
 button { background:#c0a878; color:#16161a; border:none; border-radius:9px; padding:10px 18px; font-size:15px; font-weight:600; cursor:pointer; }
 button.ghost { background:transparent; border:1px solid #4a3a3a; color:#e0a8a8; padding:3px 9px; font-size:12px; font-weight:400; }
 a { color:#c0a878; }
 .muted { color:#8d8a84; font-size:13px; }
 .msg { color:#c0a878; font-size:14px; margin-bottom:12px; }
</style></head><body>
<div class="card">
  <h1>Data Lake</h1>
  {% if msg %}<div class="msg">{{ msg }}</div>{% endif %}
  <table>
    <tr><th>Collection</th><th>Records</th></tr>
    {% for name, count in rows %}<tr><td>{{ name }}</td><td>{{ count }}</td></tr>{% endfor %}
  </table>
  <h2>Documents in the lake</h2>
  {% if docs %}
    <table><tr><th>Source</th><th>Chunks</th><th></th></tr>
    {% for s, n in docs %}
      <tr>
        <td>{{ s }}</td><td>{{ n }}</td>
        <td style="text-align:right">
          <form method="post" action="/lake/delete" style="display:inline"
                onsubmit="return confirm('Delete every chunk from {{ s }}?')">
            <input type="hidden" name="source" value="{{ s }}">
            <button class="ghost" type="submit">Delete</button>
          </form>
        </td>
      </tr>
    {% endfor %}
    </table>
    <form method="post" action="/lake/clear_documents" style="margin-top:14px"
          onsubmit="return confirm('Delete every ingested document? Conversation and wellness records are kept.')">
      <button class="ghost" type="submit">Delete all documents</button>
    </form>
  {% else %}
    <div class="muted">Nothing ingested yet. The lake holds only conversation and wellness records.</div>
  {% endif %}
  {% if internal %}
    <h2>Internal records (not documents)</h2>
    <table><tr><th>Record</th><th>Entries</th></tr>
    {% for s, n in internal %}<tr><td>{{ s }}</td><td>{{ n }}</td></tr>{% endfor %}
    </table>
    <div class="muted">These are written by the appliance itself. Delete the conversation from the
    Memory page; wellness entries are removed there too.</div>
  {% endif %}
</div>
<div class="card">
  <h1>Add to the lake</h1>
  <form method="post" action="/lake/ingest" enctype="multipart/form-data">
    <input name="source" placeholder="Source name, e.g. bloodwork-2026-11 or stoic-notes" value="">
    <input type="file" name="file" multiple accept=".txt,.text,.md,.markdown,.csv,.json,.log,.html,.htm,.pdf,.docx,.doc,.odt,.rtf">
    <div class="muted" style="margin:-4px 0 10px">Supported: .txt .text .md .markdown .csv .json .log .html .pdf .docx .doc .odt .rtf &mdash; several at once is fine.</div>
    <textarea name="text" placeholder="Or paste text to ingest. Upload takes precedence if both are given."></textarea>
    <button type="submit">Ingest</button>
  </form>
  <div class="muted">Embedding runs on this machine. Large documents take a while; nothing leaves the board.
  <a href="/">Back to the chat</a></div>
</div>
</body></html>"""


def _client():
    import chromadb
    import config
    return chromadb.PersistentClient(path=config.LAKE_INDEX_PATH)


def inventory():
    """[(collection, count)] from Chroma, [] when empty, None if unreadable."""
    rows = []
    try:
        collections = _client().list_collections()
    except Exception:
        return None
    for coll in collections:
        try:
            rows.append((coll.name, coll.count()))
        except Exception:
            rows.append((coll.name, 0))
    return rows


INTERNAL_SOURCES = {"wellness_log.txt", "chat_log.txt", "chat_summary", "conversation"}


def sources_all():
    """Every source in the knowledge lake with its chunk count."""
    counts = {}
    try:
        col = _client().get_or_create_collection("memory_lake")
        got = col.get()
        for meta in (got.get("metadatas") or []):
            if not meta:
                continue
            name = meta.get("source") or meta.get("filename") or "unknown"
            counts[name] = counts.get(name, 0) + 1
    except Exception:
        pass
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def documents():
    """Ingested documents, i.e. the things a person put there."""
    return [(s, n) for s, n in sources_all() if s not in INTERNAL_SOURCES]


def sources():
    """Backwards-compatible view used by capabilities and brief."""
    return sources_all()


def internal_counts():
    return [(s, n) for s, n in sources_all() if s in INTERNAL_SOURCES]


def delete_source(name):
    """Remove every chunk belonging to one source. Returns chunks removed."""
    if not name:
        return 0
    try:
        col = _client().get_or_create_collection("memory_lake")
        got = col.get(where={"source": name})
        ids = got.get("ids") or []
        if ids:
            col.delete(ids=ids)
        return len(ids)
    except Exception:
        return 0


def delete_all_documents():
    removed = 0
    for name, _ in documents():
        removed += delete_source(name)
    return removed


def ingested_total():
    """Chunks that came from ingestion rather than conversation or logging."""
    skip = {"chat_summary", "chat", "chat_log.txt", "raw_message", "conversation",
            "wellness_log", "wellness_log.txt"}
    total = 0
    for name, n in sources():
        if name not in skip:
            total += n
    return total


class DataLake(Module):
    id = "lake"
    label = "Data Lake"
    icon = "\U0001F30A"
    order = 10
    path = "/lake"

    def register(self, app):
        bp = Blueprint("lake_bp", __name__)

        @bp.route("/lake", methods=["GET", "POST"])
        def lake_page():
            msg = request.args.get("msg", "")
            return render_template_string(
                _PAGE, rows=inventory(), docs=documents(),
                internal=internal_counts(), msg=msg
            )

        @bp.route("/lake/delete", methods=["POST"])
        def lake_delete():
            name = request.form.get("source", "")
            removed = delete_source(name)
            return redirect(f"/lake?msg=Removed+{removed}+chunks+from+{name}.")

        @bp.route("/lake/clear_documents", methods=["POST"])
        def lake_clear():
            removed = delete_all_documents()
            return redirect(f"/lake?msg=Removed+{removed}+chunks+of+ingested+documents.")

        @bp.route("/lake/ingest", methods=["POST"])
        def lake_ingest():
            import tempfile
            from modules.lake import chunking as _chunking
            from modules.lake import extract as _extract
            import datetime as _dt
            import uuid as _uuid
            import lake_utils

            source_field = (request.form.get("source") or "").strip()
            pasted = (request.form.get("text") or "").strip()
            uploads = [f for f in request.files.getlist("file") if f and f.filename]

            # (text, source) pairs: every uploaded file, plus any pasted text.
            jobs = []
            for upload in uploads:
                suffix = os.path.splitext(upload.filename)[1].lower()
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                upload.save(tmp.name)
                try:
                    body = _extract.extract(tmp.name)
                except ValueError as exc:
                    return redirect(f"/lake?msg={str(exc).replace(' ', '+')}")
                finally:
                    try:
                        os.unlink(tmp.name)
                    except OSError:
                        pass
                name = source_field or os.path.splitext(upload.filename)[0]
                if len(uploads) > 1 and source_field:
                    name = f"{source_field}-{os.path.splitext(upload.filename)[0]}"
                jobs.append((body, name))
            if pasted:
                jobs.append((pasted, source_field or "manual"))
            if not jobs:
                return redirect("/lake?msg=Nothing+to+ingest.")

            try:
                col = lake_utils.lake_collection("memory_lake")
                done = []
                for body, name in jobs:
                    body = body[:120000]
                    pieces = _chunking.chunk_text(body)
                    ids, docs, metas = [], [], []
                    for i, piece in enumerate(pieces):
                        ids.append(f"{name}_{_uuid.uuid4().hex[:8]}")
                        docs.append(piece)
                        metas.append({"source": name, "chunk_id": i,
                                      "date": _dt.datetime.now().isoformat(),
                                      "tags": ""})
                    if ids:
                        col.add(ids=ids, documents=docs, metadatas=metas)
                    done.append(f"{name} ({len(ids)})")
                msg = "Ingested " + ", ".join(done)
                return redirect("/lake?msg=" + msg.replace(" ", "+"))
            except Exception as exc:  # noqa: BLE001
                return redirect(f"/lake?msg=Ingest+failed:+{type(exc).__name__}")

        app.register_blueprint(bp)

    def capabilities(self):
        rows = inventory()
        total = sum(n for _, n in rows) if rows else 0
        docs = ingested_total()
        if total == 0:
            return ("a private knowledge lake on this machine. It is currently empty \u2014 no records "
                    "at all, and no internet search unless enabled.")
        return (f"a private knowledge lake holding {total} records across {len(rows)} collections, "
                f"of which {docs} are ingested documents and the rest are conversation and wellness "
                f"records. Stored locally; no internet search unless enabled.")

    def brief(self):
        docs = ingested_total()
        if docs:
            return f"{docs} ingested {'document' if docs == 1 else 'documents'} in the lake."
        return ""

    def handle(self, text):
        low = text.strip().lower()
        if "lake" not in low:
            return None
        if not any(k in low for k in ("what", "which", "index", "contain", "hold",
                                      "have", "tell me", "show me", "list",
                                      "how many", "how much", "count", "number of", "size of")):
            return None
        rows = inventory()
        if rows is None:
            return "The lake is unreachable, sir \u2014 I cannot read it at all."
        if not rows:
            return ("The lake is empty, sir. Nothing has been ingested yet; the add page is at "
                    "/lake, and it takes pasted text, PDF, DOCX, markdown or plain text.")
        lines = [f"{name}: {n} records" for name, n in rows]
        total = sum(n for _, n in rows)
        src = sources()
        src_line = ""
        if src:
            shown = ", ".join(f"{s} ({n})" for s, n in src[:6])
            src_line = f" By source: {shown}."
        return (f"The lake holds {total} records: " + "; ".join(lines) + "." + src_line +
                " Nothing from the internet is in there, and nothing leaves this machine.")


MODULE = DataLake()
