# Evaluation

Written 2026-12-10, before any data was made and before any run. The pass rule below is fixed; results are added
under "Results" and never change the rule.

## Golden data sets

- **Source:** made up by `data/gen/make_sets.py` from fixed seeds. Made-up suppliers, items, prices and people. No
  real company, no real tax id, no real account. Every text document says SPECIMEN.
- **Licence:** MIT, same as the code.
- **Sets:**
  - `data/sets/dev/` development set, used while building. May be run many times.
  - `data/sets/heldout/` held-out set, harder: different suppliers, different invoice layouts (two-column pages, a
    second page, line descriptions that wrap, European number format `1.234,50`, prices with four decimals), and
    kinds of event the development set has fewer of. Run once with the model, on a frozen commit.
- **How the answers were made:** by construction. The generator first writes the true events (a PO of 10 boxes of
  12, two partial deliveries, an invoice in each instead of boxes at the right price, an invoice re-sent with the
  number written differently, tax charged on an exempt item, and so on), then writes the documents those events
  produce, and writes the answer key from the events, not from the engine. The key holds:
  - **readings:** for every text document, the typed values printed on it (header and every line).
  - **exceptions:** every mismatch the events create: kind, invoice document, invoice line, PO line, and its typed
    values (money to the cent, quantity with unit).
  - **clear:** the invoices that have no mismatch.
- **What each set must contain** (both sets): partial deliveries over two receipts; partial invoices over two
  invoices; a unit change (box and each; kilogram and gram); unit prices with more than two decimals where rounding
  must not raise a false mismatch; tax rounded per line and tax rounded per invoice; an exact duplicate; a duplicate
  with the number written differently; a duplicate under a new number; rejected quantity on a receipt; and clean
  invoices among the messy ones.

## What is scored (typed fields only)

The scorer compares typed fields: kinds from a fixed list, document ids, line numbers, decimals and unit codes. It
never compares words.

1. **Exception recall:** key exceptions found with the same kind, invoice document and invoice line (0 for the whole
   invoice).
2. **Exception precision:** listed exceptions (kinds 1 to 14) that are a key exception. A false mismatch costs a
   person time; a missed one costs money. Both are reported, precision first.
3. **Typed values:** for found exceptions, every typed value in the key (money difference, excess quantity, earlier
   document) equals the produced value exactly (decimals compared as numbers, units and currencies as codes).
4. **Clear invoices:** invoices the key lists as clear that the run lists as `clear`.
5. **Reading:** for text documents, header fields and line fields equal to the key (decimals as numbers, ids after
   the identifier rule, unit codes as codes), over all fields the key lists.
6. **Invented values:** values the model returned whose quote is not on the page or whose digits are not in the
   quote. These are not used (the quote check stops them); the count is reported.
7. **Needs review:** documents and lines sent to review, reported with the reason. Not counted as found.

## Baseline

**B1, header match:** an invoice is matched when its printed PO number exists and its printed total equals the PO's
total (sum of the PO's line amounts, before tax) plus the printed tax. Anything else is "mismatch" with no kind and no line. This
is the check a spreadsheet lookup does. For scoring, B1 is credited with every key exception on an invoice it marks
as mismatched (the most generous reading), and its false mismatches are the clear invoices it marks. B1 is fed the
key's readings, so it is not penalised for reading.

Two more comparisons, both free:
- **Engine on the key's readings** (perfect reading): measures the matching code alone.
- **Engine with the model off:** CSV documents only; every text document is listed as `needs_review`.

## The pass rule (fixed before any run)

On the held-out set, the engine with the model on passes when ALL hold:

1. Exception precision is at least 0.95.
2. Exception recall is at least 0.95.
3. Typed values are right on at least 0.98 of found exceptions.
4. Every duplicate (`duplicate_invoice`, `possible_duplicate`) in the key is found.
5. Zero invented values used: every value the engine used has its quote on the page.
6. Reading accuracy is at least 0.97 of key fields.
7. The engine on the key's readings has precision and recall 1.00 on both sets (free; run before any paid run).
8. Exception recall with the model on is higher than B1's.
9. The real-model run costs under $2.00 in total (development and held-out together), measured from the token counts
   the API returns.

A result that misses any line fails, and the failure is reported first.

## Tests that cost nothing

`python -m unittest discover tests` runs the free tests with no key and no network: money and unit parsing,
conversion, each check, the quote check, the scorer, the baseline, the report, the demo page, and a full run of both
sets on the key's readings.

## Corrections before the held-out run

2026-12-10, after the first development run (runs/dev-model-20261210-093120, $0.2706), before any held-out run:
1. **Key correction (development set only):** the Brightwater layout prints "Ln", the invoice's own line number, not a
   PO line. The key had listed PO lines 1 to 3 for those rows; the model correctly read none. The generator and
   `data/keys/dev.json` were corrected (9 po_line fields). The held-out key did not change.
2. **Engine change:** a printed item id is tried both as the buyer's SKU and as the supplier's part number (both exact
   joins in the item list). The Ostrander layout prints "Item OP-BX12" without saying whose number it is; the model
   filed it as the supplier's part, and the first engine found no item (4 false "item not on the order").
3. **Prompt version 2:** an id in an item column is read as the SKU unless labelled as the supplier's catalogue number.
The pass rule did not change.

## Results

**2026-12-10, commit a0acdab, held-out set run once with Opus 5.5: PASSED.** Failures: none against the rule.
Precision 1.00, recall 16 of 16, typed values 16 of 16, duplicates 2 of 2, 0 invented values used (0 of 365 quote
checks failed), reading 434 of 441 (0.984), engine on the key's readings 1.00 on both sets, B1 recall 0.69, total
cost $0.9078. The 7 reading misses are a fault in the held-out key (the Pinecrest "Line" column is the invoice line,
not a PO line), found by this run and left counted. Full tables in `METRICS.md`.
