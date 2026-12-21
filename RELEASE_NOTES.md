# PhotoSweep v0.8.2

**Source-only release for Windows x64 and Python 3.12.** PhotoSweep helps you combine Google Photos Takeout exports, find duplicates, review screenshots and documents, recover dates and export verified copies. Processing stays local. No Windows installer is included.

## What changed

- Windows setup checks protect linked uninstall files and reject an upgrade if the previous runtime is missing.
- Release tooling now checks the application model against its reviewed SHA-256 digest and rejects unexpected packaging scripts and binary content in text files.
- Added signing checks, a private installer test template and documentation for standard-user and clean Windows testing.

The earlier private 0.8.1 installer passed an automated Windows Server trial. Clean consumer Windows testing and production signing remain pending. These results do not certify a 0.8.2 installer.

## Run from source

Download **PhotoSweep-0.8.2-source.zip** and **PhotoSweep-0.8.2-source.zip.sha256** from this release. In PowerShell, run the check below in the download directory. The checksum applies to the named ZIP. GitHub's automatically generated archives have different contents and checksums.

~~~powershell
$zip = 'PhotoSweep-0.8.2-source.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
~~~

After verification, extract the ZIP into a new directory. Open PowerShell in the folder containing pyproject.toml.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c tools/release-requirements.txt .
.\.venv\Scripts\python.exe -m photosweep
~~~

The [README](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.2/README.md) covers optional Tesseract, FFprobe and ExifTool setup. Review suggested matches and dates before exporting. Keep original media and backups separate from application and export directories. PhotoSweep does not sign in to cloud accounts.

[GPL-3.0-only](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.2/LICENSE) · [Code signing policy](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.2/CODE_SIGNING_POLICY.md) · [Report a security issue](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.2/SECURITY.md)
