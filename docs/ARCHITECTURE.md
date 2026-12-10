# Architecture

OJ ThreeWayMatch reads supplier invoices, purchase orders and goods receipts, turns every document into typed lines,
matches each invoice line to its purchase order line and to what was received, and lists every mismatch for a person
to review. Matching, unit conversion and all money math are plain code over typed decimals. A model is used for one
thing only: reading a messy text document (a printed or PDF-style invoice or delivery note) into typed fields, each
field with the exact words it was read from. The product pays nothing and approves nothing: every invoice ends as
either "no mismatch found, for a person to approve" or "mismatches listed, for a person to review".

## 1. The steps

```
 pos.csv ───────────┐
 receipts.csv ──────┤      code
 invoices_edi.csv ──┼─▶ [1 Read CSV]──────────────┐
 items.csv,         │                             │
 item_units.csv,    │                             ▼
 suppliers.csv ─────┘                       [3 Type]──▶ [4 Link]──▶ [5 Checks]──▶ [6 Report]
                                               ▲          code        code          code
 invoices/*.txt ────┐                          │
 receipts/*.txt ────┴─▶ [2 Read text]──▶ [2b Quote check]
                        model               code
 every step ───────────────────────────────────────────────────────────────────▶ [7 Trace] trace.jsonl
```

| Step | What happens | Component | Store | Model |
|---|---|---|---|---|
| 1 Read CSV | Each CSV row is read with its file name and line number. Purchase orders, warehouse receipts, electronic invoices, the item list, the item unit table and the supplier list arrive as CSV and are read by code only. | `tri/ingest.py` | raw files kept untouched; memory | none |
| 2 Read text | Each text document is sent once to the model with a fixed JSON schema: document type, number, date, PO number, supplier tax id, currency, subtotal, tax, total, and one entry per printed line (PO line if printed, SKU, supplier part, quantity, unit code from a fixed list, pack size if printed, unit price, line amount, rejected quantity) plus the exact printed words for each field and line. | `tri/reader.py`, `tri/llm.py` | the reply is saved in the run folder | Claude Opus 5.5 |
| 2b Quote check | Code finds each quote in the document text (exact after collapsing spaces) and records its line number. For every number it also checks that the number's digits appear in its quote. A header field that fails is not used and the document goes to review; a line that fails is not used and that line goes to review. Nothing the model wrote is used unless its words are on the page. | `tri/reader.py` | memory | none |
| 3 Type | Amounts become `Decimal` with an ISO currency; quantities become `Decimal` with a unit code; dates become ISO dates. CSV numbers are parsed in the number format the settings state; a row that does not parse is listed as a rejected row with its line, never dropped. | `tri/money.py`, `tri/units.py`, `tri/ingest.py` | memory | none |
| 4 Link | Invoice to PO by the printed PO number (identifiers compared after upper-casing and removing spaces and punctuation). Invoice line to PO line by the printed PO line number, else by SKU, else by the supplier part number in the item list. Receipt lines link the same way. Two PO lines that fit one invoice line are not guessed: the line goes to review. | `tri/match.py` | memory | none |
| 5 Checks | The typed checks in section 2, invoices taken in date order so earlier invoices use up received quantity first. | `tri/match.py` | memory | none |
| 6 Report | Writes `result.json` (typed), `exceptions.csv` (one row per mismatch with its source lines) and `report.md` (plain words). | `tri/report.py` | run folder | none |
| 7 Trace | One JSON line per step: step, inputs and outputs counts, every schema and quote check with pass or fail and why, the model, tokens, cost and time of each call. | `tri/trace.py` | `trace.jsonl` in the run folder | none |

## 2. The checks (all typed, no words read by code)

Unit conversion: every quantity is converted to the item's base unit. Count packs (box, case, pack) use the factor in
`item_units.csv` for that SKU; weight units use the fixed international factors (1 kg = 1000 g, 1 lb = 453.59237 g).
A unit with no factor on file for that item is never guessed: the line is listed as `unit_unknown`. A pack size
printed on the invoice that disagrees with the factor on file is also `unit_unknown`.

Rounding: money is rounded half up to the currency's minor unit (2 places) only where a supplier would round: an
extended line amount, a tax amount. Unit prices keep every printed decimal.

| # | Kind | Rule | Typed values kept |
|---|---|---|---|
| 1 | `duplicate_invoice` | same supplier and same invoice number (after the identifier rule) as an earlier invoice. The later one is checked no further and uses up no quantity. | the earlier document |
| 2 | `possible_duplicate` | same supplier, same PO, same total and the same quantity and amount on every PO line as an earlier invoice, under a different number. Held the same way. | the earlier document |
| 3 | `no_po` | the PO number printed is not in the PO file, or none is printed | none |
| 4 | `supplier_mismatch` | the supplier tax id printed on the invoice differs from the tax id of the PO's supplier | printed id, id on file |
| 5 | `currency_mismatch` | invoice currency differs from the PO currency; price and tax checks are skipped for that invoice | both currencies |
| 6 | `unmatched_line` | an invoice line links to no PO line on that PO | none |
| 7 | `unit_unknown` | see unit conversion above | printed unit and pack size |
| 8 | `price_mismatch` | round(invoice unit price x invoiced quantity) differs from round(PO unit price x the same quantity in the PO's unit) by more than `price_tolerance` | PO price per PO unit, invoice price per PO unit, difference in money |
| 9 | `missing_receipt` | no receipt line at all for the PO line | ordered quantity |
| 10 | `quantity_over_received` | quantity invoiced so far on the PO line (earlier invoices plus this one, base unit) is more than the accepted quantity received (received minus rejected) | invoiced so far, accepted, excess in base unit |
| 11 | `quantity_over_ordered` | quantity invoiced so far on the PO line is more than the ordered quantity | invoiced so far, ordered, excess |
| 12 | `line_arithmetic` | printed line amount differs from round(quantity x unit price) by more than `line_tolerance` | printed, computed, difference |
| 13 | `total_arithmetic` | printed subtotal differs from the sum of printed line amounts, or printed total differs from subtotal + tax | which total, printed, computed, difference |
| 14 | `tax_mismatch` | printed tax differs from the tax the rate table gives for each linked line's tax code, rounded either per line or once on the invoice (both are accepted, because suppliers use both) | expected tax (invoice rounding), printed, difference |
| 15 | `needs_review` | a document or line the code could not use: unread (model off), quote check failed, two PO lines fit | the reason |

Every exception cites its sources: the invoice file and line, the PO file and line, and every receipt file and line
used.

## 3. Typed output

`result.json`:

```json
{
  "invoices": [{
    "doc": "invoices/INV-BWL-1043.txt", "number": "BWL-1043", "po": "PO-4410", "supplier": "S01",
    "status": "review",
    "lines": [{"line_no": 2, "po_line": 2, "sku": "LAB-0217",
               "quantity": {"value": "48", "unit": "EA"}, "base_quantity": {"value": "48", "unit": "EA"},
               "unit_price": {"amount": "0.525", "currency": "USD", "per": "EA"},
               "line_amount": {"amount": "25.20", "currency": "USD"}}]
  }],
  "exceptions": [{
    "kind": "price_mismatch", "doc": "invoices/INV-BWL-1043.txt", "line_no": 2, "po": "PO-4410", "po_line": 2,
    "values": {"po_unit_price": {"amount": "6.30", "currency": "USD", "per": "BX"},
               "invoice_unit_price": {"amount": "6.60", "currency": "USD", "per": "BX"},
               "difference": {"amount": "1.20", "currency": "USD"}},
    "sources": [{"file": "invoices/INV-BWL-1043.txt", "line": 14, "quote": "..."},
                {"file": "pos.csv", "line": 7}]
  }],
  "cost": {"calls": 1, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
}
```

Statuses: `clear` (no mismatch found, for a person to approve), `review` (mismatches listed). There is no approve,
pay or post field anywhere in the output.

## 4. What it does not do

- It pays, approves, posts and sends nothing.
- It does not convert currencies.
- It does not read scanned images; text documents come in as text (OpenJetty Reader turns a PDF or scan into text).
- The model never computes, rounds, converts or compares anything. It never links lines or decides a mismatch.
