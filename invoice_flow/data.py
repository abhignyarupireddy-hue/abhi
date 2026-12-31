"""Load the procurement side: vendors, POs, receipts, billing history."""
import csv
import datetime as dt
from decimal import Decimal
from pathlib import Path


def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(data_dir):
    d = Path(data_dir)
    vendors = {r["vendor_id"]: r for r in _rows(d / "vendors.csv")}
    pos = {r["po_no"]: {**r, "date": dt.date.fromisoformat(r["date"]),
                        "net_amount": Decimal(r["net_amount"]), "lines": {}} for r in _rows(d / "pos.csv")}
    for r in _rows(d / "po_lines.csv"):
        pos[r["po_no"]]["lines"][r["line"]] = {"description": r["description"], "qty": Decimal(r["qty"]),
                                               "unit_price": Decimal(r["unit_price"]), "received": Decimal(0)}
    for r in _rows(d / "receipts.csv"):
        pos[r["po_no"]]["lines"][r["line"]]["received"] += Decimal(r["qty_received"])
    return {"vendors": vendors, "pos": pos, "history": [history_entry(r) for r in _rows(d / "history.csv")]}


def history_entry(r):
    qty = {}
    for part in filter(None, (r.get("line_qty") or "").split(";")):
        line, q = part.split(":")
        qty[line] = qty.get(line, Decimal(0)) + Decimal(q)
    return {"vendor_id": r["vendor_id"], "invoice_no": r["invoice_no"],
            "date": dt.date.fromisoformat(r["invoice_date"]) if r.get("invoice_date") else None,
            "period": r.get("period") or None, "po_no": r.get("po_no") or None,
            "net": Decimal(r["net"]), "status": r["status"], "line_qty": qty}
