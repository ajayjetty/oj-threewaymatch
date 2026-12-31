"""Step 6: result.json (typed), exceptions.csv (one row per mismatch with its sources), report.md (plain words)."""
import csv
import json
import os

KIND_WORDS = {
    "duplicate_invoice": "Duplicate invoice", "possible_duplicate": "Possible duplicate",
    "no_po": "No matching purchase order", "supplier_mismatch": "Supplier tax id differs",
    "currency_mismatch": "Currency differs", "unmatched_line": "Item not on the order",
    "unit_unknown": "Unit not on file", "price_mismatch": "Price differs", "missing_receipt": "Nothing received",
    "quantity_over_received": "Billed more than received", "quantity_over_ordered": "Billed more than ordered",
    "line_arithmetic": "Line does not add up", "total_arithmetic": "Totals do not add up",
    "tax_mismatch": "Tax differs", "needs_review": "Needs a person",
}


def _m(v):
    if not v:
        return ""
    sym = {"USD": "$", "EUR": "EUR "}.get(v.get("currency"), (v.get("currency") or "") + " ")
    a = float(v["amount"]) if "." not in v["amount"] or len(v["amount"].split(".")[1]) <= 2 else None
    s = f"{sym}{a:,.2f}" if a is not None else f"{sym}{v['amount']}"
    return s + (f"/{v['per']}" if v.get("per") else "")


def _q(v):
    return f"{float(v['value']):,g} {v['unit']}" if v else ""


def describe(e):
    """One plain line per exception, figures first."""
    v = e["values"]
    k = e["kind"]
    where = f"line {e['line_no']}: " if e["line_no"] else ""
    if k in ("duplicate_invoice", "possible_duplicate"):
        return f"same as {v['of']}" + ("" if k == "duplicate_invoice" else ", under another number")
    if k == "no_po":
        return f"PO {v.get('printed') or 'not printed'} is not on file"
    if k == "supplier_mismatch":
        if not v["printed"]:
            return f"tax id missing from invoice, {v['on_file']} on file for the PO's supplier"
        return f"tax id {v['printed']} printed, {v['on_file']} on file for the PO's supplier"
    if k == "currency_mismatch":
        return f"billed in {v['invoice']}, ordered in {v['po']}; price and tax not checked"
    if k == "unmatched_line":
        return f"{where}{v.get('reason', 'no PO line')}"
    if k == "unit_unknown":
        return f"{where}unit {v['unit']} has no conversion on file"
    if k == "price_mismatch":
        return (f"{where}{_m(v['invoice_unit_price'])} billed, {_m(v['po_unit_price'])} ordered; "
                f"{_m(v['difference'])} on the line")
    if k == "missing_receipt":
        return f"{where}{_q(v['invoiced'])} billed, no receipt for the {_q(v['ordered'])} ordered"
    if k == "quantity_over_received":
        return f"{where}{_q(v['invoiced_so_far'])} billed so far, {_q(v['accepted'])} accepted; {_q(v['excess'])} over"
    if k == "quantity_over_ordered":
        return f"{where}{_q(v['invoiced_so_far'])} billed so far, {_q(v['ordered'])} ordered; {_q(v['excess'])} over"
    if k == "line_arithmetic":
        return f"{where}{_m(v['printed'])} printed, quantity times price is {_m(v['computed'])}"
    if k == "total_arithmetic":
        return f"{v['which']} {_m(v['printed'])} printed, the figures add up to {_m(v['computed'])}"
    if k == "tax_mismatch":
        return f"tax {_m(v['printed'])} printed, {_m(v['expected'])} at the rates on file; {_m(v['difference'])} more"
    return f"{where}{e.get('reason', '')}"


def write(out_dir, res):
    os.makedirs(out_dir, exist_ok=True)
    json.dump(res, open(os.path.join(out_dir, "result.json"), "w"), indent=1, default=str)
    with open(os.path.join(out_dir, "exceptions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["invoice_or_document", "line", "kind", "what", "po", "po_line", "sources"])
        for e in res["exceptions"]:
            w.writerow([e["doc"], e["line_no"] or "", KIND_WORDS[e["kind"]], describe(e), e.get("po") or "",
                        e.get("po_line") or "", " ; ".join(f"{s['file']} line {s['line']}" for s in e["sources"])])
    by_doc = {}
    for e in res["exceptions"]:
        by_doc.setdefault(e["doc"], []).append(e)
    lines = [f"# Three-way match: {res['set']}", "",
             "Nothing here is paid or approved. Each invoice is either clear (no mismatch found, for a person to approve) "
             "or has its mismatches listed for a person to review.", ""]
    clear = [i for i in res["invoices"] if i["status"] == "clear"]
    lines.append(f"{len(res['invoices'])} invoices: {len(clear)} clear, {len(res['invoices']) - len(clear)} to review.")
    lines.append("")
    for i in res["invoices"]:
        lines.append(f"## {i['doc']}: {i['number'] or 'number not read'}, PO {i['po'] or 'not printed'}, "
                     f"{'clear' if i['status'] == 'clear' else 'to review'}")
        for e in by_doc.get(i["doc"], []):
            src = "; ".join(f"{s['file']} line {s['line']}" for s in e["sources"])
            lines.append(f"- {KIND_WORDS[e['kind']]}: {describe(e)} ({src})")
        lines.append("")
    other = [e for d, es in by_doc.items() if d not in {i['doc'] for i in res['invoices']} for e in es]
    if other:
        lines.append("## Other documents")
        for e in other:
            lines.append(f"- {e['doc']}: {KIND_WORDS[e['kind']]}: {describe(e)}")
    c = res["cost"]
    lines += ["", f"Model calls {c['calls']}, {c['input_tokens']:,} tokens in, {c['output_tokens']:,} out, ${c['cost_usd']:.4f}."]
    open(os.path.join(out_dir, "report.md"), "w").write("\n".join(lines) + "\n")
