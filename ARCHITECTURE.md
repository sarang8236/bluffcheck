# Architecture

```mermaid
flowchart TD
  Browser[Local browser] --> API[FastAPI loopback service]
  CLI[CLI] --> Engine[Mutation engine]
  API --> Job[Bounded local thread job]
  Job --> Engine
  Engine --> Baseline[Baseline pytest + coverage]
  Engine --> Plan[AST first-order mutation plan]
  Plan --> Copies[Temporary project copies]
  Copies --> Runner[Local pytest subprocesses]
  Runner --> Scores[Classification and scoring]
  Scores --> Reports[JSON reports on disk]
  Reports --> API
  Reports --> CLI
```

Modules: `engine.py` owns discovery, planning and execution; `reports.py` persistence and exports; `cli.py` user commands; `api.py` loopback job lifecycle; `web/` static frontend. Baseline and every mutant have independent copies of an initial snapshot. The score is computed from actual outcomes; reports retain all classifications. Job concurrency is one analysis at a time with up to eight local subprocess workers. A server restart interrupts active work; completed reports persist.

No database server is used in this release. The storage model is a local JSON document per analysis. A proposed future relational design appears in `docs/FUTURE_SCHEMA.md`; it is not a migration or implemented persistence layer.

0.2 adds a JUnit result alongside the baseline and per-mutant test executions, allowing conservative classification using test counts and identities. The browser supports history filtering and navigation, downloads in three formats and active job recovery. The engine limits each copied snapshot to 50,000 files or 512 MiB, excludes symlinks and (where Python supports it) junctions, and prunes generated directories during discovery. These measures are not security isolation.

## v0.4 engineering studio
`labs.py` contains local tooling, pure report analytics and bounded static graph. The API coordinates one normal analysis or one execution lab at a time. Lab jobs have separate status, cancellation and progress endpoints. Mirror copies the installed engine into a focused contract project. Playground creates two temporary files. Benchmark freezes the project before comparing worker counts; Flaky repeats in independent copies and reads JUnit case outcomes. `pdf_report.py` renders measured evidence via ReportLab. `web/labs.js` adds engineering pages without replacing the original SPA. JSON reports capture bounded source snapshots from the frozen analysis copy. No database changes or new external services.

## Connected developer extension (0.6)
`git_integration.py` executes bounded, argument-vector Git read commands and optional user-initiated gh PR listing. Local change selection intersects Git's merge-base diff/untracked paths with engine discovery. The existing engine takes an optional exact source-file set for mutation planning and coverage, preserving full-suite baseline and mutant execution. CLI/API store Git provenance and quality-gate results alongside the existing report. `git.js` adds the Proof Sheet Git & CI workspace. Workflow generation uses validated owner/repository, immutable engine commit, integer limits and known dependency presets; CI summary avoids source content. `scripts/upgrade.py` verifies manifest, backs up managed files, applies source-only updates, and supports guarded rollback.

## v0.7.0 Zero & AutoFix
`POST /api/v1/repairs` creates a cancellable lab job. `repair.py` validates evidence, snapshots source, rechecks baseline/mutant, performs differential probes in child interpreters and verifies a proposed regression test using fresh full-suite executions. Jobs are polled through `/api/v1/labs/jobs/{id}`. Verified patches and JSON evidence are downloaded by `web/repair.js`; no repair source write endpoint is provided.

## v0.8.0 Turbo engine
Optional engine path uses an internal pytest coverage-context plugin and stable priority partition, validates reordered baseline groups, and retains original-order fallback. `turbo.py` owns content fingerprinting, bounded local cache, experiment comparisons and evidence analysis. Turbo shares the lab job queue/API and cancellation; normal analysis history records mode metadata and cache provenance. The standard pipeline remains default. No infrastructure or new dependencies.

## v0.9.1 Arena

`arena.py` validates trusted single-module requests, computes a fixed AST plan and calls the existing Standard engine for each suite/trial on fresh temporary copies. The optional Ollama adapter uses a fixed loopback HTTP endpoint and review-first consent. Arena shares the existing exclusive lab job queue and cancellation endpoint, while its results stay separate from normal analysis history. `arena.js` renders measured evidence, CSV/JSON export and replay manifests. No cache is used in the Arena.

## 1.0.0 local hardening

The API guard validates exact loopback authorities and same-origin requests before processing; write bodies are bounded before JSON parsing. Dashboard CSP restricts scripts and network connections. Local reports use validated UUID names and atomic replacement. Memory retention of finished jobs is bounded at new job creation. Turbo cache schema changed because mutation classification was refined. These controls complement but do not replace the trusted-local execution boundary.
