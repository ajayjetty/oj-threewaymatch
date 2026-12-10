# Status

**OJ ThreeWayMatch 0.1.0, 2026-12-10**

| Item | State |
|---|---|
| Built | Engine, CLI, local page on port 8785, scorer, B1 baseline, golden sets, all enterprise-standard docs |
| Free tests | 21 of 21 pass |
| Real-model test | PASSED on the held-out set: 16 of 16 mismatches, 0 false, values right 16 of 16, reading 0.984, $0.9078 in all (METRICS.md) |
| Hand test | Not done. Ajay's to do: `python -m tri serve`, open http://127.0.0.1:8785/, pick a set, press Match |
| Real invoices | Not tested |
| Repo | Private at ajayjetty/oj-threewaymatch. Public only on Ajay's yes |

**Open:**
- Fix the held-out key's Pinecrest PO line fields (a key fault found by the run; the result stands as scored).
- A fresh never-seen set for the final proof.
- Received and invoiced quantities kept across batches (docs/SCALING.md).
- A smaller model measured on the development set.

**Only Ajay decides:** making the repo public; any blog post about it.
