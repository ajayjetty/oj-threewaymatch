"""Local demo page for hand testing. Listens on 127.0.0.1 only. Calls no model: it runs the matching on the sample
sets with the answer key's readings, with model off, or with the readings saved by the last real-model run.

  GET  /                          the page
  GET  /api/sets                  the sample sets and their documents
  POST /api/run {"set", "reader"} reader: key | off | saved
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import cli, ingest, pipeline, report

ROOT = cli.ROOT
SETS = ("dev", "heldout")


def _read_text(path):
    with open(path) as f:
        return f.read()


def _sets():
    out = []
    for s in SETS:
        folder = os.path.join(ROOT, "data", "sets", s)
        data = ingest.load_set(folder)
        out.append({"set": s, "documents": {t["doc"]: t["text"] for t in data["texts"]},
                    "csv": {f: _read_text(os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if f.endswith(".csv")},
                    "saved_model_run": cli.latest_model_readings(s)[1]})
    return out


def _plain(res):
    """What the screen shows: plain sentences, figures first, and where each came from."""
    by_doc = {}
    for e in res["exceptions"]:
        by_doc.setdefault(e["doc"], []).append({
            "what": report.KIND_WORDS[e["kind"]], "text": report.describe(e),
            "sources": [f"{s['file']} line {s['line']}" + (f": \"{s['quote']}\"" if s.get("quote") else "")
                        for s in e["sources"]]})
    inv = [{"doc": i["doc"], "number": i["number"], "po": i["po"], "status": "Clear, for a person to approve"
            if i["status"] == "clear" else "To review", "items": by_doc.get(i["doc"], [])} for i in res["invoices"]]
    names = {i["doc"] for i in res["invoices"]}
    other = [{"doc": d, "items": v} for d, v in by_doc.items() if d not in names]
    s = res.get("score")
    return {"invoices": inv, "other": other, "score": s and {k: s[k] for k in (
        "found", "key_exceptions", "false", "typed_right", "clear_right", "clear_in_key", "needs_review")}}


def run(set_name, reader):
    if set_name not in SETS or reader not in ("key", "off", "saved"):
        return {"error": "Unknown set or reader."}
    folder = os.path.join(ROOT, "data", "sets", set_name)
    key = pipeline.load_key(ROOT, set_name)
    saved = None
    if reader == "saved":
        saved, src = cli.latest_model_readings(set_name)
        if not saved:
            return {"error": "No saved model run for this set yet."}
    res, _ = pipeline.run(folder, reader, key=key, saved=saved)
    from . import score
    res["score"] = score.score(res, key)
    return _plain(res)


class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            with open(os.path.join(ROOT, "demo", "index.html"), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path == "/api/sets":
            self._json(_sets())
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            return self._json({"error": "not found"}, 404)
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        self._json(run(req.get("set"), req.get("reader")))

    def log_message(self, *a):
        pass


def serve(port=8785):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"Demo page: http://127.0.0.1:{port}/")
    httpd.serve_forever()
