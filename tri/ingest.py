"""Step 1: read the CSV files by code, each row kept with its file and line; list the text documents for step 2.

A set folder holds: settings.json, suppliers.csv, items.csv, item_units.csv, pos.csv, receipts.csv (optional),
invoices_edi.csv (optional), invoices/*.txt and receipts/*.txt (optional). Raw files are never changed.
"""
import csv
import json
import os

from .money import canon_id, csv_number

DEFAULT_SETTINGS = {"tax_rates": {}, "price_tolerance": "0.01", "line_tolerance": "0.01",
                    "csv_number_format": "1,234.56", "csv_date_format": "YYYY-MM-DD"}


def _rows(path):
    """(line number, row dict) for each data row; the header is line 1."""
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return [(n, row) for n, row in enumerate(csv.DictReader(f), 2)]


def src(file, line, quote=None):
    out = {"file": file, "line": line}
    if quote is not None:
        out["quote"] = quote
    return out


def load_set(folder):
    s = dict(DEFAULT_SETTINGS)
    sp = os.path.join(folder, "settings.json")
    if os.path.exists(sp):
        s.update(json.load(open(sp)))
    fmt = s["csv_number_format"]
    num = lambda x: csv_number(x, fmt)
    rejected = []

    suppliers = {}
    for n, r in _rows(os.path.join(folder, "suppliers.csv")):
        suppliers[r["supplier_id"]] = {"id": r["supplier_id"], "name": r["name"], "tax_id": r["tax_id"],
                                       "currency": r["currency"], "src": src("suppliers.csv", n)}
    items, parts = {}, {}
    for n, r in _rows(os.path.join(folder, "items.csv")):
        items[canon_id(r["sku"])] = {"sku": r["sku"], "supplier_id": r["supplier_id"], "supplier_part": r["supplier_part"],
                                     "base_unit": r["base_unit"], "tax_code": r["tax_code"], "src": src("items.csv", n)}
        if r["supplier_part"]:
            parts[(r["supplier_id"], canon_id(r["supplier_part"]))] = canon_id(r["sku"])
    units = {}
    for n, r in _rows(os.path.join(folder, "item_units.csv")):
        f = num(r["factor_to_base"])
        if f is None or f <= 0:
            rejected.append({"file": "item_units.csv", "line": n, "reason": "factor is not a positive number"})
            continue
        units[(canon_id(r["sku"]), r["unit"])] = f

    pos = {}
    for n, r in _rows(os.path.join(folder, "pos.csv")):
        key = canon_id(r["po_number"])
        po = pos.setdefault(key, {"po_number": r["po_number"], "supplier_id": r["supplier_id"], "currency": r["currency"],
                                  "date": r["po_date"], "lines": {}})
        q, p, ln = num(r["quantity"]), num(r["unit_price"]), num(r["po_line"])
        if q is None or p is None or ln is None:
            rejected.append({"file": "pos.csv", "line": n, "reason": "quantity, price or line number does not parse"})
            continue
        po["lines"][int(ln)] = {"po_line": int(ln), "sku": canon_id(r["sku"]), "quantity": q, "unit": r["unit"],
                                "unit_price": p, "src": src("pos.csv", n)}

    docs = []
    # warehouse receipts: one document per receipt number, cited by its first line
    grouped = {}
    for n, r in _rows(os.path.join(folder, "receipts.csv")):
        d = grouped.get(r["receipt_number"])
        if d is None:
            d = grouped[r["receipt_number"]] = _doc(f"receipts.csv@L{n}", "receipt", "csv", "receipts.csv")
            d.update(number=r["receipt_number"], date=r["receipt_date"], po_number=r["po_number"])
            docs.append(d)
        q, rj, ln = num(r["quantity_received"]), num(r.get("quantity_rejected") or "0"), num(r["po_line"]) if r["po_line"] else None
        if q is None or rj is None:
            d["line_review"][len(d["lines"]) + 1] = "quantity does not parse"
            rejected.append({"file": "receipts.csv", "line": n, "reason": "quantity does not parse"})
            continue
        d["lines"].append({"line_no": len(d["lines"]) + 1, "po_line": int(ln) if ln is not None else None,
                           "sku": canon_id(r["sku"]), "supplier_part": "", "quantity": q, "unit": r["unit"],
                           "pack_size": None, "quantity_rejected": rj, "unit_price": None, "line_amount": None,
                           "src": src("receipts.csv", n)})
    # electronic invoices: one document per invoice number and run of rows
    cur = None
    header_cols = (("date", "invoice_date", False), ("po_number", "po_number", False),
                   ("supplier_tax_id", "supplier_tax_id", False), ("currency", "currency", False),
                   ("subtotal", "subtotal", True), ("tax_total", "tax_total", True), ("total", "total", True))
    id_fields = {"po_number", "supplier_tax_id"}
    for n, r in _rows(os.path.join(folder, "invoices_edi.csv")):
        raw_hdr = {f: (r[col] or "").strip() for f, col, _ in header_cols}
        header = {f: (num(raw_hdr[f]) if is_num else raw_hdr[f]) for f, _, is_num in header_cols}
        if cur is None or cur["number"] != r["invoice_number"] or cur["_last"] != n - 1:
            cur = _doc(f"invoices_edi.csv@L{n}", "invoice", "csv", "invoices_edi.csv")
            cur.update(number=r["invoice_number"], **header)
            cur["_header_raw"] = raw_hdr
            for f in ("number", "date", "po_number", "supplier_tax_id", "currency", "subtotal", "tax_total", "total"):
                cur["header_src"][f] = src("invoices_edi.csv", n)
            docs.append(cur)
        else:
            for f, _, _ in header_cols:
                raw_val = raw_hdr[f]
                if not raw_val:
                    continue  # blank on a later row is allowed
                first_raw = cur["_header_raw"][f]
                val = header[f]
                same = (canon_id(val) == canon_id(cur[f])) if f in id_fields else (val == cur[f])
                if not same:
                    first_src = cur["header_src"][f]
                    row_src = src("invoices_edi.csv", n)
                    first_disp = "blank" if not first_raw else (cur[f] if cur[f] is not None else first_raw)
                    row_disp = val if val is not None else raw_val
                    cur["header_review"].append(
                        f"{f.replace('_', ' ')} differs across rows ({first_disp} on line {first_src['line']}, "
                        f"{row_disp} on line {n})")
                    for s_ in (first_src, row_src):
                        if s_ not in cur["header_review_src"]:
                            cur["header_review_src"].append(s_)
        cur["_last"] = n
        vals = [num(r[k]) for k in ("line_no", "quantity", "unit_price", "line_amount")]
        if any(v is None for v in vals):
            cur["line_review"][len(cur["lines"]) + 1] = "a number does not parse"
            rejected.append({"file": "invoices_edi.csv", "line": n, "reason": "a number does not parse"})
            continue
        cur["lines"].append({"line_no": int(vals[0]), "po_line": int(num(r["po_line"])) if r["po_line"] else None,
                             "sku": canon_id(r["sku"]), "supplier_part": "", "quantity": vals[1], "unit": r["unit"],
                             "pack_size": None, "unit_price": vals[2], "line_amount": vals[3], "quantity_rejected": None,
                             "src": src("invoices_edi.csv", n)})
    for d in docs:
        d.pop("_last", None)
        d.pop("_header_raw", None)

    texts = []
    for sub, kind in (("invoices", "invoice"), ("receipts", "receipt")):
        p = os.path.join(folder, sub)
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if name.endswith(".txt"):
                    texts.append({"doc": f"{sub}/{name}", "kind_hint": kind, "text": open(os.path.join(p, name)).read()})

    return {"folder": folder, "settings": s, "suppliers": suppliers, "items": items, "parts": parts, "units": units,
            "pos": pos, "csv_docs": docs, "texts": texts, "rejected_rows": rejected}


def _doc(doc_id, kind, source, file):
    return {"doc": doc_id, "kind": kind, "source": source, "file": file, "number": None, "date": None, "po_number": None,
            "supplier_tax_id": None, "currency": None, "subtotal": None, "tax_total": None, "total": None,
            "header_src": {}, "lines": [], "review": [], "header_review": [], "header_review_src": [], "line_review": {}}
