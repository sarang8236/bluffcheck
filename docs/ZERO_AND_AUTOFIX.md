# Zero & AutoFix — verified local regression tests

## What it does
Zero searches a bounded, deterministic set of primitive inputs, prioritizing constants and neighboring boundary values found in the function AST. It compares actual return values from the original and one surviving mutation using separate subprocesses and frozen project copies. AutoFix constructs an additive pytest file and a unified Git patch only when the proposal passes verification.

No paid services, external LLM, Hypothesis or Z3 dependency is required. This release uses Python's standard library and the existing execution engine; symbolic solving and property-based generation are future extensions.

## Workflow
1. Analyze a trusted project, with a completed report containing surviving mutants and captured source snapshots.
2. In Zero & AutoFix, select a surviving mutation. The project path is prefilled for normal local analyses. Enter it if needed. Select a search budget (16–128) and per-execution timeout, then explicitly consent to repeated execution.
3. BluffCheck confirms that the snapshot matches the current target file, regenerates the mutation, reruns the original suite and the surviving mutant, and compares test case outcomes.
4. It imports the function from separate original and mutated snapshots, searches primitive inputs and finds a return-value difference if possible.
5. Up to three observed witnesses are tried as new pytest tests. A verified repair requires the original suite plus exactly one new passing test, the same existing test outcomes on the mutant, and only the new test failing on the mutant. Fixture errors, changed test IDs, timeouts, stale snapshots and inconclusive probes are not treated as verified repairs.
6. Review the observed expected value against the actual intended specification. Download the patch, the proposed Python test, or JSON evidence. No files in the user's project are automatically modified by the repair workflow. Trusted code itself can have external side effects; this is not a sandbox.
7. To adopt the patch in a trusted Git project, use `git apply --check "path-to-downloaded.patch"`, then `git apply "path-to-downloaded.patch"` from the project root. Alternatively copy the test file into the indicated directory. Run pytest and a new full analysis to measure the actual global score. The repair page's before/after evidence is for one mutant, not a whole-repository score.

## Example
Analyze `examples/repair_demo`. Choose the comparison mutation in `eligibility.py` (`age >= 18` -> `age > 18`). The search prioritizes 18; the original returns True and the mutant returns False. The generated test asserts the observed type and return value. The original test suite contains only a test for age 21.

## Supported scope and limits
- Undecorated, importable, top-level synchronous Python functions with 1–4 positional parameters, no variadic or keyword-only arguments. Methods, nested functions, generators and async functions are not supported.
- Candidate inputs and observed outputs are primitive values (int, finite float, bool, str, None); simple parameter annotations narrow candidate types. The search is heuristic, not complete; a missing witness never proves equivalence.
- Exceptions and nonprimitive outputs are not used as behavioral witnesses. A single slow input may time out an entire probe; verification can also be inconclusive on nondeterministic or stateful code. Only run against trusted, preferably deterministic side-effect-free functions. Each probe evaluates multiple inputs within its own process; shared state can affect observations. The subsequent test is independently verified with fresh copies.
- Custom pytest discovery rules can exclude the proposed test; no verified patch is offered if this happens. The proposal uses a conventional tests/ or test/ directory if present, otherwise the project root.
- Source snapshot must match the current file exactly. Other project changes are not historically fingerprinted; the engine rechecks the current suite and mutant rather than trusting the old result.
- Repair results are held in the running server's job memory and downloadable, not persisted as analysis history. Download evidence before restarting the server.
- Repair uses the same one-job-at-a-time local API, cancellation, temporary workspace and best-effort process cleanup as Engineering Lab. Do not host this API publicly or execute untrusted repositories.
