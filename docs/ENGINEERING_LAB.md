# Engineering Intelligence — v0.4.0

Start the app, then use **Engineering lab**. All tools are local; no API keys or cloud services are required. Run only code that you trust. The execution process has your local privileges; it is not a sandbox.

| Tool | How to use it | What the evidence means |
|---|---|---|
| Mirror | Engineering lab → Mirror → consent → Start self-test | Five bundled contract tests exercise the actual installed engine. Mutations are interleaved across five selected engine functions. This is a focused capped scan, not a whole-project audit. |
| Heatmap | Select an analysis → Source heatmap → file → line | Highlighted lines have recorded mutation outcomes. Unmarked lines do not imply coverage or effectiveness. Older reports or omitted large files show expression evidence only. |
| Performance Lab | Enter a trusted project and choose a scope and mutation limit | Runs the same frozen snapshot with 1, 2, and 4 workers. Compare wall time, selected results per second, sampled aggregate peak RSS and speedup only when outcomes match. |
| Flaky Test Detector | Enter a trusted project and choose 2–15 repetitions | Reports cases observed both passing and failing. Skips, errors, missing results and timeouts are inconclusive. Repetitions use independent copies. |
| Playground | Edit solution.py and test_solution.py; tests import solution | Executes both files in temporary copies with explicit consent. Inspect the real result and export it. |
| X-Ray Lite | Enter a project and scope → Build graph | A static graph of resolved local module imports and function-definition counts. Click nodes or choose a module from the list. No code execution. |
| Recommendations | Select a report → Findings | Operator-specific heuristics, including integer boundary examples where detectable. Verify semantics yourself; these are not generated or verified test repairs. |
| PDF | Select a completed or failed analysis → PDF | Branded report with score, coverage, configuration, outcomes, operator results, recommendations and mutation expressions. JSON is the canonical complete machine-readable report. |
| Operator analytics | Select an analysis → Operator analytics | Status distribution and score for each operator. Unresolved outcomes and omitted mutations are visible. |

Mirror and Playground reports persist in the same analysis history as ordinary runs. Benchmark and Flaky results can be exported as JSON from the active browser session. X-Ray is a live read-only inspection, not an archived graph. Only one execution job can run at a time; cancel from the active tool or normal analysis page.

## Quick demo
1. Analyze `examples/weak` using the normal workflow. Expected score 33.33%, coverage 100%.
2. Open Source heatmap and click a marked line; inspect its recorded mutation.
3. Open Findings: the `age >= 18` comparison has an explicit boundary recommendation.
4. Open Operator analytics and export PDF.
5. In Playground run the initial example. Add `assert eligible(18) is True` and rerun. Other surviving mutants may require additional tests.
6. Run Performance Lab on `examples/strong`, limit 6. Do not assume more workers are always faster.
7. Run Mirror, then X-Ray Lite on the BluffCheck project root.

## Privacy and limitations
New reports contain bounded copies of mutated source files (up to 80 KB per file, 512 KB total and 2,500 newline characters per file). These reports are local but may contain source code or secrets. Review before sharing. Delete old report files from the history directory if no longer needed. Test output may also contain sensitive values. PDF uses standard PDF fonts; some Unicode glyphs may not render; use JSON for exact source text. The memory sampler polls aggregate process-tree RSS every 50 ms, may double-count shared pages, and can miss brief peaks. Benchmark settings are single trials; no statistical significance claim is made. Static X-Ray does not resolve dynamic calls, external dependencies or import ambiguities; limit 150 source modules. No hosted sandbox, GitHub App, AI repair or additional language support in this release.
