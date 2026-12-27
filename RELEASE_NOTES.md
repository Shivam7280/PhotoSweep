# PhotoSweep v0.8.6

**Source-only pre-release for Windows x64 and Python 3.12.** This update focuses on safer Windows upgrades. To try PhotoSweep, install from the source ZIP below. All Windows installers remain private.

## What changed

- The setup recipe now recognizes registered 0.8.4 installations that use either an external Python environment or the runtime inherited from 0.8.0.
- Setup checks 32 installed files before upgrading 0.8.4. A missing, edited or linked migration guide stops the upgrade. Earlier installations keep any user-created guide in that location.
- The Windows test scripts exercise both upgrade paths with generated profiles and Takeout archives. They check that the existing database, preferences and library files survive the upgrade.

## Validation and limitations

The Windows source workflow requires 126 tests with no skips, including English OCR. Separate local installer trials used an unsigned private 0.8.5 build. A 0.8.6 installer still needs its own validation. Upgrades from 0.8.5, production signing and clean Windows 10 and 11 trials remain pending.

## Rehearse before using real libraries

After setup, run `.\.venv\Scripts\python.exe tools/pilot.py` from the extracted folder. Add both ZIPs from `local/Sample Takeout` and leave **Parts of one export** unchecked. The [migration guide](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.6/MIGRATION.md) walks through the ten sample files, two exact duplicate groups, one similar pair and eight verified copies.

Keep backups and review a small batch of copies first. PhotoSweep leaves original media and embedded tags unchanged. **Set copy times** can set modification times on exported files from eligible capture dates. Dates found only in JSON may display differently after upload. PhotoSweep does not connect to cloud accounts.

## Download and verify

Download **PhotoSweep-0.8.6-source.zip** and **PhotoSweep-0.8.6-source.zip.sha256** below. The checksum covers this named ZIP only. GitHub's automatic archives differ. Open PowerShell in the download directory and choose a new destination outside your media folders.

~~~powershell
$zip = 'PhotoSweep-0.8.6-source.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
Expand-Archive -LiteralPath $zip -DestinationPath .\PhotoSweep-test
Set-Location .\PhotoSweep-test\PhotoSweep-0.8.6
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

See the [README](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.6/README.md#optional-tools) for optional Tesseract, FFprobe and ExifTool setup. Review proposed matches and dates before exporting. Keep originals and backups separate from export destinations. PhotoSweep does not sign in to cloud accounts.

[GPL-3.0-only](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.6/LICENSE) · [Code signing policy](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.6/CODE_SIGNING_POLICY.md) · [Report a security issue](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.6/SECURITY.md)
