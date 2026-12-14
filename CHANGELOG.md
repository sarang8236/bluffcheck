## 1.0.2 — Windows compatibility

- Normalize temporary project paths for coverage and verified test repair.
- Preserve Git system line-ending settings during repository inspection.
- Use explicit UTF-8 for test source and subprocess output.
- Add regression coverage for path aliases and Git CRLF handling.

## 1.0.1 — redesigned UI maintenance

- Keep the supplied light/indigo interface, dark theme and logo; correct font registration, CSS overrides, contrast and responsive constraints.
- Regenerate the release manifest, add full font license text and update package/version metadata.
- Guard against stale Git inspection responses, invalid Arena manifests, form resets, overlapping notifications and malformed report data.
- Reject ambiguous local request headers, disable CDN-dependent interactive API docs and keep the raw local schema.
- Preserve all engine behavior, examples and existing dependencies. Fix Mirror package metadata copying. Add targeted regression and optional browser tests.

# Changelog

## 0.3.0 — Customer experience beta

- Redesigned customer onboarding, visual hierarchy, color palette, panels and navigation.
- Removed developer sample selection buttons from the application. Fixtures remain for internal regression testing.
- Added read-only project inspection and scope checks, standard analysis presets and advanced settings.
- Added project cards with reruns, file-level findings and matching-configuration comparisons.
- Added Windows setup/start scripts and optional `web --open` CLI switch.
- Preserved local storage, original mutation engine, scoring and export formats. New reports include local project paths and configuration metadata.
- GitHub integration, hosted execution, and AI-generated repair are intentionally deferred.

# BluffCheck changelog

## 0.2.0 — UI and engine reliability release

- Refreshed dark and light visual system, original bug/checkmark brand mark, score ring, evidence summary, status indicators and responsive layouts.
- Searchable/sortable history, command palette (Ctrl/Cmd+K), bundled sample selection, stage-by-stage progress, and one-click survivor review.
- Web exports in JSON, CSV and HTML; resume monitoring an active job after browser refresh.
- JUnit-based classification: fixture/collection failures and changed test identities or skip states are not treated as clean survivors. Baselines with no passing tests are rejected.
- AST support for annotated assignment values, match case bodies/guards, f-string expressions, identity and membership comparisons. Skip literal f-string segments and match patterns.
- Safer Unicode offsets, pruned directory traversal, bounded snapshots, symlink/junction exclusion, detection of baseline imports from the original project, more conservative coverage shortcuts, best-effort Windows process tree cleanup.
- Existing JSON history is compatible and stays in the same local directory. Original logo artwork and earlier visual concepts are included. Concepts are not screenshots of the working application.

## 0.1.0 — Initial local MVP

Initial working Python mutation engine, CLI, API, local dashboard and exports.

## 0.4.0 — Engineering Intelligence
- Added five local engineering lab tools: Playground, Mirror, Benchmark, Flaky Detector, X-Ray Lite.
- Added source snapshots and line-level mutation heatmap, operator distributions and specific rule-based recommendations.
- Added PDF export to web and CLI; sampled peak RSS and comparable worker speedups; JSON export for benchmark and repeated-test sessions.
- Added consent-gated cancellable lab jobs and separate polling channel. Original mutation score policy unchanged.
- Added seven backend tests and 14 UI logic assertions. GitHub integration deferred.

## UI redesign ("Proof sheet")

- Replaced the four stacked stylesheet layers with one design system (`web/style.css`).
- Self-hosted Anybody (display), IBM Plex Sans and IBM Plex Mono; no CDN requests.
- New page header, first-run hero and nav markup; analysis, API and lab logic unchanged.

## 0.6.0 — Connected Developer
- Retained the supplied Proof Sheet design; it was treated as v0.5.0 even though its original package metadata read v0.4.0.
- Added local Git metadata and merge-base changed-file analysis, optional read-only GitHub CLI PR listing, Git & CI UI and downloadable pull-request workflow configuration.
- Expanded CI to Windows/Linux, frontend assertions and real mutation smoke gate. Added conservative quality gate summary and report provenance.
- Added manifest-checked backup-first in-place source upgrade and rollback, retaining virtual environments and Git history. No new Python runtime dependencies.

## 0.7.0 — Advanced Intelligence
- Bounded AST-guided counterexample search for selected surviving mutants.
- Strict full-suite before/after verification; additive pytest and Git patch downloads.
- Local job progress, cancellation and evidence export in the Proof Sheet interface.
- Refreshed yellow beetle branding; no new Python dependencies.
- Added repair demo, automated regression tests and optional browser smoke test.

## 0.8.0 — Turbo Engine
- Optional coverage-context-based priority ordering, per-group baseline validation, first-failure execution and conservative fallback. Standard mode unchanged and mandatory for gates.
- Opt-in bounded exact-snapshot result cache with fresh baseline, content fingerprints, atomic writes and unresolved-result exclusions.
- Turbo comparison lab, observed test detection matrix, greedy Set Cover suggestions and equivalent mutant review.
- Six new trusted example projects, reproduction script, CLI/API/UI support and regression tests. Proof Sheet design, logo, existing features and upgrade flow preserved; no new runtime dependencies.

## 0.9.1 — AI Arena

- Controlled two-to-five-suite comparisons, shared immutable source and mutation plan, Standard-only execution and explicit rank eligibility.
- Manual import, standardized prompt, optional local Ollama generation with review-first default and explicit execution consent.
- Per-mutant matrix, repeated execution consistency checks, timing/token/cost evidence, JSON/CSV exports, replay manifests, six authored examples, CLI/API/UI integration.
- Preserved Proof Sheet design, existing engine, Turbo, AutoFix and Git workflow; no new Python runtime packages.


## 1.0.0 — Release hardening

- Strict loopback Host and Origin validation, cross-site API blocking, request body cap and dashboard CSP.
- Atomic validated report storage, safer CSV exports, graceful malformed-history handling and bounded completed-job memory.
- Conservative detection of changed test identities; old Turbo cache schema invalidated.
- Existing visual identity and feature set preserved. More runnable examples and release acceptance documentation.
- No public untrusted-code execution support.
