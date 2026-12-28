# Changelog

## 1.0.0 · Private candidate

- Retry OCR once on a reduced preview after a timeout. Keep cancellation and issue reporting active.
- Isolate the Windows build search path and reject unexpected or modified native inputs before packaging.

- Interpret local filenames and offset-free dates in a selected IANA zone. Keep explicit offsets and UTC instants intact. Report ambiguous daylight-saving times.
- Use seekable reads for large video headers and reduce document suggestions on text-like noise in personal photos.
- Add optional missing-date repair and independent verification for eligible JPEG and QuickTime-family copies. Keep default exports byte-identical.
- Package a self-contained private Windows x64 build with English OCR and the time-zone database. Public release remains on hold.

## Unreleased · Private 0.8.6 installer

- Support in-place upgrades from the verified 0.8.5 Python edition with an external or inherited runtime. Check all 32 owned files before writing.
- Exercise data preservation with synthetic databases, preferences and Takeout archives on upgrades from 0.8.5 and 0.8.2. Keep the public v0.8.6 release source-only.

## 0.8.6 · Source-only pre-release

- Extend the private setup recipe to upgrade the verified 0.8.4 Python edition in place with either an external or inherited runtime.
- Verify the existing migration guide and preserve unrelated files. Refuse missing, linked or edited installation files before writing.
- Exercise the standard installation and both upgrade layouts in isolated local storage with synthetic profiles.
- Require all 126 tests to pass without skips in Windows CI. Public downloads contain source only.

## 0.8.5 · Source-only pre-release

- Add a guided two-account rehearsal, source labels, next-step navigation and per-account utilization.
- Prefer a dated duplicate, leave inconsistent groups for review and recheck the entire last export.
- Clarify single-file confirmation, copy time eligibility and verification messages.
- Reject linked scan ancestors and protect existing local guides when upgrading from 0.8.3.
- Require the full 115-test suite with English OCR and zero skips on Windows.

## 0.8.4 · Source-only pre-release

- Extend the private Windows setup recipe to verify and upgrade standalone and inherited 0.8.2 installations. The public release contains source only.
- Add an optional export setting to restore and verify modification times on new copies without changing embedded metadata.
- Show the number of eligible copies in a separate paragraph of the export confirmation.
- Exercise cross-account Takeout migration, duplicate review, SQLite history preservation and two verified exports using generated fixtures.
- Install and verify English Tesseract in Windows CI and fail the job on skipped tests.

## 0.8.3 · Source-only pre-release

- Verify ZIP names and contents against the committed source, reject linked outputs and restrict packaged documentation to reviewed names.
- Detect additional personal paths and credentials in release inputs. Update Windows source installation and checksum instructions.
- Verify the full digest of each baseline manifest before an upgrade. Production signing and clean Windows validation remain pending.

### Private Windows packaging tested with 0.8.2

- Upgrade the private Python edition from 0.8.1 to 0.8.2 in place, including installations that inherited a 0.8.0 runtime.
- Verify the version-specific file list before writing. Require a trusted interpreter for standalone 0.8.1 installations.
- Test both upgrade histories with synthetic data and independently pinned prior installers.

## 0.8.2 · Source release

- Check the classifier digest and reject unexpected packaging scripts and binary content in source text files.
- Protect linked uninstaller files and detect missing runtimes in the private Windows setup.
- Add opt-in Windows certificate-store checks, an isolated installer trial template and standard-user verification.
- Document clean Windows testing and signing requirements. Public downloads remain source-only.

## 0.8.1 · Source release

- Install PhotoSweep with a separately prepared Python 3.12 x64 environment.
- Upgrade the private 0.8.0 Python edition in place after verifying the original application files.
- Retain the Inno Setup notice, check engine components and omit native package downloads.

## 0.8.0 · First source release

- Extended the installed self-test to include compressed Takeout import, timestamp reconciliation, SQLite history, account allocation and independent verification.
- Added a fresh-install and in-place upgrade harness with temporary destinations, version checks and synthetic preservation checks.
- Added a frozen-file inventory, reviewed codec imports and separated private Windows testing from the GitHub source release.
- Added an allowlisted source archive generator and checksum verification workflow.

## 0.7.0 · Windows release candidate

- Added a per-user x64 installer build, offline packaged self-test, license inventory and reproducible workload generator.
- Deferred export planning until the Export page opens and reused unchanged previews.
- Added Windows CI, issue templates, security guidance and release instructions.
- Licensed PhotoSweep's own code under GPL-3.0-only.

## Earlier development milestones

| Version | Delivered |
| --- | --- |
| 0.6.0 | Multi-account local staging and verified exports |
| 0.5.0 | Capture date reconciliation and Timeline previews |
| 0.4.0 | Local OCR, screenshot and document suggestions |
| 0.3.0 | Exact duplicate groups and visual comparison |
| 0.2.0 | Multiple Takeout sources and JSON matching |
| 0.1.0 | Desktop inventory and local scan summaries |
