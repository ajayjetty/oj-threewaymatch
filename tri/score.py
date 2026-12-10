"""The scorer and the B1 baseline. Typed fields only: kinds from a fixed list, document ids, line numbers, decimals
compared as numbers, units and currencies as codes, ids after the identifier rule. No words are compared."""
from decimal import Decimal

from .match import FINDING_KINDS
from .money import D, canon_id, csv_number, dec

DUP_KINDS = ("duplicate_invoice", "possible_duplicate")


def _same(kv, pv):
    """A key value equals a produced value: numbers as numbers, dicts field by field (only the key's fields)."""
    if isinstance(kv, dict):
        if not isinstance(pv, dict):
            return False
        return all(_same(v, pv.get(k)) for k, v in kv.items())
    if isinstance(pv, dict) and "amount" in pv:
        pv = pv["amount"]
    a, b = dec(str(kv)), dec(str(pv)) if pv is not None else None
    if a is not None and b is not None:
        return a == b
    return str(kv) == str(pv)


def score(result, key):
    produced = [e for e in result["exceptions"] if e["kind"] in FINDING_KINDS]
    ident = lambda e: (e["kind"], e["doc"], int(e["line_no"] or 0))
    keyed = {ident(e): e for e in key["exceptions"]}
    found, typed_ok, false = [], [], []
    used = set()
    for e in produced:
        k = ident(e)
        if k in keyed and k not in used:
            used.add(k)
            found.append(k)
            if _same(keyed[k]["values"], e["values"]):
                typed_ok.append(k)
        else:
            false.append(e)
    missed = [keyed[k] for k in keyed if k not in used]
    status = {i["doc"]: i["status"] for i in result["invoices"]}
    clear_ok = [d for d in key["clear"] if status.get(d) == "clear"]
    dups = [k for k in keyed if k[0] in DUP_KINDS]
    review = [e for e in result["exceptions"] if e["kind"] == "needs_review"]
    n_key = len(keyed)
    return {
        "key_exceptions": n_key,
        "listed": len(produced),
        "found": len(found),
        "false": len(false),
        "recall": round(len(found) / n_key, 4) if n_key else 1.0,
        "precision": round(len(found) / len(produced), 4) if produced else 1.0,
        "typed_right": len(typed_ok),
        "typed_rate": round(len(typed_ok) / len(found), 4) if found else 1.0,
        "duplicates_found": sum(1 for k in dups if k in used),
        "duplicates_in_key": len(dups),
        "clear_right": len(clear_ok),
        "clear_in_key": len(key["clear"]),
        "needs_review": len(review),
        "missed": [{"kind": m["kind"], "doc": m["doc"], "line_no": m["line_no"]} for m in missed],
        "false_listed": [{"kind": f["kind"], "doc": f["doc"], "line_no": f["line_no"], "values": f["values"]} for f in false],
        "wrong_values": [{"kind": k[0], "doc": k[1], "line_no": k[2], "key": keyed[k]["values"],
                          "produced": next(e["values"] for e in produced if ident(e) == k)}
                         for k in found if k not in typed_ok],
        "review_reasons": [{"doc": r["doc"], "line_no": r["line_no"], "reason": r.get("reason", "")} for r in review],
    }


# ---------------------------------------------------------------- reading accuracy

NUM_FIELDS = {"subtotal", "tax_total", "total", "quantity", "unit_price", "line_amount", "pack_size", "quantity_rejected"}
ID_FIELDS = {"document_number", "po_number", "supplier_tax_id", "sku", "supplier_part", "po_line"}


def _field_eq(f, k, p):
    k, p = (k or "").strip(), (p or "").strip()
    if f in NUM_FIELDS:
        if f == "quantity_rejected" and k in ("", "0") and p in ("", "0"):
            return True
        a, b = dec(k), dec(p)
        return (a is None and b is None and k == p) or (a is not None and b is not None and a == b)
    if f in ID_FIELDS:
        return canon_id(k) == canon_id(p)
    return k.upper() == p.upper()


def reading_score(readings, key):
    """readings: {doc: model reading}. Counts every field the key lists for that document."""
    head = ["document_type", "document_number", "document_date", "po_number", "supplier_tax_id", "currency",
            "subtotal", "tax_total", "total"]
    linef = ["po_line", "sku", "supplier_part", "quantity", "unit_code", "pack_size", "unit_price", "line_amount",
             "quantity_rejected"]
    total = right = 0
    wrong = []
    for doc, k in key["readings"].items():
        r = readings.get(doc)
        for f in head:
            total += 1
            if r is not None and _field_eq(f, k.get(f), r.get(f)):
                right += 1
            else:
                wrong.append({"doc": doc, "field": f, "key": k.get(f), "read": None if r is None else r.get(f)})
        rl = {l["line_no"]: l for l in (r or {}).get("lines", [])}
        for kl in k["lines"]:
            pl = rl.get(kl["line_no"])
            for f in linef:
                total += 1
                if pl is not None and _field_eq(f, kl.get(f), pl.get(f)):
                    right += 1
                else:
                    wrong.append({"doc": doc, "line_no": kl["line_no"], "field": f, "key": kl.get(f),
                                  "read": None if pl is None else pl.get(f)})
        extra = set(rl) - {kl["line_no"] for kl in k["lines"]}
        for n in sorted(extra):
            total += 1
            wrong.append({"doc": doc, "line_no": n, "field": "extra line", "key": None, "read": "a line the key does not have"})
    return {"fields": total, "right": right, "rate": round(right / total, 4) if total else 1.0, "wrong": wrong}


# ---------------------------------------------------------------- baseline B1

def baseline_b1(data, key, csv_docs):
    """B1, header match: an invoice is matched when its printed PO number exists and its printed total equals the
    PO total (sum of PO line amounts) plus the printed tax. Otherwise it is a mismatch, with no kind and no line.
    Fed the key's readings for text documents, so reading is not what is measured."""
    heads = {}
    for d in csv_docs:
        if d["kind"] == "invoice":
            heads[d["doc"]] = (d["po_number"], d["total"], d["tax_total"])
    for doc, r in key["readings"].items():
        if r["document_type"] == "invoice":
            heads[doc] = (r["po_number"], dec(r["total"]), dec(r["tax_total"]))
    flagged = set()
    for doc in key["invoices"]:
        po_no, total, tax = heads[doc]
        po = data["pos"].get(canon_id(po_no))
        if po is None or total is None or tax is None:
            flagged.add(doc)
            continue
        po_total = sum((l["quantity"] * l["unit_price"] for l in po["lines"].values()), D(0))
        if total != po_total + tax:
            flagged.add(doc)
    with_key = {e["doc"] for e in key["exceptions"]}
    credited = [e for e in key["exceptions"] if e["doc"] in flagged]
    n = len(key["exceptions"])
    return {
        "invoices_flagged": len(flagged),
        "flagged_with_a_key_mismatch": len(flagged & with_key),
        "clear_flagged": len(flagged & set(key["clear"])),
        "recall": round(len(credited) / n, 4) if n else 1.0,
        "invoice_precision": round(len(flagged & with_key) / len(flagged), 4) if flagged else 1.0,
        "duplicates_found": sum(1 for e in credited if e["kind"] in DUP_KINDS),
        "kinds_and_lines_named": 0,
    }
