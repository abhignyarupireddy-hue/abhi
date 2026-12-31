from decimal import Decimal
from pathlib import Path

import pytest

from invoice_flow import rules
from invoice_flow.data import history_entry, load
from invoice_flow.pipeline import ROOT, process

SAMPLES = ROOT / "samples"

EXPECTED = {
    "01_happy_path": ("APPROVE", set()),
    "02_split_po_overbill_SCAN": ("REVIEW", {"balance", "quantity", "receipt"}),
    "03a_monthly_retainer": ("APPROVE", set()),
    "03b_disguised_duplicate": ("REJECT", {"duplicate"}),
    "04a_implied_po_clear": ("APPROVE", set()),
    "04b_implied_po_ambiguous": ("REVIEW", {"po"}),
    "05_total_matches_lines_do_not": ("REVIEW", {"lines"}),
    "06_missing_invoice_number_SCAN": ("HOLD", {"required"}),
    "07_changed_bank_account": ("REVIEW", {"bank"}),
}


@pytest.mark.parametrize("name", EXPECTED)
def test_sample(name):
    decision, failed = EXPECTED[name]
    r = process(SAMPLES / f"{name}.pdf")
    got = {c["key"] for c in r["checks"] if c["status"] == "fail"}
    assert (r["decision"], got) == (decision, failed), r["checks"]


def test_implied_po_is_the_right_one_not_the_exact_amount():
    r = process(SAMPLES / "04a_implied_po_clear.pdf")
    assert r["po"] == "PO-1007" and r["po_inferred"]


def test_recording_then_resubmitting_is_rejected():
    db = load(ROOT / "data")
    first = process(SAMPLES / "01_happy_path.pdf", db)
    entry = {k: (str(v) if v is not None else "") for k, v in first["ledger_entry"].items()}
    db["history"].append(history_entry(entry))
    assert process(SAMPLES / "01_happy_path.pdf", db)["decision"] == "REJECT"


def test_number_normalisation():
    assert rules.normalise_number("INV-2231") == rules.normalise_number("Inv. 02231") == "2231"


@pytest.mark.parametrize("net,status", [("45900", "warn"), ("45901", "fail")])
def test_po_tolerance_boundary(net, status):
    db = load(ROOT / "data")
    po = db["pos"]["PO-1002"]
    po = {**po, "net_amount": Decimal("45000")}
    c = rules.Checks()
    inv = {"net": Decimal(net), "lines": []}
    rules.po_checks(c, inv, po, False, [], {"price_tolerance_pct": "2", "po_tolerance_pct": "2",
                    "po_tolerance_cap": "5000", "synonyms": {}, "inferred_po_approval_limit": "200000"})
    assert next(x for x in c.items if x["key"] == "balance")["status"] == status


@pytest.mark.parametrize("wording,decision,failed", [
    (None, "REVIEW", {"tax"}),
    ("Amount is inclusive of 18% GST", "APPROVE", set()),
])
def test_tax_is_never_guessed(tmp_path, monkeypatch, wording, decision, failed):
    import make_samples
    monkeypatch.setattr(make_samples, "OUT", tmp_path)
    meta = [("Invoice No", "BC-7001"), ("Invoice Date", "12-03-2026"), ("PO Number", "PO-1003")]
    if wording:
        meta.append(("Note", wording))
    # A single all-in figure: 7,67,000 is PO-1003 plus 18%, but only the wording can prove that.
    make_samples.pdf("t", "V02", meta, [("Laptop 14 inch 16GB", 10, 76700 if wording else 65000)], tax="none")
    r = process(tmp_path / "t.pdf")
    assert (r["decision"], {c["key"] for c in r["checks"] if c["status"] == "fail"}) == (decision, failed), r["checks"]


# Layouts the sample generator does not use.
def make(path, lines):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(path); y = 800
    for l in lines:
        x = 40
        for part in l.split("|"):
            c.drawString(x, y, part); x += 240 if x == 40 else 90
        y -= 18
    c.save()

CASES = {
 "hash_and_rupee_style": ["Brightline Computing LLP", "GSTIN 29AAEFB5678K1Z2", "Invoice # BL/2026/77", "Invoice Date: March 12, 2026",
    "P.O. No. PO1003", "Item|Qty|Price|Total", "Laptop 14 inch 16GB|10|65,000|6,50,000", "Sub Total|Rs. 6,50,000/-",
    "GST @ 18%|Rs. 1,17,000/-", "Total Amount|Rs. 7,67,000/-"],
 "slash_date_hsn": ["TAX INVOICE", "Brightline Computing", "Bill Number : 9912", "Dated : 12/Mar/2026", "Order Ref: PO-1003",
    "Laptop 14 inch 16GB (HSN 8471)|10 Nos|65000.00|650000.00", "Taxable Amount|650000.00", "IGST (18%)|117000.00", "Invoice Value|767000.00"],
}

@pytest.mark.parametrize("name", CASES)
def test_unfamiliar_layout(tmp_path, name):
    make(str(tmp_path / "x.pdf"), CASES[name])
    r = process(tmp_path / "x.pdf")
    assert r["decision"] == "APPROVE", (r["headline"], r["fields"], r["lines"])
    assert (r["fields"]["date"]["value"], r["po"], len(r["lines"])) == ("2026-03-12", "PO-1003", 1)
