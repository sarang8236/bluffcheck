# Six Turbo example projects

Analyze each folder separately from New analysis, or run the command from the BluffCheck root. These are small, deterministic teaching projects except the deliberately order-sensitive example. They use only Python and pytest.

| Folder | What it demonstrates | Recommended tool |
|---|---|---|
| `billing` | Duplicate tests and overlapping kill sets | Standard analysis → Turbo engine → Review selected report |
| `eligibility` | Missed comparison boundary | Standard analysis → Zero & AutoFix |
| `inventory` | Uncovered restocking function | Standard analysis → Heatmap |
| `unicode` | Unicode identifiers, match/case, f-strings | Standard analysis or Turbo comparison |
| `shipping` | Slow unrelated test, prioritization, warm cache | Turbo engine → Run comparison (5–10 mutants) |
| `order_sensitive` | Deliberately order-dependent suite | Turbo engine comparison; inspect rejected priority groups |

```cmd
bluffcheck run examples/turbo/billing --trust-project
bluffcheck run examples/turbo/eligibility --trust-project
bluffcheck run examples/turbo/inventory --trust-project
bluffcheck run examples/turbo/unicode --trust-project
bluffcheck turbo-lab examples/turbo/shipping --trust-project --max-mutants 5
bluffcheck turbo-lab examples/turbo/order_sensitive --trust-project --max-mutants 5
```

For cache reuse, run the same command twice with `--turbo --reuse-cache` on a deterministic project. Edit the source or a test and run again to observe invalidation. Do not use cached evidence for a quality gate. Run `python scripts/verify_turbo_examples.py --output results.json` to reproduce all standard scores and the shipping benchmark. Measured examples from the release build are in `docs/measured/v08-turbo-examples.json`.
