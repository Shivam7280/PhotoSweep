# PhotoSweep 0.8.2 release checklist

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

Review the contents of `dist/public-source/PhotoSweep-0.8.2-source.zip` and its matching `.sha256`. Use a fresh extraction for validation. Compare every member with its Git blob. Test the extracted source and compare the published downloads with the approved local files. Keep the digest with the release record. A checksum alone does not prove provenance. The template for the release text is [RELEASE_NOTES.md](RELEASE_NOTES.md).

## GitHub publication gate

- [ ] Review the candidate commit and archive contents before pushing. Keep the license at GPL-3.0-only.
- [ ] Confirm the intended repository and owner. Enable private vulnerability reporting. Check the issue forms and contribution guidance.
- [ ] Run the Windows workflow on the release commit and inspect any skipped optional-tool tests. Rebuild source artifacts from that same commit.
- [ ] Obtain explicit approval before pushing, tagging or publishing. Use the two reviewed source assets only. Verify downloads and SHA-256 after publication.

## Private application-only Windows setup

The scripts in this revision target 0.8.2. No installer is part of the 0.8.2 release. The earlier 0.8.1 test results below apply only to that separate private setup. The older frozen and online artifacts remain private. See [native dependency findings](NATIVE.md) and [the current license scope](THIRD_PARTY.md). The legacy script name online.py remains for continuity. The new setup neither installs packages nor invokes a network downloader.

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

Use an isolated account with no existing Python edition. The upgrade harness requires the original private 0.8.0 online executable whose hash is pinned in the harness. That old installer still downloads packages with consent. The test checks rejected upgrades, confirms the baseline still works, upgrades without a directory override, verifies registration and installed hashes, runs the synthetic application test and checks uninstallation. A fresh run also checks the Start menu shortcut command. The optional ResumeBaseline argument is reserved for a verified, isolated Phase 15 baseline. The RuntimePython parameter selects a separate fresh-test environment. See WINDOWS_TESTING.md for the full procedure. The private frozen setup has a separate ID and is outside this upgrade path.

## Private frozen Windows packaging and tests

The internal build uses PyInstaller 6.22.3 and Inno Setup 7.1.1 x64. Verify the compiler's publisher and use a clean build directory. See [Inno Setup](https://jrsoftware.org/inno-setup/downloads). The script rejects an existing unpacked candidate to avoid replacing unrelated files.

```powershell
.\tools\build.ps1 -Compiler "ISCC.exe"
.\tools\test-installer.ps1 -Mode Fresh
.\tools\test-installer.ps1 -Mode Upgrade
```

The scripts use the x64 per-user installer and the stable product identifier. The harness expects installers with companion digest files in dist, or use `-InstallerFolder` to specify another trusted location. Upgrade testing also requires the internal 0.7.0 baseline. Test only on a disposable system with no existing registered PhotoSweep. A setup writes a real temporary per-user registration. The script installs into a unique temporary folder, clears the process Python path, limits PATH to Windows, runs self-tests and invokes the test uninstaller. Existing user installations are rejected. The upgrade check intentionally omits the directory override on the second install. On failure, inspect the test log and registration before retrying. Generated sentinels and logs remain in the temporary test root for inspection.

The frozen self-test uses temporary generated media, ZIP sidecars, isolated SQLite history, Qt launch, ONNX inference, visual hashing, timeline recovery and verified two-account output. It does not exercise every decoder or the interactive cloud-provider workflow. No cloud login is supported.

## Signing and private testing

Before distributing a binary, provide the exact matching sources and packaging instructions. Never move an existing tag. Recheck the [component scope](THIRD_PARTY.md) on the exact final build.

See [the code signing review](SIGNING.md) for current limitations, provider selection, certificate privacy, SDK verification and the opt-in build. Private builds remain unsigned by default. The automatic checks never publish or promote an installer. A future signed build must pass fresh and upgrade tests with the expected publisher and SDK verifier. The harness rejects signed-mode arguments for an unsigned candidate.

Use [the Windows test procedure](WINDOWS_TESTING.md) for clean trials and interactive coverage. Prepare a private directory with the exact layout below. Verify each input against its original and keep the folder under ignored build output. The old 0.8.0 installer is held separately for authorized upgrade testing only. Do not package it with the candidate.

~~~text
WINDOWS_TESTING.md
tools/test-online.ps1
tools/verify-signature.ps1
tools/upgrade-080.txt
build/online/inventory.json
dist/private/PhotoSweep-0.8.2-Windows-x64-Python.exe
dist/private/PhotoSweep-0.8.2-Windows-x64-Python.exe.sha256
~~~

The [hosted validation procedure](WINDOWS_TESTING.md#private-github-hosted-windows-trial) uses a separate, temporary three-entry private input for one automated Windows Server job. Keep both installers out of Git and out of all public assets. Revalidate each rebuilt or newly signed setup. For a future signed trial replace the unsigned-only input policy through a separate review. The [SignPath assessment](SIGNING.md#signpath-foundation-assessment) describes unresolved conditions. Production signing is pending.

## Phase 15 automation results

The previous unsigned 0.8.1 installer passed local restricted-PATH tests on Windows 11 Home build 26300 and a separate GitHub-hosted windows-2025 job on Windows Server build 26100. The baseline SHA-256 was 3c02f1ec855aa5a29b7495d6115aafd1d2bcf6b516c5abae5d57a2d6b072990f. The hosted job used Python 3.12.10 x64 and offscreen Qt. It ran for 157 seconds. These checks exercise automated startup, including the command from the registered shortcut. They do not establish interactive shell behavior or clean consumer OS compatibility.

| Hosted check | Result |
| --- | --- |
| Account and dependencies | Standard user token with no Administrators SID. All 13 pinned runtime packages installed, pip check and native imports passed. |
| Fresh 0.8.1 | Verified payload, shortcut command, synthetic media tests, uninstallation and same-folder reinstall. Refused missing interpreter, existing and preserved folders. |
| 0.8.0 to 0.8.1 | Original setup ran. Rejected redirection, notice collision and modified file. Preserved the working baseline, upgraded in place, checked the existing runtime and removed the application. |
| Process results | 14 successful processes returned 0. Two same-version attempts returned 1. Six protected refusals returned 7. All matched expectations. |

Keep the sanitized records in ignored build/online/checks. The first draft retrieval failed with HTTP 403. The next job reached its outer timeout before the later-started inner timer. No stage marker survived the task handoff. The precise blocked operation cannot be recovered from those logs. Direct profile-loaded startup, progress reporting and shorter limits passed on the next authorized job. The draft and installer input were removed and no Actions artifacts or caches remained.

## Phase 14 local validation (superseded)

Windows 11 Home build 26300, developer PC, restricted process PATH, synthetic fixtures only. Both automated result files under build/online/checks matched the Phase 14 digest and were marked unsigned. The following checks passed locally.

- The original private 0.8.0 Python edition retained its installation after refused redirection, notice conflict and modified program file. In-place upgrade reused the registered folder, kept the runtime, verified the new payload and passed the shortcut command and application self-test.
- The independent runtime environment contained 13 packages. Setup rejected missing configuration and existing folders. The private kit passed fresh installation, inventory, removal, same-location reinstall, launch and data preservation. The external environment passed pip check and native imports after removal.
- Both tests removed the registration and shortcut. The harness polls for deferred Inno cleanup and never deletes leftovers. No production history or original photo library was used.
- SDK SignTool from Microsoft.Windows.SDK.BuildTools 10.0.26100.9457 verified the Inno compiler. The verifier rejected a wrong signer and the unsigned installer. The Inno signed branch was preprocessed only. No PhotoSweep executable was signed. A policy restriction on Windows PowerShell required PowerShell 7 for the verification helper. Execution policies were left unchanged.

## Clean Windows validation (pending)

Follow the test procedure above from clean snapshots with a matching private build. Keep the resulting records separate from the development-PC results. Neither a passing automated JSON record nor a successful source workflow establishes a clean-OS pass.

## Phase 12 private validation record (superseded)

The previous unsigned application-only candidate had SHA-256 f1fc09ee59ce1e43fe9df9b6b52ed9117454eb9994661fb11dfb7ad89e9c249f. The reviewed Inno Setup compiler signature was valid. Setup was built with 33 input files including two setup-only checks. All Python payload files follow the repository line-ending policy. The Inno license is kept byte-for-byte with its original line endings.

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
- [x] Exercise the unsigned setup pair in a private hosted Windows Server job with a standard account and verify recorded exit codes.
- [ ] For the Python edition, confirm prerequisite handling, failure recovery, shortcut launch, removal and reinstall on clean systems. Do not attach the old frozen setup.
- [ ] For the frozen edition, complete the component-specific source and redistribution checks below before reconsidering that build.

- [ ] Resolve all [native redistribution findings](THIRD_PARTY.md), including actual FFmpeg codec dependencies, corresponding source and Qt notices. Regenerate the frozen-file inventory.
- [ ] Repeat fresh installation, upgrade and removal in clean Windows 10 and 11 x64 environments without development tools. Repeat with and without the optional external tools and manually check launch and exports.
- [x] Review signing approaches and verify the signature checker using a trusted compiler, an incorrect publisher and unsigned setup.
- [ ] Select an approved public identity, sign the installer and uninstaller, verify timestamps and repeat validation on the exact final bytes. Keep all credentials outside the repository.

The tested Windows artifacts are unsigned. PyInstaller reports an optional hidden import for scipy.special._cdflib absent from the pinned SciPy distribution. The visual hashing path is included in the installed smoke test. Reassess the hook when updating SciPy or PyInstaller.
