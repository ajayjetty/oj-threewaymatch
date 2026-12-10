# OJ ThreeWayMatch

Matches supplier invoices to purchase orders and goods receipts, and lists every mismatch for a person to review: price, quantity, missing receipt, duplicate invoice, wrong tax, totals that do not add up, items not on the order, units with no conversion on file. Each mismatch cites the file and line it came from. It pays nothing and approves nothing.

Part of OpenJetty round 2 (industry workflows). Industries: manufacturing, procurement, healthcare supply, public sector.

## Misses first

- The first development run listed 4 false mismatches: one supplier prints "Item OP-BX12" without saying whose number it is, the model filed it as the supplier's part number, and the engine found no item. Fixed before the held-out run: the engine now tries a printed id as both (docs/EVALUATION.md).
- On the held-out set, 7 of 441 fields read differently from the answer key. All 7 are a fault in the key, not the model. They stay counted.
- Everything here was measured on made-up documents written by the same author as the engine. Real invoices, scans and ERP exports have not been measured.

## Results (2026-12-10, held-out set, run once)

| | Header match (PO number and total) | Model off | Claude Opus 5.5 |
|---|---|---|---|
| Mismatches found | 0.69 at most, no kind or line | 4 of 16 | 16 of 16 |
| False mismatches | 3 clean invoices flagged | 0 | 0 |
| Money and quantity values right | none given | 4 of 4 | 16 of 16 |
| Duplicates found | 0 of 2 | 0 of 2 | 2 of 2 |
| Cost | $0 | $0 | $0.37 for 17 text documents |

Full tables: [METRICS.md](METRICS.md). Pass rule and data: [docs/EVALUATION.md](docs/EVALUATION.md).

## How it works

Code reads the CSV files (POs, warehouse receipts, electronic invoices, item list, unit table, suppliers). The model reads only text documents (printed or PDF-style invoices, delivery notes, packing slips) into typed fields, each with the exact words it came from. Code then checks that every value's words are on the page; anything that fails goes to a person instead of being used. Linking, unit conversion (box to each from the unit table on file, kilogram to gram), rounding and every comparison are plain decimal code. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Install and run (about 5 minutes)

```bash
git clone https://github.com/ajayjetty/oj-threewaymatch && cd oj-threewaymatch
python3 -m unittest discover tests                 # 21 free tests, no key
python3 -m tri eval --set heldout --reader key     # matching on the answer key's readings, free
python3 -m tri serve                               # demo page at http://127.0.0.1:8785/
pip install anthropic && export ANTHROPIC_API_KEY=...
python3 -m tri match path/to/your/folder           # your own files; see docs/DEPLOY.md for the folder layout
```

## What it does not do

- Pay, approve, post or send anything.
- Convert currencies (a different currency is listed as a mismatch).
- Read scanned images (turn them into text first).
- Guess a unit conversion that is not on file.

## Cost

About $0.022 per text document with Opus 5.5; CSV documents and matching are free. [docs/COST.md](docs/COST.md).

## More

[docs/LAYERS.md](docs/LAYERS.md) · [docs/DEPLOY.md](docs/DEPLOY.md) · [docs/SCALING.md](docs/SCALING.md) · [docs/GOVERNANCE.md](docs/GOVERNANCE.md) · [docs/TRACE.md](docs/TRACE.md) · [STATUS.md](STATUS.md) · [CHANGELOG.md](CHANGELOG.md)

MIT licence. All suppliers, items and documents in `data/` are made up.
