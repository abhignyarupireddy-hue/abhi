"""PDF in, decision and full trace out."""
import base64
import datetime as dt
import json
import time
from decimal import Decimal
from pathlib import Path

from . import messages, rules
from .data import load
from .extract import field, labelled_number, parse_fields, read_pdf

ROOT = Path(__file__).resolve().parent.parent


def config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def normalise(f, lines):
    """Work out gross, net and how we know the tax basis. Never guess it."""
    total, sub, tax = f["total"]["value"], f["subtotal"]["value"], f["tax"]["value"]
    line_sum = sum((l["amount"] for l in lines), Decimal(0)) if lines else None
    gross = total
    if gross is None and tax is not None and (sub is not None or line_sum is not None):
        gross = (sub if sub is not None else line_sum) + tax
    net, basis = None, "unknown"
    if sub is not None:
        net, basis = sub, "subtotal printed"
    elif tax is not None and gross is not None:
        net, basis = gross - tax, "total less printed tax"
    elif gross is not None and f["tax_inclusive"]["value"] and f["tax_rate"]["value"]:
        net = (gross * 100 / (100 + f["tax_rate"]["value"])).quantize(Decimal("0.01"))
        basis = f"backed out of a {f['tax_rate']['value']}% inclusive total"
        # Line prices on an inclusive invoice carry tax too; POs do not.
        factor = 1 + f["tax_rate"]["value"] / 100
        lines = [{**l, "unit_price": None if l["unit_price"] is None else
                  (l["unit_price"] / factor).quantize(Decimal("0.01"))} for l in lines]
    elif gross is not None:
        net = gross
    return {"invoice_no": f["invoice_no"]["value"], "date": f["date"]["value"], "period": f["period"]["value"],
            "site": f["site"]["value"], "gross": gross, "net": net, "basis": basis, "lines": lines}


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, Decimal):
        return format(x, "f")
    if isinstance(x, dt.date):
        return x.isoformat()
    return x


def process(pdf_path, db=None, cfg=None, preview=False, on_event=None):
    """on_event receives each stage and check the moment it finishes."""
    emit = on_event or (lambda event: None)
    started = time.perf_counter()
    elapsed = lambda: round((time.perf_counter() - started) * 1000)
    cfg = cfg or config()
    db = db or load(ROOT / "data")
    emit({"type": "start", "stage": "read"})
    rows, method, png = read_pdf(pdf_path)
    emit({"type": "stage", "stage": "read", "detail": f"{method}, {len(rows)} rows of text", "ms": elapsed()})
    f, lines = parse_fields(rows, cfg["company"]["gstin"])
    inv = normalise(f, lines)
    found = sum(1 for v in f.values() if v["value"] not in (None, False))
    emit({"type": "stage", "stage": "extract", "detail": f"{found} fields, {len(lines)} line item(s)", "ms": elapsed()})
    c = rules.Checks(lambda item: emit({"type": "check", "check": _jsonable(item), "ms": elapsed()}))
    vendor, how, detail = rules.find_vendor(f, rows, db["vendors"])
    # Only fills a gap, only for the vendor the label was taught for; the payment rules are unchanged.
    label = db.get("labels", {}).get(vendor["vendor_id"]) if vendor else None
    if label and not inv["invoice_no"]:
        number, row = labelled_number(rows, label)
        if number:
            f["invoice_no"] = field(number, row)
            f["invoice_no"]["source"] += f"  (read using saved correction: '{label}')"
            inv["invoice_no"] = number

    rules.extraction_quality(c, f, lines, method, cfg)
    rules.required_fields(c, f, inv, vendor)
    rules.arithmetic(c, f, lines, cfg)
    rules.vendor_check(c, vendor, how, detail)
    rules.bank_check(c, f, vendor, inv["gross"])
    rules.duplicate_check(c, inv, vendor, db["history"], cfg)
    po, inferred, candidates = rules.resolve_po(c, f, inv, vendor, db, cfg)
    rules.tax_basis(c, f, inv)
    rules.po_checks(c, inv, po, inferred, db["history"], cfg)

    # A rejection must not rest on a shaky read.
    if method != "text layer":
        floor = cfg["ocr_min_confidence"]
        if any(f[k]["value"] is not None and f[k]["conf"] < floor for k in ("invoice_no", "total", "gstin")):
            for item in c.items:
                if item["outcome"] == "REJECT":
                    item["outcome"] = "REVIEW"

    decision, headline = rules.decide(c.items)
    actions = []
    for item in sorted((i for i in c.items if i["status"] == "fail"), key=lambda i: -rules.RANK[i["outcome"]]):
        actions.append({"owner": item["owner"], "action": item["action"], "outcome": item["outcome"],
                        "check": item["title"]})
    line_qty = []
    if po:
        for line, key, _ in rules.match.match_lines([l for l in lines if l["qty"] is not None], po, cfg["synonyms"]):
            if key:
                line_qty.append(f"{key}:{line['qty']}")
    result = {
        "file": Path(pdf_path).name, "decision": decision, "headline": headline, "actions": actions,
        "method": method, "fields": f, "lines": lines, "invoice": {k: v for k, v in inv.items() if k != "lines"},
        "vendor": vendor["name"] if vendor else None, "vendor_id": vendor["vendor_id"] if vendor else None, "po": po["po_no"] if po else None, "po_inferred": inferred,
        "candidates": candidates, "checks": c.items, "rows": rows,
        "ledger_entry": None if not vendor or inv["net"] is None or decision == "REJECT" else {
            "vendor_id": vendor["vendor_id"], "invoice_no": inv["invoice_no"] or "", "invoice_date": inv["date"],
            "period": inv["period"], "po_no": po["po_no"] if po else None, "net": inv["net"],
            "status": "approved" if decision == "APPROVE" else "pending", "line_qty": ";".join(line_qty)},
    }
    result["messages"] = messages.draft(result)
    # One figure per invoice: findings overlap, so adding them would count the same money twice.
    result["at_risk"] = max((i["at_risk"] for i in c.items if i["at_risk"] is not None), default=None)
    result["ms"] = elapsed()
    if preview:
        result["preview"] = base64.b64encode(png).decode()
    return _jsonable(result)
