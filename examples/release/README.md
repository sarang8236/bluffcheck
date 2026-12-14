# BluffCheck 1.0.0 — acceptance examples

All projects here are small, human-authored, trusted local demonstration code. Run each separately; never run the whole `examples` folder as one pytest suite. Some are deliberately broken. Keep the originals and use disposable copies for applying AutoFix or changing Git files.

## New cases

| Project (relative to installation) | Expected observation |
|---|---|
| `examples/release/warehouse` | Multi-module import graph, missed comparison boundary, heatmap and recommendations. |
| `examples/release/duplicate_detection` | All two mutations detected; duplicate test detection signatures. |
| `examples/release/identity_drift` | Some parameterized test identities change during mutation; unresolved rather than a fake successful kill. |
| `examples/release/fixture_error` | Mutation changes fixture setup; execution errors, no eligible score. |
| `examples/release/no_mutations` | Passing baseline but zero supported mutations; score unavailable. |
| `examples/release/unicode_boundary` | Unicode names and f-string arithmetic; actual mutation evidence. |
| `examples/release/broken_baseline` | Deliberately incorrect assertion; baseline fails, no score. |
| `examples/release/flaky_coin` | Intentionally random pass/fail. Use Flaky Test Detector (15 repetitions). Variation is likely, not guaranteed. Do not use it for stable scoring. |
| `examples/arena/07_shipping.json` | Imported basic vs boundary test suites; compare the same mutations. |
| `examples/arena/08_sign.json` | Positive/zero/negative boundary comparison. |

For deterministic cases run from the project root with the installed environment:

```cmd
.venv\Scripts\python.exe scripts\verify_release_examples.py
```

The script runs real analyses and writes results to `docs/measured/v100-examples.json`. It does not use paid APIs. It excludes the intentionally random flaky example; the regression suite contains a deterministic flaky-detector test.

## Feature-by-feature manual acceptance

| Existing feature | Example and steps | Acceptance condition |
|---|---|---|
| New analysis, project inspection | Inspect `examples/release/warehouse`, confirm trust and analyze | Source/test files discovered; completed report |
| Projects, history, comparison | Rerun warehouse unchanged, then inspect previous run | Both reports accessible; same-setting comparison |
| Mutation explorer, findings | Warehouse | Open a surviving comparison mutant and inspect expressions |
| Heatmap and operator analytics | Warehouse and unicode_boundary | Source line selection, operator counts and recommendation text |
| JSON, CSV, HTML, PDF | Export warehouse result | All four files open; compare counts, note report privacy |
| Mirror | Engineering Lab → Mirror | Real contract suite executes; no fabricated 100% score |
| Playground | Source `def f(n): return n >= 5` and tests `from solution import f` / `def test_f(): assert f(9) is True` | Baseline passes; boundary gap visible |
| Performance Lab | Warehouse, cap 2 mutants | Three worker trials; speedup only if outcomes agree |
| Flaky test detector | flaky_coin, 15 repeats | Observed pass/fail mixture flagged if present; otherwise inconclusive |
| X-Ray Lite | Warehouse | `orders.py` imports `stock.py`; no source execution |
| Git inspection and changed-file analysis | Copy warehouse outside app, `git init -b main`, commit all, add a comment to `stock.py`, compare against HEAD | Only modified source file targeted, whole suite still runs |
| CI quality gate | Strong vs identity_drift | Strong passes at threshold 100; unresolved identity drift fails even at threshold 0 |
| Zero & AutoFix | `examples/repair_demo`; choose surviving `>=` comparison | Finds boundary 18 and verifies an additive test; review patch before applying |
| Turbo/cache | `examples/turbo/shipping`; repeat same configuration | Warm cache hits; edit a copied input file and rerun to invalidate |
| Order fallback | `examples/turbo/order_sensitive` | Reordered baseline inconsistency triggers fallback |
| Waste Detector/Set Cover | duplicate_detection Standard report | Duplicate signatures and review candidates; never delete automatically |
| Equivalence review | Standard report with surviving mutants | Conservative syntactic review; not proof of equivalence |
| Arena | Import `07_shipping.json`, `08_sign.json`, `05_invalid_suite.json`, `06_timeout.json` | Fair selected plan, boundary suite improvement, invalid/unresolved suites unranked |
| Local Ollama | Optional: installed local model, explicit consent, review generated tests | Generation reviewed; no automatic execution without separate consent |
| Upgrade and rollback | Use a disposable copy of prior installation | Preserve environment, user files and Git history |

For browser, Windows, live GitHub and optional live Ollama validation, see `docs/RELEASE_1_0.md` and `docs/BROWSER_TEST.md`.
