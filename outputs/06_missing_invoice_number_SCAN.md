# 06_missing_invoice_number_SCAN.pdf: HOLD

Missing: invoice number. Nothing was guessed.

Vendor: Northwind Stationers. PO: PO-1005. Read by OCR.

## What happens next

- **Vendor:** Ask the vendor to reissue with invoice number.

## Draft message to Vendor

Subject: Hold: the invoice in 06_missing_invoice_number_SCAN.pdf (no number on it), Northwind Stationers

```
Hello,

We cannot process your invoice yet.

Invoice: the invoice in 06_missing_invoice_number_SCAN.pdf (no number on it) from Northwind Stationers, dated 2026-03-18
PO: PO-1005

- Missing: invoice number. Nothing was guessed.

What we need:
- Ask the vendor to reissue with invoice number.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by OCR.
- **Required fields** [FAILED] Missing: invoice number. Nothing was guessed.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - A4 printer paper carton: 60 x INR 400 = INR 24,000
    - Laser toner cartridge: 12 x INR 2,500 = INR 30,000
    - INR 54,000 + tax INR 9,720 against total INR 63,720
- **Approved vendor** [Passed] GSTIN 29AADCN3456P1Z4 belongs to Northwind Stationers.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 0 earlier invoice(s); number normalised to '-'.
- **Purchase order** [Passed] PO-1005 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 54,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Passed] Every line is on the PO at an agreed price.
    - A4 printer paper carton: billed INR 400, ordered at INR 400 (+0.0%)
    - Laser toner cartridge: billed INR 2,500, ordered at INR 2,500 (+0.0%)
- **PO balance** [Passed] Fits. INR 0 will remain on PO-1005.
    - PO-1005 value INR 54,000
    - remaining INR 54,000; this invoice INR 54,000; tolerance INR 1,080 for the whole PO
- **Quantity billed** [Passed] Within ordered quantities.
    - A4 printer paper carton: ordered 60, billed before 0, now 60
    - Laser toner cartridge: ordered 12, billed before 0, now 12
- **Goods received** [Passed] Everything billed has been received.
    - A4 printer paper carton: received 60, billed to date 60
    - Laser toner cartridge: received 12, billed to date 12
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | not found |  |
| date | 2026-03-18 | Invoice Date: 18-03-2026 |
| po ref | PO-1005 | PO Number: PO-1005 |
| period | not found |  |
| gstin | 29AADCN3456P1Z4 | GSTIN:29AADCN3456P1Z4 |
| bank account | 33445566778 | Bank: HDFC BankA/c No: 33445566778 |
| site | not found |  |
| subtotal | 54000.00 | Subtotal  54,000.00 |
| tax | 9720.00 | SGST 9%  4,860.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  4,860.00 |
| total | 63720.00 | Grand Total  63,720.00 |
