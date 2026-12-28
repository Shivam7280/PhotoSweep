# Architecture

## Desktop and data flow

- `__main__.py` starts PySide6 and resolves the per-user SQLite location through Qt. `theme.py` contains the visual style and inline vector artwork.
- `window.py` coordinates the dashboard, media library and history. One QThread runs a scan at a time. Progress signals update the status every 250 matches. Close requests interrupt a running scan and wait asynchronously for its completion.
- `scanner.py` walks a stack of directories using scandir. It examines non-following stat information, classifies case-insensitive extensions and returns an Inventory of paths, types and byte sizes. It reads no file contents. A failed root aborts the scan. Descendant errors increase the skipped count.
- `library.py` exposes the completed snapshot through QAbstractTableModel. Search matches file or folder text case-insensitively. Filtering takes linear time and the in-memory inventory grows with the number of matches.
- `history.py` owns SQLite access. One row per completed scan stores a UTC timestamp, photo count, video count, logical bytes and skipped count. Queries convert times to local time. The history view limits display to 100 rows. Clearing deletes all rows.

A failed or cancelled scan leaves the preceding snapshot intact. A database failure does not prevent browsing completed results. The filesystem can change during traversal, so totals represent observations during the scan.

## Takeout import

The worker passes an immutable source selection to takeout.import_takeouts. Extracted folders reuse the scanner with an optional JSON callback. ZIP inputs use the central directory and bounded reads of JSON members. Archive entries are never extracted. Traversal paths, absolute members and symlinks are skipped. Media contents and archive media checksums are not validated.

The importer indexes media and sidecars by source and normalised relative directory. Explicit split mode shares that directory index across sources. NFC and case folding normalise names. It removes JSON and supplemental suffixes and relocates trailing duplicate counters before the extension. A unique JSON title can recover a shortened name. Conflicting filename and title evidence, multiple claimants and multiple candidate media remain unresolved. The matching pass checks cancellation and returns a Report containing source-aware rows, totals and issue messages.

Imported rows hold matched metadata in memory. The interface displays UTC times from Unix seconds, with photoTakenTime and creationTime independent. The history database receives one aggregate row per completed batch using the existing schema. Library filtering, metadata and source queues are session-only. Memory use grows with inventory, JSON text retained and issue count.

## Duplicate analysis

- The Duplicates page in review.py runs one AnalysisWorker through the window's shared job controls. It consumes the completed inventory independently of library filters. A cancelled job leaves previous results in place. The GUI creates pixmaps from compressed preview bytes on the UI thread.
- content.py opens regular files or specific ZIP members by header offset and verifies the member path and size. It checks links and compares filesystem identity, size and modification time around reads. Each job owns its ZIP handles. These checks detect many concurrent edits but cannot freeze a changing filesystem.
- analysis.py buckets by size, streams SHA-256 for repeated sizes and verifies candidate groups against a representative in 1 MiB blocks. Only byte-equal items join an exact group. The visual stage processes one representative per group plus distinct files.
- Pillow applies EXIF orientation to photo thumbnails. PyAV uses FFmpeg to sample videos at 20%, 50% and 80% through file-like streams with restricted formats and external protocols disabled. Media over 80 million pixels is excluded from visual decoding. ImageHash computes 64-bit perceptual hashes and an 8 by 8 RGB grid provides a colour check.
- For distance k, the first hash is divided into k+1 disjoint bands. At least one band must match for candidates within k bits. The index separates photos and videos. All corresponding frames must pass the distance threshold, mean absolute channel difference must be at most 24, and duration difference must be within the larger of 250 ms or 5% of the longer clip. Large collections with many shared bands can still approach quadratic work.
- The first 5,000 visual pairs are sorted by maximum frame distance. Thumbnail payloads are limited to 64 MiB per job. Indexes, file lists and decoder buffers use additional memory. No schema change or on-disk analysis cache is required.

## Image review

ImageReview runs DetectionWorker exclusively through the window's analysis controls. It reads each photo through the same Reader used for duplicate checks. Pillow applies EXIF orientation and reduces the input to at most 1,500 pixels on its longer side. Images above 80 million pixels are rejected. Previews use a separate 64 MiB budget and missing previews do not suppress findings.

features.py invokes Tesseract in English sparse-text mode using PNG input and TSV output pipes. It polls for cancellation and stops an OCR process after 15 seconds. Only words with confidence at least 50 contribute to aggregate counts. Recognized text is discarded. OpenCV measures light and dark area, saturation, flatness, edges and sharpness.

detection.py runs layout.onnx on the ONNX Runtime CPU provider. This three-class linear softmax model combines 13 filename, OCR, aspect and image features. A screenshot or document prediction needs a score of at least 0.70 plus three recognized words or a corresponding filename hint. A screenshot filename can also trigger a separate rule. No model prediction is made after OCR failure. Quality checks use separate thresholds, including a short side below 180 pixels or fewer than 90,000 pixels. No user image contributes to training.

To regenerate the model, install the analysis extra and English Tesseract and run `python tools/train_classifier.py` from an activated project environment. This replaces only the bundled model. The script trains on 96 generated examples and checks another 24 from the same generator. Results are a pipeline check, not a real-world accuracy estimate. Review changes to the model together with the feature order and run detection tests before distribution.

## Timeline

TimelineWorker shares the exclusive job slot with scanning, duplicate analysis and image review. The inventory remains unchanged. The worker returns one Entry per file containing ordered evidence, source notes and conflict state. No paths or recovered dates are persisted.

- metadata.py uses Reader to access local files and ZIP members. ExifTool and FFprobe read up to 8 MiB from standard input with a 15-second timeout per process. No source paths are passed as tool arguments. ExifTool configuration loading is disabled. FFprobe permits only the pipe protocol and selected standalone formats. Cancellation terminates an active child process. Pillow or PyAV can retry with a seekable stream when a tool fails, is absent or a partial header lacks useful data.
- timeline.py validates calendar values and numeric offsets. It ranks original EXIF or explicit QuickTime capture evidence above matched Takeout capture, then digitization or video creation and finally recognizable filenames. Ambiguous sidecars are excluded. The optional IANA camera zone localizes naive timestamps only. Reject ambiguous or nonexistent times using a UTC round trip. Explicit instants retain their original offset. Compare in UTC and convert once for display. Independent timestamps use a two-second tolerance. A known-offset filename can corroborate the preferred timestamp within two minutes. Day-only estimates compare calendar days. Known and unknown offsets cannot establish the same instant, so differing clock readings trigger review and a note. Unresolved conflicts retain a provisional first choice.
- timeline_view.py exposes manual source selection and a return to automatic selection. The preview sorts by the displayed time basis and generates relative year, month or day paths. The planner sanitizes Windows filename characters, handles common reserved names, truncates long stems and compares candidate paths with Unicode normalization and case folding. It resolves collisions before applying UI filters. No destination is opened or reserved. The exporter rechecks source and destination state before and during copying.

## Account planning and export

export_view.py snapshots the current library or Timeline into immutable file records. Exclusions are opt-in and scoped to the inventory. Account or selection edits invalidate the preview. The window runs an exclusive ExportWorker only after confirmation. Standalone folder verification is read-only.

export.py uses a descending file-size heuristic. It first favours accounts with the lowest used fraction, then retries with best-fit if a file cannot be placed. No file is split. This heuristic can miss a feasible packing. Capacity limits apply to media bytes. Free disk estimates aggregate accounts by filesystem and include an allowance for overhead. They cannot reserve free space or determine cloud quotas.

- Preflight rejects source-folder overlap, links, junctions, unsafe paths, repeated assignments, collisions, insufficient capacity and occupied target names. The scanner records modification times so Reader can reject stale files and ZIP archives in addition to checking size and changes during reads.
- Each nonempty account receives a fresh staging folder with a unique batch identifier. Exclusive writes copy selected media from Reader in 1 MiB chunks and compute SHA-256. File and manifest buffers are flushed to disk. A versioned JSON Lines manifest records a count and one row per media path.
- The verifier checks manifest rows against the in-memory records, independently hashes destination files and checks for missing or unexpected media. Later verification uses only the stored manifest as its baseline. It rejects links and traversal paths. A manifest is an integrity record, not a signature.
- The worker waits for every account to verify before renaming staging directories. Renames are per directory, with no cross-volume transaction. On interruption, unfinished directories remain marked .incomplete. PhotoSweep never recursively deletes output. The complete export lives outside the application database.

## Release and performance

The Export page defers file list creation until it is opened. It caches the snapshot by Timeline revision, layout and UTC mode. A new inventory, recovered dates or manual date selection invalidates that state. No preview cache persists to disk. See [PERFORMANCE.md](PERFORMANCE.md) for the measured workload.

The Windows build uses a PyInstaller directory bundle inside a per-user Inno Setup installer. The frozen entry point supports an isolated self-test that constructs the Qt window, runs local inference, checks duplicate analysis and verifies generated exports in a temporary directory. External command-line tools remain separate installations.

## Planned boundaries

Keep Takeout parsing, content hashing, timestamp inference and export planning independent of Qt. Store evidence and confidence separately from proposed corrections. Treat external tool output as untrusted data. Any future provider integration requires explicit opt-in and independent remote verification.

## Windows build and validation

The private Python installer keeps its application payload separate from the user-managed Python environment. Upgrade validation checks the registered destination and baseline files before the installer writes to it. Setup rejects linked uninstall files because appending to a shared log can affect another directory. [Signing](SIGNING.md) is explicitly opt-in and runs within the Inno compilation step. Validation checks the declared signature state on setup and uninstall executables. A successful [test run](WINDOWS_TESTING.md) records the installer digest, mode, app version, OS build, UTC time, signing state and outcome in ignored local storage. It does not assert a clean OS or authorize publication.

Installer automation is separate from the desktop application and normal source CI. A local screening tool checks all three private EXEs and their unpacked payloads. A manual workflow in an isolated private repository retrieves only the three pinned setups and minimal inventory. On Windows Server a temporary standard user runs all four modes with synthetic data. Sanitized records include expected refusals and actual process exit codes. Test logs and binaries stay outside Git. This workflow neither signs files nor proves a clean consumer Windows installation.

The public Windows workflow has read-only repository permissions and builds source from the checked-out commit. The private installer workflow is distributed as an inactive template under tools. It requires separate repository settings for identity and approved digests. Neither private deployment settings nor generated installer inputs belong in a source release.

The private setup recipe accepts registered 0.8.0, 0.8.1, 0.8.2, 0.8.3, 0.8.4 and 0.8.5 installations at their original path. Each version has its own installation manifest. Preflight checks the complete SHA-256 digest of that manifest before reading any listed files. The preflight verifies all 31 files owned by 0.8.1 through 0.8.3, including the Inno notice. The 0.8.4 and 0.8.5 manifests each cover 32 files, including the migration guide. The installer embeds all six manifests and preflight as temporary inputs. An inherited 0.8.0 runtime requires both legacy provisioning files to match their original hashes. Setup uses the registered Python interpreter with isolated mode and site-packages disabled. A standalone installation of 0.8.1 through 0.8.5 requires an explicit trusted Python 3.12 environment. Setup never obtains an executable from an existing shortcut. Both cases validate dependency imports before updating the application and appending to the uninstall log. Neither installs runtime packages.

The test harness checks standalone and inherited layouts separately for 0.8.1 through 0.8.5. It verifies the previous setup against an independently supplied digest. Synthetic files inside and outside the install directory must retain their contents and modification times through the upgrade and removal. The private Windows Server workflow template targets the two 0.8.5 paths along with fresh installation and direct upgrades from 0.8.0.

## Restoring times on local copies

The export preview snapshots an optional modification time for each eligible copy. Only a selected, dated or manually reviewed instant with a UTC offset qualifies. Day-only evidence, unknown offsets and unreviewed conflicts or estimates leave the export time in place. The worker sets a modification time on the exclusive output handle after flushing the bytes. It never opens a source for writing. On Windows this uses SetFileTime. The manifest records the exact requested nanoseconds for eligible copies. Verification reopens the copy to check the time and SHA-256 and accepts older manifests without this optional field. An imprecise destination can fail verification. The export stays staged for review.

The upgrade harness uses an isolated SQLite history populated by the earlier application code, plus synthetic preferences and libraries. The desktop persists summary history only. File selections, account destinations, date choices and exclusions are session state and should be reviewed again after restarting.

## Migration review

Each automatic exclusion is separate from a manual one. Skip exact copies considers selected group members only. It favors the copy with a known Takeout time, then one with a recovered date. It holds groups with ambiguous JSON, conflicting evidence, differing dates or explicit undated choices for review. A new timeline revision clears automatic exclusions. A new library clears all exclusions.

The last successful export roots stay in memory until the next successful export or exit. Rechecking runs in a cancellable worker and reads all those manifests, even if the account list has since changed. No source names, exports, suggested labels or decisions are added to SQLite. The migration guide ships with private setup. For 0.8.4 and 0.8.5 the guide must be present, unmodified and unlinked. For earlier versions that path must be empty.

## Standalone application and capture tags

The x64 package carries Python, zoneinfo data and a local Tesseract process with English data. The frozen metadata path uses Pillow and PyAV. Large videos use a seekable stream so that atoms near the end can be read. The document classifier checks image and text evidence in addition to the ONNX score. After an OCR timeout, detection retries once at a maximum edge of 750 pixels if this reduces the input size. Cancellation stops the retry. The fallback is disclosed and the original review resolution is retained for quality measurements. Suggestions never remove media.

By default the export writer streams unchanged bytes into new files. A separate opt-in uses capture.py to plan small header changes for eligible JPEG and QuickTime-family copies. Only an unambiguous or explicitly reviewed instant qualifies. An unsupported layout keeps the original bytes. The writer hashes the source and resulting output separately, reopens the output to check the embedded time, and records the result in the private manifest. Rechecking uses the recorded output hash. No source is opened for writing.
