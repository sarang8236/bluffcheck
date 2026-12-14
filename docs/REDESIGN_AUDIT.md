# BluffCheck v1.0.1 — redesign audit

Scope: the supplied `BluffCheck_UI_Redesign.zip`, compared file by file with the previous v1.0.0 release. The light/indigo visual identity, logo, routes, example projects and original functionality are retained. This is a maintenance release, not a feature expansion. No runtime dependency was added.

## Findings and repairs

| Priority | Finding | Repair |
|---|---|---|
| Release blocker | Eight tracked files did not match the uploaded release manifest; two added documents were not included. | Regenerated the manifest to include all release files. Validate both original and redesigned v1.0.0 upgrade and rollback. |
| High (correctness) | Git inspection could finish after the user edited the repository/scope and repopulate the stale selection. | Invalidate pending inspection IDs on field edits; discard detached or stale responses. |
| High (correctness) | Arena manifest omissions inherited the previous experiment settings, and invalid kinds/settings could silently be coerced. | Validate schema, type/range and cost fields before changing the draft; apply explicit defaults. Discard detached file reads. |
| Medium | Loading saved analyses or completion of a lab could recreate an unrelated active form; new results could unexpectedly replace a report being reviewed. | Limit background rendering and preserve selected evidence while working in another workspace. |
| Medium | Report storage accepted non-finite numeric values and malformed records could break history rendering or JSON responses. | Reject invalid report shapes, invalid percentages, non-finite fields and counts; keep malformed records out of history. Reject non-finite JSON writes. |
| Medium (security hardening) | Local request guards did not explicitly reject duplicate Host, Origin or write-authorization headers. | Require unambiguous headers. Existing loopback, origin, consent, payload and CSP controls remain. |
| Medium (privacy) | Interactive developer documentation had a CSP exception and could load external CDN assets. | Disable `/docs` and `/redoc`; retain `/openapi.json` locally with normal security headers. |
| Medium (design) | Inter binary was registered as Anybody; CSS requested a different family. | Register Inter with its actual weight axis. Retain the legacy `anybody.woff2` asset path so older clients and updater do not need a file deletion. Include complete OFL notice. |
| Medium (design) | Legacy styles in the modules could win the CSS cascade; `--border` was undefined; primary-button contrast and some old hero/diff/graph styling needed attention. | Load a small final refinement stylesheet after all modules, define border token, dark/light controls, stamp styling and semantic colors. |
| Medium (layout) | Fixed-width and intrinsic-size content could overflow narrow grid cards. The mobile drawer lacked an internal close control. | Add min-width and overflow constraints, wrap long paths, responsive single-column rules and an accessible drawer-close control with background inertness and focus restoration. |
| Low | Theme storage errors and invalid values could interrupt boot; old toast timers could hide later messages. | Safe storage fallback, validated theme state, aria-pressed, single toast timer. |
| Low (release hygiene) | Font license file had attribution links only, and local backup/security artifacts were not comprehensively ignored. | Include full OFL license, update .gitignore and version metadata, and add regression checks to CI. |

During the first full audit run, the new version metadata import exposed a Mirror self-test dependency on an empty temporary `__init__.py`. The audit fixed this by copying the actual package initialization file into Mirror's temporary project. The original focused Mirror test passed when rerun. The corrected full suite passed all 103 tests (184.24 seconds). The 11 new tests cover local headers, static assets, malformed reports and finite JSON storage; the separate 14 new Node assertions cover frontend state and imports.

## Testing scope

See `measured/v101-verification.txt`, `measured/v101-environment.txt` and `measured/v101-examples.json`. Python and Node checks are actual executed tests; the CSS syntax check is static, not a rendering test. The archived submission's original test report is historical. The test suite verifies selected behavior and cannot establish zero defects.

## Remaining release gates

- Real browser visual and functional acceptance: Chromium navigation was blocked by administrator policy in the development environment. Run `scripts/browser_redesign_smoke.py` and the feature-specific smoke scripts on the intended Windows/Python 3.12 system. Check both themes, mobile/desktop layouts, keyboard focus, console errors, downloads, long paths and all features with genuine sample reports. See `BROWSER_TEST.md`.
- Windows setup/update, GitHub Actions and live GitHub PR/Ollama workflows need real target-environment validation. Ollama is optional.
- No independent penetration test or comprehensive dependency vulnerability/advisory scan. Before publishing, scan installed dependencies and review staged files for credentials, private reports and personal paths. The simple credential-pattern search found only intentional test fixtures; it is not a guarantee that no secrets exist.
- Arbitrary Python execution is not sandboxed. Never expose this backend to the Internet or publish it through a tunnel. The portfolio can be a static, clearly labeled showcase with sanitized example evidence and downloads. Do not promise live arbitrary code execution for free hosting.

## Upgrade

Use the existing `scripts/upgrade.py` with the new archive extracted outside the permanent installation, and rerun setup in the original folder. The updater verifies file integrity, not publisher authenticity. Back up user edits. It preserves `.venv`, `.git` and unknown files, and creates a sibling rollback backup. Stop the server first. See `../UPGRADE.md`.
