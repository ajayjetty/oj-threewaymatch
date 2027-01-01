"""Steps 4 and 5: link and check. Plain code over typed values; no words are read here.

Invoices are taken in date order (then document id), so earlier invoices use up received quantity first.
"""
from decimal import Decimal

from .money import D, canon_id, money, plain, q2, qty
from .units import factor_to_base

FINDING_KINDS = ["duplicate_invoice", "possible_duplicate", "no_po", "supplier_mismatch", "currency_mismatch",
                 "unmatched_line", "unit_unknown", "price_mismatch", "missing_receipt", "quantity_over_received",
                 "quantity_over_ordered", "line_arithmetic", "total_arithmetic", "tax_mismatch"]
REVIEW_KIND = "needs_review"


class Engine:
    def __init__(self, data, trace=None):
        self.d = data
        self.s = data["settings"]
        self.trace = trace or (lambda **kw: None)
        self.exceptions = []
        self.received = {}   # (po, line) -> accepted quantity in base unit
        self.receipt_src = {}  # (po, line) -> [src]
        self.invoiced = {}   # (po, line) -> quantity invoiced so far in base unit
        self.invoices = []

    # ------------------------------------------------------------ helpers
    def ex(self, kind, inv, line_no=0, po=None, po_line=None, values=None, sources=None, reason=None):
        e = {"kind": kind, "doc": inv["doc"], "line_no": line_no, "po": po, "po_line": po_line,
             "values": values or {}, "sources": [s for s in (sources or []) if s]}
        if reason:
            e["reason"] = reason
        self.exceptions.append(e)
        return e

    def item_for(self, line, supplier_id):
        """The item a printed line names: by SKU, else by the supplier's part number in the item list."""
        # A printed id is tried as the buyer's SKU and as the supplier's part number: the page does not always say
        # whose number it is. Both are exact joins on typed ids in the item list.
        for printed in (line.get("sku"), line.get("supplier_part")):
            if not printed:
                continue
            if printed in self.d["items"]:
                return self.d["items"][printed]
            sku = self.d["parts"].get((supplier_id, printed)) if supplier_id else None
            if sku:
                return self.d["items"][sku]
        return None

    def link(self, line, po, supplier_id):
        """(po line, item, reason). PO line printed, else SKU, else supplier part via the item list."""
        if line.get("po_line") is not None:
            pl = po["lines"].get(line["po_line"])
            if pl is None:
                return None, self.item_for(line, supplier_id), f"PO line {line['po_line']} is not on {po['po_number']}"
            item = self.d["items"].get(pl["sku"])
            named = self.item_for(line, supplier_id)
            if named is not None and item is not None and named["sku"] != item["sku"]:
                return None, named, f"PO line {line['po_line']} is item {item['sku']}, the line names {named['sku']}"
            return pl, item, None
        item = self.item_for(line, supplier_id)
        if item is None:
            return None, None, "the item is not in the item list"
        hits = [pl for pl in po["lines"].values() if pl["sku"] == canon_id(item["sku"])]
        if len(hits) > 1:
            return None, item, "ambiguous"
        if not hits:
            return None, item, f"{item['sku']} is not on {po['po_number']}"
        return hits[0], item, None

    def to_base(self, item, quantity, unit, pack=None):
        f, why = factor_to_base(canon_id(item["sku"]), item["base_unit"], unit, self.d["units"], pack)
        return (quantity * f, f, None) if f is not None else (None, None, why)

    # ------------------------------------------------------------ receipts
    def take_receipt(self, doc):
        if doc["review"]:
            self.ex(REVIEW_KIND, doc, reason="; ".join(doc["review"]))
            return
        po = self.d["pos"].get(canon_id(doc["po_number"]))
        if po is None:
            self.ex(REVIEW_KIND, doc, reason=f"receipt names PO {doc['po_number']}, which is not in the PO file",
                    sources=[doc["header_src"].get("po_number")])
            return
        for n, why in doc["line_review"].items():
            self.ex(REVIEW_KIND, doc, line_no=n, po=po["po_number"], reason=why)
        for line in doc["lines"]:
            pl, item, why = self.link(line, po, po["supplier_id"])
            if pl is None:
                self.ex(REVIEW_KIND, doc, line_no=line["line_no"], po=po["po_number"],
                        reason=f"receipt line not linked: {why}", sources=[line["src"]])
                continue
            got, _, why = self.to_base(item, line["quantity"], line["unit"], line.get("pack_size"))
            rej, _, why2 = self.to_base(item, line.get("quantity_rejected") or D(0), line["unit"], line.get("pack_size"))
            if got is None or rej is None:
                self.ex(REVIEW_KIND, doc, line_no=line["line_no"], po=po["po_number"], po_line=pl["po_line"],
                        reason=f"receipt unit: {why or why2}", sources=[line["src"]])
                continue
            k = (canon_id(po["po_number"]), pl["po_line"])
            self.received[k] = self.received.get(k, D(0)) + got - rej
            self.receipt_src.setdefault(k, []).append(line["src"])
            self.trace(step="receipt_line", doc=doc["doc"], line=line["line_no"], po=po["po_number"],
                       po_line=pl["po_line"], accepted_base=plain(got - rej), unit=item["base_unit"])

    # ------------------------------------------------------------ invoices
    def take_invoices(self, docs):
        seen_numbers, seen_signatures = {}, {}
        for inv in sorted(docs, key=lambda d: (d.get("date") or "9999-99-99", d["doc"])):
            self.check_invoice(inv, seen_numbers, seen_signatures)

    def check_invoice(self, inv, seen_numbers, seen_signatures):
        before = len(self.exceptions)
        rec = {"doc": inv["doc"], "number": inv["number"], "date": inv["date"], "po": inv["po_number"],
               "supplier": None, "currency": inv["currency"], "lines": [], "status": None}
        self.invoices.append(rec)
        hs = inv["header_src"]
        if inv["review"]:
            self.ex(REVIEW_KIND, inv, reason="; ".join(inv["review"]))
            rec["status"] = "review"
            return
        po = self.d["pos"].get(canon_id(inv["po_number"])) if inv["po_number"] else None
        supplier = self.d["suppliers"].get(po["supplier_id"]) if po else None
        if supplier is None and inv.get("supplier_tax_id"):
            supplier = next((s for s in self.d["suppliers"].values()
                             if canon_id(s["tax_id"]) == canon_id(inv["supplier_tax_id"])), None)
        sid = supplier["id"] if supplier else None
        rec["supplier"] = sid

        # 1 duplicate: same supplier, same number
        nkey = (sid, canon_id(inv["number"]))
        if nkey in seen_numbers:
            self.ex("duplicate_invoice", inv, values={"of": seen_numbers[nkey]}, sources=[hs.get("number")])
            rec["status"] = "review"
            return

        # link lines
        links = []
        for line in inv["lines"]:
            pl, item, why = self.link(line, po, sid) if po else (None, self.item_for(line, sid), "no PO")
            base = f_inv = None
            uwhy = None
            if item is not None:
                base, f_inv, uwhy = self.to_base(item, line["quantity"], line["unit"], line.get("pack_size"))
            links.append((line, pl, item, base, f_inv, why, uwhy))
            rec["lines"].append({"line_no": line["line_no"], "po_line": pl["po_line"] if pl else None,
                                 "sku": item["sku"] if item else None,
                                 "quantity": qty(line["quantity"], line["unit"]),
                                 "base_quantity": qty(base, item["base_unit"]) if base is not None else None,
                                 "unit_price": money(line["unit_price"], inv["currency"], line["unit"]),
                                 "line_amount": money(line["line_amount"], inv["currency"])})

        # 2 possible duplicate: same supplier, PO, total and the same lines under another number
        sig = (sid, canon_id(inv["po_number"]), inv["total"],
               tuple(sorted((str(pl["po_line"]) if pl else "-", plain(base) if base is not None else plain(line["quantity"]),
                             str(line["line_amount"])) for line, pl, item, base, *_ in links)))
        if po is not None and sig in seen_signatures:
            self.ex("possible_duplicate", inv, values={"of": seen_signatures[sig]}, sources=[hs.get("number"), hs.get("total")])
            rec["status"] = "review"
            seen_numbers[nkey] = inv["doc"]
            return
        seen_numbers[nkey] = inv["doc"]
        if po is not None:
            seen_signatures[sig] = inv["doc"]

        # 3 PO
        if po is None:
            self.ex("no_po", inv, po=inv["po_number"], sources=[hs.get("po_number")],
                    values={"printed": inv["po_number"] or ""})
        else:
            on_file = supplier["tax_id"] if supplier else None
            # 4 supplier
            if inv.get("supplier_tax_id") and on_file and canon_id(inv["supplier_tax_id"]) != canon_id(on_file):
                self.ex("supplier_mismatch", inv, po=po["po_number"],
                        values={"printed": canon_id(inv["supplier_tax_id"]), "on_file": canon_id(on_file)},
                        sources=[hs.get("supplier_tax_id"), supplier["src"]])
        # 5 currency
        currency_ok = True
        if po is not None and inv["currency"] and inv["currency"] != po["currency"]:
            currency_ok = False
            self.ex("currency_mismatch", inv, po=po["po_number"], values={"invoice": inv["currency"], "po": po["currency"]},
                    sources=[hs.get("total")])

        tol_p, tol_l = D(self.s["price_tolerance"]), D(self.s["line_tolerance"])
        cur = inv["currency"]
        for n, why in inv["line_review"].items():
            self.ex(REVIEW_KIND, inv, line_no=n, po=inv["po_number"], reason=why)
        for line, pl, item, base, f_inv, why, uwhy in links:
            ln, lsrc = line["line_no"], line["src"]
            # 12 line arithmetic
            computed = q2(line["quantity"] * line["unit_price"])
            if abs(line["line_amount"] - computed) > tol_l:
                self.ex("line_arithmetic", inv, ln, inv["po_number"], pl["po_line"] if pl else None,
                        values={"printed": money(line["line_amount"], cur), "computed": money(computed, cur),
                                "difference": money(line["line_amount"] - computed, cur)}, sources=[lsrc])
            if po is None:
                continue
            if pl is None:
                if why == "ambiguous":
                    self.ex(REVIEW_KIND, inv, ln, po["po_number"], reason="two PO lines fit this line", sources=[lsrc])
                else:
                    self.ex("unmatched_line", inv, ln, po["po_number"], values={"reason": why}, sources=[lsrc])
                continue
            k = (canon_id(po["po_number"]), pl["po_line"])
            psrc = pl["src"]
            # 7 unit
            if base is None:
                self.ex("unit_unknown", inv, ln, po["po_number"], pl["po_line"],
                        values={"unit": line["unit"], "pack_size": plain(line["pack_size"]) if line.get("pack_size") else ""},
                        sources=[lsrc, psrc], reason=uwhy)
                continue
            po_base, f_po, _ = self.to_base(item, pl["quantity"], pl["unit"])
            # 8 price
            if currency_ok and f_po is not None:
                inv_ext = q2(line["unit_price"] * line["quantity"])
                expected = q2(pl["unit_price"] * base / f_po)
                if abs(inv_ext - expected) > tol_p:
                    self.ex("price_mismatch", inv, ln, po["po_number"], pl["po_line"], values={
                        "po_unit_price": money(pl["unit_price"], po["currency"], pl["unit"]),
                        "invoice_unit_price": money(plain(line["unit_price"] * f_po / f_inv), cur, pl["unit"]),
                        "expected": money(expected, cur), "invoiced": money(inv_ext, cur),
                        "difference": money(inv_ext - expected, cur)}, sources=[lsrc, psrc])
            # 9 to 11 quantity
            so_far = self.invoiced.get(k, D(0)) + base
            self.invoiced[k] = so_far
            bu = item["base_unit"]
            rsrc = self.receipt_src.get(k, [])
            if not rsrc:
                self.ex("missing_receipt", inv, ln, po["po_number"], pl["po_line"],
                        values={"ordered": qty(po_base, bu), "invoiced": qty(base, bu)}, sources=[lsrc, psrc])
            else:
                acc = self.received[k]
                if so_far > acc:
                    self.ex("quantity_over_received", inv, ln, po["po_number"], pl["po_line"], values={
                        "invoiced_so_far": qty(so_far, bu), "accepted": qty(acc, bu),
                        "excess": qty(min(base, so_far - acc), bu)}, sources=[lsrc, psrc] + rsrc)
            if po_base is not None and so_far > po_base:
                self.ex("quantity_over_ordered", inv, ln, po["po_number"], pl["po_line"], values={
                    "invoiced_so_far": qty(so_far, bu), "ordered": qty(po_base, bu),
                    "excess": qty(min(base, so_far - po_base), bu)}, sources=[lsrc, psrc])

        # 13 totals, 14 tax: missing or unreadable amounts go to review; other checks still run
        bad_amounts = inv.get("bad_amounts") or {}
        for field, label in (("subtotal", "subtotal"), ("tax_total", "tax total"), ("total", "total")):
            if inv[field] is None:
                raw = bad_amounts.get(field)
                reason = f"{label} cannot be read: {raw}" if raw else f"{label} is missing"
                self.ex(REVIEW_KIND, inv, po=inv["po_number"], reason=reason, sources=[hs.get(field)])
        if not inv["line_review"]:
            sum_lines = sum((l["line_amount"] for l in inv["lines"]), D(0))
            if inv["subtotal"] is not None and inv["subtotal"] != sum_lines:
                self.ex("total_arithmetic", inv, po=inv["po_number"], values={
                    "which": "subtotal", "printed": money(inv["subtotal"], cur), "computed": money(sum_lines, cur),
                    "difference": money(inv["subtotal"] - sum_lines, cur)}, sources=[hs.get("subtotal")])
            if inv["total"] is not None and inv["tax_total"] is not None:
                sub = inv["subtotal"] if inv["subtotal"] is not None else sum_lines
                if inv["total"] != sub + inv["tax_total"]:
                    self.ex("total_arithmetic", inv, po=inv["po_number"], values={
                        "which": "total", "printed": money(inv["total"], cur), "computed": money(sub + inv["tax_total"], cur),
                        "difference": money(inv["total"] - sub - inv["tax_total"], cur)}, sources=[hs.get("total")])
            rates = self.s["tax_rates"]
            codes = [rates.get(item["tax_code"]) if item else None for _, _, item, *_ in links]
            if currency_ok and inv["tax_total"] is not None and links and all(c is not None for c in codes):
                exact = sum((l["line_amount"] * D(c) for (l, *_), c in zip(links, codes)), D(0))
                per_line = sum((q2(l["line_amount"] * D(c)) for (l, *_), c in zip(links, codes)), D(0))
                expected = q2(exact)
                if inv["tax_total"] not in (expected, per_line):
                    self.ex("tax_mismatch", inv, po=inv["po_number"], values={
                        "expected": money(expected, cur), "expected_per_line": money(per_line, cur),
                        "printed": money(inv["tax_total"], cur), "difference": money(inv["tax_total"] - expected, cur)},
                        sources=[hs.get("tax_total")] + [l["src"] for l, *_ in links])
            elif inv["tax_total"] is not None:
                self.trace(step="tax_not_checked", doc=inv["doc"],
                           why="currency differs from the PO" if not currency_ok else "a line's tax code is not on file")
        else:
            self.trace(step="totals_not_checked", doc=inv["doc"], why="a line could not be read")
        rec["status"] = "review" if len(self.exceptions) > before else "clear"


def run(data, docs, trace=None):
    """docs: every typed document (CSV and text). Returns the typed result."""
    eng = Engine(data, trace)
    for d in docs:
        if d["kind"] == "receipt":
            eng.take_receipt(d)
    eng.take_invoices([d for d in docs if d["kind"] == "invoice"])
    for d in docs:
        if d["kind"] not in ("receipt", "invoice"):
            eng.ex(REVIEW_KIND, d, reason="; ".join(d["review"]) or "neither an invoice nor a receipt")
    for r in data["rejected_rows"]:
        eng.exceptions.append({"kind": REVIEW_KIND, "doc": f"{r['file']}@L{r['line']}", "line_no": 0, "po": None,
                               "po_line": None, "values": {}, "sources": [{"file": r["file"], "line": r["line"]}],
                               "reason": r["reason"]})
    return {"invoices": eng.invoices, "exceptions": eng.exceptions}
