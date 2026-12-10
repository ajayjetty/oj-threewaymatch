# Metrics

Every figure here comes from a run whose output is in `runs/`. The pass rule was written in `docs/EVALUATION.md` before any data or run.

## Read this first: what these numbers do and do not show

- **Misses and faults first.** The first development run listed 4 false mismatches (the model filed the Ostrander item id as the supplier's part number, and the engine then found no item) and read 0.93 of fields right. The engine and prompt were changed before the held-out run (docs/EVALUATION.md, "Corrections"). On the held-out set the model read 7 of 441 fields differently from the key; all 7 are one fault in the key (the Pinecrest "Line" column is the invoice's own line number, and the key wrongly lists it as a PO line). They are counted as misses below and were not removed.
- The data is made up by `data/gen/make_sets.py`, written by the same author as the engine. The held-out set has suppliers, layouts and number formats the development set does not have, but the same kinds of events. Real supplier invoices have not been measured.
- The held-out set was run once with the model, on commit a0acdab.

## 2026-12-10, held-out set (19 invoices, 15 of them text in 4 new layouts; 13 receipts, 2 text; 16 mismatches in the key)

| | B1: PO number and total | Engine, model off | Engine, key's readings | Engine, Claude Opus 5.5 |
|---|---|---|---|---|
| Mismatches found (recall) | 0.69 at most (credited for every mismatch on an invoice it flags; names no kind or line) | 4 of 16 | 16 of 16 | **16 of 16** |
| False mismatches listed | 3 clean invoices flagged | 0 | 0 | **0** |
| Typed values right (money to the cent, quantity and unit) | none given | 4 of 4 | 16 of 16 | **16 of 16** |
| Duplicates found | 0 of 2 | 0 of 2 | 2 of 2 | **2 of 2** |
| Clean invoices left clear | 3 of 6 | 1 of 6 | 6 of 6 | **6 of 6** |
| Left for a person | none | 17 documents (text not read) | 0 | 0 |
| Reading, fields equal to the key | | | 441 of 441 | **434 of 441 (0.984)**; the 7 are the key fault above |
| Values whose words were not on the page | | | 0 | **0 of 365 checks failed** |
| Model calls, tokens, cost | none | none | none | 17 calls, 44,366 in, 9,591 out, **$0.3693** |

**Pass rule result: PASSED.** Precision 1.00 (rule: at least 0.95); recall 1.00 (at least 0.95); typed values 1.00 (at least 0.98); duplicates 2 of 2 (all); 0 invented values used; reading 0.984 (at least 0.97); engine on the key's readings 1.00 and 1.00 on both sets; recall 1.00 above B1's 0.69; total real-model cost $0.9078 (under $2.00).

## 2026-12-10, development set (15 invoices, 11 text; 11 receipts, 1 text; 13 mismatches in the key)

| | B1 | Model off | Key's readings | Opus 5.5, run 1 (prompt 1, first engine) | Opus 5.5, run 2 (prompt 2, frozen engine) |
|---|---|---|---|---|---|
| Found | 0.46 at most | 4 of 13 | 13 of 13 | 13 of 13 | 13 of 13 |
| False | 2 clean invoices flagged | 0 | 0 | **4** (item ids filed as supplier part) | 0 |
| Typed values right | none | 4 of 4 | 13 of 13 | 13 of 13 | 13 of 13 |
| Duplicates | 0 of 3 | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Clean invoices clear | 2 of 4 | 1 of 4 | 4 of 4 | 3 of 4 | 4 of 4 |
| Reading | | | 351 of 351 | 326 of 351 (0.929; 0.954 after the key correction) | 351 of 351 |
| Cost | | | | 12 calls, $0.2706 | 12 calls, $0.2679 |

## Totals

Real-model cost for this version: $0.9078 (dev run 1 $0.2706, dev run 2 $0.2679, held-out $0.3693), key gQAA, Claude Opus 5.5 at effort medium. About $0.022 per text document read; CSV documents cost nothing.

## Free tests

`python -m unittest discover tests`: 21 of 21 pass (2026-12-10), no key, no network to a model.

## Not measured yet

- Real supplier invoices, real ERP exports, scanned pages.
- A fresh never-seen set (the held-out set is now used).
- Smaller or open models through `tri/llm.py`.
- Volumes above a few dozen invoices a run.
