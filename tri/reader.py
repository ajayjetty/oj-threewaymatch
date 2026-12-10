"""Step 2 and 2b: read a text document into typed fields (the model), then check every value against the page (code).

Three readers share one check:
  model  the model reads the page (the product)
  key    the answer key's reading is used (free; measures the matching code alone)
  off    nothing is read; every text document goes to review
"""
import datetime
import json

from .money import canon_id, dec, digits_in
from .units import UNIT_CODES

HEADER_FIELDS = ["document_number", "document_date", "po_number", "supplier_tax_id", "subtotal", "tax_total", "total"]
LINE_FIELDS = ["po_line", "sku", "supplier_part", "quantity", "unit_code", "pack_size", "unit_price", "line_amount",
               "quantity_rejected", "quote"]
PROMPT_VERSION = 2

_str = {"type": "string"}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["document_type", "currency", "header_quotes", "lines"] + HEADER_FIELDS,
    "properties": {
        "document_type": {"type": "string", "enum": ["invoice", "receipt", "other"]},
        **{f: _str for f in HEADER_FIELDS},
        "currency": _str,
        "header_quotes": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["field", "quote"],
            "properties": {"field": {"type": "string", "enum": HEADER_FIELDS}, "quote": _str}}},
        "lines": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["line_no"] + LINE_FIELDS,
            "properties": {"line_no": {"type": "integer"}, **{f: _str for f in LINE_FIELDS},
                           "unit_code": {"type": "string", "enum": list(UNIT_CODES) + ["OTHER"]}}}},
    },
}

SYSTEM = f"""You read one supplier document into typed fields: an invoice, or a receipt (a delivery note, packing slip or receiving report).
You copy what is printed. You never compute, convert, round, correct, total or fill in a value. Empty string for anything not printed.

Header:
- document_type: invoice, receipt, or other.
- document_number: the document's own number as printed.
- document_date: YYYY-MM-DD. For an invoice, the invoice date. For a receipt, the date the goods were delivered or received (not a ship date). Read day and month in the order the document states.
- po_number: the buyer's purchase order number as printed (labels such as "Your PO", "Customer PO", "Your order", "against", "Order", "Ihre Bestellung").
- supplier_tax_id: the supplier's own tax or VAT id as printed (receipts usually have none).
- currency: the ISO code of the amounts ("$" on a US supplier's document is USD; a column "Betrag EUR" is EUR). Empty for a receipt without money.
- subtotal (before tax), tax_total, total: plain decimals with a dot and no thousands separator ("1973.50"), whatever the page's number format ("1.973,50" or "1,973.50").

Lines: one entry per item line, in printed order. Never an entry for totals, notes, continuation text or page headers.
- line_no: the printed line or position number; if none is printed, the position counting from 1.
- po_line: the purchase order line number, only when printed in its own column or as "PO line N"; otherwise empty.
- sku: the item number printed in an item column ("Item", "Item #", "Part No.", "Art.-Nr.", or "Item X" on the row), unless the page labels it as the supplier's catalogue number. supplier_part: only a number labelled as the supplier's catalogue number ("Cat. No.", "cat ..."). Copy as printed.
- quantity: on an invoice, the quantity billed (a "Shipped" or billed column, never an "Ordered" column). On a receipt, the quantity delivered in this delivery (not ordered, not backordered), including any refused part.
- quantity_rejected: receipts only: the part refused or rejected; "0" when the line shows none refused. Empty on invoices.
- unit_code: the unit of that quantity, chosen from this list: {json.dumps(UNIT_CODES)}. OTHER when none fits.
- pack_size: only when printed with the unit (for example "BX/50" gives 50); otherwise empty.
- unit_price: the price per that unit, every printed decimal kept ("0.0840"). line_amount: the printed extended amount. Plain decimals as above.
- quote: the printed row that carries this line's quantity, price and amount, copied character for character (one line of the page).

header_quotes: for each header field you filled (not currency, not document_type), the exact printed text you read it from, copied character for character from one line of the page. Part of a line is fine."""


def read_with_model(text, model, ledger, step):
    user = "Read this document.\n\n<document>\n" + text + "</document>"
    return model.call(step, SYSTEM, user, SCHEMA, ledger)


def reading_from_key(k):
    r = {f: k.get(f, "") for f in ["document_type", "currency"] + HEADER_FIELDS}
    r["header_quotes"] = [{"field": f, "quote": q} for f, q in k["header_quotes"].items()]
    r["lines"] = [dict(l) for l in k["lines"]]
    return r


# ---------------------------------------------------------------- 2b: the quote check

def _norm(s):
    return " ".join(s.split())


def find_line(text, quote):
    """1-based line number of the first page line that holds the quote (spaces collapsed), or None."""
    q = _norm(quote)
    if not q:
        return None
    for n, line in enumerate(text.split("\n"), 1):
        if q in _norm(line):
            return n
    return None


def to_doc(doc_id, text, reading, kind_hint):
    """Typed document from a reading, using only values whose words are on the page. Returns (doc, checks) where
    checks lists every check made with ok true or false; failed values are never used."""
    file = doc_id
    doc = {"doc": doc_id, "kind": kind_hint, "source": "text", "file": file, "number": None, "date": None,
           "po_number": None, "supplier_tax_id": None, "currency": None, "subtotal": None, "tax_total": None,
           "total": None, "header_src": {}, "lines": [], "review": [], "line_review": {}}
    checks = []
    if reading is None:
        doc["review"].append("the document could not be read")
        return doc, checks
    if reading.get("document_type") in ("invoice", "receipt"):
        doc["kind"] = reading["document_type"]
    elif reading.get("document_type") == "other":
        doc["review"].append("read as neither an invoice nor a receipt")
    canon_text = canon_id(text)
    quotes = {}
    for hq in reading.get("header_quotes") or []:
        quotes.setdefault(hq["field"], hq["quote"])

    def check(where, field, ok, why=""):
        checks.append({"where": where, "field": field, "ok": bool(ok), "why": "" if ok else why})
        return ok

    for f in HEADER_FIELDS:
        v = (reading.get(f) or "").strip()
        if not v:
            continue
        q = quotes.get(f)
        line = find_line(text, q) if q else None
        if not check("header", f, line, "no quote" if not q else "quote not on the page"):
            doc["review"].append(f"{f.replace('_', ' ')} could not be checked against the page")
            continue
        if f in ("subtotal", "tax_total", "total"):
            n = dec(v)
            if not check("header", f, n is not None and digits_in(n, q), "not a plain number or its digits are not in the quote"):
                doc["review"].append(f"{f.replace('_', ' ')} does not match its printed words")
                continue
            value = n
        elif f == "document_date":
            try:
                value = datetime.date.fromisoformat(v).isoformat()
            except ValueError:
                check("header", f, False, "not a YYYY-MM-DD date")
                doc["review"].append("document date is not a date")
                continue
        else:
            if not check("header", f, canon_id(v) and canon_id(v) in canon_id(q), "value not in its quote"):
                doc["review"].append(f"{f.replace('_', ' ')} does not match its printed words")
                continue
            value = v
        key = {"document_number": "number", "document_date": "date"}.get(f, f)
        doc[key] = value
        doc["header_src"][key] = {"file": file, "line": line, "quote": q}
    doc["currency"] = (reading.get("currency") or "").strip().upper() or None
    if doc["kind"] == "invoice":
        for need in ("number", "po_number", "total"):
            if doc[need] is None and not any(need.replace("_", " ") in r for r in doc["review"]):
                if need == "po_number":
                    continue  # an invoice with no PO printed is a finding (no_po), not a reading failure
                doc["review"].append(f"{need.replace('_', ' ')} not read")

    for l in reading.get("lines") or []:
        n = l.get("line_no")
        where = f"line {n}"
        q = l.get("quote") or ""
        line = find_line(text, q)
        bad = []
        if not check(where, "quote", line, "quote not on the page"):
            bad.append("its printed row was not found")
        vals = {}
        for f in ("quantity", "unit_price", "line_amount", "pack_size", "quantity_rejected"):
            v = (l.get(f) or "").strip()
            if not v:
                vals[f] = None
                continue
            x = dec(v)
            if f == "quantity_rejected" and x == 0:
                vals[f] = x
                continue
            in_row = x is not None and digits_in(x, q)
            in_page = x is not None and f == "pack_size" and digits_in(x, text)
            if not check(where, f, in_row or in_page, "not a plain number or its digits are not in the row"):
                bad.append(f"{f.replace('_', ' ')} does not match the row")
            vals[f] = x
        for f in ("sku", "supplier_part"):
            v = canon_id(l.get(f))
            if v and not check(where, f, v in canon_text, "not on the page"):
                bad.append(f"{f.replace('_', ' ')} is not on the page")
        pl = (l.get("po_line") or "").strip()
        po_line = None
        if pl:
            p = dec(pl)
            if not check(where, "po_line", p is not None and p == p.to_integral() and digits_in(p, q), "not a line number in the row"):
                bad.append("PO line does not match the row")
            else:
                po_line = int(p)
        if vals["quantity"] is None:
            bad.append("no quantity")
        if doc["kind"] == "invoice" and (vals["unit_price"] is None or vals["line_amount"] is None):
            bad.append("no price or amount")
        if bad:
            doc["line_review"][n] = "; ".join(bad)
            continue
        doc["lines"].append({"line_no": n, "po_line": po_line, "sku": canon_id(l.get("sku")),
                             "supplier_part": canon_id(l.get("supplier_part")), "quantity": vals["quantity"],
                             "unit": l.get("unit_code") or "OTHER", "pack_size": vals["pack_size"],
                             "unit_price": vals["unit_price"], "line_amount": vals["line_amount"],
                             "quantity_rejected": vals["quantity_rejected"],
                             "src": {"file": file, "line": line, "quote": q}})
    return doc, checks
