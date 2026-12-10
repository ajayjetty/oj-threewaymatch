# Changelog

## 0.1.0 (2026-12-10)

- First version: CSV and text ingestion, model reader with quote and digit checks, typed linking by PO number, PO line, SKU and supplier part, unit conversion from the item unit table and fixed weight factors, 14 typed checks, report, trace, scorer, B1 baseline, local demo page on port 8785, free tests.
- Before the held-out run: development key correction, item id tried as SKU and as supplier part, prompt version 2.
- Real-model test passed on the held-out set (METRICS.md), $0.9078 in all.
- Golden sets: development (15 invoices) and harder held-out (19 invoices), made up, with answer keys written before any run.
