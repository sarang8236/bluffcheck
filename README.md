<div align="center">
  <img src="bluffcheck/web/brand-mark.png" alt="BluffCheck logo" width="96">
  <h1>BluffCheck</h1>
  <p><strong>Don't trust tests. Test the tests.</strong></p>
  <p>Local-first mutation testing for Python and pytest.</p>
</div>

![Version](https://img.shields.io/badge/version-1.0.2-6366f1)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![License](https://img.shields.io/badge/license-MIT-green)
[![CI](https://github.com/sarang8236/bluffcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/sarang8236/bluffcheck/actions/workflows/ci.yml)

## Why BluffCheck?

A passing test suite is not necessarily a good test suite. Even 100% statement coverage can miss incorrect calculations or boundary conditions.

BluffCheck makes small changes to Python source code, runs the existing tests against each change and shows which changes went undetected. The original project stays untouched by the mutation engine; execution happens in temporary copies.

## Quick start

Use Python 3.12 for the recommended setup. Install Git if cloning the repository.

```sh
git clone https://github.com/sarang8236/bluffcheck.git
cd bluffcheck
```

**Windows:** double-click `Setup BluffCheck.cmd`, then `Start BluffCheck.cmd`.

**Linux/macOS:**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
bluffcheck web --open
```

Open <http://127.0.0.1:8765/>. Select New Analysis and enter a trusted local Python project folder. Install that project's dependencies in the same Python environment first.

## Try it with the examples

```sh
bluffcheck run examples/weak --trust-project
bluffcheck run examples/strong --trust-project
```

Both examples contain the same calculator source. Only the tests differ.

| Test suite | Coverage | Killed | Survived | Mutation score |
| --- | ---: | ---: | ---: | ---: |
| Weak | 100% | 2 | 4 | 33.33% |
| Strong | 100% | 6 | 0 | 100% |

These are recorded results from the bundled examples, not a general performance claim. See [measured evidence](docs/measured/) and [scoring rules](docs/SCORING.md).

## Features

| Tool | Purpose |
| --- | --- |
| Mutation analysis | AST mutations, pytest execution, coverage and missed changes |
| Engineering Lab | Source heatmap, dependency graph, playground, self-analysis, flaky checks and benchmarks |
| Zero & AutoFix | Search for counterexamples and verify proposed pytest assertions |
| Turbo | Optional test prioritization, snapshot caching and performance comparison |
| Waste Detector | Review redundant detection patterns using greedy Set Cover |
| Git & CI | Changed-file analysis, GitHub CLI integration and quality gates |
| AI Arena | Compare 2–5 test suites against a fixed mutation plan, with optional local Ollama generation |
| Reports | Local history and JSON, CSV, HTML and PDF exports |

## How it works

```mermaid
flowchart TD
    A[Trusted Python project] --> B[Baseline pytest and coverage]
    B --> C[AST mutation plan]
    C --> D[Temporary project copies]
    D --> E[Execute tests per mutant]
    E --> F[Classify outcomes]
    F --> G[Reports and dashboard]
```

The score is killed / (killed + survived + not covered). Invalid mutations, timeouts and execution errors are reported separately. An incomplete result is not proof of test quality. A 100% score does not prove correctness.

## Development

```sh
python -m pip install -e '.[dev]'
python -m pytest -q
python scripts/verify_release_examples.py
node scripts/redesign_ui_test.cjs
```

The Windows CMD equivalent of the installation command uses double quotes around `.[dev]`. Node.js is only needed for frontend development checks.

The v1.0.1 release recorded 103 passing Python tests, 90 frontend logic assertions and nine deterministic release scenarios in its Linux verification environment. See the [verification log](docs/measured/v101-verification.txt). GitHub Actions runs the regression suite on Windows and Ubuntu; its badge reflects actual CI status. See [Windows compatibility notes](docs/WINDOWS_COMPAT.md) for the 1.0.2 patch.

## Project layout

```text
bluffcheck/     Python engine, API, CLI and web assets
examples/       Sample projects and Arena manifests
tests/          Python regression tests
scripts/        Verification, browser checks and upgrade tools
docs/           Technical guides and measured examples
```

Read the [architecture](ARCHITECTURE.md), [example guide](examples/release/README.md), [upgrade guide](UPGRADE.md) and [known limitations](KNOWN_LIMITATIONS.md) for more detail.

## Security and limitations

BluffCheck executes Python tests with local OS permissions. It is not a security sandbox. Only analyze reviewed, trusted projects and test suites. Keep the dashboard bound to loopback; do not expose the execution API publicly. Reports may contain source code, test logs and local paths. Review them before sharing.

The current engine focuses on Python/pytest. Live Ollama inference, large-repository scalability and independent security auditing remain areas for further validation. See [security policy](SECURITY.md).

## License

[MIT](LICENSE). Bundled font licenses are in [FONT_LICENSES.txt](bluffcheck/web/FONT_LICENSES.txt).
