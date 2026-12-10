# Reading the trace

Every run writes `trace.jsonl` in its run folder, one JSON line per step, written as it goes.
`python -m tri trace runs/<run>` prints it as plain lines.

| step | What it says |
|---|---|
| `read_csv` | how many CSV documents, POs, items and text documents were found, and rows rejected |
| `read_text` | one per text document: the reader (model, key, saved, off), lines used, schema ok, every quote check with ok and why, and for a model call the model, tokens, cost and stop reason |
| `receipt_line` | each receipt line linked: PO, PO line, accepted quantity in the base unit |
| `tax_not_checked`, `totals_not_checked` | why a check was skipped for an invoice |
| `checks` | totals: invoices, mismatches, needs review, cost |

A failed quote check stops that value: the field or line is not used, and the document or line is listed as needs review with the reason.
