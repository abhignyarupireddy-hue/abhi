"""Generate the sample invoices (three vendor layouts, some as image-only scans)."""
import io
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageFilter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent / "samples"
BUYER = "Bill to: Kaveri Instruments Pvt Ltd, Bengaluru  GSTIN 29AAKCK4821M1Z3"
VENDORS = {
    "V01": ("Meridian Office Furnishings", "29AABCM1234F1Z5", "50200011223344"),
    "V02": ("Brightline Computing LLP", "29AAEFB5678K1Z2", "001105009876"),
    "V03": ("Sentinel Facility Services", "29AACCS9012L1Z8", "918020045612378"),
    "V04": ("Northwind Stationers", "29AADCN3456P1Z4", "33445566778"),
    "V05": ("Coolair Engineering Works", "29AAHFC7890Q1Z6", "602100998877"),
}


def amt(x):
    return f"{x:,.2f}"


def pdf(name, vendor, meta, lines, layout=0, tax="split", scan=False, account=None):
    vname, gstin, acct = VENDORS[vendor]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    font = ["Helvetica", "Times-Roman", "Courier"][layout]
    bold = ["Helvetica-Bold", "Times-Bold", "Courier-Bold"][layout]
    c.setFont(bold, 17)
    c.drawString(50, H - 60, vname)
    c.setFont(font, 10)
    c.drawString(50, H - 78, f"GSTIN: {gstin}")
    c.setFont(bold, 12)
    c.drawRightString(W - 50, H - 60, "TAX INVOICE")
    c.setFont(font, 10)
    y = H - 110
    for label, value in meta:
        c.drawString(50 if layout != 1 else 320, y, f"{label}: {value}")
        y -= 16
    c.drawString(50, y - 8, BUYER)
    y -= 45
    itemised = any(len(l) == 3 for l in lines)
    c.setFont(bold, 10)
    c.drawString(50, y, "Description")
    if itemised:
        c.drawRightString(340, y, "Qty")
        c.drawRightString(440, y, "Rate (INR)")
    c.drawRightString(545, y, "Amount (INR)")
    c.line(50, y - 5, 545, y - 5)
    y -= 22
    c.setFont(font, 10)
    net = 0
    for line in lines:
        c.drawString(50, y, line[0])
        if len(line) == 3:
            total = line[1] * line[2]
            c.drawRightString(340, y, str(line[1]))
            c.drawRightString(440, y, amt(line[2]))
        else:
            total = line[1]
        c.drawRightString(545, y, amt(total))
        net += total
        y -= 18
    c.line(50, y + 6, 545, y + 6)
    y -= 14
    gst = round(net * 0.18, 2)
    if tax == "split":
        summary = [("Subtotal", net), ("CGST 9%", gst / 2), ("SGST 9%", gst / 2), ("Grand Total", net + gst)]
    elif tax == "single":
        summary = [("Taxable value", net), ("IGST 18%", gst), ("Amount Due", net + gst)]
    else:
        summary = [("Total", net)]
    for label, value in summary:
        c.drawString(360, y, label)
        c.drawRightString(545, y, amt(value))
        y -= 17
    y -= 20
    c.drawString(50, y, f"Bank: HDFC Bank  A/c No: {account or acct}")
    c.drawString(50, y - 16, "Payment due within 30 days.")
    c.save()
    data = buf.getvalue()
    if scan:
        src = fitz.open(stream=data, filetype="pdf")
        img = Image.open(io.BytesIO(src[0].get_pixmap(dpi=170).tobytes("png"))).convert("L")
        img = img.rotate(0.35, fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.5))
        jpg = io.BytesIO()
        img.save(jpg, "JPEG", quality=72)
        out = fitz.open()
        page = out.new_page(width=W, height=H)
        page.insert_image(page.rect, stream=jpg.getvalue())
        data = out.tobytes()
    (OUT / f"{name}.pdf").write_bytes(data)


def main():
    OUT.mkdir(exist_ok=True)
    pdf("01_happy_path", "V02", [("Invoice No", "BC-5521"), ("Invoice Date", "12-03-2026"), ("PO Number", "PO-1003")],
        [("Laptop 14 inch 16GB", 10, 65000)])
    pdf("02_split_po_overbill_SCAN", "V01",
        [("Invoice No", "MOF/149"), ("Date", "04 Apr 2026"), ("PO Ref", "PO-1001")],
        [("Ergonomic office chair", 46, 6000)], layout=1, scan=True)
    pdf("03a_monthly_retainer", "V03",
        [("Invoice No", "INV-2258"), ("Invoice Date", "30-04-2026"), ("PO Number", "PO-1002"),
         ("Service period", "April 2026")], [("Monthly security and housekeeping retainer", 1, 45000)], tax="single")
    pdf("03b_disguised_duplicate", "V03",
        [("Bill No", "Inv. 02231"), ("Date", "02 April 2026"), ("Purchase Order", "1002"),
         ("Service period", "March 2026")], [("Security and housekeeping retainer", 45000)], layout=2)
    pdf("04a_implied_po_clear", "V05", [("Invoice No", "CEW-881"), ("Invoice Date", "28-03-2026")],
        [("HVAC maintenance Block B incl. consumables", 120000)], layout=1)
    pdf("04b_implied_po_ambiguous", "V05", [("Invoice No", "CEW-902"), ("Invoice Date", "31-03-2026")],
        [("Maintenance services - March", 120000)], layout=1)
    pdf("05_total_matches_lines_do_not", "V02",
        [("Invoice No", "BC-5590"), ("Invoice Date", "25-03-2026"), ("PO Number", "PO-1004")],
        [("27 inch monitor", 50, 12600), ("Monitor arm", 35, 2000)])
    pdf("06_missing_invoice_number_SCAN", "V04", [("Invoice Date", "18-03-2026"), ("PO Number", "PO-1005")],
        [("A4 printer paper carton", 60, 400), ("Laser toner cartridge", 12, 2500)], scan=True)
    pdf("07_changed_bank_account", "V02",
        [("Invoice No", "BC-5602"), ("Invoice Date", "27-03-2026"), ("PO Number", "PO-1003")],
        [("Laptop 14 inch 16GB", 10, 65000)], account="778899001122")


if __name__ == "__main__":
    main()
    print("samples written to", OUT)
