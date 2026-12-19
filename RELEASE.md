# PhotoSweep 0.8.1 release checklist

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

Review the contents of `dist/public-source/PhotoSweep-0.8.1-source.zip` and its matching `.sha256`. Use a fresh extraction for validation. Keep the digest with the release record. A checksum alone does not prove provenance. The template for the release text is [RELEASE_NOTES.md](RELEASE_NOTES.md).

## GitHub publication gate

- [ ] Review the candidate commit and archive contents before pushing. Keep the license at GPL-3.0-only.
- [ ] Confirm the intended repository and owner. Enable private vulnerability reporting. Check the issue forms and contribution guidance.
- [ ] Run the Windows workflow on the release commit and inspect any skipped optional-tool tests. Rebuild source artifacts from that same commit.
- [ ] Obtain explicit approval before pushing, tagging or publishing. Use the two reviewed source assets only. Verify downloads and SHA-256 after publication.

## Private application-only Windows setup

Use the 0.8.1 Python installer for this review. The older frozen and online artifacts remain private. See [native dependency findings](NATIVE.md) and [the current license scope](THIRD_PARTY.md). The legacy script name online.py remains for continuity. The new setup neither installs packages nor invokes a network downloader.

Build on Windows x64 with the repository environment and the reviewed Inno Setup 7.1.1 x64 compiler. Verify a valid signature from Pyrsys B.V. before compiling. The builder checks 11 Inno inputs including the compiler, loader, setup templates and engine license. The license retains its original CRLF bytes. Preserve original engine notices. Recheck the engine distribution and associated files when changing compilers.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
$compiler = ".\build\inno\ISCC.exe"
Get-AuthenticodeSignature $compiler
& $python -m pip check
& $python -m pytest -q -rs -W error
& $python tools/online.py $compiler
.\tools\test-online.ps1 -Mode Fresh
.\tools\test-online.ps1 -Mode Upgrade
~~~

Stop on failure. Inspect the installer hash and build/online/inventory.json. Two embedded inputs are used exclusively during setup. Check the remaining installed payload against the inventory. No dependency archives, audit reports or build directories belong in the distribution. Never share dist/private or temporary setup logs.

Fresh install requires a new directory and a trusted, independently prepared Python 3.12 x64 environment with python.exe, pythonw.exe and runtime packages. Choose the interpreter in setup or use /PYTHON="absolute path to python.exe" for silent installation. Setup uses isolated mode and tests native imports. Keep the environment accessible after installation. Removing PhotoSweep leaves that environment in place.

For an upgrade close the application. Setup accepts the registered private 0.8.0 Python edition in its original location. It validates the baseline files against tools/upgrade-080.txt, rejects redirected destinations and conflicting notices, checks the runtime and appends to the previous Inno uninstall log. It reuses the existing runtime without copying, replacing or downloading libraries. The older launcher, provisioner and pinned list have different roles. Setup replaces launcher.py. The two unused legacy provisioning files remain covered by the original uninstall log. Same-version reinstalls and upgrades from different releases are refused. Future upgrades need a new baseline manifest, version handling and migration tests.

Use an isolated account with no existing Python edition. The upgrade harness requires the original private 0.8.0 online executable whose hash is pinned in the harness. That old installer still downloads packages with consent. The test checks rejected upgrades, confirms the baseline still works, upgrades without a directory override, verifies registration and installed hashes, runs the synthetic application test and checks uninstallation. A fresh run also checks the Start menu shortcut command. The optional ResumeBaseline argument is reserved for a verified test installation from the same harness. The private frozen setup has a separate ID and is outside this upgrade path.

## Private frozen Windows packaging and tests

The internal build uses PyInstaller 6.22.3 and Inno Setup 7.1.1 x64. Verify the compiler's publisher and use a clean build directory. See [Inno Setup](https://jrsoftware.org/inno-setup/downloads). The script rejects an existing unpacked candidate to avoid replacing unrelated files.

```powershell
.\tools\build.ps1 -Compiler "ISCC.exe"
.\tools\test-installer.ps1 -Mode Fresh
.\tools\test-installer.ps1 -Mode Upgrade
```

The scripts use the x64 per-user installer and the stable product identifier. The harness expects installers with companion digest files in dist, or use `-InstallerFolder` to specify another trusted location. Upgrade testing also requires the internal 0.7.0 baseline. Test only on a disposable system with no existing registered PhotoSweep. A setup writes a real temporary per-user registration. The script installs into a unique temporary folder, clears the process Python path, limits PATH to Windows, runs self-tests and invokes the test uninstaller. Existing user installations are rejected. The upgrade check intentionally omits the directory override on the second install. On failure, inspect the test log and registration before retrying. Generated sentinels and logs remain in the temporary test root for inspection.

The frozen self-test uses temporary generated media, ZIP sidecars, isolated SQLite history, Qt launch, ONNX inference, visual hashing, timeline recovery and verified two-account output. It does not exercise every decoder or the interactive cloud-provider workflow. No cloud login is supported.

## Clean Windows validation procedure (pending)

Start with separate clean Windows 10 and 11 x64 environments. Take a snapshot or use a disposable local account with no PhotoSweep installation. Record OS build, interpreter version, installer SHA-256, test mode and results without personal paths. Never transfer test assets via a public release.

1. Copy only the test harness and baseline hash list under tools, the matching local inventory under build/online and the private 0.8.1 setup and digest under dist/private. The upgrade trial also needs the original 0.8.0 online setup from the private build directory. Do not copy a development virtual environment, user profile or library.
2. Try a fresh setup without Python, then with an empty environment. Confirm a clear refusal and no installation. Provide a separately prepared, trusted Python 3.12 x64 runtime with the declared dependencies. Keep the interpreter outside the install folder.
3. From the test root run the following commands in PowerShell. Replace the example interpreter path. The fresh test should also work disconnected. The baseline upgrade requires the registered python.org interpreter, pip and network access for 0.8.0.

~~~powershell
.\tools\test-online.ps1 -Mode Fresh -RuntimePython 'C:\TestRuntime\Scripts\python.exe'
.\tools\test-online.ps1 -Mode Upgrade
~~~

4. Restore clean state between trials. Repeat interactively with and without optional tools. Launch via Start, import only synthetic fixtures, review duplicate results, perform a verified export, then uninstall and confirm the user files survive. Check cancellation, a failed prerequisite check, an occupied folder and a changed app file before accepting any upgrade.
5. Recheck both the checksum and the test evidence after any rebuild or signing change. A fresh Python environment on a development PC does not establish clean Windows compatibility.

## Phase 12 private validation record

The unsigned application-only candidate has SHA-256 f1fc09ee59ce1e43fe9df9b6b52ed9117454eb9994661fb11dfb7ad89e9c249f. The reviewed Inno Setup compiler signature was valid. Setup was built with 33 input files including two setup-only checks. All Python payload files follow the repository line-ending policy. The Inno license is kept byte-for-byte with its original line endings.

The test machine was Windows 11 Home x64, build 26300, with development tools present. Test processes used a PATH limited to Windows system directories. The isolated upgrade from the original private 0.8.0 setup used its existing runtime. The baseline still worked after an attempted destination change and notice collision. The test checked registration, the upgraded Start menu command, application self-test, removal and preservation of synthetic files. The new installation used a separate environment containing only the 13 verified upstream runtime packages, without a development install of PhotoSweep.

Clean Windows 10 and 11 testing, interactive validation and the signing decision remain open. The source-only candidate can be reviewed separately. No installers, runtime caches, external tool binaries, certificates or local test artifacts are public assets.

## Phase 11 private validation record (superseded)

The previous private Python installer SHA-256 was 90cd661d22c37ffc87242950b35312e0882668c00c1f8948dd20b4b1163feed4. The builder recorded 33 inputs, including two temporary setup checks. The reviewed Inno Setup compiler signature was valid for Pyrsys B.V. The installer itself is unsigned. This result applies to that exact local build only.

On the Windows 11 Home development PC a fresh installation using the project environment and an in-place upgrade from the original 0.8.0 Python setup passed. The fresh test executed the shortcut command with the synthetic self-test. The upgrade used the prior runtime, with shortcuts disabled on the baseline. Setup rejected unsafe locations and conflicting new notice content. An empty Python environment was rejected without registering the application. Neither uninstall removed synthetic user files. The harness leaves generated markers in temporary directories.

Repeat with clean Windows accounts, a non-development environment, interactive launch and an upgrade with shortcuts enabled. Check application closure, uninstallation, failure recovery and optional external tools before a public decision. This record grants no rights to the historical frozen bundle.

## Historical frozen validation record

On Windows 11 Home x64 build 26300, the fresh per-user 0.8.0 test and the 0.7.0 to 0.8.0 upgrade passed. Both registrations were removed after testing. The upgrade reused the original path and changed the installed executable to the new build. The test verified preservation of synthetic content inside and outside the installation folder. The baseline wait timed out during packaging, so the upgrade was resumed after verifying the baseline path, version, executable and fixtures. The harness now checks that both installers exist before starting an upgrade.

These were isolated installations on a development PC with a restricted process PATH. The optional tools may still be discoverable by absolute path. This does not establish compatibility with a pristine OS. No personal media or real library database was used. The expanded 0.8.0 self-test checked a generated library and an independent verification pass on two exported collections.

## Binary release gate

- [x] The Python edition removes runtime downloads and bundles the engine notice. See the [historical native evidence](NATIVE.md).
- [ ] For the Python edition, confirm prerequisite handling, failure recovery, shortcut launch, removal and reinstall on clean systems. Do not attach the old frozen setup.
- [ ] For the frozen edition, complete the component-specific source and redistribution checks below before reconsidering that build.

- [ ] Resolve all [native redistribution findings](THIRD_PARTY.md), including actual FFmpeg codec dependencies, corresponding source and Qt notices. Regenerate the frozen-file inventory.
- [ ] Repeat fresh installation, upgrade and removal in clean Windows 10 and 11 x64 environments without development tools. Repeat with and without the optional external tools and manually check launch and exports.
- [ ] Review signing with the maintainer. If signing, sign before calculating final checksums. Keep certificates and credentials outside the repository.

The tested Windows artifacts are unsigned. PyInstaller reports an optional hidden import for scipy.special._cdflib absent from the pinned SciPy distribution. The visual hashing path is included in the installed smoke test. Reassess the hook when updating SciPy or PyInstaller.
