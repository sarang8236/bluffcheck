# Implementation plan and acceptance

1. Foundation: installable package, documented commands, architecture, design system. Implemented.
2. Mutation engine: deterministic plans, real pytest runs, baseline failure handling, transparent score, independent copies, tests. Implemented for supported Python expressions.
3. CLI: run, report, history, web, limits, CI gates. Implemented; configuration file and benchmark command deferred.
4. Local web MVP: real job API, progress, cancellation, dashboard, explorer, history, JSON export. Implemented; browser E2E not verified in build environment.
5. GitHub integration: local CI gate exists; GitHub App/webhooks and changed-code analysis deferred.
6. AI intelligence: deferred. Add opt-in provider interfaces and execution-verified repairs after reliable project compatibility.
7. Commercial features: deferred. Validate demand before billing and multi-user tenancy.
8. Production: deferred. Security audit and isolation, load tests, accessibility audit, deployment, operational monitoring.

Acceptance for this archive: real weak and strong examples, baseline failure, uncovered handling, source unchanged for examples, score and exports, actual API job, local access guards, syntax checks and packaged source.

## 0.2 release checkpoint

UI refinement and targeted engine reliability improvements implemented; 33 pytest tests and Node syntax validation passed. Browser smoke test remains outstanding due to administrator policy. Next: validate the actual Windows interface, pilot with larger trusted Python projects, improve repeatability and incremental execution, then prioritize verified test repair and GitHub integration. Production execution must remain gated on a separate security review.

## v0.6 connected developer
Implemented local Git inspection, changed-file scoping, optional gh PR metadata, gate/summary, workflow generator and CI, backup-first local upgrade, tests and documentation. Next: validate GitHub-hosted runs and Windows/browser interactions; then consider execution-verified repair and counterexample discovery.

## v0.8 checkpoint
Implemented optional Turbo, cached outcome provenance, controlled benchmark, test detection matrix and equivalence review. Full release verification and measured example evidence recorded in `docs/measured/`. Next: AI Arena (optional provider adapters and controlled evaluation), then release hardening and browser/Windows validation.

## v0.9.1 checkpoint

AI Arena imported suites, optional local generation, controlled repeated trials, fixed plan and ranking, reproducibility exports, UI and examples are implemented. Next: actual Windows/browser verification, live optional local model validation, broader project compatibility and production hardening. Do not mark hosted code execution secure.

## 1.0.0 release checkpoint

Release hardening and regression validation complete in the available Linux environment. Windows and real browser acceptance are required before calling the release fully verified. GitHub publication, safe static hosting, final project report and slides are subsequent user-approved steps. No additional feature expansion planned for this milestone.
