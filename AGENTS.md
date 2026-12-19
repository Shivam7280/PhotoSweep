# PhotoSweep engineering instructions

- Protect original media. Scan read-only, avoid traversing links and junctions, and never rename, delete, move or rewrite sources. Future exports must use separate destinations, collision checks and explicit user review.
- Keep processing local by default. No telemetry, automatic uploads or network calls during scanning. Keep credentials outside source control and use OS credential storage for future integrations.
- Never commit personal paths, media, Takeout archives, tokens, databases, logs, environments or generated output. Use synthetic fixtures in temporary directories. Review `git status --short -uall` and staged changes before committing. The ignore file allows only selected source and documentation patterns. Extend deliberately.
- Use Python 3.12 and the repository .venv. Install in editable mode with the dev and analysis extras. Keep Qt code separate from scanning and SQLite. Use pathlib, parameterised SQL and cancellable workers for expensive work. Touch widgets only on the GUI thread.
- Add regression tests for scanner, privacy and persistence changes. Run `.\.venv\Scripts\python.exe -m pytest -q` and `.\.venv\Scripts\python.exe -m pip check`. Smoke-test desktop changes with `.\.venv\Scripts\python.exe -m photosweep`.
- Update PROGRESS.md for delivered work, ROADMAP.md for scope changes and README.md or ARCHITECTURE.md for changes to setup, behaviour or data handling. Distinguish working features from plans.

## Release maintenance

- Follow RELEASE.md for packaging and validation. Never publish a build, tag or source archive without explicit approval.
- Keep PhotoSweep code under GPL-3.0-only. Review bundled library notices, native codecs and source obligations on every dependency update.
- Keep the version in pyproject.toml, the desktop title, installer definition, build script and release notes consistent.
- Build and benchmark using generated inputs only. Keep local build products, logs, caches and test captures out of Git.
