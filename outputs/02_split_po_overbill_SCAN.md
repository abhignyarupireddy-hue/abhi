# 02_split_po_overbill_SCAN.pdf: REVIEW

INR 36,000 more than remains on PO-1001 after 2 earlier invoice(s).

Vendor: Meridian Office Furnishings. PO: PO-1001. Read by OCR.

## What happens next

- **Procurement:** Raise a PO amendment or ask for a corrected invoice.
- **Procurement:** Challenge the extra units.
- **Receiving:** Hold until the goods receipt is posted.

## Draft message to Procurement

Subject: Review: invoice MOF/149, Meridian Office Furnishings

```
Hi Procurement,

This invoice needs your decision.

Invoice: invoice MOF/149 from Meridian Office Furnishings, dated 2026-04-04
PO: PO-1001

- INR 36,000 more than remains on PO-1001 after 2 earlier invoice(s).
- Ergonomic office chair: 106 billed against 100 ordered.

What we need:
- Raise a PO amendment or ask for a corrected invoice.
- Challenge the extra units.

Thank you,
Accounts Payable
```

## Draft message to Receiving

Subject: Review: invoice MOF/149, Meridian Office Furnishings

```
Hi Receiving,

Please check a delivery for us.

Invoice: invoice MOF/149 from Meridian Office Furnishings, dated 2026-04-04
PO: PO-1001

- Ergonomic office chair: 6 billed but not received.

What we need:
- Hold until the goods receipt is posted.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by OCR.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - Ergonomic office chair: 46 x INR 6,000 = INR 2,76,000
    - INR 2,76,000 + tax INR 49,680 against total INR 3,25,680
- **Approved vendor** [Passed] GSTIN 29AABCM1234F1Z5 belongs to Meridian Office Furnishings.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 2 earlier invoice(s); number normalised to 'MOF149'.
- **Purchase order** [Passed] PO-1001 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 2,76,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Passed] Every line is on the PO at an agreed price.
    - Ergonomic office chair: billed INR 6,000, ordered at INR 6,000 (+0.0%)
- **PO balance** [FAILED] INR 36,000 more than remains on PO-1001 after 2 earlier invoice(s).
    - PO-1001 value INR 10,00,000
    - less MOF/118 (paid) INR 3,60,000
    - less MOF/131 (paid) INR 4,00,000
    - remaining INR 2,40,000; this invoice INR 2,76,000; tolerance INR 5,000 for the whole PO
- **Quantity billed** [FAILED] Ergonomic office chair: 106 billed against 100 ordered.
    - Ergonomic office chair: ordered 100, billed before 60, now 46
- **Goods received** [FAILED] Ergonomic office chair: 6 billed but not received.
    - Ergonomic office chair: received 100, billed to date 106
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | MOF/149 | Invoice No: MOF/149 |
| date | 2026-04-04 | Date: 04 Apr 2026 |
| po ref | PO-1001 | PO Ref: PO-1001 |
| period | not found |  |
| gstin | 29AABCM1234F1Z5 | GSTIN: 29AABCM1234F1Z5 |
| bank account | 50200011223344 | Bank: HDFC Bank A/c No: 50200011223344 |
| site | not found |  |
| subtotal | 276000.00 | Subtotal  276,000.00 |
| tax | 49680.00 | SGST 9%  24,840.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  24,840.00 |
| total | 325680.00 | Grand Total  325,680.00 |
