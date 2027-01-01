"""PDF -> rows of text (text layer or OCR) -> structured fields, each with its source."""
import datetime as dt
import re
from decimal import Decimal

import pymupdf as fitz

_ocr = None
MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def _group_rows(boxes):
    """boxes: (x0, y0, x1, y1, text, conf). Join into visual rows; wide gaps become two spaces."""
    rows = []
    for b in sorted(boxes, key=lambda b: ((b[1] + b[3]) / 2, b[0])):
        mid, height = (b[1] + b[3]) / 2, b[3] - b[1]
        if rows and abs(mid - rows[-1]["mid"]) <= 0.5 * height:
            rows[-1]["boxes"].append(b)
        else:
            rows.append({"mid": mid, "boxes": [b]})
    out = []
    for row in rows:
        text, prev = "", None
        for b in sorted(row["boxes"], key=lambda b: b[0]):
            if prev is not None:
                text += "  " if b[0] - prev[2] > 0.9 * (b[3] - b[1]) else " "
            text += b[4].strip()
            prev = b
        out.append({"text": text, "conf": round(min(b[5] for b in row["boxes"]), 3)})
    return out


def read_pdf(path):
    """Return (rows, method, png_bytes_of_first_page)."""
    global _ocr
    rows, methods, preview = [], set(), None
    with fitz.open(path) as doc:
        if doc.page_count > 5:
            raise ValueError("more than 5 pages; this desk reads invoices, not bundles")
        for page in doc:
            if preview is None:
                preview = page.get_pixmap(dpi=90).tobytes("png")
            words = page.get_text("words")
            if sum(len(w[4]) for w in words) >= 40:
                methods.add("text layer")
                rows += _group_rows([(w[0], w[1], w[2], w[3], w[4], 1.0) for w in words])
                continue
            methods.add("OCR")
            if _ocr is None:
                from rapidocr import RapidOCR
                # Tuned to fit a 512 MB host: one thread, no memory arena, smaller detector input.
                _ocr = RapidOCR(params={
                    "EngineConfig.onnxruntime.intra_op_num_threads": 1,
                    "EngineConfig.onnxruntime.inter_op_num_threads": 1,
                    "EngineConfig.onnxruntime.enable_cpu_mem_arena": False,
                    "Det.limit_type": "max", "Det.limit_side_len": 960,
                    "Global.use_cls": False, "Rec.rec_batch_num": 1})
            result = _ocr(page.get_pixmap(dpi=150).tobytes("png"))
            boxes = []
            if result.boxes is not None:
                for quad, text, score in zip(result.boxes, result.txts, result.scores):
                    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
                    boxes.append((min(xs), min(ys), max(xs), max(ys), text, float(score)))
            rows += _group_rows(boxes)
    return rows, " + ".join(sorted(methods)), preview


def money(text):
    return Decimal(text.replace(",", ""))


def parse_date(text):
    text = text.strip()
    for pattern, order in ((r"(\d{4})-(\d{1,2})-(\d{1,2})", "ymd"),
                           (r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", "dmy")):
        m = re.search(pattern, text)
        if m:
            parts = dict(zip(order, map(int, m.groups())))
            try:
                return dt.date(parts["y"], parts["m"], parts["d"])
            except ValueError:
                return None
    for pattern, order in ((r"(\d{1,2})[\s\-/]*([A-Za-z]{3,9})\.?[\s\-,/]*(\d{4})", "dmy"),
                           (r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", "mdy")):
        m = re.search(pattern, text)
        if m:
            parts = dict(zip(order, m.groups()))
            month = MONTHS.get(parts["m"][:3].lower())
            if month:
                try:
                    return dt.date(int(parts["y"]), month, int(parts["d"]))
                except ValueError:
                    return None
    return None


# In a line table a price needs comma grouping or paise, so model numbers are not read as money.
PRICE = r"(?:(?:Rs\.?|INR|\u20b9)\s*)?(\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?|\d+\.\d{2})(?:\s*/-)?"


def last_money(text):
    """The right-most amount on a labelled row; percentages are not amounts."""
    found = re.findall(r"(?<![\w.])(\d[\d,]*(?:\.\d{1,2})?)(?![\d,.]*\s*%)(?![\w])", text)
    return money(found[-1].rstrip(",")) if found else None


def field(value, row=None):
    return {"value": value, "conf": row["conf"] if row else None, "source": row["text"] if row else None}


def _first(rows, pattern):
    for row in rows:
        m = re.search(pattern, row["text"], re.I)
        if m:
            return m, row
    return None, None


def parse_fields(rows, company_gstin):
    f = {}
    m, row = _first(rows, r"\b(?:invoice|inv|bill)\s*\.?\s*(?:no|number|num|#)\s*[.:#\-]*\s*"
                          r"([A-Z]{0,6}[\-/. ]?\d[A-Z0-9\-/]*)")
    if not m:
        m, row = _first(rows, r"\b((?:inv)\s*\.\s*\d{3,})\b")
    f["invoice_no"] = field(m.group(1).strip() if m else None, row)

    date, date_row = None, None
    for r in rows:
        m = re.search(r"\b(?:invoice\s*date|bill\s*date|dated|date)\b\s*[:.\-]*\s*(.+)", r["text"], re.I)
        if m and not re.search(r"due date|p\.?o\.? date", r["text"], re.I):
            date = parse_date(m.group(1))
            if date:
                date_row = r
                break
    f["date"] = field(date, date_row)

    m, row = _first(rows, r"\b(?:P\.?\s?O\.?|purchase\s*order|order\s*ref)\s*(?:no|number|ref(?:erence)?|#)?"
                          r"\s*[.:#\-]*\s*(?:PO[\s\-]?)?(\d{4,})")
    f["po_ref"] = field("PO-" + m.group(1) if m else None, row)

    m, row = _first(rows, r"(?:period|for the month of)\s*[:\-]?\s*([A-Za-z]{3,9})[\s\-,]*(\d{4})")
    period = None
    if m and m.group(1)[:3].lower() in MONTHS:
        period = f"{m.group(2)}-{MONTHS[m.group(1)[:3].lower()]:02d}"
    f["period"] = field(period, row if period else None)

    gstin, gstin_row = None, None
    for r in rows:
        for found in re.findall(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b", r["text"].upper()):
            if found != company_gstin and not gstin:
                gstin, gstin_row = found, r
    f["gstin"] = field(gstin, gstin_row)

    m, row = _first(rows, r"(?:a/c|account|acct)\.?\s*(?:no|number)?\.?\s*[:\-]?\s*(\d{9,18})")
    f["bank_account"] = field(m.group(1) if m else None, row)

    m, row = _first(rows, r"\bsite\b.*?\b(block\s*[A-Z])\b|\b(block\s*[A-Z])\b")
    site = None
    if m:
        site = "Block " + (m.group(1) or m.group(2))[-1].upper()
    f["site"] = field(site, row)

    value, row = None, None
    for r in rows:
        if re.match(r"\s*(?:sub\s*-?\s*total|taxable\s*(?:value|amount))", r["text"], re.I):
            value, row = last_money(r["text"]), r
            break
    f["subtotal"] = field(value, row)

    tax, tax_row, rate = None, None, Decimal(0)
    for r in rows:
        m = re.match(r"\s*(?:add\s*:?\s*)?(CGST|SGST|IGST|GST)\b(?!\s*IN)", r["text"], re.I)
        value = last_money(r["text"]) if m else None
        if value is not None:
            tax = (tax or Decimal(0)) + value
            tax_row = r
            pct = re.search(r"(\d+(?:\.\d+)?)\s*%", r["text"])
            if pct:
                rate += Decimal(pct.group(1))
    f["tax"] = field(tax, tax_row)

    m, row = _first(rows, r"incl(?:\.|usive|uding)?\s*(?:of)?\s*(?:all\s*)?(?:(\d+)\s*%\s*)?(?:GST|tax(?:es)?)")
    f["tax_inclusive"] = field(bool(m), row)
    if m and m.group(1) and not rate:
        rate = Decimal(m.group(1))
    f["tax_rate"] = field(rate or None, row if m else tax_row)

    total, total_row = None, None
    for label in (r"grand\s*total", r"total\s*payable", r"(?:net\s*)?amount\s*(?:due|payable)",
                  r"invoice\s*(?:total|value|amount)", r"total\s*(?:amount|value)",
                  r"(?<!sub)(?<!sub )(?<!sub-)\btotal\b"):
        for r in rows:
            if re.match(r"\s*" + label, r["text"], re.I) and last_money(r["text"]) is not None:
                total, total_row = last_money(r["text"]), r
                break
        if total_row:
            break
    f["total"] = field(total, total_row)
    return f, parse_lines(rows)


def labelled_number(rows, label):
    """Invoice number written after a label a reviewer taught for this vendor."""
    words = r"\s*".join(re.escape(w) for w in label.split())
    m, row = _first(rows, r"(?<![A-Za-z])" + words + r"\s*[.:#\-]*\s*([A-Z0-9\-/]*\d[A-Z0-9\-/]*)")
    return (m.group(1), row) if m else (None, None)


def parse_lines(rows):
    """Line items sit between the table header and the first totals row."""
    start = 0
    for i, r in enumerate(rows):
        if re.search(r"\b(description|particulars|item)\b.*\b(amount|total|value)\b", r["text"], re.I):
            start = i + 1
            break
    stop = re.compile(r"\s*(sub\s*-?\s*total|total|grand|taxable|cgst|sgst|igst|gst|amount\s|net\s+amount|"
                      r"invoice\s+(total|value|amount)|balance|bank|a/c)", re.I)
    lines = []
    for r in rows[start:]:
        text = r["text"].strip()
        if stop.match(text):
            if start:
                break
            continue
        text = re.sub(r"^\d{1,2}[.)]?\s{2,}", "", text)
        text = re.sub(r"\s*\(?\b(?:HSN|SAC)\b[\s:]*\d{4,8}\)?", "", text, flags=re.I)
        m = re.match(r"(.+?)\s+(\d+(?:\.\d+)?)\s*(?:nos?|pcs?|units?|ea)?\.?\s+" + PRICE + r"\s+" + PRICE + r"$",
                     text, re.I)
        if m:
            lines.append({"description": m.group(1).strip(), "qty": Decimal(m.group(2)),
                          "unit_price": money(m.group(3)), "amount": money(m.group(4)), "conf": r["conf"]})
            continue
        m = re.match(r"(.+?)\s{2,}" + PRICE + r"$", text, re.I)
        if m:
            lines.append({"description": m.group(1).strip(), "qty": None, "unit_price": None,
                          "amount": money(m.group(2)), "conf": r["conf"]})
    return lines
