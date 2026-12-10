# Layers

How OJ ThreeWayMatch does each layer of the OpenJetty enterprise standard, why, and what was rejected.

| # | Layer | How this product does it | Why | Rejected |
|---|---|---|---|---|
| 1 | Ingestion | CSV files (POs, warehouse receipts, electronic invoices, items, units, suppliers) are read by code with file and line kept. Text documents (printed or PDF-style invoices, delivery notes, packing slips, receiving reports) are read by the model. | ERP exports are already typed; only paper-style documents need reading. | Sending CSVs to the model: costs money and adds a way to get a number wrong. |
| 2 | Chunking | None. One document is one call; a two-page invoice is one call. | Invoices are short; splitting a page would split a line from its header. | Page or token chunks. |
| 3 | Storage | Raw files untouched in the set folder; each run writes `result.json`, `exceptions.csv`, `report.md`, `trace.jsonl` in its own folder. Nothing is deleted. | Every run can be audited and rescored. | A database for v0.1: not needed at this size. |
| 4 | Typed persistence | Money is a Decimal with an ISO currency; quantities are a Decimal with a unit code; unit prices carry the unit they are per. | Money math must be exact. | Floats; amounts as text. |
| 5 | Entity resolution | Supplier from the PO's supplier id; when there is no PO, by the printed tax id (identifier rule). Items by SKU, else by the supplier's part number in `items.csv`. All joins on typed ids. | Name matching is word matching; ids are typed. | Fuzzy supplier names. |
| 6 | Ontology | A small fixed one: supplier has items; item has a base unit, pack units with factors and a tax code; PO has lines; receipt and invoice lines point at PO lines. Unit codes are a fixed list. | One buyer, few sources. | A reviewed ontology file: not needed until several ERPs name things differently. |
| 7 | Tool registry | No tools. The model has one job (read a page into a fixed JSON schema) and returns structured output only. | Nothing for it to call. | Tool-calling agents. |
| 8 | Search vs retrieval | None. Linking is by typed ids, not search. | Invoices name the PO number. | Vector search over POs. |
| 9 | Freshness | Readings are saved per run; `--reader saved` reuses them with no call. A changed document is re-read only if its run is repeated. | Cheap reruns of the matching code. | A content-hash cache: next version. |
| 10 | Orchestration | One model call per text document; everything else is code. | Measured: one call reads a whole invoice. | Multi-agent. |
| 11 | Guardrails | Every value the model returns must have its quote on the page and its digits in the quote, or it is not used and the document or line goes to a person. Unknown units are never guessed. | No invented values. | Trusting structured output alone. |
| 12 | Governance | See GOVERNANCE.md. | | |
| 13 | Cost | Opus 5.5 only for text documents; CSV is free. Cost per call in the trace. | | |
| 14 | Sovereign | The reader is one class (`tri/llm.py`); any model that returns the same JSON can replace it, and the quote check still applies. Model off runs with no network. | | |
