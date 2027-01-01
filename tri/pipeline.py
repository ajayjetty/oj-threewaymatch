"""The whole run: read CSVs, read text documents (model, key or off), check quotes, link, check, return the result."""
import json
import os

from . import ingest, match, reader
from .llm import Ledger


def run(folder, mode="model", model=None, key=None, saved=None, trace=None, only=None, data=None):
    """mode: model | key | off | saved (re-use readings saved by an earlier model run; no call).
    Returns the typed result with the readings used, every quote check, and the cost."""
    tr = trace or (lambda **kw: None)
    data = data if data is not None else ingest.load_set(folder)
    tr(step="read_csv", folder=os.path.basename(folder.rstrip("/")), csv_documents=len(data["csv_docs"]),
       pos=len(data["pos"]), items=len(data["items"]), text_documents=len(data["texts"]),
       rejected_rows=len(data["rejected_rows"]))
    ledger = Ledger()
    docs = list(data["csv_docs"])
    readings, checks = {}, {}
    for t in data["texts"]:
        doc_id = t["doc"]
        if only and doc_id not in only:
            continue
        if mode == "off":
            d, c = reader.to_doc(doc_id, t["text"], None, t["kind_hint"])
            d["review"] = ["not read: the model is off"]
            tr(step="read_text", doc=doc_id, reader="off")
        else:
            if mode == "key":
                r = reader.reading_from_key(key["readings"][doc_id]) if doc_id in key["readings"] else None
                entry = None
            elif mode == "saved":
                r = saved.get(doc_id)
                entry = None
            else:
                r, entry = reader.read_with_model(t["text"], model, ledger, f"read {doc_id}")
            readings[doc_id] = r
            d, c = reader.to_doc(doc_id, t["text"], r, t["kind_hint"])
            tr(step="read_text", doc=doc_id, reader=mode, lines=len(d["lines"]),
               schema_ok=r is not None, checks=c, **({k: entry[k] for k in ("model", "input_tokens", "output_tokens",
                                                                             "cost_usd", "stop_reason")} if entry else {}))
        checks[doc_id] = c
        docs.append(d)
    res = match.run(data, docs, tr)
    failed = sum(1 for c in checks.values() for x in c if not x["ok"])
    res.update(set=os.path.basename(folder.rstrip("/")), mode=mode, readings=readings,
               quote_checks={"made": sum(len(c) for c in checks.values()), "failed": failed},
               failed_checks=[{"doc": d, **x} for d, c in checks.items() for x in c if not x["ok"]],
               cost=ledger.totals(), settings=data["settings"])
    tr(step="checks", invoices=len(res["invoices"]),
       exceptions=sum(1 for e in res["exceptions"] if e["kind"] != "needs_review"),
       needs_review=sum(1 for e in res["exceptions"] if e["kind"] == "needs_review"), cost=res["cost"])
    return res, data


def load_key(root, set_name):
    p = os.path.join(root, "data", "keys", f"{set_name}.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)
