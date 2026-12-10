# Scaling

| At | What breaks | Plan |
|---|---|---|
| 10x (about 300 invoices a run) | Nothing measured to break: linking is dictionary lookups, checks are one pass. Model calls grow linearly (about 30 seconds and a few cents each). | Run calls in a small pool; reuse saved readings. |
| 100x (thousands a day) | Holding all POs and receipts in memory; one run folder per batch gets large; duplicate checks need history beyond one batch. | Keep received and invoiced quantities and seen invoice numbers in a database table keyed by PO line and supplier, so later batches see earlier ones. Batch API for reading. |
| Many ERPs | Different CSV column names. | A column map per source, as in OJ Recon. |

None of these was measured; v0.1 was run on 15 and 19 invoices.
