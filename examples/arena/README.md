# Six Arena challenge manifests

These are **human-authored example test suites**, not AI-generated output or vendor benchmarks. Import a JSON file in AI Arena, inspect the code and confirm local execution. Each is self-contained and uses the same module across its competing suites. Alternatively run `bluffcheck arena examples/arena/01_eligibility.json --trust-project`.

| Manifest | What it demonstrates |
|---|---|
| 01_eligibility.json | Boundary checks versus a happy-path test |
| 02_arithmetic.json | Operand/constant mutation detection |
| 03_boolean.json | Truth-table coverage versus a positive-only test |
| 04_unicode.json | Unicode identifiers, match-case and f-strings |
| 05_invalid_suite.json | Baseline failure and all-skipped suites do not get ranks |
| 06_timeout.json | Timed-out mutants make a suite unrankable even if its ordinary score looks high |

`06_timeout` has deliberately nonterminating mutations. Keep the timeout finite; if the baseline exceeds five seconds on your PC, increase it. All execution is trusted-local and not sandboxed. `python scripts/verify_arena_examples.py` runs the bundled challenges and writes measured summaries to `docs/measured/arena-examples.json`; it overwrites that measured file. Timings and classifications can differ across environments.
