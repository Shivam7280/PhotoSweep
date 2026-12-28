# Private Windows installer tests

## 1.0.0 standalone edition

Use the [standalone build and trial commands](RELEASE.md#standalone-windows-x64-candidate) on isolated test machines. Supply only approved private installers, checksums, test script and generated fixtures. A developer checkout, Python, OCR installation, package download or earlier private staging directory must not be needed at runtime.

1. Use separate clean Windows 10 and 11 x64 images with standard local accounts. Record the OS build, SHA-256 from an independent trusted record and publisher status. Keep Defender, SmartScreen and UAC enabled. Keep personal files off test machines.
2. Check setup while offline, Start menu launch, all eight pages, English OCR, local AI, photos and video. Follow [the generated rehearsal](MIGRATION.md) with copied sample archives. Verify the expected original and output hashes. Test a named camera zone near midnight.
3. Verify the installed launcher and uninstaller signatures for signed trials. Remove via Windows Settings. Recheck shortcuts, registration and retained synthetic history. Reinstall and confirm the counts. Restore the clean snapshot before the next trial.
4. Test the previous standalone build in place with the pinned 0.8.0 baseline. Also test side-by-side installation with a working legacy 0.8.6 Python edition using generated history. Confirm independent shortcuts and removal in either order. Keep the old runtime while the Python edition remains installed.
5. Log every exit code and unexpected dialog privately. A standard-user trial on a development machine or Windows Server does not certify clean Windows. Repeat the matrix after signing.

## Historical Python edition


This is an engineering test kit for the PhotoSweep Python edition. Do not publish, email or attach it to an issue. Test only on a disposable account. The scripts perform real per-user installations, create shortcuts and uninstall the test application. Never run these trials where a real PhotoSweep installation or personal collection is present. Use only generated fixtures.

## What qualifies as a clean run

Use independent, freshly provisioned Windows 10 and Windows 11 x64 images or restore clean snapshots. No developer environment, saved PhotoSweep configuration, cached runtime or private trust roots should be present. Keep security settings enabled. Record the Windows edition and build, snapshot or provisioning method, Python version, optional tools, setup SHA-256, signing result and observed behavior. Use identifiers that do not reveal personal or host details. A new venv, another directory, Windows Server CI or a restricted PATH on a development PC is insufficient.

Review the kit before use. The approved setup checksum should be obtained independently. Compare it with the EXE, checksum file and inventory. Confirm an unsigned candidate stays within internal testing. A signed trial needs a trusted Microsoft SDK SignTool on the validation host and the independently approved certificate thumbprint. The test checks both the installer and the installed uninstaller.

## Procedure

1. Start from a clean snapshot. Try setup without a selected interpreter and with an empty Python environment. Check that no application files or registration are left behind. Cancel a setup interactively before installation and check again.
2. Prepare a trusted, dedicated Python 3.12 x64 environment outside the app directory. It must contain PySide6 with QtSvgWidgets, Pillow, NumPy, ImageHash, SciPy, PyWavelets, ONNX Runtime, PyAV, OpenCV and their dependencies. Keep the runtime installed. Do not install PhotoSweep itself in that environment. Use PowerShell 7. Run the fresh test without network access when feasible. Do not disable OS trust checks.
3. Restore the clean snapshot. For the upgrade trial install the registered python.org 3.12 x64 interpreter and pip. The test requires the separately held original private PhotoSweep-0.8.0-Windows-x64-Online.exe in dist/private. It is omitted from the kit. Use it only in an authorized isolated trial. That legacy setup downloads its pinned upstream dependencies. Its hash is checked before use. Keep network access available for that step.
4. From the kit root run the commands below on the appropriate separate snapshots. Supply an absolute interpreter path. The empty parameter table is for private unsigned tests only. For a signed candidate set both fields on each test system. Do not change execution policy to run an untrusted script.

~~~powershell
$verification = @{}
# Signed trial only
# $verification = @{ SignTool = $sdkTool; ExpectedThumbprint = $approvedThumbprint }
.\tools\test-online.ps1 -Mode Fresh -RuntimePython 'C:\TestRuntime\Scripts\python.exe' @verification
# Separate upgrade snapshot
.\tools\test-online.ps1 -Mode Upgrade @verification
~~~

5. Inspect the test result. Fresh checks include exact installed files, rejection of invalid targets, removal, same-path reinstall and preservation of an occupied directory. Upgrade checks include rejection of redirection, a notice conflict and an edited program file before an in-place upgrade. Both modes run the registered shortcut command with a self-test, verify generated exports, then remove the installation. The script writes a successful result only after final checks. It leaves temporary markers and logs for diagnosis. Do not share raw logs. If a run fails, inspect the isolated state and restore the snapshot before retrying.
6. In a separate interactive trial launch from Start, review synthetic photos and a generated Takeout ZIP, preview dates, export two collections, independently verify hashes and confirm the input files remain unchanged. Repeat with and without optional tools. Check blocked and failed prerequisites, interrupted installation, cancellation, upgrade after closing the app, shortcut behavior, removal and reinstall. Confirm the original interpreter and external media are untouched.

## In-place upgrades from 0.8.1 through 0.8.5

Restore a separate snapshot for each mode. These scripts target 0.8.6. Keep evidence for earlier builds separate. Use the verified Phase 24 Python edition for 0.8.5 and the Phase 22 edition for 0.8.4. Both 32-file manifests include MIGRATION.md. For the stable 0.8.2 source version, use the verified private Python setup with its own digest. Check refusals for a missing, hard-linked or edited guide, then restore a verified regular copy. Older versions must reject an unexpected guide. Keep all installers and temporary test paths outside synced locations. Use the matching installer, test scripts and independent approved SHA-256 values. Keep the previous private setups in dist/private on the test host, separate from the consumer kit. Only legacy trials require the 0.8.0 network installer.

| Mode | Initial installation | Runtime during upgrade |
| --- | --- | --- |
| Fresh | None | Dedicated Python environment |
| Upgrade085 | Standalone 0.8.5 | Select the trusted 0.8.5 environment again |
| Upgrade084 | Standalone 0.8.4 | Select the trusted 0.8.4 environment again |
| Chain085 | Original 0.8.0 upgraded to 0.8.5 | Existing runtime inside the installation |
| Chain084 | Original 0.8.0 upgraded to 0.8.4 | Existing runtime inside the installation |
| Upgrade083 | Standalone 0.8.3 | Select the trusted 0.8.3 environment again |
| Chain083 | Original 0.8.0 upgraded to 0.8.3 | Existing runtime inside the installation |
| Upgrade082 | Standalone 0.8.2 | Select the trusted 0.8.2 environment again |
| Chain082 | Original 0.8.0 upgraded to 0.8.2 | Existing runtime inside the installation |
| Upgrade | Original 0.8.0 | Existing runtime inside the installation |
| Upgrade081 | Standalone 0.8.1 | Select the trusted 0.8.1 environment again |
| Chain081 | Original 0.8.0 upgraded to 0.8.1 | Existing runtime inside the installation |

~~~powershell
# Use separate, absolute Python paths to the prepared and empty environments.
.\tools\test-online.ps1 -Mode Fresh -RuntimePython $runtimePython -EmptyPython $emptyPython @verification
# Restore a fresh snapshot before each of the following trials.
.\tools\test-online.ps1 -Mode Upgrade085 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline085SHA256 $approved085 @verification
.\tools\test-online.ps1 -Mode Upgrade084 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline084SHA256 $approved084 @verification
.\tools\test-online.ps1 -Mode Chain085 -Baseline085SHA256 $approved085 @verification
.\tools\test-online.ps1 -Mode Chain084 -Baseline084SHA256 $approved084 @verification
.\tools\test-online.ps1 -Mode Upgrade083 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline083SHA256 $approved083 @verification
.\tools\test-online.ps1 -Mode Chain083 -Baseline083SHA256 $approved083 @verification
.\tools\test-online.ps1 -Mode Upgrade082 -RuntimePython $runtimePython -EmptyPython $emptyPython -Baseline082SHA256 $approved082 @verification
.\tools\test-online.ps1 -Mode Chain082 -Baseline082SHA256 $approved082 @verification
# Earlier private 0.8.1 regression paths
.\tools\test-online.ps1 -Mode Upgrade081 -RuntimePython $runtimePython -EmptyPython $emptyPython -PreviousSHA256 $approved081 @verification
.\tools\test-online.ps1 -Mode Chain081 -PreviousSHA256 $approved081 @verification
~~~

For the 0.8.2, 0.8.3, 0.8.4 and 0.8.5 trials the previous application creates a populated scan-history database. A test helper also creates settings and preference fixtures and two generated Takeout ZIPs in an unrelated subdirectory inside the temporary installation. Check the previous version still launches after rejected redirection, changed files and an edited notice. Verify the original registration, shortcut and application files before upgrading. The database, settings, preferences, archives and synthetic markers must retain their bytes and modification times through the upgrade and removal. Settings files simulate unrelated user data. PhotoSweep currently persists scan counts in SQLite and keeps account choices and selections in memory.

The installed 0.8.6 modules re-open the existing database, match five sidecars, identify the cross-account copy, recover dates and export four distinct files to two destinations. The helper independently checks SHA-256, folder names and restored copy modification times. Retain only sanitized test records outside the isolated machine.

For interactive upgrades close PhotoSweep first. Standalone 0.8.5, 0.8.4, 0.8.3, 0.8.2 and 0.8.1 users should select their original trusted external python.exe. For a silent upgrade provide the absolute path with /PYTHON=. Inherited installations use the registered Python interpreter without site-packages. Stop and investigate any modified, missing or linked file. Never force a new install into an occupied folder.

## Evidence required before a release decision

Store one sanitized test record for each OS and mode in the private release records. Automated JSON under build/online/checks deliberately says automated-only. It does not certify a clean image or manual results. Review all applicable results per OS and complete the interactive evidence for the same installer hash. Any rebuild or new signature invalidates prior evidence for publication. Keep legacy installers, logs, compiler tools, raw certificates, reports and the kit private. The maintainer must approve publication separately.

## Private GitHub-hosted Windows trial

The [manual workflow template](tools/installer-validation.yml) is restricted to the owner, private validation repository, main branch and a new dispatch. Only install this template under .github/workflows in an isolated private repository. The public source workflow receives no installer inputs. Use the private trial only with authorization and a confirmed remaining free compute and storage allowance plus a hard zero spending limit. The confirmation input is an operator assertion, not a billing API check. The standard Windows job has a 15-minute timeout, no automatic retry, no Actions cache and no artifact upload. Account for earlier attempts and billing rounding before another dispatch. Keep private repository log retention at one day.

1. Review all three EXEs. Check the independent baseline080.json and baseline085.json inventories and the candidate inventory.json in build/online. Set PREVIOUS_SHA256 to the approved 0.8.5 digest. Set the local CANDIDATE_SHA256 environment variable to the independently reviewed lowercase SHA-256 of the matching unsigned 0.8.6 setup. Run `.\.venv\Scripts\python.exe tools/scan_installer.py` locally. For these exact Inno builds it checks pinned setup hashes and every LZMA2 member against their respective inventories. It scans raw bytes and payloads for local identifiers, paths, email, credentials and other selected patterns, ignoring specific Inno help placeholders. Review any findings locally. Pattern matching cannot exclude every possible identifier. Use only the output of a successful scan.
2. Review the four entries in ignored `build/online/checks/validation.zip`, the three installers and reduced inventory. Verify its SHA-256 independently. In the private repository set Actions variables VALIDATION_REPOSITORY to the exact owner/repository, KIT_SHA256 to the approved ZIP digest, PREVIOUS_SHA256 to the approved 0.8.5 digest and CANDIDATE_SHA256 to the approved setup digest. The [fetcher](tools/fetch_validation.py) requires lowercase hexadecimal digests. Keep those settings outside the public tree. Any changed candidate needs a fresh review and updated pins. The trial accepts only these unsigned builds. Never commit the kit. Confirm the validation repository is private, owner-only and isolated from other repositories. Its test commit needs only the workflow, fetcher, hosted wrapper, test-online.ps1, trial_data.py, upgrade-080.txt, upgrade-081.txt, upgrade-082.txt, upgrade-083.txt, upgrade-084.txt, upgrade-085.txt and windows-runtime.txt.
3. Put the verified kit in a temporary **unpublished draft** in that private repository. Confirm the uploaded digest. Dispatch with the numeric asset ID and cost confirmation. The draft requires repository contents write permission for this one gated job. Checkout does not persist credentials. Only the fetch step receives the token in its environment. It verifies repository privacy, bundle digest, member names, all three setup hashes and unsigned inventory before writing new files. Never publish the draft.
4. The [hosted wrapper](tools/hosted_validation.ps1) provisions a temporary local standard user and launches a limited process with its own profile. It checks the actual token and absence of the Administrators SID, registers the runner's Python 3.12 x64 in that account, creates a separate environment, installs 13 hash-pinned wheels and checks pip and native imports. It runs Fresh, Upgrade085, Upgrade and Chain085 with offscreen Qt and a restricted PATH. Only the temporary test user runs setup. The legacy baseline still downloads its own pinned packages. No optional command-line tool is required. The wrapper writes stage and process events immediately, sets a 60-second limit for the first child message and a 13-minute process limit. It removes the temporary account on exit. GitHub discards the VM.
5. Check the private job log for setup stages, process IDs, per-process start times, durations, the standard-user assertion, imports, verified digests and four JSON records. Successful setup, Python launches and removal must return 0. The same-version refusal must return 1 and prerequisite, edited-file, notice and destination refusals must return 7. A timeout or unrelated failure is a failed trial. A verified download alone establishes no installer results. Save only the sanitized records in ignored storage, then remove the temporary settings, draft and asset. One day of Actions log retention does not expire draft assets.

[GitHub's Windows runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) start with administrative access and development tools. These trials exercise a standard account on Windows Server with preinstalled software. They cannot establish interactive Start menu behavior, SmartScreen prompts, optional tools, or clean Windows 10/11 compatibility.
