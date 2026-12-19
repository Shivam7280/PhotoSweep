# Progress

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
