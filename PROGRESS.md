# Progress

## Acceptance fixes for 1.0.0

- Added a bounded OCR retry with cancellation checks and regression tests. Only a smaller in-memory preview is used for the second attempt.
- Isolated the Windows packaging search path. A real build replay rejected unrelated DLL sources. An isolated application freeze passed origin checks and the offscreen self-test. The existing private installation and its setup were left unchanged.
- Completed the private native component review with a hold on distribution. See [the findings](NATIVE.md). Clean client Windows trials, trusted production signing, real migration acceptance and publication approval are pending. The public Windows check requires at least 153 tests with zero skips.

## 1.0.0 standalone candidate · private testing

- Added IANA camera clocks for naive dates, single conversion of explicit instants, daylight-saving conflict checks and seekable large-video metadata reads. Improved document precision on synthetic textured and highly coloured scenes. Image review remains advisory.
- Added optional capture tags on supported new JPEG and QuickTime-family copies. Verified independent ExifTool and FFprobe reads across midnight, identical decoded pixels and video frames, unchanged input hashes and timestamps, and correct calendar folders. Regression tests cover unchanged video packets, preserved EXIF and quota accounting.
- All 150 tests passed locally without skips. Dependency checks passed. The eight-page source launch reopened synthetic 0.8.6 scan history unchanged. The public Windows workflow now requires at least 150 tests and English OCR.
- Two generated Takeout accounts produced 10 matched items, two exact groups, one visual pair, a screenshot, a document and four quality flags. Eight byte-identical copies across two quotas passed manifest and date checks. Eliminated 3,197,629 of 7,745,989 bytes. This small fixture is a functional check, not an estimate for personal libraries.
- The private unsigned x64 candidate includes Python, English Tesseract, zoneinfo, ONNX Runtime and media libraries. Local fresh installation and in-place upgrade from the standalone 0.8.0 baseline passed startup and removal checks with development paths removed. Synthetic databases, settings, preferences, ZIPs and a user-created file survived the upgrade and uninstallation. The Python 0.8.6 edition has a separate registration and is retained.
- Public release is pending approval, a supervised two-account pilot, a Google timeline check, native dependency clearance, production signing and clean Windows 10 and 11 x64 trials. No personal inputs or installer binaries are part of the source package.

## Phase 26 - Private 0.8.6 installer and migration rehearsal

The private setup now accepts registered 0.8.5 Python installations at their existing location. It checks 32 owned files against the verified Phase 24 build. Missing, changed or linked files stop the upgrade. The 0.8.2 path still refuses to replace an unrelated migration guide. These changes follow the public source tag. The public release remains source-only.

Windows CI now requires at least 137 tests with no skips. The [local upgrade procedure](WINDOWS_TESTING.md#in-place-upgrades-from-081-through-085) covers both external and inherited Python runtimes. Keep installer trials, generated account libraries, private migration copies and exports in separate local folders outside Git and sync services. Production signing and clean Windows 10 and 11 x64 testing remain pending.

All 137 tests passed without skips and pip reported no dependency conflicts. Five [private installer trials](RELEASE.md#phase-26-private-086-candidate) produced 82 expected process results on the development PC. Each of the four upgrade trials preserved all five synthetic profile files through removal. The final per-user installation passed the Start menu launch check and a separate automated eight-page rehearsal with temporary history. Both generated archives stayed unchanged. Personal libraries have not been tested.

## Phase 25 - 0.8.6 source-only pre-release

The source package includes the Phase 24 setup changes, the pinned 0.8.4 file list and regression tests for both upgrade layouts. Windows CI now requires at least 126 tests and rejects any skip. The [publication checklist](RELEASE.md#github-publication-gate) requires green runs on the branch and tag plus a byte comparison of the source ZIP with the reviewed commit.

The [release notes](RELEASE_NOTES.md) cover installing from source and rehearsing with generated archives. The earlier unsigned installer stays private. Production signing, validation of the exact signed build and clean Windows 10 and 11 trials remain open.

## Phase 24 - Private 0.8.5 Windows upgrade

The Python installer now accepts the verified 0.8.4 edition at its existing location. Setup checks its 32 installed files, including the migration guide. The guide must be original and unlinked. Earlier versions still protect an unrelated file in that location. Standalone installations use a trusted external Python environment and inherited installations keep the runtime installed by 0.8.0.

Build and test in an independent local workspace outside synced folders. The manifest regression test now mirrors the temporary files extracted by Inno Setup and also rejects a hard link to an otherwise valid manifest. The [Windows testing procedure](WINDOWS_TESTING.md) includes the two 0.8.4 upgrade paths, prior-version controls and synthetic data preservation checks. Keep the installer, private test inputs and diagnostic records outside Git. The published v0.8.5 tag remains source-only.

All 126 tests passed without skips. Both 0.8.4 upgrade paths, the 0.8.3 regression, fresh setup, startup, removal and same-directory reinstall passed on the Windows development machine. The [private trial record](RELEASE.md#phase-24-private-085-candidate) describes the scope. The ten-item rehearsal verified eight exported copies and dates, two duplicate groups and unchanged inputs. Production signing and clean Windows 10 and 11 trials remain pending.

## Phase 23 - 0.8.5 source-only pre-release

The source release includes the [generated migration rehearsal](MIGRATION.md), safer exact-copy selection, clearer account allocations and a one-click recheck of all destinations used by the last export. Source users can generate the two sample ZIPs locally. The download contains no sample media, personal libraries or Windows installer.

The Windows workflow checks English OCR and requires at least 115 tests with zero skips. The [release procedure](RELEASE.md) checks source contents against the reviewed commit, requires successful branch and tag builds and compares published assets with their local checksums. The earlier installer trials apply only to the private 0.8.4 development build. Trusted signing and clean Windows 10 and 11 testing remain pending.

## Phase 22 - Private migration rehearsal

The [migration guide](MIGRATION.md) starts with two generated Takeout accounts and ends with a checklist for working copies of real libraries. No personal export was used. The private pilot has a separate practice history. The desktop now shows Takeout source names, offers next-step navigation and displays destination utilization and date status. Changing the source list clears the multipart choice. Exact-copy selection prefers known Takeout evidence and leaves inconsistent groups for manual review. Changes to Timeline invalidate automatic exclusions. The export screen retains the final allocation and can recheck all used manifests in one action. Scanning rejects linked ancestors.

Inspected all eight pages at 1080 × 720 and 900 × 625 using the Windows Qt platform. The packaged application matched ten sidecars, identified two exact groups across the accounts and retained two visually similar JPEGs. English OCR and the bundled model flagged a screenshot and a document. Four samples received quality flags. All ten files had dates. Both destinations passed verification with eight files across six year/month buckets. Independent checks confirmed SHA-256, modification times, full-resolution JPEG dimensions, original EXIF timestamps and unchanged input archives. A separate decode compared the pixels of all seven exported photos and all three frames of the generated silent video with the archive inputs. PhotoSweep leaves embedded tags untouched. A date recovered only from JSON can be lost on re-upload. Keep the original archives, private manifests and backups.

The [measurements](PERFORMANCE.md) cover three successful timed runs and a separate 100,000-entry workload. An earlier image review assertion failed under concurrent testing. Additional diagnostics and subsequent runs did not reproduce it. The [private Windows record](RELEASE.md#phase-22-private-084-candidate) covers local setup and upgrade testing. Single-file confirmations and results now use the singular and explain when the copy time is ineligible. All 115 tests passed with warnings treated as errors and zero skips. Both the development and dedicated pilot environments passed dependency checks. The 0.8.4 installer contains local changes after the public source tag. No new release or hosted installer run was made. Clean Windows validation, trusted production signing and a pilot on approved copies remain open.

## Phase 21 - 0.8.4 source-only pre-release

Prepared the Phase 20 changes for source distribution. Updated the package, desktop title, setup recipes, release notes and download instructions. The export confirmation now puts the number of eligible copies on a separate line. The two-account desktop test checks this text before approving the synthetic export.

The Windows workflow installs English Tesseract and requires all 103 tests to run. The [release procedure](RELEASE.md) covers branch and tag validation and comparison of published downloads with the reviewed source archive. Only the named source ZIP and checksum belong on the [pre-release](https://github.com/Shivam7280/PhotoSweep/releases/tag/v0.8.4). Windows installers, generated collections and test logs stay private.

## Phase 20 - Private 0.8.3 migration trial

The Python edition now upgrades registered 0.8.2 installations with either a standalone Python environment or the runtime inherited from 0.8.0. Setup checks the old files against a pinned manifest. The two upgrade trials preserved a populated SQLite database, settings and preferences files, and two generated Takeout libraries through upgrade, launch, export and removal. The settings files simulate user data. PhotoSweep persists scan summaries and keeps selections and account choices in memory.

Two independent Takeout ZIPs supplied four photos, one video and five matched sidecars. One exact pair crossed the two accounts. After excluding one copy, export verified four files across two destinations, including two distinct photos with the same name. The optional **Set copy times** control restored four modification times from known instants. The tests verified year/month paths, SHA-256 and timestamps and detected a subsequent timestamp change. Source ZIPs and embedded metadata stayed unchanged.

All 103 local tests passed with warnings treated as errors. Dependency checks and the eight-page desktop launch passed. The [dedicated English OCR workflow](https://github.com/Shivam7280/PhotoSweep/actions/runs/50872636268) ran the 91 existing tests with zero skips. Only the workflow went to the public branch during Phase 20.

Three local trials recorded 42 expected process exits. One private Windows Server job under a standard account completed four trials with 54 expected exits in 154 seconds. See the [validation record](RELEASE.md#phase-20-private-083-candidate). The unsigned candidate differs from the source-only pre-release. Production signing, clean Windows 10 and 11 validation and approval to publish a matching build remain pending.

## Phase 19 - 0.8.3 source-only pre-release

Aligned the project version, desktop title, packaging recipes, test harnesses, release notes and Windows source instructions. The source packager now checks an explicit documentation list, additional credential and home-directory patterns, linked output paths and the exact bytes of every archive entry. Setup verifies both upgrade manifests against their reviewed hashes before trusting their paths.

All 91 local tests passed on Python 3.12 with warnings treated as errors. Dependency checks passed. The desktop entry point displayed version 0.8.3 and eight pages using a temporary history database. All test inputs were synthetic.

Only the source ZIP and its checksum are intended for the [v0.8.3 pre-release](https://github.com/Shivam7280/PhotoSweep/releases/tag/v0.8.3). The private Windows installer tests below cover earlier 0.8.2 builds. Production signing, clean Windows 10 and 11 installation and upgrade testing, and final binary review remain pending.

## Phase 18 - In-place 0.8.1 upgrades

The private 0.8.2 Python installer upgrades both standalone 0.8.1 and installations that went through 0.8.0. Standalone upgrades require a trusted Python selection. Legacy upgrades reuse the original runtime. Setup verifies the registered path, version-specific file hashes, uninstall files and dependency imports before writing. The private build includes packaging changes after the published source tag.

All 87 tests passed with warnings treated as errors. Dependency checks passed. On the Windows 11 development PC, fresh setup, the standalone upgrade and the chained upgrade passed. The original 0.8.0 baseline was installed separately and verified before resuming the chain. The three completed records contain 38 matching process exits. The earlier 0.8.2 build and its evidence remain separate.

The first local and hosted standalone trials exposed a test error after successful upgrade and uninstall. The occupied-directory check omitted the destination, so setup installed to the default per-user folder. The local copy was identified by its exact file set, test interpreter and creation times and removed with its own uninstaller. The corrected test supplies the occupied path explicitly. Local checks found no registration, shortcut or default installation. Synthetic markers survived. Only generated media was used.

After correction, a single private Windows Server 2025 job passed all four modes under a temporary standard user. All 50 process exits matched in 208 seconds. The 94-second failed attempt and the successful job are recorded separately. The temporary private draft, input ZIP and settings were removed. No hosted artifacts or caches remained. The private evidence and consumer test kit are in ignored build/phase18.

The [release checklist](RELEASE.md) tracks the remaining clean Windows 10 and 11 interactive trials, trusted signing of setup and uninstaller, provider eligibility, matching source and final verification. The public v0.8.2 release remains source-only.

## Phase 17 - Private 0.8.2 Windows installer (historical)

Built the unsigned application-only installer from a fresh extraction of the published source. All 78 source files matched v0.8.2 at 0a1ed3a. The compiler signature and 11 engine inputs passed verification. Screening verified both setup digests and all 65 extracted members of the 0.8.0 and 0.8.2 installers. No unresolved privacy matches remained.

Fresh install, shortcut launch, synthetic import and export, reinstall and removal passed locally with a dedicated Python 3.12 environment. Setup rejected an empty Python environment. The registered 0.8.0 installation upgraded in place using its existing runtime after three conflict refusals. That build excluded the private 0.8.1 edition from in-place migration. Tests confirmed the refused upgrade preserved its files, shortcut and startup. Removal and replacement in a new directory retained the generated marker.

One private Windows Server 2025 trial passed all 22 process checks in 129 seconds under a verified standard user. The temporary draft, installer input and job variables were removed. No Actions artifacts or caches remained. All 81 regression tests and both pip checks passed. The [test procedure](WINDOWS_TESTING.md) covers clean snapshots, the new missing-dependency and replacement tests and the separate hosted workflow. Sanitized evidence and the clean-system test kit are local under ignored build/phase17.

The [SignPath assessment](SIGNING.md) records the first-installer eligibility and trusted-build questions. Production signing and clean consumer Windows 10/11 validation remain pending. The public v0.8.2 release is unchanged and source-only.

## Phase 16 - 0.8.2 source release

Prepared the 0.8.2 source package, release notes and checksum instructions. The desktop title, project metadata and packaging recipes agree on the version. The source generator checks the classifier digest and restricts packaging scripts to reviewed filenames. The read-only public Windows job checks the tag against the package version. The installer trial is an inactive template with separate private configuration. No Windows binary or installer test data belongs in the public release.

Local validation passed all 77 tests with warnings treated as errors, pip check, an offline wheel build, the offscreen desktop launch with temporary history and a synthetic two-account export. The earlier 0.8.1 Windows Server results below apply only to that private build. Clean Windows validation and production signing remain pending.

## Phase 15 - Installer testing and signing preparation

The private 0.8.1 application-only installer now has PhotoSweep product and version metadata. Both local trials on Windows 11 Home build 26300 used the [same unsigned setup](RELEASE.md#phase-15-signing-and-private-testing). Fresh installation, the Start menu command with synthetic tests, same-folder reinstall, upgrade from the original 0.8.0 Python installation and removal passed. Edited installation files, notice conflicts, redirection and occupied destinations were protected. Successes returned 0, same-version rejection returned 1 and invalid prerequisites or destinations returned 7. The external runtime still passed dependency and native import checks after removal.

Before transferring the private input, the local scanner matched 32 baseline members and 33 candidate members against their inventories and screened both setup files and decompressed contents. The password switch matches were Inno help placeholders. The repeat scan found no outstanding indicators. The three-entry input used an unpublished draft in a separate private repository with no Actions artifact upload or cache. Actions log retention was one day. No user collection, local logs, runtime directory or signing credentials were uploaded.

The first Windows Server job could not read the draft with a read-only token. A permission limited to the private, owner-dispatched job fixed the download. The second verified both installer digests but hit the 22-minute GitHub limit without reporting the scheduled task's progress. Its internal deadline started later and could not diagnose a stuck startup before cancellation. The specific stalled operation was not observable. Preserved duration, status and verified hash evidence locally in ignored build/online/checks/hosted-attempts.json. Replaced scheduled task polling with a profile-loaded standard-user process, progress events and shorter startup and execution limits. The revised workflow caps the entire job at 15 minutes.

All 75 tests passed with warnings treated as errors. The offline wheel and pip checks passed. The isolated kit repeated the fresh trial and recorded timestamps, elapsed time and expected and actual codes for 11 processes. The revised private job passed in 2 minutes 37 seconds on GitHub-hosted Windows Server 2025 build 26100 with Python 3.12.10 and offscreen Qt. The new process verified a standard token without the Administrators SID. All 22 expected exit codes matched. Both trials passed, including the Start menu command, synthetic self-test, native imports, integrity, preservation and uninstallation. These are automated results only. The temporary draft and its bundle were removed. No GitHub Actions artifacts or caches remained.

The ignored local hosted.json and hosted-processes.json under build/online/checks preserve both outcomes and 100 sanitized events. See the [release evidence](RELEASE.md#phase-15-automation-results) for scope.

The [store preflight and SignPath assessment](SIGNING.md) and [draft policy](CODE_SIGNING_POLICY.md) are available for review. The configured current-user profile has no selected certificate or timestamp endpoint. The signed-layout message-file check compiled in an unsigned rehearsal. Production signing, testing the exact signed bytes on clean consumer Windows 10/11 systems, publishing matching packaging sources under a new revision and explicit release approval remain pending. The public v0.8.1 tag and assets are unchanged.

## Phase 14 - Private installer validation and signing review

Added upgrade checks for hard-linked uninstaller files and a missing runtime, and guarded repeated prerequisite checks in the wizard. The private test harness verifies the declared signature state and records sanitized results bound to the setup digest. Added the [signing review](SIGNING.md) and [clean Windows procedure](WINDOWS_TESTING.md). The application-only setup build has an optional Windows certificate-store signing path. Default builds remain unsigned. This change affects the installer and test tooling after v0.8.1 was published. It does not change the existing public release.

All 68 tests passed with warnings treated as errors. The Python environment passed pip check and the offline wheel built. A separate synthetic self-test passed with the three optional command-line tools unavailable. The private 0.8.0 Python installation survived three rejected upgrade cases. The valid upgrade reused its original path and runtime, passed the shortcut command and application tests, and uninstalled while preserving synthetic data.

The private seven-file kit passed a fresh trial with a runtime-only Python environment, exact inventory check, Start menu command and same-path reinstall. Windows can finish removing the application directory after the original uninstaller exits. The harness now waits up to 60 seconds for cleanup without deleting any leftovers. The rerun passed. An occupied folder was protected, synthetic markers survived, and the external interpreter and packages still worked. Both automated records matched the same unsigned installer digest and the final registration and shortcut were absent.

SignTool accepted the timestamped Inno compiler and rejected the unsigned application installer. The helper rejected a mismatched publisher. This PC has no usable code signing identity in the checked Windows stores. No signing key was created or used. The signed build path still needs a real approved identity and end-to-end validation. Clean-OS testing was explicitly deferred. Keep the installer private.

## Phase 13 - Public source release

Published [v0.8.1](https://github.com/Shivam7280/PhotoSweep/releases/tag/v0.8.1) from f10d474. Main and tag workflows passed. The two uploaded assets were the source ZIP and its checksum. The public downloads matched the reviewed files.


## 0.8.1 - Phase 12 source candidate

Prepared version-specific release notes and reviewed the source archive boundary. The application-only private installer now checks the build engine components and preserves the Inno license verbatim. The pinned installer inputs include no third-party runtime binaries. Historical online and frozen builds remain private. Their native redistribution issues are outside the source candidate and remain unresolved for those builds.

All 66 automated tests passed on the development PC. The separate runtime-only environment passed its dependency checks. With a restricted PATH, the registered 0.8.0 Python edition upgraded in place and its Start menu command, launch, synthetic export and removal checks passed. A fresh installation also launched from the shortcut command. The fresh inventory comparison now runs before the preservation fixture is added. The rerun matched all 31 installed files plus both uninstaller files. Removal and preservation checks passed.

Clean Windows testing remains pending by agreement. See [release evidence and pending checks](RELEASE.md). No new GitHub release or tag has been published.


## 0.8.1 - Phase 11 private application-only installer

The new setup distributes PhotoSweep source, its synthetic classifier, documentation, notices and setup checks using the original Inno Setup engine. It removes automatic third-party downloads. The private frozen installer and 0.8.0 online setup remain excluded from distribution. Fresh installs require a user-maintained Python 3.12 x64 environment. The registered Python edition can upgrade from the exact private 0.8.0 baseline with its existing runtime. The external environment remains separate from new installs.

All 64 tests passed on Windows, including synthetic links and file conflict cases. Dependency checks passed. On this Windows 11 Home PC, a real isolated 0.8.0 installation survived refusal of a directory change and a conflicting new notice. The successful upgrade retained its location and runtime, verified installed hashes and passed the app self-test. The original temporary baseline had shortcuts disabled. The separate fresh test checked the actual Start menu command after correcting the harness's group assumption. Both uninstalls preserved synthetic user files. A missing interpreter selection, an unprepared Python environment and an occupied fresh directory were rejected.

The private build and checksum stay under dist/private. No clean OS or signing claim is made. The public source release remains 0.8.0.


## Phase 10 - Private Windows setup and licensing

The public v0.8.0 release remains source-only. The frozen installer is still blocked. [Native evidence](NATIVE.md) records the PyAV vendor patch affecting GPL detection and the OpenCV plugin's upstream object and source recipe. The private Python installer ships PhotoSweep source and a wheel lock. It requests consent for upstream downloads and requires registered Python 3.12 x64 with pip. It uses a separate registration and requires a new folder. In-place upgrades are unsupported for this edition.

On this Windows 11 Home development PC, all 62 automated tests passed and pip reported consistent dependencies. The separate wheel audit checked 13 downloads and inventoried 428 native files. The unsigned online setup was built with Inno Setup 7.1.1. Isolated installation and removal passed twice. The final build rejected missing silent consent and an existing folder, verified installed files, loaded all required runtime packages for the synthetic self-test, exercised local exports and removed its runtime and registration. Both synthetic user files survived. The harness uses a direct interpreter launch without shortcuts.

The [release checklist](RELEASE.md) keeps publication pending review of automatic dependency retrieval, clean Windows validation, interactive launch and signing. No personal media was needed.

## 0.8.0 - Phase 9 public source release

[PhotoSweep on GitHub](https://github.com/Shivam7280/PhotoSweep) has private vulnerability reporting enabled. The release archive now uses committed files only. Windows checks cover tests, wheel building and source validation. Public release assets are limited to the source ZIP and checksum. The installer stays private.

## 0.8.0 — Phase 8 release preparation

Prepared a source-only first GitHub release. Release notes, local verification instructions and the source archive generator are included. The Windows workflow validates the source package without publishing it.

On Windows 11 Home x64, a fresh per-user 0.8.0 installation and an in-place 0.7.0 to 0.8.0 upgrade passed in unique temporary locations. Both versions passed self-tests with Python removed from PATH. After a build wait timed out, the test checked the baseline registration, original executable hash and generated file markers before resuming. Upgrade reused the previous location and replaced the executable with the expected build. Both uninstallations removed their registrations and executables and preserved the generated user files. Neither installer requested a restart. Clean-OS testing remains pending.

All 60 automated tests passed with warnings treated as errors. The local wheel passed license and model checks. The candidate audit recorded 532 frozen files. Native codec imports and licensing need further evidence before binary distribution. See THIRD_PARTY.md and RELEASE.md. Only synthetic media was used.

## 0.7.0 — Phase 7 release candidate

Configured GPL-3.0-only for PhotoSweep, added a per-user Windows x64 installer build, local self-test, package notices, version-pinned build requirements and GitHub documentation, issue templates and Windows test workflow. The repository remains local and unpublished.

Two synthetic 100,000-item workloads completed successfully. Peak process working set stayed below 313 MiB on this machine. Deferred flat export planning and cached unchanged previews. See PERFORMANCE.md for test boundaries and individual timings.

Verified 58 tests passing with warnings treated as errors, dependency consistency, wheel license metadata and the bundled model. The standalone executable and installed executable passed native self-tests. The installer was tested in an isolated per-user location on the development machine. Installation and uninstall returned zero, and removal of the test executable and registration was confirmed.

The installer remains unsigned. Clean-machine and upgrade testing, native dependency redistribution review and GitHub publication are outstanding. The local source package contains the project and build instructions, not third-party source trees. See RELEASE.md.


## 0.6.0 — Phase 6

Implemented confirmed, read-only-source exports from folders and Takeout ZIPs. The Export page supports local destinations, manual per-account quotas, whole-file allocation previews, explicit exclusions and optional skipping of exact copies. Timeline choices drive relative paths and recorded dates. The media bytes are preserved.

Each account receives a separate Media folder and SHA-256 manifest. The worker checks source changes, available disk space, links, paths and collisions. It rereads destination bytes and checks all staged accounts before publication. Standalone verification detects modified, missing and unexpected files. Interrupted output can remain under .incomplete names. Publication across different directories is not atomic.

Verified 56 passing Windows tests with warnings treated as errors. Tested mixed compressed ZIP and folder input, two-account distribution, byte preservation, cancellation, deliberate corruption, insufficient capacity and disk space, stale inputs, junctions, unsafe paths, truncated manifests, confirmation and independent rechecking. Inspected the native two-account Timeline preview. Dependency checks passed, packaged files matched source and the installed desktop app launched successfully.

Only generated data and temporary local destinations were used. No personal media was exported and no provider was contacted. Account capacity is entered manually. Cloud authentication, live quota queries and network transfer are outside this release.


## 0.5.0 — Phase 5

Timeline now reads local and archived photo and video metadata, reconciles matched Takeout capture dates and flags disagreements. Original camera dates and explicit QuickTime capture tags take precedence. Weaker digitization, container creation and filename dates are estimates. Unknown offsets are preserved. Users can choose available evidence or leave a file undated and preview year, month or day folders. No source changes, destination writes or database migrations are involved.

Verified all 39 Windows tests with warnings treated as errors. Checked ExifTool 13.68 and FFprobe 9.1 against generated media, Pillow and PyAV fallbacks, compressed ZIP sources, conflict resolution, cancellation during external reads, malformed dates, subsecond order, UTC year rollover and collision handling. A corrupt PNG initially lacked an error note under ExifTool. The reader now checks the detected media type, with regression coverage for valid undated images too. Fixture bytes and modification times were unchanged.

Dependency checks passed. Verified packaged source and model files and a responsive native launch. No personal collection was scanned. Large archive performance and unusual camera metadata remain unverified. Future export must check the actual destination separately.




## 0.4.0 — Phase 4

Image review now checks scanned and imported photos, including ZIP entries, with Tesseract English OCR, OpenCV measurements and a local ONNX classifier. The interface presents screenshot and document suggestions, separate quality flags, previews, reasons and read issues. Dismissals are reversible within a review. No source edits or persistent OCR data are involved.

The included training script generated 96 training examples and 24 held-out examples. All 24 synthetic checks passed. No personal photos were used. This small classifier needs broader validation before its scores can be interpreted as reliable performance on real collections. Handwriting and languages beyond English are outside the current scope.

Verified 30 passing Windows tests with warnings treated as errors. Covered native English OCR on neutral filenames, an invoice in a compressed ZIP, missing OCR, timeout handling, quality checks, cancellation, privacy and the review interface. Verified the installed launcher, dependency consistency, native rendering and inclusion of the exact source files and offline model in the wheel.




## 0.3.0 — Phase 3

Implemented read-only exact duplicate groups and visual pair review for local folders, extracted Takeout sources and ZIP members. The desktop can compare an entire inventory, show per-file issues, cancel analysis and inspect side-by-side previews. Results are session-only. No automatic deletion or selection of originals is included.

Verified 25 tests on Windows with warnings treated as errors. Coverage includes forced hash collisions, resized photos, different solid colours, video sampling from ZIPs, duplicate member names, unreadable media, session-only results, cancellation, limits and the import-to-review GUI flow. Generated fixtures retained their bytes and modification times. Inspected a native Windows preview with an exact group and a similar pair. The installed editable package passed pip check.

Added PyAV for seekable FFmpeg decoding directly from archive streams. No real personal media was analyzed. Large personal libraries and uncommon codecs remain untested. The next milestone is unwanted media review.


## 0.2.0 — Phase 2

Combined imports from extracted folders and ZIP archives now support independent exports and explicitly grouped split parts. The library displays matching status, source paths, JSON details and separate capture and creation times. Issues remain reviewable on the import page. Only aggregate history persists.

Verified on Windows with 17 passing tests, including generated multi-source fixtures, unchanged contents and modification times, numbered and shortened names, Unicode, conflicts, archive boundaries, cancellation, failed-batch recovery and GUI filtering. Checked native rendering with a synthetic ZIP and corrected metadata contrast. Real personal exports were not used.



## 0.1.0 — Phase 1

Initialized Git on main and created a local Python 3.12.10 environment. The checkout was empty at setup. Installed the project in editable mode with the development and analysis dependencies.

Delivered a native PySide6 dashboard, background folder scanning, cancellation, search, media filters and clearable SQLite summary history. The scanner uses file extensions and sizes. Content analysis, Takeout reconciliation, timestamp repair and export are future work.

### Windows verification

- Imported SQLite 3.49.1, PySide6 6.12.1, Pillow 13.0.0, OpenCV 5.1.0, ImageHash 5.0.3 and ONNX Runtime 1.32.0. pip check reported no broken requirements.
- Verified version output for ExifTool 13.68, FFmpeg and FFprobe 9.1, and Tesseract 5.4.0. The installed tools were available through the Windows user PATH. ExifTool fell back to the C locale in the development shell.
- Seven tests passed on Windows. Coverage includes unchanged fixture contents and modification times, nested folders, junction avoidance, empty scans, cancellation, progress, SQLite persistence, filtering, navigation and recovery after a failed scan.
- Inspected the native dashboard and confirmed the installed launcher opened a responsive window. The sandbox offscreen renderer lacked usable fonts, so native Windows rendering was used for visual verification.
- Checked Git ignore behaviour for the virtual environment, media, Takeout data, credentials, environment files and SQLite history.

No real media was needed for Phase 1 verification.
