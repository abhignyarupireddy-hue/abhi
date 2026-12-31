# 04b_implied_po_ambiguous.pdf: REVIEW

No PO quoted. PO-1008 (1.0) and PO-1007 (0.93) are too close to choose between; a winner needs a lead of 0.2.

Vendor: Coolair Engineering Works. PO: none. Read by text layer.

## What happens next

- **Procurement:** Ask the requester which PO this belongs to.

## Draft message to Procurement

Subject: Review: invoice CEW-902, Coolair Engineering Works

```
Hi Procurement,

This invoice needs your decision.

Invoice: invoice CEW-902 from Coolair Engineering Works, dated 2026-03-31
PO: none matched

- No PO quoted. PO-1008 (1.0) and PO-1007 (0.93) are too close to choose between; a winner needs a lead of 0.2.

What we need:
- Ask the requester which PO this belongs to.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - INR 1,20,000 + tax INR 21,600 against total INR 1,41,600
- **Approved vendor** [Passed] GSTIN 29AAHFC7890Q1Z6 belongs to Coolair Engineering Works.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 0 earlier invoice(s); number normalised to 'CEW902'.
- **Purchase order** [FAILED] No PO quoted. PO-1008 (1.0) and PO-1007 (0.93) are too close to choose between; a winner needs a lead of 0.2.
    - PO-1008: 1.0  description 1.0, amount 1.0, date 1.0
    - PO-1007: 0.93  description 1.0, amount 0.83, date 1.0
- **Tax basis** [Passed] Net INR 1,20,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Not run] Needs a confirmed PO and a net amount.
- **PO balance** [Not run] Needs a confirmed PO and a net amount.
- **Quantity billed** [Not run] Needs a confirmed PO and a net amount.
- **Goods received** [Not run] Needs a confirmed PO and a net amount.
- **Authority for inferred PO** [Not run] Needs a confirmed PO and a net amount.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | CEW-902 | Invoice No: CEW-902 |
| date | 2026-03-31 | Invoice Date: 31-03-2026 |
| po ref | not found |  |
| period | not found |  |
| gstin | 29AAHFC7890Q1Z6 | GSTIN: 29AAHFC7890Q1Z6 |
| bank account | 602100998877 | Bank: HDFC Bank A/c No: 602100998877 |
| site | not found |  |
| subtotal | 120000.00 | Subtotal  120,000.00 |
| tax | 21600.00 | SGST 9%  10,800.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  10,800.00 |
| total | 141600.00 | Grand Total  141,600.00 |
