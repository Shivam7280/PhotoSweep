# PhotoSweep 0.8.0 · First public source release

PhotoSweep helps you organise a local photo library and prepare verified collections for re-upload. It runs on Windows x64 with Python 3.12. This release contains source and a SHA-256 checksum. No Windows installer is offered for public download.

## What you can do

- Combine multiple Google Photos Takeout folders and ZIP files, including split sidecars.
- Verify exact duplicates by content and compare visually similar photos and videos.
- Review local English OCR and image-quality suggestions without automatic deletion.
- Reconcile timestamp evidence and preview chronological folders.
- Distribute selected copies across manually entered capacities and verify each local collection.

## Get started

Download PhotoSweep-0.8.0-source.zip and compare its SHA-256 digest with the companion checksum. Extract it and open PowerShell in the directory containing pyproject.toml.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c tools/release-requirements.txt .
.\.venv\Scripts\python.exe -m photosweep
```

See README.md for optional Tesseract, FFprobe and ExifTool installation and workflow details. Begin with a small backed-up collection. Use an unsynced output directory for fully local staging.

## Limits

OCR and visual matches are suggestions. Camera dates may lack time zones. Large distinct libraries and unfamiliar codecs need more testing. There is no cloud sign-in or direct upload. Installer testing on a clean Windows machine is pending. Windows binary redistribution is on hold during native dependency review.

Report reproducible issues using synthetic samples. Follow SECURITY.md for sensitive reports. PhotoSweep code is licensed under GPL-3.0-only.
