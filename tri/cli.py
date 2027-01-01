"""tri: three-way match of invoices, purchase orders and goods receipts.

  python -m tri match FOLDER [--out DIR] [--reader model|off] [--dry-run] [--model M] [--effort E]
  python -m tri eval --set dev|heldout [--reader model|key|off|saved] [--dry-run] [--model M] [--effort E]
  python -m tri baseline --set dev|heldout
  python -m tri rescore runs/<run>          score a saved run again (no model call)
  python -m tri trace runs/<run>
  python -m tri serve [--port 8785]
"""
import argparse
import datetime
import glob
import json
import os
import sys

from . import ingest, pipeline, report, score, trace
from .llm import DEFAULT_EFFORT, DEFAULT_MODEL, Model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_json(path):
    with open(path) as f:
        return json.load(f)


def latest_model_readings(set_name):
    runs = sorted(glob.glob(os.path.join(ROOT, "runs", f"{set_name}-model-*", "result.json")))
    runs = [r for r in runs if not _read_json(r)["cost"].get("estimated")]
    return (_read_json(runs[-1])["readings"], os.path.basename(os.path.dirname(runs[-1]))) if runs else ({}, None)


def run_eval(set_name, mode, model=None, effort=None, dry_run=False, out=None):
    folder = os.path.join(ROOT, "data", "sets", set_name)
    key = pipeline.load_key(ROOT, set_name)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = out or os.path.join(ROOT, "runs", f"{set_name}-{mode}{'-dry' if dry_run else ''}-{stamp}")
    os.makedirs(out, exist_ok=True)
    tr = trace.Trace(os.path.join(out, "trace.jsonl"))
    saved = None
    m = None
    if mode == "model":
        m = Model(model or DEFAULT_MODEL, effort or DEFAULT_EFFORT, dry_run=dry_run)
    if mode == "saved":
        saved, src = latest_model_readings(set_name)
        if not saved:
            raise SystemExit(f"No saved model run for {set_name} yet.")
        tr(step="saved_readings", from_run=src)
    res, data = pipeline.run(folder, mode, model=m, key=key, saved=saved, trace=tr)
    tr.close()
    if key:
        res["score"] = score.score(res, key)
        if res["readings"]:
            res["reading_score"] = score.reading_score(res["readings"], key)
    res["model"] = {"name": m.name, "effort": m.effort, "dry_run": dry_run} if m else None
    report.write(out, res)
    return res, out


def summary(res):
    s = res.get("score")
    c = res["cost"]
    lines = [f"{res['set']} reader={res['mode']}: {len(res['invoices'])} invoices, "
             f"{sum(1 for i in res['invoices'] if i['status'] == 'clear')} clear"]
    if s:
        lines.append(f"  found {s['found']} of {s['key_exceptions']} (recall {s['recall']}), listed {s['listed']}, "
                     f"false {s['false']} (precision {s['precision']}), typed values right {s['typed_right']} of {s['found']}, "
                     f"duplicates {s['duplicates_found']} of {s['duplicates_in_key']}, clear right {s['clear_right']} of "
                     f"{s['clear_in_key']}, needs review {s['needs_review']}")
        for x in s["missed"]:
            lines.append(f"  MISSED {x['kind']} {x['doc']} line {x['line_no']}")
        for x in s["false_listed"]:
            lines.append(f"  FALSE  {x['kind']} {x['doc']} line {x['line_no']} {json.dumps(x['values'])}")
        for x in s["wrong_values"]:
            lines.append(f"  VALUE  {x['kind']} {x['doc']} key {json.dumps(x['key'])} produced {json.dumps(x['produced'])}")
    if res.get("reading_score"):
        r = res["reading_score"]
        lines.append(f"  reading: {r['right']} of {r['fields']} fields right ({r['rate']})")
    lines.append(f"  quote checks {res['quote_checks']['made']}, failed {res['quote_checks']['failed']}; "
                 f"model calls {c['calls']}, {c['input_tokens']:,} in, {c['output_tokens']:,} out, ${c['cost_usd']:.4f}"
                 f"{' (estimated, nothing sent)' if c.get('estimated') else ''}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tri", description="Three-way match. Pays and approves nothing.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("match")
    a.add_argument("folder")
    a.add_argument("--out")
    a.add_argument("--reader", default="model", choices=["model", "off"])
    for p in (a, sub.add_parser("eval")):
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--model")
        p.add_argument("--effort")
    e = sub.choices["eval"]
    e.add_argument("--set", required=True)
    e.add_argument("--reader", default="key", choices=["model", "key", "off", "saved"])
    e.add_argument("--out")
    b = sub.add_parser("baseline")
    b.add_argument("--set", required=True)
    r = sub.add_parser("rescore")
    r.add_argument("run")
    t = sub.add_parser("trace")
    t.add_argument("run")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8785)
    args = ap.parse_args(argv)

    if args.cmd == "match":
        try:
            data = ingest.load_set(args.folder)
        except ingest.FolderError as e:
            print(e, file=sys.stderr)
            raise SystemExit(2)
        m = Model(args.model or DEFAULT_MODEL, args.effort or DEFAULT_EFFORT, args.dry_run) if args.reader == "model" else None
        out = args.out or os.path.join(os.getcwd(), "tri-out")
        os.makedirs(out, exist_ok=True)
        tr = trace.Trace(os.path.join(out, "trace.jsonl"))
        res, _ = pipeline.run(args.folder, args.reader, model=m, trace=tr, data=data)
        tr.close()
        report.write(out, res)
        print(summary(res))
        print(f"Written to {out}: report.md, exceptions.csv, result.json, trace.jsonl")
    elif args.cmd == "eval":
        res, out = run_eval(args.set, args.reader, args.model, args.effort, args.dry_run, args.out)
        print(summary(res))
        print(f"Run folder: {os.path.relpath(out, ROOT)}")
    elif args.cmd == "baseline":
        key = pipeline.load_key(ROOT, args.set)
        data = ingest.load_set(os.path.join(ROOT, "data", "sets", args.set))
        print(json.dumps(score.baseline_b1(data, key, data["csv_docs"]), indent=1))
    elif args.cmd == "rescore":
        res = _read_json(os.path.join(args.run, "result.json"))
        key = pipeline.load_key(ROOT, res["set"])
        res["score"] = score.score(res, key)
        if res["readings"]:
            res["reading_score"] = score.reading_score(res["readings"], key)
        print(summary(res))
    elif args.cmd == "trace":
        print(trace.show(os.path.join(args.run, "trace.jsonl")))
    elif args.cmd == "serve":
        from . import server
        server.serve(args.port)


if __name__ == "__main__":
    main(sys.argv[1:])
