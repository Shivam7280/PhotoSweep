# PhotoSweep v0.8.3

**Source-only pre-release for Windows x64 and Python 3.12.** PhotoSweep reviews Google Photos Takeout exports locally, finds duplicates, suggests capture dates and exports verified copies. This preview focuses on safer packaging and installation tests. It includes no Windows installer.

## What changed

- The source packager checks approved document names, flags more personal paths and credentials, rejects linked output files and verifies the archived bytes against Git.
- The Windows setup recipe recognizes both standalone 0.8.1 installations and those upgraded from 0.8.0. It checks the upgrade manifests and installed files before writing.
- The private Windows test harness covers both upgrade histories and explicitly checks that setup refuses an occupied folder after uninstall.

The earlier private 0.8.2 installer passed automated tests on a development PC and a Windows Server runner. Production signing and clean Windows 10 and 11 installation and upgrade tests are still pending. No 0.8.3 Windows binary has been validated for release.

## Download and verify

Download **PhotoSweep-0.8.3-source.zip** and **PhotoSweep-0.8.3-source.zip.sha256** below. The checksum covers this named ZIP only. GitHub's automatic archives differ. Open PowerShell in the download directory and choose a new destination outside your media folders.

~~~powershell
$zip = 'PhotoSweep-0.8.3-source.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
Expand-Archive -LiteralPath $zip -DestinationPath .\PhotoSweep-test
Set-Location .\PhotoSweep-test\PhotoSweep-0.8.3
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

See the [README](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.3/README.md#optional-tools) for optional Tesseract, FFprobe and ExifTool setup. Review proposed matches and dates before exporting. Keep originals and backups separate from export destinations. PhotoSweep does not sign in to cloud accounts.

[GPL-3.0-only](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.3/LICENSE) · [Code signing policy](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.3/CODE_SIGNING_POLICY.md) · [Report a security issue](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.3/SECURITY.md)
