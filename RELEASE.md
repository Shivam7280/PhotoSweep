# PhotoSweep 0.8.0 release plan

**GitHub releases contain source only.** [Release notes](RELEASE_NOTES.md) and [component review](THIRD_PARTY.md) describe scope and limitations. Do not attach Windows installers, frozen application directories, native binary inventories or earlier dist contents to the public release.

## Prepare the source release

Start with a clean checkout of the exact commit intended for publication on Windows x64 and Python 3.12. Use synthetic fixtures. Install English Tesseract, ExifTool and FFprobe for full integration coverage.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tools/release-requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q -rs -W error
.\.venv\Scripts\python.exe -m pip check
git status --short -uall
git diff --cached --check
.\.venv\Scripts\python.exe tools/source_release.py
```

The generator uses regular files committed at HEAD. It checks allowed paths, symlinks and common private-data patterns. It ignores working tree edits and untracked files. These checks cannot replace human review. A public build must use a clean working tree and a reviewed commit. The archive uses sorted entries, fixed ZIP timestamps and relative paths. Checksums may differ across compression implementations.

Review the contents of `dist/public-source/PhotoSweep-0.8.0-source.zip` and its matching `.sha256`. Use a fresh extraction for validation. Keep the digest with the release record. A checksum alone does not prove provenance. The template for the release text is [RELEASE_NOTES.md](RELEASE_NOTES.md).

## GitHub publication gate

- [ ] Review all tracked files, history and generated archive contents before creating the first public commit. Keep the license at GPL-3.0-only.
- [ ] Confirm the intended repository and owner. Enable private vulnerability reporting. Check the issue forms and contribution guidance.
- [ ] Run the Windows workflow on the release commit and inspect any skipped optional-tool tests. Rebuild source artifacts from that same commit.
- [ ] Obtain explicit approval before pushing, tagging or publishing. Use the two reviewed source assets only. Verify downloads and SHA-256 after publication.

## Local Windows packaging and tests

The internal build uses PyInstaller 6.22.3 and Inno Setup 7.1.1 x64. Verify the compiler's publisher and use a clean build directory. See [Inno Setup](https://jrsoftware.org/inno-setup/downloads). The script rejects an existing unpacked candidate to avoid replacing unrelated files.

```powershell
.\tools\build.ps1 -Compiler "ISCC.exe"
.\tools\test-installer.ps1 -Mode Fresh
.\tools\test-installer.ps1 -Mode Upgrade
```

The scripts use the x64 per-user installer and the stable product identifier. The harness expects installers with companion digest files in dist, or use `-InstallerFolder` to specify another trusted location. Upgrade testing also requires the internal 0.7.0 baseline. Test only on a disposable system with no existing registered PhotoSweep. A setup writes a real temporary per-user registration. The script installs into a unique temporary folder, clears the process Python path, limits PATH to Windows, runs self-tests and invokes the test uninstaller. Existing user installations are rejected. The upgrade check intentionally omits the directory override on the second install. On failure, inspect the test log and registration before retrying. Generated sentinels and logs remain in the temporary test root for inspection.

The frozen self-test uses temporary generated media, ZIP sidecars, isolated SQLite history, Qt launch, ONNX inference, visual hashing, timeline recovery and verified two-account output. It does not exercise every decoder or the interactive cloud-provider workflow. No cloud login is supported.

## Local validation record

On Windows 11 Home x64 build 26300, the fresh per-user 0.8.0 test and the 0.7.0 to 0.8.0 upgrade passed. Both registrations were removed after testing. The upgrade reused the original path and changed the installed executable to the new build. The test verified preservation of synthetic content inside and outside the installation folder. The baseline wait timed out during packaging, so the upgrade was resumed after verifying the baseline path, version, executable and fixtures. The harness now checks that both installers exist before starting an upgrade.

These were isolated installations on a development PC with a restricted process PATH. The optional tools may still be discoverable by absolute path. This does not establish compatibility with a pristine OS. No personal media or real library database was used. The expanded 0.8.0 self-test checked a generated library and an independent verification pass on two exported collections.

## Binary release gate

- [ ] Resolve all [native redistribution findings](THIRD_PARTY.md), including actual FFmpeg codec dependencies, corresponding source and Qt notices. Regenerate the frozen-file inventory.
- [ ] Repeat fresh installation, upgrade and removal in clean Windows 10 and 11 x64 environments without development tools. Repeat with and without the optional external tools and manually check launch and exports.
- [ ] Review signing with the maintainer. If signing, sign before calculating final checksums. Keep certificates and credentials outside the repository.

The tested Windows artifacts are unsigned. PyInstaller reports an optional hidden import for scipy.special._cdflib absent from the pinned SciPy distribution. The visual hashing path is included in the installed smoke test. Reassess the hook when updating SciPy or PyInstaller.
