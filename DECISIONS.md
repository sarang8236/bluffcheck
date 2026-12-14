# Architecture decisions

- ADR-001: Local trusted code only. Reject public multi-tenant execution until an independently reviewed sandbox is available.
- ADR-002: FastAPI + dependency-free HTML/CSS/JavaScript rather than Next.js/React for this first runnable release. Avoid frontend toolchain downloads and deliver a small local app. A React migration can happen when collaboration and routing complexity justify it.
- ADR-003: Atomic JSON report files rather than PostgreSQL/Redis/Celery. One local job at a time; no durable queue or cross-user data.
- ADR-004: Source-span AST replacements preserve surrounding text; parenthesized expressions preserve precedence in common cases. Compile-check every mutant. Equivalent detection is not attempted.
- ADR-005: Exclude timeouts and execution errors from eligible score, retain counts; include uncovered as undetected. Score gates fail on unresolved results or truncated plans.
- ADR-006: MIT license for the community package, an initial choice subject to founder review before publication. No publication or external deployment performed.

## 0.2 UI and reliability decisions
- Retain FastAPI and dependency-free browser assets rather than introducing a Node build. Keep API compatibility and local JSON history.
- The provided logo artwork says “buffcheck”; retain its bug/checkmark symbol as a sharpened crop and render the established product name “BluffCheck” as accessible text. Preserve the original artwork separately.
- Use factual score rings, per-run score bars and counts rather than decorative invented trends or timestamps. Design concepts in docs/design are references only.
- Prefer conservative JUnit classification over conflating test errors and assertion failures. Snapshot limits and Windows taskkill are safety conveniences, not a sandbox.

## 0.3 customer beta
Retain the tested engine and local JSON format; store resolved project path only in new local reports for reruns. Inspection never imports project code. Use user-controlled project paths and presets rather than demonstration shortcuts. No GitHub integration, authentication or cloud runner added. The brand remains BluffCheck, as in previous versions.

## v0.4
- Preserve the existing scoring policy; add JUnit case outcomes and bounded source snapshots, not a new engine architecture.
- Use a focused, function-filtered Mirror budget rather than claiming complete self-testing.
- Use static import-only X-Ray and deterministic recommendations rather than inventing dynamic edges or AI fixes.
- Sample aggregate RSS with psutil; mark non-comparable benchmark runs rather than displaying misleading speedups.
- Local JSON history remains the normal report store; benchmark/flaky results are session-scoped and exportable.

## v0.6 decisions
- Treat uploaded redesign as user v0.5, move metadata to v0.6; retain style.css and logo/assets. Extend via git.css.
- Local clone and gh CLI rather than storing OAuth tokens. No automatic repo writes; PR workflow/check is user-installed. Whole-file scoping, full suite, no optimistic incremental cache. Conservative gate rejects unresolved and capped runs.
- Source-only manifest updater rather than copying environments or online updater. Backup existing managed files, refuse rollback over subsequent edits, retain existing environment and history.

## v0.7.0: Bounded differential search
Use existing Python/pytest stack with separate trusted subprocesses rather than adding Hypothesis, Z3 or model APIs. Verify the regenerated mutant against the live source snapshot and require exactly one new failing test on the mutant before offering a patch. Avoid automatic edits or global score extrapolation.

## v0.8.0: Conservative Turbo feedback
Prefer a separately labeled opt-in execution mode over silently changing default classification. Reordering is validated on original suite groups and cached results are never required. No cross-edit reuse or automatically skipped relevant tests. Keep CI gates standard-only; compare outcomes, not just score. Greedy coverage review is observational, and equivalent mutant candidates do not alter score. No new dependencies or APIs.

## v0.9.1: Fair comparisons and review-first generation

Use a fixed standalone module, fixed selected plan, full standard test suite and equal resource settings. Do not rank incomplete or unstable results; report the ordinary engine score separately from the fixed-denominator Arena detection floor. Imported suite/model labels and costs are self-reported. Retain explicit consent and default to reviewing generated code rather than automatically executing it. Choose an optional fixed-loopback Ollama adapter instead of paid external APIs or model downloads. Record reproducibility evidence; defer whole-repo and multi-generation benchmarks.

## 1.0.0 refinement

Feature freeze. Keep the existing dependency ranges and record observed test environment versions rather than imposing an unverified cross-platform lock. Harden local requests and report handling without claiming a public sandbox. Preserve the existing Standard/Turbo workflows; reject newly introduced failing test identities and bump the cache schema. Use a static portfolio showcase for any future public link, not the execution API.
