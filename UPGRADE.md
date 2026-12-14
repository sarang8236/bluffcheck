# Upgrade to v1.0.1 without reinstalling everything

This patch builds on the user-provided v1.0.0 UI redesign. The repaired manifest supports upgrades from either the original or redesigned v1.0.0 installation. It preserves existing workflows.

## Recommended: keep one permanent project folder

1. Stop the existing server (Ctrl+C). Commit your own changes or keep a separate backup first. Review the new ZIP and extract it OUTSIDE the existing project folder. The new folder is only a release source; do not run its setup if you want to reuse your old environment.
2. Open CMD in the new extracted `bluffcheck` folder (where `pyproject.toml` is). Run the updater using the existing Python interpreter. Adjust the target path to your actual current install:

```cmd
"C:\my project\bluffcheck\.venv\Scripts\python.exe" scripts\upgrade.py --target "C:\my project\bluffcheck" --apply
```

3. The updater verifies the release manifest (file integrity, not cryptographic publisher authentication), backs up all overwritten files to a sibling directory, then copies release-managed source files. It does not touch `.venv`, `.git`, local history, or unknown files. It can overwrite your edited source, docs and workflow files; they are saved in the backup. It does not remove stale files from earlier releases. Copy any changes you need from the backup after reviewing them. Do not run concurrent upgrades or interrupt the copy. The script attempts to restore changes if a copy fails; unexpected OS/power failures may need manual recovery from the backup.
4. In the ORIGINAL project folder, run `Setup BluffCheck.cmd`. It reuses the existing environment and installs/reconciles the current package. It may download changed dependencies or build requirements; dependencies already compatible normally stay installed. No new runtime dependencies were added in v1.0.1. Then run `Start BluffCheck.cmd`.
5. Verify `python -m bluffcheck.cli --version` with the environment active. Run regression tests using `uv pip install --python ".venv\Scripts\python.exe" -e ".[dev]"` then `.venv\Scripts\python.exe -m pytest -q`.

## Rollback
Stop the server. Use the updater from the new extracted archive and the exact sibling backup directory it printed:

```cmd
"C:\my project\bluffcheck\.venv\Scripts\python.exe" scripts\upgrade.py --rollback "C:\my project\bluffcheck-upgrade-backup-EXAMPLE" --apply
```

Rollback refuses to overwrite files changed since the upgrade. It restores source files, not the dependency environment; rerun the old setup to reconcile packages. It does not delete the backup. Source upgrades preserve the default `~/.bluffcheck/runs` history. Always keep your old archive or commit as well.

## Fresh installation
Extract the ZIP, open the inner `bluffcheck` folder and run Setup BluffCheck.cmd then Start BluffCheck.cmd. Use this only if you don't have an existing installation. Git and optionally GitHub CLI are needed for the existing Git features; no new Python runtime dependency is required. See docs/GIT_AND_CI.md.
