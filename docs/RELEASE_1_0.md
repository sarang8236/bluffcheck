# Release 1.0.0 — local edition acceptance record

## Scope

Refinement of the actual 0.9.1 release. No extra feature or new runtime dependency. Existing source analysis, history, Engineering Lab, Git, AutoFix, Turbo and Arena remain present. The Proof Sheet visual identity and logo are unchanged; focus states, disabled controls, small-screen notifications and help text are refined.

## Measured validation

- Python 3.13.5 on Linux: **92 passed in 185.25 seconds**, including the 81 existing tests and 11 new hardening tests. See `measured/v100-verification.txt`.
- Six Node UI suites: 76 logic assertions passed. All dashboard JavaScript syntax checks passed. These are not browser end-to-end tests.
- Nine deterministic new scenarios executed successfully; see `measured/v100-examples.json`. The additional random flaky example is deliberately nondeterministic; the existing regression suite tests controlled flakiness.
- Actual HTTP server served the dashboard, health endpoint, application JavaScript and OpenAPI schema with status 200. API TestClient tests include real analysis and lab jobs.
- Python wheel built and verified for version and bundled assets. No dependency installation was needed here. The exact package versions present during Linux testing are recorded in `measured/tested-dependencies-linux-py313.txt`. This file is evidence, not a validated lock for Windows or other platforms.

## Before GitHub publishing

1. Upgrade the permanent installation using `UPGRADE.md`. Back up your edits and keep the original `.venv`.
2. Verify version 1.0.0 and run the complete pytest suite on Windows with Python 3.12. Use the existing dev dependency command if needed.
3. Run the UI feature matrix in `../examples/release/README.md`; execute the browser checks in `BROWSER_TEST.md` and inspect the console. Test both themes, keyboard focus, mobile layout and exports.
4. Review `.gitignore`, staged files and reports for secrets and private source. Publish only the project and sanitized bundled evidence. Use GitHub Actions on Windows and Linux and verify the live workflow results. Optionally validate Ollama only with a reviewed local model.
5. If a test fails, capture the exact error and fix it before tagging. A test pass does not prove zero defects.

## Hosting boundary

This version is the trusted-local Community Edition. Do not bind the Python execution API to a public network or publish it through a reverse proxy/tunnel. Arbitrary Python code runs with the local user's permissions. Local request protections are not isolation. No independent security audit, Windows execution, Docker execution, live GitHub Actions or live Ollama verification has been completed here. Chromium blocked localhost navigation (`ERR_BLOCKED_BY_ADMINISTRATOR`).

For a publicly accessible portfolio link, publish a static, read-only project showcase with screenshots, prerecorded example evidence, documentation and a link to the downloadable local release. Clearly label any prerecorded data. Do not connect the public page to this local execution API. A fully interactive public execution service requires a separately designed and reviewed isolation architecture, which is outside this release.

After local acceptance: publish repository, verify CI, publish the safe portfolio page, and then prepare the project report and presentation using actual final screenshots and measured data.
