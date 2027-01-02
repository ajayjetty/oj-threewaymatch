"""Free tests: no key, no network. python -m unittest discover tests"""
import ast
import copy
import json
import os
import threading
import unittest
import urllib.request

from tri import ingest, match, pipeline, reader, report, score
from tri.money import D, canon_id, csv_number, dec, digits_in, q2
from tri.units import factor_to_base

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SET = lambda s: os.path.join(ROOT, "data", "sets", s)


class Money(unittest.TestCase):
    def test_dec_plain_only(self):
        self.assertEqual(dec("1234.50"), D("1234.50"))
        self.assertEqual(dec("-0.72"), D("-0.72"))
        for bad in ("1,234.50", "$12", "12 EA", "1.2.3", "", None, "4-2"):
            self.assertIsNone(dec(bad), bad)

    def test_round_half_up(self):
        self.assertEqual(q2(D("6.105")), D("6.11"))
        self.assertEqual(q2(D("32.043")), D("32.04"))
        self.assertEqual(q2(D("7.425")), D("7.43"))

    def test_csv_formats(self):
        self.assertEqual(csv_number("1,234.56"), D("1234.56"))
        self.assertEqual(csv_number("1.234,56", "1.234,56"), D("1234.56"))

    def test_identifier_rule(self):
        self.assertEqual(canon_id("MMD-50071"), canon_id("mmd 50071"))
        self.assertNotEqual(canon_id("INV-2041"), canon_id("2041"))

    def test_digits_in(self):
        self.assertTrue(digits_in(D("1699.20"), "1.699,20"))
        self.assertTrue(digits_in(D("1000"), "qty 1,000 EA"))
        self.assertTrue(digits_in(D("84"), "$84.00"))
        self.assertFalse(digits_in(D("85.00"), "$84.00"))


class Units(unittest.TestCase):
    def test_pack_weight_and_unknown(self):
        t = {("LAB0217", "BX"): D(100)}
        self.assertEqual(factor_to_base("LAB0217", "EA", "BX", t)[0], 100)
        self.assertEqual(factor_to_base("X", "KG", "G", {})[0], D("0.001"))
        self.assertEqual(factor_to_base("X", "KG", "LB", {})[0], D("0.45359237"))
        self.assertIsNone(factor_to_base("X", "EA", "SP", {})[0])
        self.assertIsNone(factor_to_base("LAB0217", "EA", "BX", t, printed_pack=D(50))[0])


class QuoteCheck(unittest.TestCase):
    TEXT = "Invoice No: X-1  Date: 2026-10-09\nCustomer PO: PO-1\n1  A-1  Widget  10  EA  $2.50  $25.00\nTotal due: $25.00\n"

    def reading(self, **over):
        r = {"document_type": "invoice", "document_number": "X-1", "document_date": "2026-10-09", "po_number": "PO-1",
             "supplier_tax_id": "", "currency": "USD", "subtotal": "", "tax_total": "", "total": "25.00",
             "header_quotes": [{"field": "document_number", "quote": "Invoice No: X-1"},
                               {"field": "document_date", "quote": "Date: 2026-10-09"},
                               {"field": "po_number", "quote": "Customer PO: PO-1"},
                               {"field": "total", "quote": "Total due: $25.00"}],
             "lines": [{"line_no": 1, "po_line": "", "sku": "A-1", "supplier_part": "", "quantity": "10", "unit_code": "EA",
                        "pack_size": "", "unit_price": "2.50", "line_amount": "25.00", "quantity_rejected": "",
                        "quote": "1  A-1  Widget  10  EA  $2.50  $25.00"}]}
        r.update(over)
        return r

    def test_good_reading_used_with_line_numbers(self):
        d, c = reader.to_doc("x.txt", self.TEXT, self.reading(), "invoice")
        self.assertEqual(d["review"], [])
        self.assertEqual(d["total"], D("25.00"))
        self.assertEqual(d["lines"][0]["src"]["line"], 3)
        self.assertTrue(all(x["ok"] for x in c))

    def test_invented_total_is_not_used(self):
        d, c = reader.to_doc("x.txt", self.TEXT, self.reading(total="52.00"), "invoice")
        self.assertIsNone(d["total"])
        self.assertTrue(d["review"])

    def test_quote_not_on_page_sends_line_to_review(self):
        r = self.reading()
        r["lines"][0]["quote"] = "1 A-1 Widget 12 EA $2.50 $30.00"
        d, _ = reader.to_doc("x.txt", self.TEXT, r, "invoice")
        self.assertEqual(d["lines"], [])
        self.assertIn(1, d["line_review"])

    def test_invented_sku_sends_line_to_review(self):
        r = self.reading()
        r["lines"][0]["sku"] = "B-9"
        d, _ = reader.to_doc("x.txt", self.TEXT, r, "invoice")
        self.assertIn(1, d["line_review"])


def key_run(s):
    key = pipeline.load_key(ROOT, s)
    res, data = pipeline.run(SET(s), "key", key=key)
    return res, key, data


class KeyReadingRuns(unittest.TestCase):
    """The matching code alone, on perfect readings, must find every key mismatch and nothing else (pass rule 7)."""

    def test_both_sets_perfect(self):
        for s in ("dev", "heldout"):
            res, key, _ = key_run(s)
            sc = score.score(res, key)
            self.assertEqual((sc["recall"], sc["precision"], sc["typed_rate"]), (1.0, 1.0, 1.0), (s, sc["missed"], sc["false_listed"]))
            self.assertEqual(sc["clear_right"], sc["clear_in_key"])
            self.assertEqual(sc["needs_review"], 0)
            self.assertEqual(score.reading_score(res["readings"], key)["rate"], 1.0)

    def test_every_exception_cites_a_source(self):
        res, _, _ = key_run("heldout")
        for e in res["exceptions"]:
            self.assertTrue(e["sources"], e)
            for s in e["sources"]:
                self.assertIn("line", s)

    def test_no_pay_or_approve_field(self):
        res, _, _ = key_run("dev")
        text = json.dumps(res).lower()
        for word in ('"approved"', '"paid"', '"pay"', '"post"', '"approve"'):
            self.assertNotIn(word, text)
        self.assertEqual({i["status"] for i in res["invoices"]}, {"clear", "review"})


class Checks(unittest.TestCase):
    def run_with(self, mutate):
        key = copy.deepcopy(pipeline.load_key(ROOT, "dev"))
        mutate(key)
        res, _ = pipeline.run(SET("dev"), "key", key=key)
        return res

    def kinds(self, res, doc):
        return sorted(e["kind"] for e in res["exceptions"] if e["doc"] == doc)

    def test_price_raised_is_listed(self):
        # the quote check refuses values not in the row, so the row on the page is changed too
        data = ingest.load_set(SET("dev"))
        t = next(x for x in data["texts"] if x["doc"] == "invoices/A07.txt")["text"]
        key = pipeline.load_key(ROOT, "dev")
        r = reader.reading_from_key(key["readings"]["invoices/A07.txt"])
        t2 = t.replace("@ 0.85 | 850.00", "@ 0.86 | 860.00")
        r["lines"][0].update(unit_price="0.86", line_amount="860.00", quote=r["lines"][0]["quote"].replace("@ 0.85 | 850.00", "@ 0.86 | 860.00"))
        d, _ = reader.to_doc("invoices/A07.txt", t2, r, "invoice")
        others = [x for x in data["csv_docs"]]
        res = match.run(data, others + [d])
        self.assertIn("price_mismatch", self.kinds(res, "invoices/A07.txt"))

    def test_rejected_quantity_counts(self):
        res, _, _ = key_run("dev")
        e = next(e for e in res["exceptions"] if e["doc"] == "invoices/A04.txt")
        self.assertEqual(e["values"]["accepted"], {"value": "180", "unit": "EA"})

    def test_tax_rounding_either_way_is_accepted(self):
        res, _, _ = key_run("dev")
        st = {i["doc"]: i["status"] for i in res["invoices"]}
        self.assertEqual(st["invoices/A01.txt"], "clear")  # invoice rounding 32.04, per line would be 32.05
        self.assertEqual(st["invoices/A09.txt"], "clear")  # four-decimal price within 0.01 of the order

    def test_model_off_sends_text_to_review(self):
        res, _ = pipeline.run(SET("dev"), "off")
        reviewed = {e["doc"] for e in res["exceptions"] if e["kind"] == "needs_review"}
        self.assertIn("invoices/A01.txt", reviewed)
        self.assertNotIn("invoices/A01.txt", {e["doc"] for e in res["exceptions"] if e["kind"] != "needs_review"})


class Baseline(unittest.TestCase):
    def test_b1_names_no_kinds(self):
        for s in ("dev", "heldout"):
            key = pipeline.load_key(ROOT, s)
            data = ingest.load_set(SET(s))
            b = score.baseline_b1(data, key, data["csv_docs"])
            self.assertLess(b["recall"], 1.0)
            self.assertEqual(b["kinds_and_lines_named"], 0)


class Scorer(unittest.TestCase):
    def test_false_and_missed_counted(self):
        key = {"exceptions": [{"kind": "price_mismatch", "doc": "a", "line_no": 1, "values": {"difference": "1.20"}}],
               "clear": ["b"]}
        res = {"invoices": [{"doc": "a", "status": "review"}, {"doc": "b", "status": "review"}],
               "exceptions": [{"kind": "price_mismatch", "doc": "a", "line_no": 1,
                               "values": {"difference": {"amount": "1.2", "currency": "USD"}}},
                              {"kind": "tax_mismatch", "doc": "b", "line_no": 0, "values": {}}]}
        s = score.score(res, key)
        self.assertEqual((s["found"], s["false"], s["typed_right"], s["clear_right"]), (1, 1, 1, 0))


class NothingSent(unittest.TestCase):
    def test_only_the_model_client_reaches_the_network(self):
        for name in os.listdir(os.path.join(ROOT, "tri")):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(open(os.path.join(ROOT, "tri", name)).read())
            mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            mods |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertFalse(mods & {"smtplib", "requests", "urllib3", "httpx", "socket"}, name)
            if "anthropic" in mods:
                self.assertEqual(name, "llm.py")


class Page(unittest.TestCase):
    def test_demo_page_runs(self):
        from http.server import ThreadingHTTPServer
        from tri import server
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        try:
            self.assertIn(b"Invoice, order and receipt match", urllib.request.urlopen(base + "/").read())
            req = urllib.request.Request(base + "/api/run", data=json.dumps({"set": "heldout", "reader": "key"}).encode(),
                                         method="POST")
            r = json.loads(urllib.request.urlopen(req).read())
            self.assertEqual(r["score"]["found"], r["score"]["key_exceptions"])
            text = json.dumps(r)
            self.assertNotIn("—", text)
            self.assertNotIn("price_mismatch", text)
        finally:
            httpd.shutdown()

    def test_blank_supplier_tax_id_flagged_for_review(self):
        from tri.match import run, REVIEW_KIND
        from tri.money import D

        data = {
            "settings": {
                "price_tolerance": "0.01",
                "line_tolerance": "0.01",
                "tax_rates": {"STD": "0.10"},
            },
            "suppliers": {
                "S1": {"id": "S1", "name": "Acme Corp", "tax_id": "TAX-999", "src": "suppliers.csv:2"}
            },
            "pos": {
                "PO100": {
                    "po_number": "PO100",
                    "supplier_id": "S1",
                    "currency": "USD",
                    "lines": {
                        "1": {
                            "po_line": "1",
                            "sku": "SKU-1",
                            "quantity": D("2"),
                            "unit": "ea",
                            "unit_price": D("10.00"),
                            "src": "pos.csv:2",
                        }
                    },
                }
            },
            "items": {
                "SKU-1": {"sku": "SKU-1", "base_unit": "ea", "tax_code": "STD", "src": "items.csv:2"}
            },
            "units": {},
            "rejected_rows": [],
        }

        docs = [
            {
                "kind": "receipt",
                "doc": "rec1",
                "po_number": "PO100",
                "review": [],
                "line_review": {},
                "lines": [
                    {
                        "line_no": "1",
                        "po_line": "1",
                        "sku": "SKU-1",
                        "quantity": D("2"),
                        "unit": "ea",
                        "accepted": D("2"),
                        "src": "rec1:1",
                    }
                ],
            },
            {
                "kind": "invoice",
                "doc": "inv1",
                "number": "INV-001",
                "date": "2027-01-02",
                "po_number": "PO100",
                "supplier_tax_id": "",
                "currency": "USD",
                "subtotal": D("20.00"),
                "tax_total": D("2.00"),
                "total": D("22.00"),
                "header_src": {"po_number": "inv1:1", "total": "inv1:2", "tax_total": "inv1:3", "number": "inv1:4"},
                "review": [],
                "line_review": {},
                "lines": [
                    {
                        "line_no": "1",
                        "po_line": "1",
                        "sku": "SKU-1",
                        "quantity": D("2"),
                        "unit": "ea",
                        "unit_price": D("10.00"),
                        "line_amount": D("20.00"),
                        "src": "inv1:line1",
                    }
                ],
            },
        ]

        res = run(data, docs)
        inv = res["invoices"][0]
        self.assertEqual(inv["status"], "review")
        self.assertTrue(
            any(
                e["kind"] == REVIEW_KIND and "tax id" in e.get("reason", "").lower()
                for e in res["exceptions"]
            ),
            f"Expected blank supplier tax ID review exception, got: {res['exceptions']}",
        )

if __name__ == "__main__":
    unittest.main()
