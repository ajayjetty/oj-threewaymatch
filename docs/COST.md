# Cost

Measured 2026-12-10 with Claude Opus 5.5 at effort medium ($4 in, $20 out per million tokens):

| Run | Text documents read | Tokens in / out | Cost | Per document |
|---|---|---|---|---|
| Development, run 2 | 12 | 30,731 / 7,251 | $0.2679 | $0.022 |
| Held-out | 17 | 44,366 / 9,591 | $0.3693 | $0.022 |

CSV documents (POs, warehouse receipts, electronic invoices) cost nothing: code reads them. Matching costs nothing.

How to cut it (none of these is measured yet):
- A smaller model through `TRI_MODEL`, measured on the development set first.
- Effort low through `TRI_EFFORT`.
- Prompt caching of the fixed instructions (about 1,300 tokens per call).
- The Batch API for overnight runs.
- Re-matching saved readings costs nothing: `python -m tri eval --set dev --reader saved`.
