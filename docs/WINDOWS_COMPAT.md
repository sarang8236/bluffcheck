# Windows compatibility (1.0.2)

The first public CI run ([run 49265657388](https://github.com/sarang8236/bluffcheck/actions/runs/49265657388)) passed on Ubuntu and failed on Windows (87 passed, 16 failed). The strong-example smoke gate passed.

## Changes

- Resolve temporary workspace paths before coverage collection and repair validation. Windows may return short (8.3) paths while Python resolves long paths. Comparing these different spellings can cause valid files to appear outside the workspace.
- Preserve Git's system configuration, including `core.autocrlf`, during inspection. The previous system-config override could produce inconsistent worktree comparisons. Existing optional-lock, prompt, hook and fsmonitor restrictions remain in place. Only inspect trusted repositories and Git configurations.
- Read the Unicode fixture as UTF-8. Run test subprocesses in UTF-8 mode so captured logs can be decoded consistently.
- Add three regression tests: aliased temporary paths with real coverage and AutoFix; a CRLF Git checkout; and preservation of normal Git system configuration.

No tests were removed and the Windows and Ubuntu CI jobs are unchanged. The frontend design and features are unchanged apart from the version label. Windows CI remains the acceptance gate for this patch.
