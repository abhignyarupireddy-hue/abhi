# 05_total_matches_lines_do_not.pdf: REVIEW

'27 inch monitor' is +5.0% on unit price, INR 30,000 extra. A matching total does not excuse this.

Vendor: Brightline Computing LLP. PO: PO-1004. Read by text layer.

## What happens next

- **Procurement:** Dispute the price or get a PO amendment.

## Draft message to Procurement

Subject: Review: invoice BC-5590, Brightline Computing LLP

```
Hi Procurement,

This invoice needs your decision.

Invoice: invoice BC-5590 from Brightline Computing LLP, dated 2026-03-25
PO: PO-1004

- '27 inch monitor' is +5.0% on unit price, INR 30,000 extra. A matching total does not excuse this.

What we need:
- Dispute the price or get a PO amendment.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - 27 inch monitor: 50 x INR 12,600 = INR 6,30,000
    - Monitor arm: 35 x INR 2,000 = INR 70,000
    - INR 7,00,000 + tax INR 1,26,000 against total INR 8,26,000
- **Approved vendor** [Passed] GSTIN 29AAEFB5678K1Z2 belongs to Brightline Computing LLP.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 0 earlier invoice(s); number normalised to 'BC5590'.
- **Purchase order** [Passed] PO-1004 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 7,00,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [FAILED] '27 inch monitor' is +5.0% on unit price, INR 30,000 extra. A matching total does not excuse this.
    - 27 inch monitor: billed INR 12,600, ordered at INR 12,000 (+5.0%)
    - Monitor arm: billed INR 2,000, ordered at INR 2,000 (+0.0%)
- **PO balance** [Passed] Fits. INR 0 will remain on PO-1004.
    - PO-1004 value INR 7,00,000
    - remaining INR 7,00,000; this invoice INR 7,00,000; tolerance INR 5,000 for the whole PO
- **Quantity billed** [Passed] Within ordered quantities.
    - 27 inch monitor: ordered 50, billed before 0, now 50
    - Monitor arm: ordered 50, billed before 0, now 35
- **Goods received** [Passed] Everything billed has been received.
    - 27 inch monitor: received 50, billed to date 50
    - Monitor arm: received 35, billed to date 35
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | BC-5590 | Invoice No: BC-5590 |
| date | 2026-03-25 | Invoice Date: 25-03-2026 |
| po ref | PO-1004 | PO Number: PO-1004 |
| period | not found |  |
| gstin | 29AAEFB5678K1Z2 | GSTIN: 29AAEFB5678K1Z2 |
| bank account | 001105009876 | Bank: HDFC Bank A/c No: 001105009876 |
| site | not found |  |
| subtotal | 700000.00 | Subtotal  700,000.00 |
| tax | 126000.00 | SGST 9%  63,000.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  63,000.00 |
| total | 826000.00 | Grand Total  826,000.00 |
