"""The checks. Each one returns a finding; nothing stops early, precedence decides at the end."""
import difflib
import re
from decimal import Decimal

from . import match

RANK = {"APPROVE": 0, "HOLD": 1, "REVIEW": 2, "REJECT": 3}
ZERO = Decimal(0)


def inr(x):
    if x is None:
        return "not stated"
    s = f"{abs(x):.2f}"
    whole, frac = s.split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
        whole = head + "," + tail
    return ("-" if x < 0 else "") + "INR " + whole + ("" if frac == "00" else "." + frac)


def normalise_number(n):
    s = re.sub(r"[^A-Z0-9]", "", (n or "").upper())
    s = re.sub(r"^(INVOICE|INV|BILL)", "", s)
    return s.lstrip("0")


class Checks:
    def __init__(self, on_add=None):
        self.items = []
        self.on_add = on_add

    def add(self, key, title, status, reason, outcome=None, owner=None, action=None, evidence=None, at_risk=None):
        """status: pass | warn | fail | not_run | na"""
        self.items.append({"key": key, "title": title, "status": status, "reason": reason,
                           "outcome": outcome if status == "fail" else None, "owner": owner if status == "fail" else None,
                           "action": action if status == "fail" else None, "evidence": evidence or [],
                           "at_risk": at_risk if status == "fail" else None})
        if self.on_add:
            self.on_add(self.items[-1])


def extraction_quality(c, f, lines, method, cfg):
    floor = cfg["ocr_min_confidence"]
    keys = ("invoice_no", "total", "gstin", "po_ref", "date")
    low = [k for k in keys if f[k]["value"] is not None and f[k]["conf"] < floor]
    low += [f"line '{l['description']}'" for l in lines if l["conf"] < floor]
    evidence = [f"Read by {method}."]
    if low:
        c.add("extraction", "Extraction quality", "fail", "Low-confidence read on: " + ", ".join(low) + ".",
              "REVIEW", "AP team", "Check those values against the PDF.", evidence)
    else:
        c.add("extraction", "Extraction quality", "pass", f"All key values read at {floor:.0%} confidence or better.",
              evidence=evidence)


def required_fields(c, f, inv, vendor):
    missing = [name for name, v in (("invoice number", f["invoice_no"]["value"]), ("invoice date", f["date"]["value"]),
                                    ("vendor", vendor), ("amount", inv["gross"])) if not v]
    if missing:
        c.add("required", "Required fields", "fail", "Missing: " + ", ".join(missing) + ". Nothing was guessed.",
              "HOLD", "Vendor", "Ask the vendor to reissue with " + " and ".join(missing) + ".")
    elif f["total"]["value"] is None:
        c.add("required", "Required fields", "warn", "No total printed; derived from line items and tax.")
    else:
        c.add("required", "Required fields", "pass", "Invoice number, date, vendor and total are all present.")


def arithmetic(c, f, lines, cfg):
    line_tol, total_tol = Decimal(cfg["line_rounding"]), Decimal(cfg["total_rounding"])
    sub, tax, total = f["subtotal"]["value"], f["tax"]["value"], f["total"]["value"]
    errors, done = [], []
    for l in lines:
        if l["qty"] is not None:
            done.append(f"{l['description']}: {l['qty']} x {inr(l['unit_price'])} = {inr(l['amount'])}")
            if abs(l["qty"] * l["unit_price"] - l["amount"]) > line_tol:
                errors.append(f"{l['description']}: {l['qty']} x {inr(l['unit_price'])} is not {inr(l['amount'])}")
    line_sum = sum((l["amount"] for l in lines), ZERO)
    if lines and sub is not None and abs(line_sum - sub) > total_tol:
        errors.append(f"lines add to {inr(line_sum)} but subtotal says {inr(sub)}")
    if tax is not None and total is not None:
        base = sub if sub is not None else line_sum
        done.append(f"{inr(base)} + tax {inr(tax)} against total {inr(total)}")
        if abs(base + tax - total) > total_tol:
            errors.append(f"{inr(base)} plus tax {inr(tax)} is not the total {inr(total)}")
    if errors:
        c.add("arithmetic", "Arithmetic", "fail", "; ".join(errors) + ".", "REVIEW", "AP team",
              "Ask the vendor to correct the invoice.", done)
    elif done:
        c.add("arithmetic", "Arithmetic", "pass", "Lines, tax and total agree.", evidence=done)
    else:
        c.add("arithmetic", "Arithmetic", "warn", "Bundled amount only; there is nothing to re-add.")


def find_vendor(f, rows, vendors):
    """(vendor or None, how, detail)"""
    gstin = f["gstin"]["value"]
    for v in vendors.values():
        if gstin and v["gstin"] == gstin:
            return v, "tax id", f"GSTIN {gstin} belongs to {v['name']}."
    if gstin:
        return None, "unknown", f"GSTIN {gstin} is not in the vendor master."
    squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    head = [squash(r["text"]) for r in rows[:8]]
    best, best_score = None, 0.0
    for v in vendors.values():
        for name in [v["name"], *filter(None, v["aliases"].split(";"))]:
            n = squash(name)
            for h in head:
                if n in h:
                    return v, "name", f"Name '{name}' found on the invoice."
                s = difflib.SequenceMatcher(None, n, h).ratio()
                if s > best_score:
                    best, best_score = v, s
    if best_score >= 0.90:
        return best, "fuzzy", f"Name resembles {best['name']} ({best_score:.0%}); no GSTIN to confirm it."
    return None, "unknown", "No GSTIN and no matching name in the vendor master."


def vendor_check(c, vendor, how, detail):
    if not vendor:
        c.add("vendor", "Approved vendor", "fail", detail, "REVIEW", "Procurement",
              "Onboard the vendor or return the invoice.")
    elif vendor["status"] == "blocked":
        c.add("vendor", "Approved vendor", "fail", f"{vendor['name']} is blocked. {detail}", "REJECT",
              "AP team", "Return the invoice; do not pay.")
    else:
        c.add("vendor", "Approved vendor", "warn" if how == "fuzzy" else "pass", detail)


def bank_check(c, f, vendor, amount=None):
    printed = f["bank_account"]["value"]
    if not vendor:
        c.add("bank", "Bank details", "not_run", "No vendor to compare against.")
    elif not printed:
        c.add("bank", "Bank details", "warn", "No account printed; payment would use the master record.")
    elif printed != vendor["bank_account"]:
        c.add("bank", "Bank details", "fail",
              f"Invoice asks for payment to account {printed}; the master record is {vendor['bank_account']}.",
              "REVIEW", "AP lead", "Phone a known contact at the vendor before paying. Possible payment fraud.",
              at_risk=amount)
    else:
        c.add("bank", "Bank details", "pass", "Account matches the vendor master.")


def duplicate_check(c, inv, vendor, history, cfg):
    title = "Duplicate"
    if not vendor:
        c.add("duplicate", title, "not_run", "No vendor to search history for.")
        return
    mine = [h for h in history if h["vendor_id"] == vendor["vendor_id"]]
    number = normalise_number(inv["invoice_no"])
    searched = [f"Compared with {len(mine)} earlier invoice(s); number normalised to '{number or '-'}'."]
    fail = lambda reason, outcome, action: c.add("duplicate", title, "fail", reason, outcome, "AP team",
                                                 action, searched, at_risk=inv["gross"])
    notes = []
    for h in mine:
        label = f"{h['invoice_no']} of {h['date']} ({inr(h['net'])}, {h['status']})"
        if number and normalise_number(h["invoice_no"]) == number:
            if h["status"] == "rejected":
                notes.append(f"Resubmission of rejected {label}.")
                continue
            if inv["net"] == h["net"]:
                if h["status"] == "pending":
                    fail(f"Same number and amount as {label}, which is still open.", "REVIEW",
                         "Decide which copy to keep before either is paid.")
                else:
                    fail(f"'{inv['invoice_no']}' is {label} again: same number once formatting is removed, "
                         f"same amount.", "REJECT", "Return to vendor as already billed.")
            else:
                fail(f"Number already used by {label} but the amount differs.", "REVIEW",
                     "Confirm with the vendor whether this revises the earlier invoice.")
            return
    for h in mine:
        if h["status"] == "rejected" or inv["net"] is None or h["net"] != inv["net"]:
            continue
        if not (inv["date"] and h["date"]) or abs((inv["date"] - h["date"]).days) > cfg["duplicate_window_days"]:
            continue
        label = f"{h['invoice_no']} of {h['date']}"
        if inv["period"] and h["period"] and inv["period"] != h["period"]:
            notes.append(f"Same amount as {label}, but it covers {h['period']} and this covers {inv['period']}: "
                         f"a recurring charge, not a repeat.")
            continue
        fail(f"Different number but same amount as {label}, with nothing showing it is a different supply.",
             "REVIEW", "Compare the two documents.")
        return
    c.add("duplicate", title, "pass", " ".join(notes) or "No earlier invoice looks like this one.",
          evidence=searched)


def billed_so_far(history, po_no):
    live = [h for h in history if h["po_no"] == po_no and h["status"] != "rejected"]
    qty = {}
    for h in live:
        for k, v in h["line_qty"].items():
            qty[k] = qty.get(k, ZERO) + v
    return sum((h["net"] for h in live), ZERO), qty, live


def resolve_po(c, f, inv, vendor, db, cfg):
    """Return (po or None, inferred?, candidates)."""
    title = "Purchase order"
    if not vendor:
        c.add("po", title, "not_run", "No vendor, so no PO can be chosen safely.")
        return None, False, []
    candidates = []
    for po in db["pos"].values():
        if po["vendor_id"] != vendor["vendor_id"] or po["status"] != "open":
            continue
        if inv["date"] and po["date"] > inv["date"]:
            continue
        billed, _, _ = billed_so_far(db["history"], po["po_no"])
        candidates.append(match.score_po(po, inv, po["net_amount"] - billed, cfg))
    candidates.sort(key=lambda x: (-x["score"], x["po_no"]))
    ref = f["po_ref"]["value"]
    if ref:
        po = db["pos"].get(ref)
        problem = None
        if not po:
            problem = f"{ref} is quoted but does not exist."
        elif po["vendor_id"] != vendor["vendor_id"]:
            problem = f"{ref} belongs to a different vendor."
        elif po["status"] != "open":
            problem = f"{ref} is {po['status']}."
        if problem:
            c.add("po", title, "fail", problem + " It was not silently swapped for another PO.", "REVIEW",
                  "Procurement", "Confirm the correct PO with the requester.")
            return None, False, candidates
        c.add("po", title, "pass", f"{ref} is quoted on the invoice, open and issued to this vendor.")
        return po, False, candidates
    chosen, reason = match.infer(candidates, cfg)
    evidence = [f"{x['po_no']}: {x['score']}  " + ", ".join(f"{k} {v}" for k, v in x["signals"].items())
                for x in candidates]
    if chosen:
        c.add("po", title, "warn", "No PO quoted. " + reason, evidence=evidence)
        return db["pos"][chosen], True, candidates
    c.add("po", title, "fail", "No PO quoted. " + reason, "REVIEW", "Procurement",
          "Ask the requester which PO this belongs to.", evidence)
    return None, False, candidates


def tax_basis(c, f, inv):
    title = "Tax basis"
    if inv["basis"] == "unknown":
        c.add("tax", title, "fail",
              f"The invoice never says whether {inr(inv['gross'])} includes tax. POs are held before tax, so this "
              f"changes the result.", "REVIEW", "AP team", "Get a tax invoice with GST shown.")
        return
    rate = f["tax_rate"]["value"]
    if f["tax"]["value"] is not None and rate and inv["net"]:
        if abs(inv["net"] * rate / 100 - f["tax"]["value"]) > inv["net"] * rate / 100 * Decimal("0.005") + 1:
            c.add("tax", title, "fail", f"Tax {inr(f['tax']['value'])} is not {rate}% of {inr(inv['net'])}.",
                  "REVIEW", "AP team", "Ask the vendor to correct the tax.")
            return
    c.add("tax", title, "pass", f"Net {inr(inv['net'])} ({inv['basis']}). PO comparisons use this figure.")


def po_checks(c, inv, po, inferred, history, cfg):
    names = (("lines", "Line items and price"), ("balance", "PO balance"), ("quantity", "Quantity billed"),
             ("receipt", "Goods received"), ("limit", "Authority for inferred PO"))
    if not po or inv["net"] is None:
        for key, title in names:
            c.add(key, title, "not_run", "Needs a confirmed PO and a net amount.")
        return
    billed, billed_qty, prior = billed_so_far(history, po["po_no"])
    priced = [l for l in inv["lines"] if l["qty"] is not None]
    paired = match.match_lines(priced, po, cfg["synonyms"])
    ptol = Decimal(cfg["price_tolerance_pct"]) / 100

    problems, evidence, extra = [], [], ZERO
    for line, key, _ in paired:
        if not key:
            problems.append(f"'{line['description']}' is not on {po['po_no']}")
            continue
        agreed = po["lines"][key]["unit_price"]
        change = (line["unit_price"] - agreed) / agreed
        evidence.append(f"{line['description']}: billed {inr(line['unit_price'])}, ordered at {inr(agreed)} "
                        f"({change:+.1%})")
        if change > ptol:
            extra += (line["unit_price"] - agreed) * line["qty"]
            problems.append(f"'{line['description']}' is {change:+.1%} on unit price, "
                            f"{inr((line['unit_price'] - agreed) * line['qty'])} extra")
    if problems:
        c.add("lines", "Line items and price", "fail", "; ".join(problems) + ". A matching total does not excuse this.",
              "REVIEW", "Procurement", "Dispute the price or get a PO amendment.", evidence, at_risk=extra or None)
    elif priced:
        c.add("lines", "Line items and price", "pass", "Every line is on the PO at an agreed price.", evidence=evidence)
    else:
        c.add("lines", "Line items and price", "warn", "Bundled invoice: compared at total level only.")

    remaining = po["net_amount"] - billed
    over = inv["net"] - remaining
    allowed = min(po["net_amount"] * Decimal(cfg["po_tolerance_pct"]) / 100, Decimal(cfg["po_tolerance_cap"]))
    ledger = [f"{po['po_no']} value {inr(po['net_amount'])}"] + [
        f"less {h['invoice_no']} ({h['status']}) {inr(h['net'])}" for h in prior] + [
        f"remaining {inr(remaining)}; this invoice {inr(inv['net'])}; tolerance {inr(allowed)} for the whole PO"]
    if over > allowed:
        c.add("balance", "PO balance", "fail",
              f"{inr(over)} more than remains on {po['po_no']} after {len(prior)} earlier invoice(s).", "REVIEW",
              "Procurement", "Raise a PO amendment or ask for a corrected invoice.", ledger, at_risk=over)
    elif over > 0:
        c.add("balance", "PO balance", "warn", f"{inr(over)} over the remaining balance, inside tolerance.",
              evidence=ledger)
    else:
        c.add("balance", "PO balance", "pass",
              f"Fits. {inr(-over)} will remain on {po['po_no']}.", evidence=ledger)

    this_qty = {}
    for line, key, _ in paired:
        if key:
            this_qty[key] = this_qty.get(key, ZERO) + line["qty"]
    if not this_qty:
        c.add("quantity", "Quantity billed", "na", "No quantities to compare.")
        c.add("receipt", "Goods received", "na" if po["type"] == "service" else "fail",
              "Service PO: no goods receipt applies." if po["type"] == "service" else
              "Goods PO, but the invoice gives no quantities to check against receipts.",
              "HOLD", "Receiving", "Confirm what was delivered.")
    else:
        over_qty, short, q_ev, r_ev = [], [], [], []
        for key, q in this_qty.items():
            pl = po["lines"][key]
            before = billed_qty.get(key, ZERO)
            q_ev.append(f"{pl['description']}: ordered {pl['qty']}, billed before {before}, now {q}")
            if before + q > pl["qty"]:
                over_qty.append(f"{pl['description']}: {before + q} billed against {pl['qty']} ordered")
            if po["type"] == "goods":
                r_ev.append(f"{pl['description']}: received {pl['received']}, billed to date {before + q}")
                if before + q > pl["received"]:
                    short.append(f"{pl['description']}: {before + q - pl['received']} billed but not received")
        if over_qty:
            c.add("quantity", "Quantity billed", "fail", "; ".join(over_qty) + ".", "REVIEW", "Procurement",
                  "Challenge the extra units.", q_ev)
        else:
            c.add("quantity", "Quantity billed", "pass", "Within ordered quantities.", evidence=q_ev)
        if po["type"] == "service":
            c.add("receipt", "Goods received", "na", "Service PO: no goods receipt applies.")
        elif short:
            c.add("receipt", "Goods received", "fail", "; ".join(short) + ".", "HOLD", "Receiving",
                  "Hold until the goods receipt is posted.", r_ev)
        else:
            c.add("receipt", "Goods received", "pass", "Everything billed has been received.", evidence=r_ev)

    limit = Decimal(cfg["inferred_po_approval_limit"])
    if not inferred:
        c.add("limit", "Authority for inferred PO", "na", "PO was quoted by the vendor.")
    elif inv["net"] > limit:
        c.add("limit", "Authority for inferred PO", "fail", f"Inferred match above {inr(limit)}.", "REVIEW",
              "AP lead", "Confirm the PO before payment.")
    else:
        c.add("limit", "Authority for inferred PO", "pass", f"Inferred match is under {inr(limit)}.")


def decide(checks):
    failed = [x for x in checks if x["status"] == "fail"]
    decision = max((x["outcome"] for x in failed), key=RANK.get, default="APPROVE")
    if decision == "APPROVE" and any(x["status"] == "not_run" for x in checks):
        return "REVIEW", "A required check could not run, so this cannot be approved automatically."
    if decision == "APPROVE":
        warns = [x["reason"] for x in checks if x["status"] == "warn"]
        return decision, "All checks passed." + (" Note: " + " ".join(warns) if warns else "")
    return decision, next(x["reason"] for x in failed if x["outcome"] == decision)
