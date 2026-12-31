# 5-minute demo script

Before recording: start the desk, press **Clear history**, open *Run an invoice*, set the browser to 100% zoom.

| Time | Do | Say (in your own words) |
|---|---|---|
| 0:00 | Show the run page | An AP clerk opens each invoice, finds the PO in a spreadsheet and judges it. This does that and shows its working. It decides one of four things: approve, hold, review, reject. |
| 0:25 | Run `01 happy path` | Read, extract, validate, match, decide. Every check runs even after a failure, so the clerk sees all the problems at once. |
| 1:15 | Press *Record as approved*, then *Run again* | Now it is in billing history, so the same invoice is rejected. The desk remembers. |
| 1:45 | Run `02 split po overbill SCAN` | A scan, read by OCR. It looks fine against the PO total, but two earlier invoices have used most of it. Review beats Hold, so the price question is not hidden behind a missing receipt. |
| 2:35 | Run `04a`, then `04b` | No PO number. The exact amount points at the wrong PO; the description and block point at the right one. When that evidence is missing it asks a person and does not guess. |
| 3:35 | Run `03b disguised duplicate` | Different-looking number, same invoice. The April retainer with the same amount passes, because it covers a different month. |
| 4:10 | Open *Dashboard* | What is ready to pay, what is stuck and why, what is left on each PO. Click a row to reopen its trace. |
| 4:40 | Stay on dashboard | Choices: rules, not a model, so every decision can be explained and repeated. Limit: the reader is pattern based; next I would add a document model for extraction and keep the same rules. |

## Questions to be ready for

- **Why not use an AI model?** Payment decisions must be repeatable and auditable. A model fits the reading step, not the rules.
- **Where do the thresholds come from?** They are proposed defaults in `config.json`; a real client would set them.
- **What happens with a layout you have not seen?** Missing values lead to Hold or Review. Show it with *Add a PDF*.
- **How is the PO inferred?** Weighted evidence: description, remaining amount, site, date, price. It needs a 0.75 score
  and a 0.2 lead, and an amount alone is never enough.
- **Is the live view real?** The stages and checks are streamed by the server. The rules finish in milliseconds, so the
  page spaces them out for reading; the times on screen are real.
- **What would break at volume?** One run at a time, file-based history, no logins. A database and a queue come first.
