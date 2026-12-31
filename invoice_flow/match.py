"""Text similarity, line matching and implied-PO scoring."""
import re
from decimal import Decimal

STOP = set("and the of for incl including inclusive with a an to per nos no service services charges "
           "charge block site month monthly january february march april may june july august september "
           "october november december 2025 2026 2027".split())


def tokens(text, synonyms):
    out = set()
    for t in re.findall(r"[a-z0-9]+", text.lower()):
        if len(t) < 2 or t in STOP:
            continue
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        out.add(synonyms.get(t, t))
    return out


def similarity(invoice_text, po_text, synonyms):
    """Share of the invoice's meaningful words that the PO text also has."""
    a, b = tokens(invoice_text, synonyms), tokens(po_text, synonyms)
    return len(a & b) / len(a) if a else 0.0


def match_lines(inv_lines, po, synonyms):
    """Pair each invoice line with its closest PO line (None if nothing is close enough)."""
    out = []
    for line in inv_lines:
        best, best_score = None, 0.0
        for key, po_line in po["lines"].items():
            s = similarity(line["description"], po_line["description"], synonyms)
            if s > best_score:
                best, best_score = key, s
        out.append((line, best if best_score >= 0.5 else None, round(best_score, 2)))
    return out


WEIGHTS = {"description": 0.35, "amount": 0.30, "site": 0.15, "date": 0.10, "price": 0.10}


def score_po(po, inv, remaining, cfg):
    syn = cfg["synonyms"]
    po_text = po["description"] + " " + " ".join(l["description"] for l in po["lines"].values())
    signals = {}
    inv_text = " ".join(l["description"] for l in inv["lines"])
    if tokens(inv_text, syn):
        signals["description"] = similarity(inv_text, po_text, syn)
    if inv["net"] is not None:
        if remaining <= 0:
            signals["amount"] = 0.0
        else:
            over = float((inv["net"] - remaining) / remaining)
            signals["amount"] = 1.0 if abs(over) < 0.001 else 0.6 if over < 0 else max(0.0, 1 - over / 0.10)
    if inv["site"] and po["site"]:
        signals["site"] = 1.0 if inv["site"] == po["site"] else 0.0
    if inv["date"]:
        signals["date"] = 1.0 if po["date"] <= inv["date"] else 0.0
    priced = [l for l in inv["lines"] if l["unit_price"] is not None]
    if priced:
        hits = sum(1 for l, key, _ in match_lines(priced, po, syn)
                   if key and abs(l["unit_price"] - po["lines"][key]["unit_price"])
                   <= po["lines"][key]["unit_price"] * Decimal("0.02"))
        signals["price"] = hits / len(priced)
    weight = sum(WEIGHTS[k] for k in signals)
    score = sum(WEIGHTS[k] * v for k, v in signals.items()) / weight if weight else 0.0
    return {"po_no": po["po_no"], "score": round(score, 2), "evidence_weight": round(weight, 2),
            "signals": {k: round(v, 2) for k, v in signals.items()}}


def infer(candidates, cfg):
    """Return (chosen_po_no or None, reason). Accept only a clear, well-evidenced winner."""
    m = cfg["match"]
    if not candidates:
        return None, "No open PO for this vendor is dated on or before the invoice."
    best = candidates[0]
    runner = candidates[1]["score"] if len(candidates) > 1 else 0.0
    sig = best["signals"]
    if best["score"] < m["accept_score"]:
        return None, f"Best candidate {best['po_no']} scores {best['score']}, below {m['accept_score']}."
    if len(candidates) > 1 and best["score"] - runner < m["margin"]:
        return None, (f"{best['po_no']} ({best['score']}) and {candidates[1]['po_no']} ({runner}) are too close "
                      f"to choose between; a winner needs a lead of {m['margin']}.")
    if best["evidence_weight"] < m["min_evidence"]:
        return None, "Too little evidence on the invoice to trust a match."
    if sig.get("description", 0) < m["min_description"] and sig.get("site", 0) < 1:
        return None, "Only the amount or date agrees; an amount alone does not identify a PO."
    lead = f", {best['score'] - runner:.2f} ahead of the next" if len(candidates) > 1 else ""
    return best["po_no"], f"Inferred {best['po_no']}: score {best['score']}{lead}."
