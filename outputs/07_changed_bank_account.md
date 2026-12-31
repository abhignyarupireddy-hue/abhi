# 07_changed_bank_account.pdf: REVIEW

Invoice asks for payment to account 778899001122; the master record is 001105009876.

Vendor: Brightline Computing LLP. PO: PO-1003. Read by text layer.

## What happens next

- **AP lead:** Phone a known contact at the vendor before paying. Possible payment fraud.

## Draft message to AP lead

Subject: Review: invoice BC-5602, Brightline Computing LLP

```
Hi,

Please look at this before any payment is made.

Invoice: invoice BC-5602 from Brightline Computing LLP, dated 2026-03-27
PO: PO-1003

- Invoice asks for payment to account 778899001122; the master record is 001105009876.

What we need:
- Phone a known contact at the vendor before paying. Possible payment fraud.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - Laptop 14 inch 16GB: 10 x INR 65,000 = INR 6,50,000
    - INR 6,50,000 + tax INR 1,17,000 against total INR 7,67,000
- **Approved vendor** [Passed] GSTIN 29AAEFB5678K1Z2 belongs to Brightline Computing LLP.
- **Bank details** [FAILED] Invoice asks for payment to account 778899001122; the master record is 001105009876.
- **Duplicate** [Passed] No earlier invoice looks like this one.
    - Compared with 0 earlier invoice(s); number normalised to 'BC5602'.
- **Purchase order** [Passed] PO-1003 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 6,50,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Passed] Every line is on the PO at an agreed price.
    - Laptop 14 inch 16GB: billed INR 65,000, ordered at INR 65,000 (+0.0%)
- **PO balance** [Passed] Fits. INR 0 will remain on PO-1003.
    - PO-1003 value INR 6,50,000
    - remaining INR 6,50,000; this invoice INR 6,50,000; tolerance INR 5,000 for the whole PO
- **Quantity billed** [Passed] Within ordered quantities.
    - Laptop 14 inch 16GB: ordered 10, billed before 0, now 10
- **Goods received** [Passed] Everything billed has been received.
    - Laptop 14 inch 16GB: received 10, billed to date 10
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | BC-5602 | Invoice No: BC-5602 |
| date | 2026-03-27 | Invoice Date: 27-03-2026 |
| po ref | PO-1003 | PO Number: PO-1003 |
| period | not found |  |
| gstin | 29AAEFB5678K1Z2 | GSTIN: 29AAEFB5678K1Z2 |
| bank account | 778899001122 | Bank: HDFC Bank A/c No: 778899001122 |
| site | not found |  |
| subtotal | 650000.00 | Subtotal  650,000.00 |
| tax | 117000.00 | SGST 9%  58,500.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  58,500.00 |
| total | 767000.00 | Grand Total  767,000.00 |
