# PhotoSweep v1.0.0

**Private release candidate. No stable or signed v1.0 release is available.** Review two Takeout accounts together, resolve duplicate and date decisions, and verify local output before a manual upload. The public downloads remain source-only.

## Changes

- On a timeout, the source version can retry English OCR with a smaller image in memory. The original private installer predates this fix and the stricter packaging checks.

- Select the camera time zone before recovery. Explicit UTC and offset-aware timestamps retain their instant. Review conflicts and daylight-saving gaps.
- Large videos use a seekable metadata reader. Image classification requires stronger evidence for documents.
- Default copies remain byte-identical. The optional **Fill missing dates** control writes missing metadata on supported new JPEG and video copies. It never overwrites source files or replaces existing metadata.
- The private x64 standalone edition includes its own Python runtime, English OCR and classifier. It can coexist with the earlier Python edition.

## Candidate verification

Compare PhotoSweep-1.0.0-source.zip against PhotoSweep-1.0.0-source.zip.sha256 before extraction. Use 64-bit Python 3.12 and follow the [source instructions](README.md#run-from-source). See [optional tools](README.md#optional-tools) and [the pilot guide](MIGRATION.md).

A real two-account pilot and Google timeline check remain outstanding. Clean Windows trials, third-party release review, a production signing identity, timestamped signatures and explicit publication approval remain required. Never attach the private setup or test logs to GitHub.
