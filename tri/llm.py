# Adapted from OJ RAG (ajayjetty/oj-rag, MIT) ojrag/llm.py at commit 742496a, by way of OJ LoanPack.
"""The one place that calls Claude. Every model step goes through `Model.call`, which returns parsed JSON (the API's
structured outputs make it match the schema), and records tokens, cost and time in a Ledger.

Dry run: nothing is sent; input tokens are estimated as characters / 4, only for planning a paid run's cost. Real runs
record the exact counts the API returns.
"""
import json
import os
import time

# First-party prices, USD per million tokens (input, output), from the Anthropic model table cached 2026-11-03.
# Thinking tokens are billed as output.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

DEFAULT_MODEL = os.environ.get("TRI_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.environ.get("TRI_EFFORT", "medium")


class Ledger:
    def __init__(self):
        self.calls = []

    def add(self, **kw):
        self.calls.append(kw)
        return kw

    def totals(self):
        return {
            "calls": len(self.calls),
            "input_tokens": sum(c["input_tokens"] for c in self.calls),
            "output_tokens": sum(c["output_tokens"] for c in self.calls),
            "cost_usd": round(sum(c["cost_usd"] for c in self.calls), 6),
            "model_ms": round(sum(c["ms"] for c in self.calls), 1),
            "estimated": any(c.get("estimated") for c in self.calls),
        }


def _key_from_file():
    """Reads ANTHROPIC_API_KEY from the file named by TRI_KEY_FILE, so the key never sits on a command line or in the
    process environment. TRI_KEY_SUFFIX, when set, must equal the key's last characters. The key is never printed."""
    path = os.path.expanduser(os.environ["TRI_KEY_FILE"])
    key = None
    with open(path) as f:
        for line in f:
            if line.strip().startswith("ANTHROPIC_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
                break
    if not key:
        raise SystemExit(f"No ANTHROPIC_API_KEY line in {path}.")
    want = os.environ.get("TRI_KEY_SUFFIX")
    if want and not key.endswith(want):
        raise SystemExit(f"The key in {path} does not end with {want}; nothing was sent.")
    return key


class Model:
    def __init__(self, name=DEFAULT_MODEL, effort=DEFAULT_EFFORT, dry_run=False):
        self.name = name
        self.effort = effort
        self.dry_run = dry_run
        self._client = None
        if not dry_run:
            try:
                import anthropic
            except ImportError:
                raise SystemExit("Reading text documents needs the Anthropic SDK: pip install anthropic, then set ANTHROPIC_API_KEY. "
                                 "The key reader, model off, the scorer and --dry-run work without it.")
            self._client = anthropic.Anthropic(api_key=_key_from_file()) if os.environ.get("TRI_KEY_FILE") \
                else anthropic.Anthropic()

    def call(self, step, system, user, schema, ledger, max_tokens=16000):
        """Returns (parsed JSON or None, ledger entry). None means nothing usable came back; the entry says why."""
        if self.dry_run:
            est = (len(system) + len(user) + len(json.dumps(schema))) // 4
            return None, ledger.add(step=step, model=self.name, input_tokens=est, output_tokens=0, cost_usd=0.0,
                                    ms=0.0, estimated=True, stop_reason="dry_run")
        t = time.perf_counter()
        resp = self._client.messages.create(
            model=self.name,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        ms = (time.perf_counter() - t) * 1000
        pin, pout = PRICES.get(self.name, (0.0, 0.0))
        cost = resp.usage.input_tokens * pin / 1e6 + resp.usage.output_tokens * pout / 1e6
        entry = ledger.add(step=step, model=self.name, input_tokens=resp.usage.input_tokens,
                           output_tokens=resp.usage.output_tokens, cost_usd=cost, ms=ms, estimated=False,
                           stop_reason=resp.stop_reason, priced=self.name in PRICES)
        if resp.stop_reason in ("refusal", "max_tokens"):
            return None, entry
        text = next(b.text for b in resp.content if b.type == "text")
        return json.loads(text), entry
