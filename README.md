# PhotoSweep

**Review Google Photos Takeout exports on Windows without uploading your library.** PhotoSweep finds duplicates, highlights screenshots and documents, recovers likely capture dates and prepares verified media folders for re-upload.

**1.0.0 candidate · Windows x64 · [GPL-3.0-only](LICENSE) · [Privacy](PRIVACY.md)**

## Install and run

The [published v0.8.6 pre-release](https://github.com/Shivam7280/PhotoSweep/releases/tag/v0.8.6) contains source only. This branch prepares v1.0.0. No stable v1.0 installer has been published. The private standalone Windows candidate includes Python, English OCR, Pillow, FFmpeg through PyAV, the ONNX classifier and time-zone data. It needs no project folder or developer environment. Do not redistribute the unsigned setup or bypass Windows protections.

For approved local testing, check SHA-256 against the independently supplied value, close the earlier app and run setup for your own user. Start **PhotoSweep** from Start. The older **PhotoSweep (Python)** edition keeps its separate registration and runtime. Both use the same scan history. Close one before opening the other. Keep the Python edition's environment while that edition is installed. Remove the standalone edition using **Settings → Apps → Installed apps → PhotoSweep**.

## Run from source

Use 64-bit Python 3.12. Start in a checkout of this branch or the reviewed **PhotoSweep-1.0.0-source.zip** after comparing its SHA-256 with the supplied checksum. Install in a new folder outside media directories. The source installation needs access to a package index or local wheels.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c tools/release-requirements.txt .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m photosweep
~~~

## Migration rehearsal

Read the [two-account migration guide](MIGRATION.md) before working with copies of personal exports. It covers a generated rehearsal, safe sidecar matching, visual review, quotas, copy verification and checking dates at the destination. To generate two sample accounts, run `.\.venv\Scripts\python.exe tools/pilot.py` from the extracted release folder after installing PhotoSweep.

## Quick start

1. Open **Import Takeout** and add the ZIP files or extracted folders. Use **Scan folder** for ordinary media folders.
2. Run **Duplicates** and **Image review**. Inspect suggestions before excluding anything.
3. In **Timeline**, check **Camera time zone**, choose **Recover dates**, compare conflicting evidence and pick a layout.
4. In **Export**, choose separate local destinations, enter available capacity and review the split before copying. Use **Verify folder** to recheck a completed export.

Original media stays in place. PhotoSweep does not access cloud accounts. If you select a folder managed by another sync application, that application may upload its contents. Keep independent backups.

[Release notes](RELEASE_NOTES.md) · [Changelog](CHANGELOG.md) · [Performance](PERFORMANCE.md) · [Build and release](RELEASE.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

## Optional tools

Source edition only. For English OCR install Tesseract with the `eng` language data. PhotoSweep looks in the standard Windows Program Files Tesseract-OCR directory, then on PATH. Run `tesseract --list-langs` if installed on PATH and check for `eng`. Restart the app after changing PATH. For timestamp recovery install ExifTool and FFprobe (included with FFmpeg) separately. Make them available on PATH and verify with `exiftool -ver` and `ffprobe -version`. PhotoSweep also checks the Windows user Programs directory for ExifTool and FFmpeg installations. If either tool is missing, the app records a note and tries Pillow for photos or PyAV for videos. These fallbacks may read fewer tags.

## First scan

1. Select **Scan folder** and choose an ordinary local directory. Use **Import Takeout** for JSON matching.
2. Review photo count, video count, combined size and skipped entries. Cancellation keeps the previous completed inventory.
3. Choose **Browse files** to search paths and filter by type. Hover over a row for the full path.
4. Open **Scan history** to review the latest 100 summaries or clear all saved summaries.

The scanner uses [extensions](src/photosweep/scanner.py) and logical file sizes. Renamed or corrupt media can count, and distinct paths to identical files count separately. Unsupported files including JSON sidecars are ignored. Links, Windows reparse points including some cloud placeholders, and inaccessible entries are skipped. One skipped directory may represent many files.

## Import Google Photos Takeout

1. Open **Import Takeout**. Add extracted folders one at a time or select several ZIP files together. You can mix both. Choose Google Photos exports or their photo folders because the importer examines all supported files beneath each source, including unrelated ones in mixed archives. TAR archives require separate extraction.
2. Leave **Parts of one export** off for independent exports or accounts. Enable it only when every selected source belongs to one split export and the folder layouts line up. For example, a photo in one ZIP and JSON in another must share the same relative directory. Adding another source resets this option.
3. Choose **Import sources**. The completed batch replaces the previous in-memory inventory. Repeated selections of the same source count once. Overlapping folders are rejected. Distinct copies stay separate. Cancelling or failing to open a source preserves the previous inventory.
4. Filter **Media library** by **Matched**, **Missing** or **Ambiguous**. Select a row to see the source, file, matched JSON, title, description and UTC timestamps. Unknown capture time stays blank in the table. Creation time is shown separately. No timestamp is written back.
5. Return to **Import Takeout** for the last batch's JSON issues, including unmatched sidecars. Fix the source selection and reimport as needed. **Remove selected** only changes the input list.

Matching handles ordinary and supplemental JSON names, numbered copies, case differences and shortened names with a usable title. It is heuristic. Conflicting candidates stay unassigned. Invalid or oversized JSON (over 2 MiB) is skipped. A matched sidecar can lack a valid capture date.

## Find duplicates and similar media

1. Scan a folder or import Takeout sources. Open **Duplicates** and choose **Analyze library**. This reads the entire current library, even if the media table is filtered.
2. **Exact groups** lists files with identical bytes. Select a group for every path and size. Extra bytes count all copies beyond one per group, using logical file sizes. This is not a prediction of disk space recovered from archives or hard links.
3. **Similar pairs** shows visual suggestions ordered by perceptual hash distance. Smaller values mean closer features. Even zero can occur for different files. Review both previews and paths before making any decision. A video preview shows the middle sample.
4. **Read issues** lists files the app could not read or decode. A file can still match exactly if its visual format is unsupported. Some HEIC and RAW formats may require codecs unavailable in Pillow.

**Exact only** skips visual decoding and previews. **Exact + similar** allows up to 6 differing bits per 64-bit hash. **Strict** uses 3 and **broader** uses 8. All visual modes compare colour as well. Videos use three frames and similar durations. Audio is ignored for visual matching. Crops, edits, rotations and brief video changes can fool these checks.

The app compares one representative per exact group. Visual review stops at 5,000 candidate pairs. Preview storage is capped at 64 MiB and later rows may lack images. The summary flags either limit. Try a smaller selection if needed. The scanner does not decode media until you request analysis. Cancellation preserves previous results. A new successful scan or import clears them.

## Review screenshots, documents and quality

1. Scan a folder or import one or more Takeout sources. Open **Image review** and choose **Check images**. This checks photos across the full current inventory, including ZIP members. Videos are excluded. OCR can take time on large libraries. If recognition times out on a large image, the current source retries once using a smaller in-memory preview. The image review summary identifies this fallback. Check **Read issues** for unresolved failures.
2. Choose **Screenshot**, **Document** or **Quality** to filter suggestions. Select an image for a preview, dimensions, source, OCR counts and detection reasons. Categories can overlap. A model score describes the classifier output and is not a measured probability of correctness.
3. Use **Dismiss suggestion** to hide an image from all active categories. Select **Dismissed** and **Restore suggestion** to bring it back. Totals describe the original run. A new completed check, scan or import resets decisions. Cancellation preserves the previous review.
4. Check **Read issues** for unsupported formats, unreadable files or OCR errors. If Tesseract is missing, PhotoSweep warns you and runs filename and quality checks only. If English data is missing or OCR times out, the affected images still receive those checks.

The offline classifier was trained on generated layouts. It may miss unfamiliar interfaces, handwriting, non-English text or photographed pages. The quality rules flag very dark, nearly white, uniform, low-detail or small images. A legitimate night shot or icon may be flagged. Only you decide which images are unwanted. The app never automatically removes them.

## Recover dates and preview folders

1. Scan a folder or import Takeout sources. Choose **Timeline** → **Recover dates**. This checks the entire current library, including media in ZIP files. Use Import Takeout for sidecar dates. Ordinary folder scans ignore JSON.
2. Select **Year / Month**, **Year / Month / Day** or **Year**. For example, a March 2021 photo can appear as `2021/03/15/IMG_1234.jpg`. The table sorts by the proposed date. Files without usable evidence appear last in `Undated`.
3. Check **Camera time zone** before recovery. The selector suggests the Windows zone when available. Select **Asia/Kolkata** for India local clocks. Choose **Unknown** for mixed-zone batches or process each zone separately. Camera time shows the instant in the chosen zone. **As recorded** keeps the source clock time when the zone is unknown. **UTC if known** converts offset-aware times before sorting and grouping, which can change the day or year. Z denotes UTC. Times without an offset stay as recorded. A date-only filename never supplies an invented time of day.
4. Filter by **Conflict** to inspect disagreements. Select a row and use the menu below the table to choose an available source, leave the file undated or restore automatic selection. **Reviewed** shows manual decisions. **With notes** includes read failures and other context.
5. Check the preview paths. Names that collide within a proposed folder receive suffixes such as ` (2)` before the extension. Filtering never changes the names. Changing the layout, time basis or chosen date may change them.

Automatic selection prefers an embedded original photo date or explicit QuickTime capture date, followed by matched Takeout photoTakenTime. Digitization time, video creation time and dates inferred from filenames are weaker evidence marked **Estimated** when used alone. Recognized filenames include `IMG_20240229_203045.jpg` and `Screenshot 2020-01-02.png`. Takeout creationTime is context only. Filesystem modification dates and ZIP entry dates are never used as capture dates.

These are proposals. The preview creates no folders and never edits timestamps, metadata or files. It does not check an existing destination. A completed recovery, new scan or import replaces prior choices. Cancellation preserves the last completed preview. Close the app to discard it.

When both sources have known offsets, a filename within two minutes of the preferred timestamp is treated as supporting evidence. Independent embedded and Takeout timestamps use a two-second tolerance. Daylight-saving gaps and repeated local times stay unresolved. A date without a time cannot supply a precise instant.

## Export verified collections

**Fill missing dates** is optional and off by default. It can add EXIF to a JPEG without an EXIF block or fill empty creation fields in a simple MP4, M4V or MOV container. This changes the copy checksum without re-encoding. It reserves up to 512 extra bytes per eligible JPEG. Existing tags are never replaced. **Set copy times** is independent and changes filesystem modification times only.

Review the private manifest before upload. A capture result of **added** or **present** means that an independent reader confirmed the selected instant to the second. **unchanged-unverified** or no capture result gives no such guarantee. See the [pilot guide](MIGRATION.md) for the re-upload test.

PhotoSweep prepares local folders for re-upload. You supply each account's available capacity. There is no cloud login, live quota lookup or direct transfer. Choose an unsynced folder if you want to keep everything offline. An external sync client may upload files in its folders, including temporary files and manifests.

1. Scan a folder or import Takeout. Optionally run **Timeline**, resolve conflicts and choose a layout. Without recovery, output is flat. With recovery, the export uses all current Timeline paths, even when the table is filtered. Unresolved conflicts use the provisional date. Default copies keep the source bytes and tags. By default, recovered dates affect only the folder layout and manifest. Enable **Set copy times** in step 4 to apply eligible dates to the exported files.
2. In **Export**, select **Add account** for each destination. Choose an existing local folder outside your source folders. Double-click the label or **Free GB** to edit it. Use a short local alias and the available space in decimal GB (1 GB = 1,000,000,000 bytes). Leave headroom for provider overhead. Multiple accounts can share one staging directory.
3. Review the full library. Uncheck files to leave them out. Hover over a row for the source and date status. **Skip exact copies** is available after duplicate analysis. It prefers a selected copy with a Takeout capture date. Groups with different dates, unresolved conflicts, ambiguous matches or an explicit undated choice require manual review. Changing the timeline resets automatic exclusions. Review the split again. Visual similarities and image-review flags never exclude files automatically. **Include all** resets exclusions.
4. Optionally enable **Set copy times** after recovering dates. This sets only the modification time of newly exported files. Dated or manually reviewed instants with a known UTC offset qualify. Unresolved conflicts, estimates, dates without a time zone and undated items keep their export time. Check the eligible count and review exclusions before copying. With **Fill missing dates** off, embedded metadata stays unchanged. Originals always stay unchanged. A cloud provider may use different dates on upload.
5. Choose **Preview split**. Check the account assigned to each file and planned counts and sizes. Large files are placed first, aiming for similar capacity usage across accounts. Whole files stay together. If a split cannot be found, change quotas, add an account or exclude files. Preview changes do not write files.
6. Choose **Export and verify** and review the destination paths in the confirmation. PhotoSweep checks local disk space, streams selected files and ZIP entries, then rereads each copy and compares its size and SHA-256 checksum. Unused accounts receive no folder. Hover over **Verified** in the account table for completed paths. Use **Verify last export** to recheck all folders from the last successful export during this session.
7. Each nonempty account gets a new `PhotoSweep-…` directory. Upload only its **Media** subfolder. Keep the sibling `manifest.jsonl` locally if you want to recheck it. To recheck later, use **Verify folder** and choose the account directory containing the manifest. This works without the original library.

The manifest contains relative paths, sizes, checksums, proposed dates and review status. For restored copies it also stores the modification time in nanoseconds. Verification checks this timestamp as well as the bytes. Use a local file system that preserves the requested precision, such as NTFS. A mismatch during export stops verification and leaves the staging folder for inspection. The manifest omits absolute source paths, OCR text and credentials. Filenames and dates may be private. Verification detects changes relative to the manifest. It does not authenticate the manifest or verify copies held by a cloud provider.

No existing collection is merged or overwritten. Cancellation or failure can leave `.incomplete` directories. Do not upload them. Inspect them separately, correct the issue and build a new preview to retry. A failure during final folder renames can leave some accounts complete and others staged. Check each destination before retrying. Update free capacity manually after uploading. Account choices and exclusions are session-only.

## Privacy

PhotoSweep never edits originals or uploads data. Only confirmed local exports write media copies and checksum manifests. Import reads ZIP directories and JSON without extracting media. Selected source paths, metadata, hashes, previews, matches and issue details stay in memory. Analysis streams ZIP members directly and writes no extracted copies. Tesseract receives a resized grayscale image through a local pipe. Recognized words are reduced to counts and discarded. No OCR text, previews, predictions or dismissal decisions are written to SQLite. Close the app to discard them. PhotoSweep holds the latest file list in memory until replaced or closed. SQLite stores dates, counts, sizes and skipped totals under the user's local application data directory in `PhotoSweep/history.sqlite3`. Summaries persist until cleared. Windows may retain folder picker history independently.

## Development

From a fresh checkout, use the editable install below for tests and model development.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c tools/release-requirements.txt -e ".[dev,analysis]"
~~~

Run `.\.venv\Scripts\python.exe -m pytest -q` and `.\.venv\Scripts\python.exe -m pip check`. Tests use generated fixtures. The junction test needs a filesystem that permits junctions or symlinks.

See the [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [progress](PROGRESS.md) and [contributor instructions](AGENTS.md).

## License

Copyright 2026 PhotoSweep contributors. PhotoSweep's own code is licensed under the GNU General Public License version 3 only (SPDX identifier `GPL-3.0-only`) and comes without warranty. See [LICENSE](LICENSE) for the complete text and [THIRD_PARTY.md](THIRD_PARTY.md) for bundled components.
