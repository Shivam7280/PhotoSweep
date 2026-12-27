# PhotoSweep v0.8.5

**Source-only pre-release for Windows x64 and Python 3.12.** Rehearse a migration from two Google Photos accounts with generated Takeout archives, then verify the exported files on your computer. The download includes no installer or media.

## What changed

- The library shows which archive each item came from. Next-step buttons guide you through duplicate review, image suggestions, date recovery and export.
- **Skip exact copies** favors a copy with a known Takeout date. Groups with ambiguous or conflicting dates stay available for review. Changing date choices resets automatic exclusions while preserving manual exclusions.
- **Preview split** shows each destination’s planned usage. **Verify last export** checks every destination used in the last export against its manifest.
- Folder scanning rejects paths through links and junctions. Changing the list of Takeout sources clears the multipart selection.

## Rehearse before using real libraries

After setup, run `.\.venv\Scripts\python.exe tools/pilot.py` from the extracted folder. Add both ZIPs from `local/Sample Takeout` and leave **Parts of one export** unchecked. The [migration guide](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.5/MIGRATION.md) walks through the ten sample files, two exact duplicate groups, one similar pair and eight verified copies.

Keep backups and review a small batch of copies first. PhotoSweep leaves original media and embedded tags unchanged. **Set copy times** can set modification times on exported files from eligible capture dates. Dates found only in JSON may display differently after upload. PhotoSweep does not connect to cloud accounts.

## Validation and limitations

The Windows workflow checks English Tesseract and requires the full 115-test suite with no skips. Image classifications are suggestions. Local quota estimates use the capacity you enter. Production signing and clean Windows 10 and 11 installer trials remain pending. All Windows installers remain private.

## Download and verify

Download **PhotoSweep-0.8.5-source.zip** and **PhotoSweep-0.8.5-source.zip.sha256** below. The checksum covers this named ZIP only. GitHub's automatic archives differ. Open PowerShell in the download directory and choose a new destination outside your media folders.

~~~powershell
$zip = 'PhotoSweep-0.8.5-source.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
Expand-Archive -LiteralPath $zip -DestinationPath .\PhotoSweep-test
Set-Location .\PhotoSweep-test\PhotoSweep-0.8.5
~~~

## Run from source

Use 64-bit Python 3.12. In PowerShell, run these commands from the extracted folder containing pyproject.toml. Installation needs access to a package index or a local wheel directory.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c tools/release-requirements.txt .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m photosweep
~~~

To reopen PhotoSweep, run the last command in the same directory. To try this pre-release alongside a previous version, use a new folder and virtual environment. The application uses the same local scan history for both versions.

See the [README](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.5/README.md#optional-tools) for optional Tesseract, FFprobe and ExifTool setup. Review proposed matches and dates before exporting. Keep originals and backups separate from export destinations. PhotoSweep does not sign in to cloud accounts.

[GPL-3.0-only](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.5/LICENSE) · [Code signing policy](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.5/CODE_SIGNING_POLICY.md) · [Report a security issue](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.5/SECURITY.md)
