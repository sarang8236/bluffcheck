# Known limitations — 1.0.0

The historical sections below describe prior releases; later additions supersede earlier missing-feature statements.

## 1.0.0 release boundary

- Zero defects cannot be guaranteed by a passing test suite. Full Windows, browser, live Ollama, live GitHub Actions and independent security validation remain separate acceptance gates.
- Trusted local projects only. Never expose the API to the Internet; headers and temporary copies are not a sandbox. Tests may access files or networks with local permissions.
- Finished in-memory job records are pruned at new-job creation (eight previous records per channel retained before starting the next job); saved analysis reports remain available on disk. Export lab evidence before another series of runs or shutdown.
- The 2 MiB request limit covers request payloads, not every possible filesystem, process or memory resource. Existing per-copy snapshot limits and timeouts are best-effort safeguards.
- Old reports retain their original scoring and cache evidence. Turbo schema bumped to force fresh results. Reanalyze for the refined classifier.
- Dependency ranges remain compatible with existing installations. Tested package versions are recorded separately, not a cross-platform dependency lock.

# 0.3.0 customer beta limitations

- The software requires Python/uv and installed dependencies, not a standalone executable. Windows scripts need local testing.
- Folder selection uses pasted paths (no native directory picker); inspection is heuristic, read-only and bounded, not a guarantee of successful baseline tests.
- New reports store an absolute local project path. History is capped at 100 reports in the UI. Older reports remain readable but lack paths for reruns.
- Score comparisons are descriptive only, even with matching settings; mutation sets may differ.
- Findings suggest manual test improvements; they are not AI-generated or execution-verified repair patches.
- Full browser validation remains blocked by environment policy. The existing local-only trust boundary remains mandatory.

# Known limitations — 0.2.0

- Local trusted Python/pytest projects only. This is not hostile-code isolation. Do not expose the API publicly. Tests can read/write files and access the network with your OS permissions. Windows process-tree termination uses best-effort taskkill and is not verified here. Python 3.10/3.11 may not expose junction detection.
- Requires project dependencies in the same environment. Pytest third-party plugin autoload is disabled. Hidden config files except .coveragerc, links, and generated folders are skipped. Some projects relying on installed imports, plugins, unusual package layouts or dynamic code may fail. Detection of imports from the original tree is best effort; installed copies elsewhere are not reliably detectable.
- First-order AST mutation only. Match pattern literals, annotations, decorators, and literal parts of f-strings are intentionally skipped. Some syntactically unusual or unsupported constructs are not covered. Equivalent mutants cannot reliably be detected automatically; flaky tests can distort results. No repeated-run flakiness diagnosis yet.
- Coverage is line-based, not expression-level. Fixture/collection errors are conservatively excluded even when caused by a real regression. JUnit outcomes are aggregate evidence, not proof of correctness. Scores are unavailable if no eligible mutants exist.
- Full test suite per mutant; no incremental selection, caching, resume, representative sampling or hard OS-level quotas. Snapshot limit is 512 MiB or 50,000 files per copy; parallel copies may consume several GiB. Test-created files/logs can exceed those limits. Cancellation is checked between stages and during execution, not during every filesystem operation.
- Local reports contain code snippets and pytest logs; review before sharing. Data is not encrypted. UI history shows up to 100 reports. Old reports remain compatible but retain their old classification policy. Re-run them for 0.2 classification.
- Browser automation blocked by administrator policy; live UI behavior and accessibility have not been fully verified. Windows and Docker builds are not tested here. Dependencies are ranges, not a locked cross-platform graph.
- No AI repair, AI benchmarking, GitHub App, public execution, OAuth, payments, PDF exports, full source heatmap or production SaaS. No claim of perfect detection or production readiness.

## v0.4 additions
- Mirror is a focused contract scan of five functions, not comprehensive self-testing. Capped results are partial.
- Heatmap snapshots are bounded; they are not full code coverage. Reports now may contain private source; review before sharing.
- Static import graph resolves local module names only; no dynamic dependency or per-test execution graph. Max 150 source modules.
- Flaky findings require observed pass/fail variation. Independent copies reset in-project state; no detected variation is not evidence of perfect stability.
- Benchmark is one trial per worker count with approximate process-tree RSS. Only matching mutant outcomes get a speedup. Benchmark/flaky session history is not persisted; export JSON before refreshing.
- PDF standard fonts do not support every Unicode character. JSON preserves original code. Recommendations are heuristics, not verified fixes.
- Browser and Windows launchers not verified in this environment; no public sandbox or GitHub integration. Existing security restrictions still apply.

## 0.6.0 Git & upgrade limitations
- Git change detection selects whole changed Python files, not changed lines; no incremental result caching. Full suite runs for each mutant. Test-only PRs fail the conservative gate if no eligible source mutants exist. Git comparison is local and may be stale; keep the working tree stable during inspection and analysis. Trust local Git configuration as well as project code.
- No GitHub App/OAuth, automatic clone/fetch/checkout, webhook listener, PR comments or remote repository writes. Optional gh CLI PR listing uses credentials managed by gh. Live GitHub API/Actions execution remains unverified; tests use local Git repos and a mocked gh response. Generated workflows expect a public pinned engine repository; private installation requires separate setup.
- No automatic updates or dependency rollback: source updater verifies checksums, not publisher signatures; user must stop server, review archive, and reconcile dependencies after apply/rollback. It preserves unmanaged files and can overwrite managed customizations (backed up). Windows launchers and update flow need Windows validation.
- Source snapshots and reports can contain proprietary code. CI summaries intentionally contain counts only. No public hosted execution or hostile-code isolation.

## 0.7.0 Zero & AutoFix
See [supported scope, verification policy and limitations](docs/ZERO_AND_AUTOFIX.md). The search uses finite primitive inputs rather than symbolic execution or a model. A verified test locks in observed original behavior, not necessarily intended behavior. The result applies to one selected mutation. Review before adoption. Trusted local execution only.

## 0.8.0 Turbo
Turbo is feedback only: prioritization, early failure and external state can change outcomes. Cold runs can be slower. Exact-snapshot caching detects copied-content and tracked configuration changes, not arbitrary external state. Set Cover is greedy over complete observed mutant outcomes only and never recommends automatic deletion. Equivalent-mutant review is syntactic, not semantic proof. See docs/TURBO_ENGINE.md. Windows/browser verification and live CI still need local confirmation.

## v0.9.1 Arena

Single standalone module and test file per entrant only. User-reported imported labels/costs are not authenticated. Ollama adapter tested with mocked responses, not live model inference. Ollama may proxy cloud models; use an installed local-only model and configure the daemon accordingly. Generated code is review-only by default; direct execution is unsafe for untrusted code. Model timeout is a socket timeout, and cancellation may wait for the request. Repeated trials reuse one suite, not multiple generations. Capped runs compare selected mutants only, and incomplete/unstable entrants are unranked. Source/test/prompt code appears in exports; no persistent Arena history. See docs/AI_ARENA.md for precise methodology.
