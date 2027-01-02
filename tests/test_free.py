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

    def _run_edi_variant(self, mutate_lines):
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            tmp = os.path.join(d, "qa")
            shutil.copytree(SET("heldout"), tmp)
            p = os.path.join(tmp, "invoices_edi.csv")
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
            mutate_lines(lines)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(lines) + "\n")
            res, _ = pipeline.run(tmp, "off")
            return res

    def test_edi_conflicting_header_across_rows_flagged(self):
        # Row 3 (index 2) is the 2nd row of HPE-55120: change subtotal 466.40 -> 999.00
        res = self._run_edi_variant(lambda ls: ls.__setitem__(2, ls[2].replace(",466.40,", ",999.00,", 1)))
        inv = next(i for i in res["invoices"] if i["doc"] == "invoices_edi.csv@L2")
        self.assertEqual(inv["status"], "review")
        ex = [e for e in res["exceptions"] if e["doc"] == "invoices_edi.csv@L2" and e["kind"] == "needs_review"]
        self.assertTrue(ex)
        self.assertIn("subtotal", ex[0]["reason"])
        self.assertEqual({(s["file"], s["line"]) for s in ex[0]["sources"]},
                         {("invoices_edi.csv", 2), ("invoices_edi.csv", 3)})
        # Equivalent numeric formatting (466.4 vs 466.40) stays clear
        res2 = self._run_edi_variant(lambda ls: ls.__setitem__(2, ls[2].replace(",466.40,", ",466.4,", 1)))
        inv2 = next(i for i in res2["invoices"] if i["doc"] == "invoices_edi.csv@L2")
        self.assertEqual(inv2["status"], "clear")

    def test_edi_header_conflict_still_runs_other_checks(self):
        def mutate(ls):
            # Row 2 (index 1): raise unit_price 0.61 -> 0.71 and line_amount 305.00 -> 355.00 (price mismatch)
            ls[1] = ls[1].replace(",0.61,305.00,", ",0.71,355.00,", 1)
            # Row 3 (index 2): conflicting subtotal 466.40 -> 999.00
            ls[2] = ls[2].replace(",466.40,", ",999.00,", 1)
        res = self._run_edi_variant(mutate)
        kinds = self.kinds(res, "invoices_edi.csv@L2")
        self.assertIn("needs_review", kinds)
        self.assertIn("price_mismatch", kinds)

    def test_edi_same_id_written_two_ways_not_flagged(self):
        def mutate(ls):
            ls[2] = ls[2].replace("US-19-6640385", "US196640385", 1).replace("PO-34050", "po 34050", 1)
        res = self._run_edi_variant(mutate)
        inv = next(i for i in res["invoices"] if i["doc"] == "invoices_edi.csv@L2")
        self.assertEqual(inv["status"], "clear")
        self.assertEqual(self.kinds(res, "invoices_edi.csv@L2"), [])

    def test_edi_blank_header_on_later_rows_not_flagged(self):
        import csv as _csv
        def mutate(ls):
            rows = list(_csv.reader(ls))
            hdr = rows[0]
            blank_cols = [hdr.index(c) for c in ("invoice_date", "supplier_tax_id", "po_number", "currency",
                                                 "subtotal", "tax_total", "total")]
            for r in rows[2:4]:  # 2nd and 3rd rows of HPE-55120
                for idx in blank_cols:
                    r[idx] = ""
            ls[:] = [",".join(r) for r in rows]
        res = self._run_edi_variant(mutate)
        inv = next(i for i in res["invoices"] if i["doc"] == "invoices_edi.csv@L2")
        self.assertEqual(inv["status"], "clear")
        self.assertEqual(self.kinds(res, "invoices_edi.csv@L2"), [])

    def test_edi_blank_header_on_first_row_flagged_as_blank(self):
        # Row 2 (index 1, first row of HPE-55120): blank subtotal while rows 3 and 4 have 466.40
        res = self._run_edi_variant(lambda ls: ls.__setitem__(1, ls[1].replace(",466.40,", ",,", 1)))
        inv = next(i for i in res["invoices"] if i["doc"] == "invoices_edi.csv@L2")
        self.assertEqual(inv["status"], "review")
        ex = [e for e in res["exceptions"] if e["doc"] == "invoices_edi.csv@L2" and e["kind"] == "needs_review"]
        self.assertTrue(ex)
        self.assertIn("blank", ex[0]["reason"])
        self.assertNotIn("None", ex[0]["reason"])
        self.assertTrue({("invoices_edi.csv", 2), ("invoices_edi.csv", 3)} <= {(s["file"], s["line"]) for s in ex[0]["sources"]})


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


if __name__ == "__main__":
    unittest.main()
