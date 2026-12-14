# Historical redesign submission report

This is the report included in the original submitted ZIP, not a new verification of v1.0.1. See [redesign audit](docs/REDESIGN_AUDIT.md) for current results.

# Regression test report

Environment: Linux, Python 3.12 virtualenv, Node. No browser was installed, so nothing was run in a browser.

| Check | Original | Redesigned | Method | Status |
|---|---|---|---|---|
| Python test suite (`pytest`, 92 tests: engine, API, upload/inspection, reports, arena, turbo, repair, git, labs, upgrade, release) | 92 passed | 92 passed | Executed on a pristine copy and on the redesigned project | **Pass** |
| Frontend logic tests (`ui_logic_test`, `git_ui_test`, `lab_ui_test`, `arena_ui_test`, `repair_ui_test`, `turbo_ui_test`) | ok | ok | Executed with Node | **Pass** |
| Backend, tests, examples, configs, docs, `index.html`, all other JS | n/a | Byte-identical to original | `diff -rq` against the original extract | **Pass** |
| Files that differ | n/a | `style.css`, `arena.css`, `repair.css`, `turbo.css`, `app.js` (1 default), `anybody.woff2`, `FONT_LICENSES.txt`, plus 2 new docs | `diff -rq` | As intended |
| Rendering at desktop, tablet and mobile widths | n/a | not tested | No browser available | **Not tested** |
| Browser smoke scripts (`scripts/browser_*_smoke.py`) | not run | not run | Need Playwright browsers | **Not tested** |
| Upload, GitHub import, analysis run, report download through the UI | not run | not run | Covered only by the API tests above | **Not tested in UI** |
| Keyboard focus, contrast, reduced motion | n/a | by stylesheet review only | Code review | **Not tested** |

Pre-existing issues found: none. One pytest deprecation warning (starlette `httpx`) exists in both versions.
