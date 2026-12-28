# PhotoSweep 0.8.6 pre-release checklist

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

Review the contents of `dist/public-source/PhotoSweep-0.8.6-source.zip` and its matching `.sha256`. Use a fresh extraction for validation. Compare every member with its Git blob. Test the extracted source and compare the published downloads with the approved local files. Keep the digest with the release record. A checksum alone does not prove provenance. For v0.8.6, verify successful branch and tag runs, mark the release as a pre-release and leave the latest stable download unchanged. The template for the release text is [RELEASE_NOTES.md](RELEASE_NOTES.md).

## GitHub publication gate

- [ ] Review the candidate commit and archive contents before pushing. Keep the license at GPL-3.0-only.
- [ ] Confirm the intended repository and owner. Enable private vulnerability reporting. Check the issue forms and contribution guidance.
- [ ] For the next source release, verify all 137 tests pass without skips on the release commit and the matching tag, including English OCR. The published v0.8.6 source tag ran 126 tests. Rebuild source artifacts from that same commit.
- [ ] Obtain explicit approval before pushing, tagging or publishing. Use the two reviewed source assets only. Verify downloads and SHA-256 after publication.

## Private application-only Windows setup

The v0.8.6 pre-release contains source only. The private Phase 26 recipe postdates the source tag and accepts registered Python editions through 0.8.5. Use the independently verified Phase 24 setup for 0.8.5 and the private Python setup for 0.8.2. Neither baseline is a public binary. No public Windows release is approved. See [native dependency findings](NATIVE.md) and [the current license scope](THIRD_PARTY.md). The script retains the historical name online.py. The current Python edition requires a prepared local runtime and does not download packages. Keep older frozen and online builds private.

Keep all private work in a new local, non-synced directory outside the project checkout. A Git ignore rule cannot prevent a sync client from reading a file or adding hard links. Use a private directory under local AppData after checking its ancestors, registered sync roots and temporary directory. Copy only allowlisted sources, reviewed tools and verified test inputs as ordinary files. Compare their digests with the reviewed originals. Reject reparse points, linked output paths and unexpected extra links. Keep build, dist, logs, test profiles and archived evidence in this private workspace. Do not copy an installer into a synced tree.

Run the commands below from that staged copy. Build on Windows x64 with the repository environment and the reviewed Inno Setup 7.1.1 x64 compiler. Verify a valid signature from Pyrsys B.V. before compiling. The builder checks 11 Inno inputs including the compiler, loader, setup templates and engine license. The license retains its original CRLF bytes. Preserve original engine notices. Recheck the engine distribution and associated files when changing compilers.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
$compiler = ".\build\inno\ISCC.exe"
Get-AuthenticodeSignature $compiler
& $python -m pip check
& $python -m pytest -q -rs -W error
& $python tools/online.py $compiler
# Run each mode separately on an isolated test account with no existing installation.
# Set $runtimePython, $emptyPython, $approved085 and $approved082 following WINDOWS_TESTING.md.
.\tools\test-online.ps1 -Mode Fresh -RuntimePython $runtimePython -EmptyPython $emptyPython
.\tools\test-online.ps1 -Mode Upgrade085 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline085SHA256 $approved085
.\tools\test-online.ps1 -Mode Upgrade082 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline082SHA256 $approved082
# The inherited-runtime trial uses the network-enabled 0.8.0 baseline.
.\tools\test-online.ps1 -Mode Chain085 -Baseline085SHA256 $approved085
.\tools\test-online.ps1 -Mode Chain082 -Baseline082SHA256 $approved082
~~~

Stop on failure. Inspect the installer hash and build/online/inventory.json. Seven inputs are temporary during setup. They are preflight.py and six version-specific upgrade manifests. Both 0.8.4 and 0.8.5 own MIGRATION.md. Verify its original hash and reject missing, edited or linked guides. An existing guide at that location conflicts with any earlier baseline. Check the remaining installed payload against the inventory. No dependency archives, audit reports or build directories belong in the distribution. Never share dist/private or temporary setup logs.

Fresh install requires a new directory and a trusted, independently prepared Python 3.12 x64 environment with python.exe, pythonw.exe and runtime packages. Choose the interpreter in setup or use /PYTHON="absolute path to python.exe" for silent installation. Setup uses isolated mode and tests native imports. Keep the environment accessible after installation. Removing PhotoSweep leaves that environment in place.

Close PhotoSweep before upgrading. The current recipe accepts the registered 0.8.0, 0.8.1, 0.8.2, 0.8.3, 0.8.4 and 0.8.5 Python editions only at their existing location. A standalone 0.8.1, 0.8.2, 0.8.3, 0.8.4 or 0.8.5 upgrade asks for the trusted external Python environment again. For an inherited runtime, setup verifies the old provisioner and package list, reuses the runtime and retains the original uninstall log. Direct 0.8.0 upgrades must have no existing Inno notice. The 0.8.1, 0.8.2, 0.8.3, 0.8.4 or 0.8.5 notice must match its baseline hash. Changed or linked program files, mixed layouts and same-version installs stop setup.

Use an isolated test account without a Python edition already installed. See [Windows testing](WINDOWS_TESTING.md) for the full trial procedure. Use an independently reviewed digest for each previous setup. The legacy 0.8.0 setup needs permission to download the pinned packages. Reserve ResumeBaseline for a verified temporary Phase 26 installation of that version. The frozen setup uses a separate ID and has an independent release review.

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

Use [the Windows test procedure](WINDOWS_TESTING.md) for clean trials and interactive coverage. Prepare a private directory with the exact layout below. Verify each input against its original and keep the folder outside synced locations and the checkout. Keep previous installers separate from this kit for authorized upgrade testing only.

~~~text
WINDOWS_TESTING.md
tools/test-online.ps1
tools/trial_data.py
tools/verify-signature.ps1
tools/upgrade-080.txt
tools/upgrade-081.txt
tools/upgrade-082.txt
tools/upgrade-083.txt
tools/upgrade-084.txt
tools/upgrade-085.txt
build/online/inventory.json
dist/private/PhotoSweep-0.8.6-Windows-x64-Python.exe
dist/private/PhotoSweep-0.8.6-Windows-x64-Python.exe.sha256
~~~

The [hosted validation procedure](WINDOWS_TESTING.md#private-github-hosted-windows-trial) uses a separate, temporary four-entry private input for one automated Windows Server job. Keep all three installers out of Git and out of all public assets. Revalidate each rebuilt or newly signed setup. For a future signed trial replace the unsigned-only input policy through a separate review. The [SignPath assessment](SIGNING.md#signpath-foundation-assessment) describes unresolved conditions. Production signing is pending.

## Phase 26 private 0.8.6 candidate

This unsigned Python edition was built after the v0.8.6 source tag. The private build used an independent, non-synced local directory. The compiler signature was valid and all 11 pinned engine files matched. The setup contains 32 installed files and seven temporary checks. Each embedded file matched its inventory. Local screening found no matches in the four private installers and their 143 payload entries. No installer went to GitHub.

All five trials used the same candidate on a non-elevated Windows 11 development machine with isolated directories and synthetic data. Every process returned its expected exit code. Of 82 checks, 47 expected success and 35 expected setup to stop. Same-version attempts returned 1. Other deliberate refusals returned 7.

| Mode | Expected results | Installation path tested |
| --- | --- | --- |
| Fresh | 12/12 | New environment, removal and same-directory reinstall |
| Upgrade085 | 19/19 | 0.8.5 to 0.8.6 with external Python |
| Chain085 | 18/18 | 0.8.0 through 0.8.5 to 0.8.6 with inherited runtime |
| Upgrade082 | 17/17 | 0.8.2 to 0.8.6 with external Python |
| Chain082 | 16/16 | 0.8.0 through 0.8.2 to 0.8.6 with inherited runtime |

The four upgrade trials preserved the populated SQLite history, two settings and preference fixtures and two synthetic archives through upgrade and uninstall. Checks covered SHA-256 and modification times. Both 0.8.5 layouts rejected a missing, edited or linked migration guide. Both 0.8.2 layouts protected an unrelated guide. Each upgrade reopened the database and verified four distinct exports across two destinations. All temporary registrations and shortcuts were removed.

A separate per-user installation passed file, shortcut and startup checks. The installed desktop rehearsal used ten generated media items and isolated history. See [the measured pilot](PERFORMANCE.md#phase-26-installed-rehearsal). These results cover this development machine only. Keep the installer, runtime, checksums and logs private. Before any binary release, sign setup and the uninstaller, verify their publisher and timestamps and repeat the trials on clean Windows 10 and 11 snapshots.

## Phase 24 private 0.8.5 candidate

The public v0.8.5 release remains source-only. This subsequent unsigned build was compiled in a non-synced directory under local AppData with a verified Inno compiler and 11 checked engine files. All 38 installer inputs matched the inventory, including 32 installed files. The local screening of the candidate and the two private trial baselines reported no matches across 107 payload entries.

| Windows 11 development PC | Result | Coverage |
| --- | --- | --- |
| Fresh | Passed | Missing prerequisites, new install, Start menu command, removal, same-path reinstall and final uninstall |
| Upgrade084 | Passed | Registered 0.8.4 using an independent Python environment |
| Chain084 | Passed | 0.8.0 upgraded to 0.8.4 then 0.8.5 with its inherited runtime |
| Upgrade083 | Passed | Previous layout with no installer-owned migration guide |

The two 0.8.4 trials refused a missing, edited or hard-linked guide and a redirected destination. After restoring the test files, both upgrades used the registered location. In all three upgrade trials the five synthetic data files kept their SHA-256 digests and modification times through upgrade, launch, verified export and removal. The application re-opened the existing database and rechecked exports to two destinations. Settings and preferences were preservation fixtures. The app keeps individual review choices in memory.

Keep the installer hash, exit records and 12-file private test kit outside the checkout. Only the local developer machine was used. Signing, clean consumer Windows testing and publication approval are outstanding. A signed or rebuilt installer needs new evidence.

## Phase 22 private 0.8.4 candidate

This unsigned development build uses working-tree changes made after the public 0.8.4 source tag. Keep it private. The local check matched all 37 payload entries, including 32 installed files. The compiler signature and 11 engine inputs were checked. The local privacy scan reported no matches across the three test installers and their 104 entries. Keep the private validation input and the separate 11-file clean Windows kit outside Git.

| Windows 11 Home development PC | Process results | Scope |
| --- | ---: | --- |
| Fresh | 12/12 | Prerequisite failures, install, launch, removal and same-directory reinstall |
| Upgrade083 | 17/17 | Standalone 0.8.3 to 0.8.4 |
| Chain083 | 16/16 | 0.8.0 via 0.8.3 to 0.8.4 with the inherited runtime |

Both upgrade trials exercised refusals for a different destination, conflicting guide or notice and edited program files. The previous application still launched. The successful in-place upgrades preserved all five generated data files through migration and removal. The test confirmed registration, shortcut startup, application self-test, intact inputs and verified output. The installer digest, process exit codes, timings and benchmark summaries are held under ignored build output. No hosted trial was run for this candidate.

The separate [two-account rehearsal](MIGRATION.md) used a verified copy of this application with a dedicated external runtime. See [performance results](PERFORMANCE.md). Before publishing any binary, assign a distinct version to the reviewed changes, build from its matching committed source and repeat the applicable upgrade matrix, interactive clean-system tests and signature checks on the final bytes. Keep v0.8.4 source-only.

## Phase 20 private 0.8.3 candidate

This unsigned Python edition includes in-place 0.8.2 upgrades and optional restoration of modification times on exported copies. The published v0.8.3 source tag predates these changes. Keep the installer and logs private. The installer and all 35 inputs matched the candidate inventory. A pre-upload scan of three setup files and their 101 payload entries returned no findings.

| Automated trial | Fresh and reinstall | Standalone 0.8.2 | 0.8.0 via 0.8.2 | Direct 0.8.0 |
| --- | --- | --- | --- | --- |
| Windows 11 Home development PC | Passed | Passed | Passed | Not run |
| Windows Server 2025, standard account | Passed | Passed | Passed | Passed |

The local records cover 42 expected process exits. The local chain began with a separately verified 0.8.0 setup. One private hosted job took 154 seconds and recorded 54 expected process exits including deliberate refusals. The runner verified the installer digests, Python 3.12 x64 prerequisites, native imports, shortcut command with offscreen Qt, registration, file preservation and uninstall. Both environments exercised the two-account Takeout migration after each 0.8.2 upgrade. No personal media was used.

Use the [consumer test procedure](WINDOWS_TESTING.md) for interactive validation on clean Windows 10 and 11 images. Repeat the checks for a build from reviewed matching source after signing and timestamping both setup and uninstaller. Recheck distribution notices, dependencies and the binary release gate before requesting publication. Keep the source-only tag unchanged.

## Phase 18 private 0.8.2 candidate (historical)

The application payload still reports 0.8.2. The packaging changes follow the v0.8.2 source release. Keep this unsigned candidate private. The public ZIP cannot reproduce the new installer. Preserve the existing tag and prepare a reviewed matching source revision before a binary release.

- The new installer contains 31 installed files and three temporary inputs. The private screening run verified all 99 payload hashes across the original 0.8.0, 0.8.1 and revised 0.8.2 setups. No credential or personal-identifier patterns remained flagged.
- Windows 11 Home build 26300 passed fresh install and reinstall, standalone 0.8.1 upgrade and the 0.8.0 through 0.8.1 upgrade. The local harness recorded 22 successful exits, three same-version refusals and 13 protected refusals. The initial 0.8.0 setup exited successfully before the harness resumed the chained trial.
- The first hosted trial reached successful standalone upgrade and removal. The post-uninstall test omitted the target directory. It tested the default path and returned 0 instead of the expected 7. The corrected harness always supplies the occupied test directory for this check. The candidate bytes did not change.
- A separately authorized retry on Windows Server 2025 build 26100 passed all four modes in 208 seconds without an Administrators SID. The job used Python 3.12.10, 13 pinned wheels, a separate empty environment and offscreen Qt. Dependency checks and native imports passed. All 50 exit codes matched. Thirty processes returned 0, four same-version refusals returned 1 and sixteen prerequisite or protection checks returned 7.
- The temporary private draft, installer ZIP and four variables were removed. No Actions artifacts or caches remained. The only public downloads are source and its checksum. Ignored build/phase18 contains validation.json, the first job diagnostics, the successful job records and the consumer-kit directory. These tests establish automated behavior for the specified unsigned installer only.

## Phase 17 automation results (historical)

The private unsigned 0.8.2 setup was built from a fresh extraction of the published ZIP. All 78 files matched tag v0.8.2 at 0a1ed3a. The reviewed compiler and 11 engine inputs passed verification. The build contained 33 project inputs including two temporary checks. Setup product name, version, unsigned state and SHA-256 matched the private evidence. Keep the digest and the executable outside Git.

- A local Windows 11 Home build 26300 trial used a new runtime with 13 hash-verified wheels and a separate empty Python 3.12 environment. The missing dependencies produced exit 7. The prepared runtime passed the fresh trial and remained functional after uninstall.
- The Windows 11 development PC also passed the 0.8.0 upgrade, including rejection of redirected, conflicting and modified destinations. Across all three local trials 40 expected process results matched. Only the synthetic markers remained in four test locations. Registration and shortcut checks were clear. The external runtime remained usable.
- A private GitHub-hosted Windows Server 2025 build 26100 job ran both real setups under a temporary standard user with Python 3.12.10 and offscreen Qt. The 129-second run matched all 22 expected results. Fourteen successful processes returned 0, two same-version refusals returned 1, and six prerequisite or conflict refusals returned 7. The original 0.8.0 upgraded in place. The private draft, asset and temporary settings were removed. No Actions artifacts or caches remained.
- The local 0.8.1 trial confirmed that the installer refuses in-place migration. The old application launched again with unchanged hashes. Its removal preserved synthetic data. Setup refused the occupied folder and installed 0.8.2 in a new location.
- The local validation.json under ignored build/phase17 records the source commit, exact digests, 40 local and 22 hosted results. The separate consumer-kit directory contains the matching unsigned setup, verification material, test scripts and procedure.
- These trials do not establish clean consumer OS or interactive compatibility. Follow [Windows testing](WINDOWS_TESTING.md) on pristine Windows 10 and 11 x64 snapshots. A newly signed or rebuilt installer needs its own results.

## Phase 15 automation results (historical)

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
- [x] Verify fresh setup, the direct 0.8.0 upgrade and both 0.8.1 upgrade paths under a standard user on Windows Server with the unsigned Phase 18 candidate.
- [x] Verify fresh setup, reinstall, the direct 0.8.0 upgrade and both 0.8.2 upgrade paths with the unsigned Phase 20 candidate on Windows Server.
- [x] Check the unsigned Phase 22 build locally for fresh setup, reinstall and both 0.8.3 upgrade paths.
- [x] Verify fresh setup, reinstall, both 0.8.4 upgrade paths and the 0.8.3 regression with the private Phase 24 candidate locally.
- [x] Verify the private Phase 26 candidate locally for fresh setup, reinstall, 0.8.5 and 0.8.2 upgrades with both runtime layouts and installed migration rehearsal.
- [ ] Build from a reviewed matching source revision and repeat all binary checks for that exact installer. Keep earlier private candidates separate from v0.8.6.
- [ ] For the Python edition, confirm prerequisite handling, failure recovery, shortcut launch, removal and reinstall on clean systems. Do not attach the old frozen setup.
- [ ] For the frozen edition only, resolve all [native redistribution findings](THIRD_PARTY.md), including actual FFmpeg codec dependencies, corresponding source and Qt notices. Regenerate the frozen-file inventory.
- [ ] Repeat fresh installation, upgrade and removal in clean Windows 10 and 11 x64 environments without development tools. Repeat with and without the optional external tools and manually check launch and exports.
- [x] Review signing approaches and verify the signature checker using a trusted compiler, an incorrect publisher and unsigned setup.
- [ ] Select an approved public identity, sign the installer and uninstaller, verify timestamps and repeat validation on the exact final bytes. Keep all credentials outside the repository.

The tested Windows artifacts are unsigned. PyInstaller reports an optional hidden import for scipy.special._cdflib absent from the pinned SciPy distribution. The visual hashing path is included in the installed smoke test. Reassess the hook when updating SciPy or PyInstaller.
