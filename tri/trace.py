"""Step 7: the run trace. One JSON line per step, written as the run goes, so a failed run still leaves its trace."""
import json
import time


class Trace:
    def __init__(self, path=None):
        self.path = path
        self.rows = []
        self.t0 = time.perf_counter()
        self._f = open(path, "w") if path else None

    def __call__(self, **kw):
        kw = {"ms": round((time.perf_counter() - self.t0) * 1000, 1), **kw}
        self.rows.append(kw)
        if self._f:
            self._f.write(json.dumps(kw, default=str) + "\n")
            self._f.flush()

    def close(self):
        if self._f:
            self._f.close()


def show(path):
    """Plain lines a person can read."""
    out = []
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            step = r.pop("step", "?")
            ms = r.pop("ms", 0)
            rest = ", ".join(f"{k}={v}" for k, v in r.items() if k not in ("checks",))
            if "checks" in r:
                bad = [c for c in r["checks"] if not c["ok"]]
                rest += f", checks {len(r['checks']) - len(bad)} passed, {len(bad)} failed"
                rest += "".join(f"\n      failed: {c['where']} {c['field']}: {c['why']}" for c in bad)
            out.append(f"{ms:>9.1f} ms  {step:<20} {rest}")
    return "\n".join(out)
