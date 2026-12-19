# Contributing to PhotoSweep

Read [AGENTS.md](AGENTS.md) and [ARCHITECTURE.md](ARCHITECTURE.md) first. Use a clean Python 3.12 virtual environment and follow the [source setup](README.md#run-from-source). Keep changes focused and add regression tests to the closest test module.

Use synthetic media and temporary directories. For file operations compare source bytes and modification times before and after the operation. Include an error path and a cancellation test for new workers. Keep Qt widget access on the GUI thread.

Run the following in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -rs -W error
git status --short -uall
git diff --cached --check
```

Report skipped integrations and optional tools used. For scaling changes run the [benchmark](PERFORMANCE.md). The repository allows selected file patterns only. Review new paths carefully. Never post a personal export or raw error log.

Contributions to PhotoSweep are under GPL-3.0-only. Only submit work you have the right to license. Include origin and license details for any third-party code.
