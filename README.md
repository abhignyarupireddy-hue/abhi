# Invoice to decision

Takes a vendor invoice PDF (digital or scanned) and returns **Approve**, **Hold**, **Needs review** or **Reject**,
with the reason, the person who has to act, and every step in between.

## Run it

```powershell
.venv\Scripts\python app.py                       # review desk at http://127.0.0.1:8765
.venv\Scripts\python run.py samples\01_happy_path.pdf    # same trace in the terminal (add --json)
.venv\Scripts\python -m pytest
```

On a new machine: `python -m venv .venv`, then `.venv\Scripts\pip install -r requirements.txt`.
`make_samples.py` regenerates the sample invoices. Everything runs offline, with no API key.

## The process

1. **Read** the PDF text layer. A page without one is rendered and put through OCR (RapidOCR), with confidence kept.
2. **Extract** number, date, vendor, PO reference, service period, lines, tax and totals. Each value keeps the line it came from.
3. **Run every check**, without stopping at the first failure.
4. **Decide** by precedence: Reject > Needs review > Hold > Approve. Review outranks Hold because a hold can clear by
   itself when a document arrives, and that must not hide a price problem.

| Decision | Meaning |
|---|---|
| Approve | Every check passed. Notes are still shown. |
| Hold | Something specific is missing (invoice number, goods receipt). Says who supplies it. |
| Needs review | A person has to judge: variance, unclear PO, changed bank account. |
| Reject | Do not pay: confirmed duplicate or blocked vendor. |

Checks: read quality, required fields, arithmetic, approved vendor, bank account, duplicate, purchase order,
tax basis, line price, remaining PO balance, quantity billed, goods received, limit for an inferred PO.

Three principles sit behind them:

- **Never guess.** A missing field stays missing, and a check that cannot run blocks approval.
- **Measure against what is left**, not the PO's face value. Tolerance applies once per PO, not once per invoice.
- **Compare like with like.** POs are held before tax, so the invoice must show or state its tax.

Thresholds live in `config.json`; vendors, POs, receipts and billing history are CSVs in `data/`.
The thresholds are proposed defaults, not anyone's real policy.

## Edge cases

| # | Sample | What a naive matcher does | What this does, and why |
|---|---|---|---|
| 1 | `02_split_po_overbill_SCAN` (scanned) | Below the PO total, unit price right: approve | **Review.** Two earlier invoices leave INR 2,40,000; this bills 2,76,000 and takes chairs to 106 of 100. Receipts fall short too, and Review wins over that Hold. |
| 2 | `03a_monthly_retainer` and `03b_disguised_duplicate` | Flags the April retainer as a repeat; misses `Inv. 02231` | April is **approved** (same amount, different service period). `Inv. 02231` is **rejected**: it is `INV-2231`, already paid. |
| 3 | `04a_implied_po_clear` and `04b_implied_po_ambiguous` | Picks PO-1008 because the amount is exact | With "HVAC, Block B" it picks PO-1007, 2,000 over but inside tolerance: **approve**. With only "Maintenance services" both POs fit: **review**, showing both scores. |
| 4 | `05_total_matches_lines_do_not` | Total equals the PO: approve and close it | **Review.** Monitors billed 5% high (INR 30,000), hidden because 15 monitor arms are left off. |

Supporting samples: `01` happy path, `06` scanned invoice with no number (**Hold**), `07` changed bank account
(**Review**, possible payment fraud).

**See history matter:** run `01_happy_path`, press *Record as approved*, then *Run again*: it now comes back **Reject**
as a duplicate. *Clear history* undoes it.

## The interface

- **Run an invoice:** pick a sample or add a PDF. Read, Extract, Validate, Match and Decide light up as the server
  reports them, and each check appears as it finishes. The rules take milliseconds, so the page spaces them about a
  quarter of a second apart to make them readable; the times shown are the real ones.
- **Dashboard:** totals by decision and value, every run with its status and reason (click one to reopen its full
  trace), and each purchase order's remaining balance.

## After the decision

- **Reviewer actions:** approve or reject a flagged invoice (reject a held one) with your name and a reason. The invoice is
  checked again before approval, so two copies cannot both be approved.
- **Draft messages:** one for each person who has to act. Nothing is sent.
- **Money flagged:** shown on the dashboard.

`export_outputs.py` writes every sample's result to `outputs/`, and `make_guide.py` builds
`outputs/Invoice_to_Decision_Guide.pdf`.

## Assumptions

- Invoices are in INR with GST; purchase orders are held before tax.
- "Approved vendor" means present in the vendor master and not blocked.
- Goods POs need a goods receipt before payment; service POs do not.
- Email intake is out of scope: the input is the PDF itself.
- History, uploads and recorded invoices are shared by everyone using one desk. Only the newest 20 uploads are kept.

## Limits

- The samples are synthetic. Field and line parsing uses patterns for common English layouts; a new vendor layout can
  be missed. A missing key value leads to Hold or Review by design, but test with real invoices before trusting it.
- Multi-line descriptions, multi-page line tables with carried totals, credit notes, foreign currency and discounts are
  not handled.
- PO text similarity is word overlap with a small synonym list. Different wording lowers the score and sends the
  invoice to a person.
- It is a demo desk: no logins, approval routing, email intake or tamper-proof audit store.

A real next step for extraction is a document model that returns the same field structure, leaving the rules as they are.
