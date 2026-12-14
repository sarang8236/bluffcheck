# BluffCheck 1.0.2 — Windows compatibility patch

First public CI run: Ubuntu and the mutation smoke gate passed; Windows passed 87 of 103 tests. This patch addresses temporary path aliases, UTF-8 and Git system line-ending configuration. Windows CI must verify the patch before tagging a release. See [compatibility notes](docs/WINDOWS_COMPAT.md).

## Historical 1.0.1 status

# BluffCheck 1.0.1 — redesigned release candidate

Verification: 103 Python tests, 90 frontend logic assertions and nine deterministic release scenarios passed. Full browser and Windows acceptance remain pending. Feature freeze remains in effect. This is a maintenance patch on the uploaded redesign. See [the current audit](docs/REDESIGN_AUDIT.md) for actual validation and open acceptance checks.

## Historical 1.0.0 status

# BluffCheck 1.0.0 — release candidate for trusted local use

Baseline: v0.9.1 AI Arena. Feature freeze: no new product features or runtime dependencies. All existing application sections, CLI entry points, example sets and branding retained.

- Hardening: validated loopback authority and origin; cross-site API blocking; request body limits; restrictive dashboard CSP; safer report IDs, CSV escaping and atomic report writes; corrupt-history handling; bounded finished-job memory; conservative test-identity classification and cache invalidation.
- Verification: 92 Python tests passed (81 prior plus 11 release hardening tests); 76 frontend logic assertions passed; all JavaScript syntax checks passed; nine deterministic new example scenarios verified; package wheel built; live local HTTP smoke passed. See docs/RELEASE_1_0.md and docs/measured/v100-verification.txt.
- Included: eight new example project folders (one intentionally flaky) and two new Arena manifests, plus feature-by-feature acceptance instructions. Historical examples remain intact.
- Remaining acceptance gates: Windows and complete browser testing, live GitHub Actions, optional live Ollama; no independent security audit. Trusted local execution only. Zero defects cannot be certified.
- Next: review and publish to GitHub, CI verification, safe read-only portfolio hosting, project report and presentation. Public arbitrary code execution is not supported.
