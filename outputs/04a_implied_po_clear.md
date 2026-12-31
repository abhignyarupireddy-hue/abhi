# 04a_implied_po_clear.pdf: APPROVE

All checks passed. Note: No PO quoted. Inferred PO-1007: score 0.94, 0.37 ahead of the next. Bundled invoice: compared at total level only. INR 2,000 over the remaining balance, inside tolerance.

Vendor: Coolair Engineering Works. PO: PO-1007 (inferred). Read by text layer.

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - INR 1,20,000 + tax INR 21,600 against total INR 1,41,600
- **Approved vendor** [Passed] GSTIN 29AAHFC7890Q1Z6 belongs to Coolair Engineering Works.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 0 earlier invoice(s); number normalised to 'CEW881'.
- **Purchase order** [Note] No PO quoted. Inferred PO-1007: score 0.94, 0.37 ahead of the next.
    - PO-1007: 0.94  description 1.0, amount 0.83, site 1.0, date 1.0
    - PO-1008: 0.57  description 0.33, amount 1.0, site 0.0, date 1.0
- **Tax basis** [Passed] Net INR 1,20,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Note] Bundled invoice: compared at total level only.
- **PO balance** [Note] INR 2,000 over the remaining balance, inside tolerance.
    - PO-1007 value INR 1,18,000
    - remaining INR 1,18,000; this invoice INR 1,20,000; tolerance INR 2,360 for the whole PO
- **Quantity billed** [Not needed] No quantities to compare.
- **Goods received** [Not needed] Service PO: no goods receipt applies.
- **Authority for inferred PO** [Passed] Inferred match is under INR 2,00,000.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | CEW-881 | Invoice No: CEW-881 |
| date | 2026-03-28 | Invoice Date: 28-03-2026 |
| po ref | not found |  |
| period | not found |  |
| gstin | 29AAHFC7890Q1Z6 | GSTIN: 29AAHFC7890Q1Z6 |
| bank account | 602100998877 | Bank: HDFC Bank A/c No: 602100998877 |
| site | Block B | HVAC maintenance Block B incl. consumables  120,000.00 |
| subtotal | 120000.00 | Subtotal  120,000.00 |
| tax | 21600.00 | SGST 9%  10,800.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  10,800.00 |
| total | 141600.00 | Grand Total  141,600.00 |
