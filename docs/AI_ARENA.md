# AI Arena — v0.9.1

Compare two to five test suites against **one trusted standalone Python module**. Arena is a controlled experiment, not a public model leaderboard. It measures detection of the selected first-order mutations and keeps failed, skipped, timed-out and unresolved outcomes visible. You can compare your own tests, externally generated tests, or suites produced by an optional local Ollama model.

## Quick start (no model or API key needed)

1. Start BluffCheck and open **AI Arena**. Click **Load example** to try the eligibility challenge, or use **Import manifest** to open a JSON file from `examples/arena/`.
2. Inspect the shared source (`solution.py`) and each suite (`test_solution.py`). The tests should import the functions from `solution`. They must be standalone; external project files and pytest plugins are not copied into this experiment.
3. Choose the same mutation cap, timeouts, workers and trials for everyone. Confirm that all source/test code is trusted for execution on your computer.
4. Start the controlled comparison. Read the baseline results, rankable scores, unresolved outcomes and per-mutant matrix. The best score is only the best observed result on this particular challenge.
5. Export evidence JSON (full reproducibility details and source/tests), CSV (summary), or download an input manifest. Use **Load suites for review / replay** to rerun identical generated/imported suites without calling a model. Review any code before execution. A replay can only be loaded if there are at least two available suites.

## Compare external AI tools for free

Use **Copy standardized AI prompt** to obtain the same source, specification and instructions. Paste the prompt into each AI service yourself (only if you are permitted to share the code). Paste the resulting pure Python test file into each entrant card. Record the exact model/version in its label when known. Labels and optional USD generation costs are self-reported, not authenticated; the software does not infer that any vendor actually generated imported tests. You can also import human-written test suites. BluffCheck itself makes no requests to external model providers in import mode.

## Optional Ollama adapter

Install and run Ollama separately from its official distribution, then install a model suitable for your own machine. `ollama list` prints available model tags. Model files can occupy several gigabytes and are **not installed or bundled by BluffCheck**. Use a genuinely local model and configure Ollama not to use cloud-backed services if you require offline privacy. Enter the exact tag and select Ollama as an entrant's input method. The adapter sends the standardized prompt to the fixed loopback endpoint `http://127.0.0.1:11434/api/generate`; it does not support arbitrary URLs, environment proxies or redirects. It uses non-streaming generation, temperature 0, a shared seed and a 4096-token generation cap. These settings aid comparability, not guaranteed determinism. Source and specification are sent to the local daemon, which is outside BluffCheck's control. See the [Ollama API reference](https://docs.ollama.com/api/generate).

Review mode is the default for generated suites. With only the model-request consent enabled, generated code is returned for inspection and is **not executed**. Import the generated code after reviewing it, then rerun. A separate checkbox/CLI flag authorizes immediate execution of generated code, but that is inherently risky and is not a security boundary. Model failures and truncated/invalid outputs are shown separately. Cancellation of a model request may wait for the network operation to return or time out. Live generation requires the user's installed daemon/model; transport, prompt settings and handling of generation outcomes are covered by mocked tests, not a real inference benchmark.

## Fair scoring methodology

- Freeze normalized UTF-8 `solution.py` and create one ordered AST mutation plan before running any suite. All entrants use the same selected mutant IDs and cap, with omitted count disclosed. The engine runs in Standard mode without Turbo or cache reuse. Each trial gets a fresh project directory and independent baseline/mutant copies. Workers and per-execution timeouts are identical. No silent generation or syntax repair is done for imported tests.
- An entrant must pass its baseline with at least one passing test. Trial plan IDs must match exactly. The Arena ranking score is **killed / selected × 100**, only when every selected mutation is resolved as killed, survived or not covered. Unlike the ordinary engine score, a trial with excluded results is unrankable. Its detection floor (known killed / selected) and the ordinary engine score are shown separately. A missing/mismatched plan does not get a floor or score. A capped experiment can rank its selected set, but not claim complete repository quality.
- Repeat trials reuse the exact same generated/imported suite. If mutation outcomes differ between trials, the entrant is flagged inconsistent and unranked even if the numerical scores happen to match. Equal stable scores share the same rank. Fewer than two rankable suites cannot establish a head-to-head conclusion. Run order, timing, machine load and nondeterministic code can still affect results. This is not a randomized clinical-style benchmark or proof of program correctness.
- Coverage is statement coverage. Durations are measured analysis times; median execution duration is reported for repeated trials. Ollama reports generation duration/token counts when available. Optional cost is the user's total cost to obtain one suite (USD); cost per killed mutant divides it by mean killed count for a stable suite, not by total executions. Missing costs are unknown, never silently zero. No model prices or vendor rankings are invented.
- Exports include source/test/prompt fingerprints, selected plan and engine file fingerprints, trial statuses, configuration, Python, pytest and coverage versions, and platform. Exact machine, package versions beyond those recorded, external state and Ollama model digest are not captured. Seed does not guarantee identical generated code; replay exported tests to reproduce the evaluation input. Model-reported tags are not cryptographic identity checks. Source code and tests are included in JSON and manifests; review before sharing. Arena results live in server memory for the session, not the ordinary analysis history. Download evidence before restarting.

## CLI

```cmd
bluffcheck arena examples/arena/01_eligibility.json --trust-project --output arena-evidence.json
```

For a manifest containing `kind: ollama`, add `--allow-local-model`. Add `--execute-generated` only if you explicitly authorize direct execution of generated tests. Consent in a JSON manifest is deliberately ignored; command-line consent is required. A CLI exit code of 0 means the experiment finished, not that all entrants passed or were ranked; inspect the report. No paid API or new runtime package is required for the imported mode.

## Scope and security

The Arena currently supports a single standalone Python module plus a single pytest file per entrant (30,000 characters each), 2–5 suites, 1–3 trials, at most 50 selected mutants per trial. It does not compare full repositories or automatically call proprietary AI services. Model generation occurs once per entrant, not per trial. It is not a sandbox: tests can execute arbitrary Python under the user's OS permissions. Do not execute unfamiliar code, expose the server publicly, or treat generated assertions as proof of intended behavior. Reproducibility hashes describe the evidence, not a publisher signature.
