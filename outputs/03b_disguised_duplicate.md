# 03b_disguised_duplicate.pdf: REJECT

'Inv. 02231' is INV-2231 of 2026-03-31 (INR 45,000, paid) again: same number once formatting is removed, same amount.

Vendor: Sentinel Facility Services. PO: PO-1002. Read by text layer.

## What happens next

- **AP team:** Return to vendor as already billed.

## Draft message to AP team

Subject: Reject: invoice Inv. 02231, Sentinel Facility Services

```
Hi team,

This invoice needs a look.

Invoice: invoice Inv. 02231 from Sentinel Facility Services, dated 2026-04-02
PO: PO-1002

- 'Inv. 02231' is INV-2231 of 2026-03-31 (INR 45,000, paid) again: same number once formatting is removed, same amount.

What we need:
- Return to vendor as already billed.

Thank you,
Accounts Payable
```

## Draft message to Vendor

Subject: Reject: invoice Inv. 02231, Sentinel Facility Services

```
Hello,

We cannot process your invoice yet.

Invoice: invoice Inv. 02231 from Sentinel Facility Services, dated 2026-04-02
PO: PO-1002

- Our records show this invoice has already been billed.

What we need:
- No action is needed if this was sent in error. Otherwise, reply with the supporting details.

Thank you,
Accounts Payable
```

## Checks

- **Extraction quality** [Passed] All key values read at 85% confidence or better.
    - Read by text layer.
- **Required fields** [Passed] Invoice number, date, vendor and total are all present.
- **Arithmetic** [Passed] Lines, tax and total agree.
    - INR 45,000 + tax INR 8,100 against total INR 53,100
- **Approved vendor** [Passed] GSTIN 29AACCS9012L1Z8 belongs to Sentinel Facility Services.
- **Bank details** [Passed] Account matches the vendor master.
- **Duplicate** [FAILED] 'Inv. 02231' is INV-2231 of 2026-03-31 (INR 45,000, paid) again: same number once formatting is removed, same amount.
    - Compared with 3 earlier invoice(s); number normalised to '2231'.
- **Purchase order** [Passed] PO-1002 is quoted on the invoice, open and issued to this vendor.
- **Tax basis** [Passed] Net INR 45,000 (subtotal printed). PO comparisons use this figure.
- **Line items and price** [Note] Bundled invoice: compared at total level only.
- **PO balance** [Passed] Fits. INR 3,60,000 will remain on PO-1002.
    - PO-1002 value INR 5,40,000
    - less INV-2175 (paid) INR 45,000
    - less INV-2203 (paid) INR 45,000
    - less INV-2231 (paid) INR 45,000
    - remaining INR 4,05,000; this invoice INR 45,000; tolerance INR 5,000 for the whole PO
- **Quantity billed** [Not needed] No quantities to compare.
- **Goods received** [Not needed] Service PO: no goods receipt applies.
- **Authority for inferred PO** [Not needed] PO was quoted by the vendor.

## Extracted fields

| Field | Value | Read from |
|---|---|---|
| invoice no | Inv. 02231 | Bill No: Inv. 02231 |
| date | 2026-04-02 | Date: 02 April 2026 |
| po ref | PO-1002 | Purchase Order: 1002 |
| period | 2026-03 | Service period: March 2026 |
| gstin | 29AACCS9012L1Z8 | GSTIN: 29AACCS9012L1Z8 |
| bank account | 918020045612378 | Bank: HDFC Bank  A/c No: 918020045612378 |
| site | not found |  |
| subtotal | 45000.00 | Subtotal  45,000.00 |
| tax | 8100.00 | SGST 9%  4,050.00 |
| tax inclusive | False |  |
| tax rate | 18 | SGST 9%  4,050.00 |
| total | 53100.00 | Grand Total  53,100.00 |
