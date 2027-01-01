"""Review desk:  python app.py  then open http://127.0.0.1:8765

Set PUBLIC=1 (and PORT) to serve it on a host; see DEPLOY.md."""
import csv
import datetime as dt
import io
import json
import os
import re
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pymupdf
from PIL import Image, ImageOps

from invoice_flow.data import history_entry, load
from invoice_flow.pipeline import ROOT, process
from invoice_flow.rules import billed_so_far

PORT = int(os.environ.get("PORT", 8765))
PUBLIC = os.environ.get("PUBLIC") == "1"
UPLOADS, LEDGER = ROOT / "runtime" / "uploads", ROOT / "runtime" / "ledger.csv"
COLUMNS = ["vendor_id", "invoice_no", "invoice_date", "period", "po_no", "net", "status", "line_qty", "run_id"]
RUNS = ROOT / "runtime" / "runs.jsonl"
LABELS = ROOT / "runtime" / "labels.json"
LOCK = threading.Lock()


def runs():
    if not RUNS.exists():
        return []
    return [json.loads(line) for line in RUNS.read_text(encoding="utf-8").splitlines() if line.strip()]


def save_runs(items):
    RUNS.parent.mkdir(exist_ok=True)
    RUNS.write_text("".join(json.dumps(x) + "\n" for x in items[-500:]), encoding="utf-8")


def po_balances():
    db = database()
    out = []
    for po in db["pos"].values():
        billed, _, prior = billed_so_far(db["history"], po["po_no"])
        out.append({"po_no": po["po_no"], "vendor": db["vendors"][po["vendor_id"]]["name"],
                    "description": po["description"], "value": str(po["net_amount"]), "billed": str(billed),
                    "remaining": str(po["net_amount"] - billed), "invoices": len(prior)})
    return out


def ledger_rows():
    if not LEDGER.exists():
        return []
    with open(LEDGER, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def save_ledger(rows):
    LEDGER.parent.mkdir(exist_ok=True)
    with open(LEDGER, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def labels():
    return json.loads(LABELS.read_text(encoding="utf-8")) if LABELS.exists() else {}


def new_run(name, result):
    run = {"id": uuid.uuid4().hex[:10], "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "file": name, "decision": result["decision"], "headline": result["headline"],
           "vendor": result["vendor"], "po": result["po"], "invoice_no": result["fields"]["invoice_no"]["value"],
           "amount": result["invoice"]["gross"], "at_risk": result["at_risk"], "ms": result["ms"],
           "recorded": None, "review": None, "result": result}
    save_runs(runs() + [run])
    return run


def teach(run_id, label):
    """Save where this vendor prints its invoice number, then check the invoice again. Caller holds LOCK."""
    run = next((x for x in runs() if x["id"] == run_id), None)
    path = files().get(run["file"]) if run else None
    if not path:
        return 404, {"error": "That run or its PDF is no longer stored."}
    vendor_id = run["result"].get("vendor_id")
    if not vendor_id or run["invoice_no"] or run.get("review"):
        return 409, {"error": "There is nothing to correct on this run."}
    if not 3 <= len(label) <= 30 or re.search(r"\b(p\.?o|order|gst\w*|a/c|account|date|total|amount)\b", label, re.I):
        return 400, {"error": "Type the words printed just before the invoice number, such as Ref No."}
    saved = {**labels(), vendor_id: label}
    db = database()
    db["labels"] = saved
    result = process(path, db)
    if not result["fields"]["invoice_no"]["value"]:
        return 400, {"error": f"No number found after '{label}' on this invoice. Nothing was saved."}
    LABELS.parent.mkdir(exist_ok=True)
    LABELS.write_text(json.dumps(saved), encoding="utf-8")
    return 200, new_run(run["file"], result)


def database(without_run=None):
    db = load(ROOT / "data")
    db["labels"] = labels()
    db["history"] += [history_entry(r) for r in ledger_rows() if without_run is None or r["run_id"] != without_run]
    return db


def review(run_id, action, reviewer, reason):
    """A person settles a held or flagged invoice. Returns (http status, body). Caller holds LOCK."""
    items = runs()
    run = next((x for x in items if x["id"] == run_id), None)
    if not run:
        return 404, {"error": "That run has been cleared."}
    if action not in ("approve", "reject") or not reviewer or not reason:
        return 400, {"error": "Give your name, a reason, and approve or reject."}
    if run.get("review"):
        return 409, {"error": "This run has already been reviewed."}
    if run["decision"] not in ("REVIEW", "HOLD"):
        return 409, {"error": "Only held or flagged invoices can be reviewed."}
    if action == "approve" and run["decision"] == "HOLD":
        return 409, {"error": "A held invoice is missing something. Get it and run again, or reject."}
    path = files().get(run["file"])
    if not path:
        return 404, {"error": "The PDF is no longer stored."}
    # Check again against today's history, so two copies cannot both be approved.
    fresh = process(path, database(without_run=run_id))
    if action == "approve" and (fresh["decision"] == "REJECT" or not fresh["ledger_entry"]):
        return 409, {"error": "Cannot approve. It now comes back as: " + fresh["headline"]}
    entry = fresh["ledger_entry"] or run["result"]["ledger_entry"]
    rows = [r for r in ledger_rows() if r["run_id"] != run_id]
    if entry:
        status = "approved" if action == "approve" else "rejected"
        rows.append({**entry, "status": status, "run_id": run_id})
        run["recorded"] = status
    save_ledger(rows)
    run["review"] = {"action": action, "by": reviewer[:60], "reason": reason[:500],
                     "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    save_runs(items)
    return 200, run


def files():
    found = {p.name: p for p in sorted((ROOT / "samples").glob("*.pdf"))}
    found.update({p.name: p for p in sorted(UPLOADS.glob("*.pdf"))})
    return found


def ledger_count():
    return len(ledger_rows())


def read_preview(path):
    with pymupdf.open(path) as doc:
        return doc[0].get_pixmap(dpi=90).tobytes("png")


def photo_to_pdf(data):
    """Turn a JPG or PNG into a one-page PDF, so it goes through the same OCR path as a scan."""
    image = Image.open(io.BytesIO(data))
    if image.format not in ("JPEG", "PNG", "MPO"):  # MPO: some phone JPEGs
        raise ValueError("unsupported image")
    image = ImageOps.exif_transpose(image).convert("L")
    image.thumbnail((2000, 2000))  # phone photos are large; keep OCR memory down
    out = io.BytesIO()
    image.save(out, "PDF", resolution=max(image.size) * 72 / 842)  # long side = A4
    return out.getvalue()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        """Refuse cross-site pages, and (unless public) any host name but this machine's."""
        host, origin = self.headers.get("Host"), self.headers.get("Origin")
        if origin and urlparse(origin).netloc != host:
            return False
        return PUBLIC or host in {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

    def do_GET(self):
        if not self.local():
            return self.send(403, {"error": "Local use only."})
        url = urlparse(self.path)
        static = {"/": ("index.html", "text/html; charset=utf-8"), "/font.css": ("font.css", "text/css")}
        if url.path in static:
            name, kind = static[url.path]
            return self.send(200, (ROOT / "web" / name).read_bytes(), kind)
        if url.path == "/api/files":
            return self.send(200, {"files": list(files()), "recorded": ledger_count()})
        if url.path == "/api/runs":
            with LOCK:
                items = [{k: v for k, v in x.items() if k != "result"} for x in runs()]
                return self.send(200, {"runs": items[::-1], "pos": po_balances(), "recorded": ledger_count()})
        if url.path == "/api/past":
            wanted = parse_qs(url.query).get("id", [""])[0]
            for x in runs():
                if x["id"] == wanted:
                    return self.send(200, x)
            return self.send(404, {"error": "That run has been cleared."})
        if url.path == "/api/preview":
            path = files().get(parse_qs(url.query).get("file", [""])[0])
            if not path:
                return self.send(404, {"error": "No such invoice."})
            try:
                with LOCK:
                    return self.send(200, read_preview(path), "image/png")
            except Exception:
                return self.send(422, {"error": "No preview for this file."})
        self.send(404, {"error": "Not found."})

    def do_POST(self):
        if not self.local():
            return self.send(403, {"error": "Local use only."})
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/api/run":
            return self.stream(query.get("file", [""])[0])
        length = int(self.headers.get("Content-Length") or 0)
        if length > 10_000_000:
            return self.send(413, {"error": "File is over 10 MB."})
        body = self.rfile.read(length)
        if url.path == "/api/upload":
            stem = re.sub(r"[^A-Za-z0-9_\-]", "_", Path(query.get("name", ["invoice"])[0]).stem)[:60] or "invoice"
            if not body.startswith(b"%PDF"):
                try:
                    body = photo_to_pdf(body)
                except Exception:
                    return self.send(400, {"error": "Upload a PDF, JPG or PNG."})
            UPLOADS.mkdir(parents=True, exist_ok=True)
            name = f"upload_{stem}_{uuid.uuid4().hex[:4]}.pdf"
            (UPLOADS / name).write_bytes(body)
            for old in sorted(UPLOADS.glob("*.pdf"), key=lambda p: p.stat().st_mtime)[:-20]:
                old.unlink()
            return self.send(200, {"file": name})
        if url.path == "/api/record":
            wanted = query.get("id", [""])[0]
            run = next((x for x in runs() if x["id"] == wanted), None)
            path = files().get(run["file"]) if run else None
            if not path:
                return self.send(404, {"error": "No such invoice."})
            with LOCK:
                entry = process(path, database())["ledger_entry"]
                if not entry:
                    return self.send(409, {"error": "Nothing to record: rejected or unidentified invoice."})
                save_ledger(ledger_rows() + [{**entry, "run_id": wanted}])
                items = runs()
                for x in items:
                    if x["id"] == wanted:
                        x["recorded"] = entry["status"]
                save_runs(items)
            return self.send(200, {"status": entry["status"]})
        if url.path == "/api/review":
            try:
                form = json.loads(body or b"{}")
                action, who, why = (str(form.get(k) or "").strip() for k in ("action", "reviewer", "reason"))
            except (ValueError, AttributeError):
                return self.send(400, {"error": "Unreadable form."})
            with LOCK:
                return self.send(*review(query.get("id", [""])[0], action, who, why))
        if url.path == "/api/teach":
            try:
                label = str(json.loads(body or b"{}").get("label") or "").strip()
            except (ValueError, AttributeError):
                return self.send(400, {"error": "Unreadable form."})
            with LOCK:
                return self.send(*teach(query.get("id", [""])[0], label))
        if url.path == "/api/reset":
            with LOCK:
                LEDGER.unlink(missing_ok=True)
                RUNS.unlink(missing_ok=True)
                LABELS.unlink(missing_ok=True)
            return self.send(200, {})
        self.send(404, {"error": "Not found."})

    def stream(self, name):
        """Run one invoice, writing each stage as a JSON line as soon as it happens."""
        path = files().get(name)
        if not path:
            return self.send(404, {"error": "No such invoice."})
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        def write(event):
            try:
                self.wfile.write((json.dumps(event) + "\n").encode())
                self.wfile.flush()
            except OSError:
                pass  # the viewer left; finish the run so history stays complete

        with LOCK:
            try:
                result = process(path, database(), on_event=write)
            except Exception as exc:  # a bad PDF must not take the desk down
                return write({"type": "error", "error": f"Could not read this file: {exc}"})
            run = new_run(name, result)
        write({"type": "done", "run": run})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Review desk on http://127.0.0.1:{PORT}  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("0.0.0.0" if PUBLIC else "127.0.0.1", PORT), Handler).serve_forever()
