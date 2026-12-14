# Browser smoke test

Start a local server from the repository root, preferably with an isolated BLUFFCHECK_HISTORY directory. Install Playwright with `python -m pip install playwright` and `python -m playwright install chromium`, then run `python scripts/browser_smoke.py`. Optional CHROMIUM_PATH selects a browser executable. This release's attempt returned ERR_BLOCKED_BY_ADMINISTRATOR during localhost navigation. Node rendering logic is independently checked with `node scripts/ui_logic_test.cjs`. These checks are not a substitute for a successful browser end-to-end run.

## Arena browser smoke

With the local server running, execute `python scripts/browser_arena_smoke.py`. It loads the real built-in eligibility challenge, verifies the results, downloads JSON and checks that replay requires fresh consent. The optional browser script is not a runtime dependency. `node scripts/arena_ui_test.cjs` exercises rendering logic, not browser interactions.


## 1.0.0 acceptance

Run the existing `browser_smoke.py`, `browser_labs_smoke.py`, `browser_git_smoke.py`, `browser_repair_smoke.py`, `browser_turbo_smoke.py` and `browser_arena_smoke.py` against a clean local server, preferably with a separate history directory. Confirm navigation, download links, both themes, 390px and desktop widths, keyboard navigation and browser console errors. Repeat on Windows using Python 3.12. Linux TestClient and CLI tests are not a substitute. The release attempt reached the running loopback server process but Chromium returned `ERR_BLOCKED_BY_ADMINISTRATOR` at navigation.

## 1.0.1 redesign acceptance

On a running local server, execute `python scripts/browser_redesign_smoke.py` after installing Playwright and Chromium. It covers 19 routes at 1440, 768, 390 and 320 pixels in both themes, checks horizontal overflow, Inter loading, the mobile drawer and page errors. Also run all feature-specific smoke scripts; the new script is not a replacement. Linux Chromium still returned `ERR_BLOCKED_BY_ADMINISTRATOR`, so no visual success is claimed.
