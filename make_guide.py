"""Build outputs/Invoice_to_Decision_Guide.pdf. Results are computed by running the pipeline, not typed in."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import pymupdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer,
                                Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from invoice_flow.data import load
from invoice_flow.pipeline import ROOT, config, process

OUT = ROOT / "outputs" / "Invoice_to_Decision_Guide.pdf"
INK, SOFT, RULE, TINT = (colors.HexColor(c) for c in ("#17202b", "#566272", "#d9dee5", "#eef1f4"))
TONE = {"APPROVE": "#0f6b3f", "HOLD": "#1d5796", "REVIEW": "#8a5200", "REJECT": "#a92020"}
WORD = {"APPROVE": "Approve", "HOLD": "Hold", "REVIEW": "Needs review", "REJECT": "Reject"}
STATE = {"pass": "Passed", "warn": "Note", "fail": "Failed", "not_run": "Not run", "na": "Not needed"}
WIDTH = A4[0] - 40 * mm

base = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=base["Normal"], fontName="Helvetica", fontSize=10.5, leading=15.5,
                      textColor=INK, spaceAfter=7, alignment=TA_LEFT)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.3, leading=10.4, spaceAfter=0)
HEAD = ParagraphStyle("cellhead", parent=CELL, fontName="Helvetica-Bold")
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=20, leading=25, spaceAfter=12)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=13, leading=17, spaceBefore=8, spaceAfter=6)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=3)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=8.3, leading=11, backColor=TINT,
                      borderPadding=7, spaceBefore=6, spaceAfter=12)


def p(text, style=BODY):
    return Paragraph(text, style)


def bullets(*items):
    return [Paragraph(i, BULLET, bulletText="\u2022") for i in items]


def table(rows, widths, head=True):
    data = [[x if not isinstance(x, str) else p(x, HEAD if head and i == 0 else CELL) for x in row]
            for i, row in enumerate(rows)]
    t = Table(data, colWidths=[w * WIDTH for w in widths], repeatRows=1 if head else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head:
        style.append(("BACKGROUND", (0, 0), (-1, 0), TINT))
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 10)]


def picture(path, width=1.0):
    pix = pymupdf.Pixmap(str(path))
    w = WIDTH * width
    img = Image(str(path), width=w, height=w * pix.height / pix.width)
    img.hAlign = "LEFT"
    return img


def invoice_image(name, folder):
    """Top half of the sample invoice; the rest of the page is blank."""
    with pymupdf.open(ROOT / "samples" / f"{name}.pdf") as doc:
        page = doc[0]
        clip = pymupdf.Rect(20, 20, page.rect.width - 20, page.rect.height * 0.46)
        target = folder / f"{name}.png"
        page.get_pixmap(dpi=130, clip=clip).save(target)
    t = Table([[picture(target, 0.52)]], colWidths=[0.54 * WIDTH], hAlign="LEFT")
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, RULE)]))
    return t


def verdict(r):
    d = r["decision"]
    return p(f'<font color="{TONE[d]}" size="14"><b>{WORD[d]}</b></font> &nbsp; {escape(r["headline"])}')


def case(name, results, folder):
    r = results[name]
    rows = [["Check", "Result", "What it found"]]
    for c in r["checks"]:
        found = escape(c["reason"])
        if c["status"] in ("fail", "warn") and c["evidence"]:
            found += "<br/><font color='#566272'>" + "<br/>".join(map(escape, c["evidence"])) + "</font>"
        word = STATE[c["status"]]
        if c["status"] == "fail":
            word = f'<font color="{TONE["REJECT"]}"><b>{word}</b></font>'
        rows.append([c["title"], word, found])
    out = [p(f"Sample: <font name='Courier'>{name}.pdf</font>, read by {r['method']}.", CELL), Spacer(1, 5),
           invoice_image(name, folder), Spacer(1, 8), verdict(r)]
    out += table(rows, [0.22, 0.11, 0.67])
    if r["actions"]:
        out.append(KeepTogether([p("Who does what next", H2)] + bullets(*[f"<b>{a['owner']}:</b> {escape(a['action'])}" for a in r["actions"]])))
    return out


class Guide(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "h1":
            key = f"s{self.page}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(), key, 0)
            self.notify("TOCEntry", (0, flowable.getPlainText(), self.page, key))


def footer(canvas, doc):
    if doc.page > 1:
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SOFT)
        canvas.drawString(20 * mm, 12 * mm, "Invoice to decision")
        canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, str(doc.page))


def story(folder, shots):
    cfg, db = config(), load(ROOT / "data")
    results = {f.stem: process(f) for f in sorted((ROOT / "samples").glob("*.pdf"))}
    s = [Spacer(1, 55 * mm), p("Invoice to decision", ParagraphStyle("t", parent=H1, fontSize=36, leading=42)),
         p("A reading guide to the build: what it does, why it decides what it decides, and how to talk about it.",
           ParagraphStyle("sub", parent=BODY, fontSize=14, leading=20)),
         Spacer(1, 12), p("Case study PS-1, invoice processing. All vendors, orders and invoices are invented.", CELL),
         PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("toc", parent=BODY, fontSize=11.5, leading=20)]
    s += [p("Contents", H2), toc, PageBreak()]

    s += [p("1. The problem, in one page", H1),
          p("A mid-size company gets hundreds of vendor invoices a month as PDFs. Someone on the accounts payable "
            "(AP) team opens each one, finds the purchase order (PO) in a spreadsheet, compares the numbers and "
            "decides what to do. It is slow and repetitive, and a tired person can pay the wrong amount or pay twice."),
          p("The difficulty is not reading numbers. It is that the obvious comparison is often the wrong one:")]
    s += bullets("An invoice can be below the PO total and still overspend it, because earlier invoices used most of it.",
                 "Two invoices with the same amount can be a normal monthly charge or a double payment.",
                 "The PO with the matching amount can be the wrong PO.",
                 "A total can match exactly while the price of an item is inflated.")
    s += [p("So the aim is a process that reaches one of four decisions, says why in plain words, names who has to "
            "act, and shows every step so a person can check it."),
          p("Four decisions", H2)]
    s += table([["Decision", "Meaning", "Example"],
                ["Approve", "Every check passed. Notes may still be shown.", "A monthly retainer for a new month."],
                ["Hold", "Something specific is missing. It may clear when it arrives.", "No invoice number."],
                ["Needs review", "A person must judge.", "Price above the PO, or two possible POs."],
                ["Reject", "Do not pay. Send it back.", "Already paid, or a blocked vendor."]], [0.17, 0.45, 0.38])
    s += [p("If several problems occur, the strongest wins: <b>Reject, then Needs review, then Hold, then Approve</b>. "
            "Review outranks Hold on purpose: a hold can clear by itself when a document arrives, and that must not "
            "let a price problem slip through."), PageBreak()]

    s += [p("2. The journey of one invoice", H1)]
    s += table([["Stage", "What happens", "What you see"],
                ["1. Read", "The text layer of the PDF is read. A page without one is turned into an image and read by "
                 "OCR (RapidOCR), which also reports how sure it is.", "Text layer or OCR, rows read, time taken."],
                ["2. Extract", "Invoice number, date, vendor tax ID, PO number, service period, bank account, lines, "
                 "tax and total are pulled out. Each keeps the line of text it came from.", "A table of fields and sources."],
                ["3. Validate", "Read quality, required fields, arithmetic, vendor, bank account, duplicate.",
                 "One result per check, as it finishes."],
                ["4. Match", "PO, tax basis, line price, PO balance, quantity, goods received, authority.",
                 "PO candidates with scores, and the sums."],
                ["5. Decide", "Precedence picks one decision. Actions and draft messages are written.",
                 "Decision, reason, who acts."]], [0.14, 0.56, 0.30])
    s += [p("Two rules apply throughout. <b>Never guess:</b> a missing value stays missing, and a check that cannot "
            "run blocks approval. <b>Do not stop early:</b> all checks run even after one fails, so the reviewer sees "
            "every problem in one go.")]
    if (shots / "done.png").exists():
        s += [p("The run screen", H2), picture(shots / "done.png")]
    s += [PageBreak(), p("3. Every check, and why it exists", H1)]
    s += table([["Check", "What it asks", "If it fails", "Why it matters"],
                ["Extraction quality", f"Were key values read with at least {cfg['ocr_min_confidence']:.0%} confidence?",
                 "Review", "A misread digit on a scan should not pay or reject anything."],
                ["Required fields", "Number, date, vendor, amount present?", "Hold", "Without a number, duplicates cannot be tracked."],
                ["Arithmetic", "Do quantity x price, subtotal, tax and total agree?", "Review", "Catches vendor errors and bad reads."],
                ["Approved vendor", "Is the tax ID in the vendor master, and not blocked?", "Review, or Reject if blocked",
                 "Names are easy to imitate; tax IDs less so."],
                ["Bank details", "Does the account match our record?", "Review", "Changed bank details are a common fraud."],
                ["Duplicate", "Seen before, even with the number formatted differently?", "Reject or Review", "Paying twice."],
                ["Purchase order", "Is the quoted PO valid, or can one be inferred safely?", "Review",
                 "Everything after this depends on the right PO."],
                ["Tax basis", "Do we know if the amount includes tax?", "Review", "POs are held before tax."],
                ["Line items and price", f"Is each price within {cfg['price_tolerance_pct']}% of the PO?", "Review",
                 "A matching total can hide an overcharge."],
                ["PO balance", f"Does it fit what is left, within {cfg['po_tolerance_pct']}% capped at INR "
                 f"{cfg['po_tolerance_cap']}?", "Review", "Split billing can overspend in small steps."],
                ["Quantity billed", "Total billed units no more than ordered?", "Review", "Same reason, in units."],
                ["Goods received", "For goods, has it arrived?", "Hold", "Do not pay for what is not here."],
                ["Inferred PO authority", f"If we inferred the PO, is it under INR {cfg['inferred_po_approval_limit']}?",
                 "Review", "Large sums should not rest on an inference."]], [0.19, 0.31, 0.14, 0.36])
    s += [p("The numbers are proposed defaults in <font name='Courier'>config.json</font>. A real company would set its own. "
            "Tolerance is measured once across the whole PO, not once per invoice.")]

    s += [PageBreak(), p("4. Duplicates, tax and the missing PO", H1), p("Spotting a duplicate", H2),
          p("Invoice numbers are normalised first: capital letters, no punctuation, no leading INV or BILL, no leading "
            "zeros. So <font name='Courier'>INV-2231</font> and <font name='Courier'>Inv. 02231</font> are the same number.")]
    s += table([["Situation", "Outcome"],
                ["Same number and amount as a paid or approved invoice", "Reject"],
                ["Same number and amount as one still pending", "Review"],
                ["Same number, different amount", "Review: possibly a revision"],
                [f"Different number, same amount within {cfg['duplicate_window_days']} days, no difference shown", "Review"],
                ["Same amount, but a different service period", "Passes: a recurring charge"],
                ["Earlier copy was rejected", "Passes: a resubmission"]], [0.66, 0.34])
    s += [p("Tax", H2),
          p("A printed subtotal or tax line settles it. Wording such as \"inclusive of 18% GST\" also does, and the tax "
            "is then removed from the total and the line prices. A bare total with no mention of tax is sent to a "
            "person, even if adding 18% would make it fit the PO neatly. A fit is not proof."),
          p("Inferring the PO", H2),
          p("Only open POs of the same vendor, dated on or before the invoice, are candidates. Each is scored on the "
            "evidence that is actually present:")]
    s += table([["Signal", "Weight", "How it scores"],
                ["Description", "0.35", "Share of meaningful invoice words also on the PO"],
                ["Amount against what remains", "0.30", "1 if equal, 0.6 if below, falling to 0 at 10% above"],
                ["Site", "0.15", "Same block 1, different block 0"],
                ["Date", "0.10", "PO dated before the invoice"],
                ["Unit price", "0.10", "Share of lines priced as on the PO"]], [0.35, 0.12, 0.53])
    m = cfg["match"]
    s += [p(f"A PO is accepted only if it scores at least {m['accept_score']}, leads the next by {m['margin']}, rests on "
            f"enough evidence, and agrees on the description or the site. An amount alone never identifies a PO.")]

    s += [PageBreak(), p("5. The data it checks against", H1), p("Vendors", H2)]
    s += table([["Vendor", "Status", "GSTIN"]] + [[v["name"], v["status"], v["gstin"]] for v in db["vendors"].values()],
               [0.45, 0.18, 0.37])
    s += [p("Purchase orders, before tax", H2)]
    s += table([["PO", "For", "Type", "Value (INR)"]] + [[x["po_no"], x["description"], x["type"], f"{x['net_amount']:,}"]
               for x in db["pos"].values()], [0.14, 0.54, 0.13, 0.19])
    s += [p("Already billed", H2)]
    s += table([["Invoice", "PO", "Net (INR)", "Status"]] +
               [[h["invoice_no"], h["po_no"], f"{h['net']:,}", h["status"]] for h in db["history"]], [0.3, 0.24, 0.24, 0.22])

    s += [PageBreak(), p("6. The happy path", H1),
          p("Start here when you demonstrate. Everything agrees, so it shows the full sequence without distraction.")]
    s += case("01_happy_path", results, folder)

    cases = [
        ("7. Edge case 1: the last split invoice overbills", ["02_split_po_overbill_SCAN"],
         "A PO for chairs and desks has already been billed twice. The third invoice is for less than the PO total "
         "and the unit price is right.",
         "A matcher that compares one invoice with the PO total approves it.",
         "It subtracts earlier invoices first, counts units billed to date, and checks receipts. It is also a scan, "
         "so the reading step has to work from an image."),
        ("8. Edge case 2: a monthly charge and a disguised duplicate",
         ["03a_monthly_retainer", "03b_disguised_duplicate"],
         "A retainer of the same amount arrives every month. Then a March invoice arrives again with its number "
         "written differently.",
         "Matching on amount flags the genuine April bill. Matching on the exact number misses the repeat.",
         "It normalises numbers and compares service periods."),
        ("9. Edge case 3: no PO number, and the exact amount is wrong",
         ["04a_implied_po_clear", "04b_implied_po_ambiguous"],
         "One vendor has two open POs. The invoice quotes neither, and its amount equals the wrong one exactly.",
         "Picking the PO by amount posts the cost to the electrical job instead of the HVAC job.",
         "It weighs description and site above amount, and refuses to choose when they are missing."),
        ("10. Edge case 4: the total matches, the lines do not", ["05_total_matches_lines_do_not"],
         "Monitors are billed 5% high, and some monitor arms are left off, so the total still equals the PO.",
         "A total check approves it and closes the PO, leaving no money for the arms still owed.",
         "It compares each line price with the PO, so the overcharge shows.")]
    for title, names, situation, naive, ours in cases:
        s += [PageBreak(), p(title, H1), p("<b>The situation.</b> " + situation), p("<b>The trap.</b> " + naive),
              p("<b>What the process does.</b> " + ours)]
        for i, name in enumerate(names):
            if i:
                s.append(PageBreak())
            s += case(name, results, folder)

    s += [PageBreak(), p("11. Two further situations", H1), p("Missing invoice number", H2)]
    s += case("06_missing_invoice_number_SCAN", results, folder)
    s += [PageBreak(), p("Changed bank account", H2)]
    s += case("07_changed_bank_account", results, folder)

    s += [PageBreak(), p("12. After the decision", H1), p("A person has the last word", H2),
          p("A flagged invoice can be approved or rejected, and a held one rejected. A name and a reason are required "
            "and stay with the run. Before an approval is accepted the invoice is checked again against current "
            "history, so two copies cannot both be approved.")]
    if (shots / "review.png").exists():
        s += [picture(shots / "review.png")]
    s += [p("Messages", H2),
          p("For each person who has to act, a draft is written from the findings. Nothing is sent. A changed bank "
            "account produces a note to the AP lead only, never a reply to the invoice sender, because the sender may "
            "be the fraudster. Here is the vendor draft for the invoice with no number:")]
    s.append(Preformatted(results["06_missing_invoice_number_SCAN"]["messages"][0]["body"], CODE, maxLineLength=88))
    s += [PageBreak(), p("Dashboard", H2),
          p("It totals decisions and money, lists every run with its status and reason, reopens any past run, and "
            "shows what remains on each PO. \"Flagged before payment\" counts the whole invoice for a duplicate or a "
            "changed bank account, and only the excess for a price or PO overrun.")]
    if (shots / "dash2.png").exists():
        s += [picture(shots / "dash2.png")]

    s += [PageBreak(), p("13. How it is built", H1)]
    s += table([["File", "Job"],
                ["invoice_flow/extract.py", "PDF to text rows (text layer or OCR), then to fields and lines"],
                ["invoice_flow/data.py", "Loads vendors, POs, receipts and billing history from CSV"],
                ["invoice_flow/match.py", "Word similarity, line pairing, PO scoring"],
                ["invoice_flow/rules.py", "The checks and the precedence rule"],
                ["invoice_flow/messages.py", "Draft messages from findings"],
                ["invoice_flow/pipeline.py", "Joins the stages and reports each as it happens"],
                ["app.py, web/index.html", "The desk: live run, dashboard, review"],
                ["config.json", "Every threshold"],
                ["tests/", "Samples, unfamiliar layouts, tolerance edges, review rules"]], [0.34, 0.66])
    s += [p("Why rules and not an AI model for the decision", H2),
          p("A payment decision should be the same every time and explainable line by line. A model is a good fit for "
            "reading unfamiliar layouts, and could be added at the Extract stage without touching the rules."),
          p("Running it", H2)]
    s.append(Preformatted(".venv\\Scripts\\python app.py        then open http://127.0.0.1:8765\n"
                          ".venv\\Scripts\\python -m pytest     the tests\n"
                          ".venv\\Scripts\\python export_outputs.py\n"
                          ".venv\\Scripts\\python make_guide.py  this document", CODE))

    s += [PageBreak(), p("14. Limits, assumptions and what comes next", H1), p("Assumptions", H2)]
    s += bullets("Invoices are in INR with GST, and POs are held before tax.",
                 "Approved means listed in the vendor master and not blocked.",
                 "Goods need a receipt before payment; services do not.",
                 "Email intake is out of scope: the input is the PDF.")
    s += [p("Limits", H2)]
    s += bullets("Tested only on invented invoices, including two layouts the sample generator does not use.",
                 "The reader is pattern based. Multi-page tables, multi-line descriptions, credit notes, discounts and "
                 "foreign currency are not handled.",
                 "PO wording is compared by shared words with a small synonym list.",
                 "A demo desk: no logins, no tamper-proof audit store, one run at a time, history kept in files.",
                 "Not deployed. The Dockerfile has not been built on this machine.")
    s += [p("Next", H2)]
    s += bullets("A document model for reading, with the same rules deciding.",
                 "Mail intake and batch upload.", "Logins, approval levels and a proper database.",
                 "Thresholds per vendor or category.")

    s += [PageBreak(), p("15. Presenting it", H1), p("Five-minute order", H2)]
    s += table([["Time", "Show", "Point to make"],
                ["0:00", "Run screen", "What the clerk does today, and the four decisions."],
                ["0:25", "01 happy path", "Five stages, every check visible."],
                ["1:10", "Record it, run again", "It remembers, so the repeat is rejected."],
                ["1:40", "02 split PO scan", "Compare with what is left, not the PO total."],
                ["2:30", "04a then 04b", "Infer when the evidence is clear, ask when it is not."],
                ["3:30", "03b duplicate", "Same invoice, different-looking number."],
                ["4:00", "05, then approve or reject it", "A matching total is not enough; a person has the last word."],
                ["4:35", "Dashboard", "History, money flagged, and one honest limit."]], [0.1, 0.3, 0.6])
    s += [p("Questions you may be asked", H2)]
    for q, a in [
        ("Why should I trust the decision?", "Every check shows its inputs and sums, and the same input gives the same answer."),
        ("What if it reads the invoice wrongly?", "A missing key value leads to Hold or Review. Arithmetic checks catch "
         "many misreads. A wrong but consistent read is still possible, which is why source text is shown."),
        ("Why does Review beat Hold?", "A hold can clear itself when a document arrives and would hide the other problem."),
        ("How did you pick 2%?", "It is an assumption, in one config file, for the client to change."),
        ("Is the live view real?", "Stages and checks are streamed by the server. The rules take milliseconds, so the "
         "page spaces them out for reading. The times shown are real."),
        ("What breaks first at scale?", "File storage and one-at-a-time processing. A database and a queue come first."),
        ("What would you do with another week?", "Model-based reading, mail intake, and testing on real invoices.")]:
        s.append(KeepTogether([p(f"<b>{q}</b>", ParagraphStyle("q", parent=BODY, spaceAfter=1)), p(a)]))
    s += [p("Words used here", H2)]
    s += table([["Word", "Meaning"],
                ["AP", "Accounts payable, the team that pays suppliers"],
                ["PO", "Purchase order, what the company agreed to buy and at what price"],
                ["GRN / receipt", "Record that goods actually arrived"],
                ["GSTIN", "Indian tax registration number"],
                ["OCR", "Reading text from an image"],
                ["Tolerance", "How far over is accepted without a person"]], [0.22, 0.78])
    return s


def main():
    shots = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "outputs" / "screens"
    folder = ROOT / "outputs" / "invoice_images"
    folder.mkdir(parents=True, exist_ok=True)
    doc = Guide(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                bottomMargin=20 * mm, title="Invoice to decision: reading guide")
    doc.multiBuild(story(folder, shots), onFirstPage=footer, onLaterPages=footer)
    print(OUT, "pages:", pymupdf.open(OUT).page_count)


if __name__ == "__main__":
    main()
