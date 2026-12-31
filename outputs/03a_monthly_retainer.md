# 03a_monthly_retainer.pdf: APPROVE

All checks passed.

Vendor: Sentinel Facility Services. PO: PO-1002. Read by text layer.

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - Monthly security and housekeeping retainer: 1 x INR 45,000 = INR 45,000
    - INR 45,000 + tax INR 8,100 against total INR 53,100
- **Approved vendor** [Passed] GSTIN 29AACCS9012L1Z8 belongs to Sentinel Facility Services.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [Passed] Same amount as INV-2231 of 2026-03-31, but it covers 2026-03 and this covers 2026-04: a recurring charge, not a repeat.
    - Compared with 3 earlier invoice(s); number normalised to '2258'.
- **Purchase order** [Passed] PO-1002 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 45,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Passed] Every line is on the PO at an agreed price.
    - Monthly security and housekeeping retainer: billed INR 45,000, ordered at INR 45,000 (+0.0%)
- **PO balance** [Passed] Fits. INR 3,60,000 will remain on PO-1002.
    - PO-1002 value INR 5,40,000
    - less INV-2175 (paid) INR 45,000
    - less INV-2203 (paid) INR 45,000
    - less INV-2231 (paid) INR 45,000
    - remaining INR 4,05,000; this invoice INR 45,000; tolerance INR 5,000 for the whole PO
- **Quantity billed** [Passed] Within ordered quantities.
    - Monthly security and housekeeping retainer: ordered 12, billed before 3, now 1
- **Goods received** [Not needed] Service PO: no goods receipt applies.
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | INV-2258 | Invoice No: INV-2258 |
| date | 2026-04-30 | Invoice Date: 30-04-2026 |
| po ref | PO-1002 | PO Number: PO-1002 |
| period | 2026-04 | Service period: April 2026 |
| gstin | 29AACCS9012L1Z8 | GSTIN: 29AACCS9012L1Z8 |
| bank account | 918020045612378 | Bank: HDFC Bank A/c No: 918020045612378 |
| site | not found |  |
| subtotal | 45000.00 | Taxable value  45,000.00 |
| tax | 8100.00 | IGST 18%  8,100.00 |
| tax inclusive | False |  |
| tax rate | 18 | IGST 18%  8,100.00 |
| total | 53100.00 | Amount Due  53,100.00 |
