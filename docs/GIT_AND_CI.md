# Git & CI — Connected Developer

## Local checkout
Install Git. Clone a repository you trust using Git/GitHub CLI, install its dependencies in the Python environment running BluffCheck, and make sure its pytest suite passes. Git & CI accepts the repository root and an existing local reference (e.g. `origin/main`, `HEAD~1`, or a commit). Fetch the base manually if it is stale. No automatic clone, fetch, checkout, push, or PR modification takes place.

The preview finds the merge base of HEAD and the chosen reference, then compares that commit to the current working tree. It includes tracked changed and nonignored untracked Python source files; excludes deleted files, tests and ignored directories. Renames are considered as deletions plus additions. It mutates **entire selected files**, not just modified lines. All baseline tests still execute. Coverage is scoped to these files. A changed test or configuration alone does not create source mutation candidates. The preview is recomputed when the analysis begins; keep the checkout unchanged during a run. A local ref can be stale. Report HEAD is not an attestation of a dirty worktree's contents.

```cmd
bluffcheck git-info . --base origin/main
bluffcheck run . --trust-project --changed-from origin/main --min-score 70 --max-mutants 100
```

Use only trusted repositories, including for Git inspection: local Git configuration and filters can affect Git commands. No raw remote URL is displayed or stored, since it may contain credentials. Only recognized github.com origin slugs are linked. Other Git remotes still work locally.

## GitHub pull requests (optional)
Install GitHub CLI and authenticate yourself using `gh auth login` and `gh auth status`. In Git & CI, inspect a checkout whose origin is on GitHub and click Fetch open PRs. BluffCheck invokes `gh pr list` with that repository and reads up to 20 open PRs; no credentials are entered into the app or stored by it. This sends a repository metadata request to GitHub. It does not fetch code, checkout the PR or create a comment. GitHub CLI owns credential management and access permissions. Live GitHub authentication and PR listing have not been verified against a real account in this build; the adapter is tested with a simulated command response.

## Automated pull-request check
1. Publish a trusted BluffCheck engine repository and note the full engine commit SHA (`git rev-parse HEAD`). For generated workflows it must be a publicly readable repository; no private-repository credentials are configured.
2. In Git & CI, supply its `owner/repo`, SHA, threshold and mutant limit, and select project dependency installation. Review the generated YAML. If your Python package uses unusual build/dependency steps, edit the workflow yourself.
3. Save as `.github/workflows/bluffcheck.yml` in the target project. Commit and push. On a pull request, the default GitHub merge checkout and the event's base SHA are used for changed-file evaluation. On manual workflow dispatch, full analysis runs.
4. In Actions, review the job and source-free step summary. If desired, require the successful mutation-gate check through GitHub branch protection/rulesets. A workflow alone cannot configure branch protection. The workflow fails closed when no eligible score exists (including test-only PRs), the candidate budget was exceeded, planning failed, there are unresolved outcomes or score is below threshold. Tune the threshold and budget appropriately; use a separate ordinary unit-test check.

The generated workflow installs the engine at a supplied immutable Git commit, and uses GitHub-maintained action version tags. For hardened production workflows, pin all third-party actions to reviewed full commit SHAs. Use GitHub-hosted runners, `pull_request`, read-only contents permission, no secrets, and no persistent checkout credentials. Never switch to `pull_request_target` or self-hosted runners to execute unfamiliar PR code. Keep GitHub's fork-run approval policies in place. GitHub usage and plan limits apply. No actual remote workflow has been dispatched in this environment.

## Quality gate policy
Exit 0 = success (or completed run with no requested gate); 2 = baseline/analysis/configuration failure; 3 = completed run that fails requested quality gate. No eligible score, unresolved/cancelled/invalid mutants, omitted candidates, or source planning failures fail the gate. The source-free Markdown summary can be written with `--summary path.md` alongside `--min-score`. Raw JSON, HTML, CSV and PDF reports may contain source and sensitive execution output; don't upload these to GitHub without review. The supplied repository CI also runs a known strong-example gate and regression tests on Linux and Windows.
