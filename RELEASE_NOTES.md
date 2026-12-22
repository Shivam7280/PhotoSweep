# PhotoSweep v0.8.4

**Source-only pre-release for Windows x64 and Python 3.12.** This preview adds an option to restore capture times on exported copies. It includes no Windows installer.

## Try a migration

1. Import a small batch of Google Photos Takeout ZIPs. Leave **Parts of one export** unchecked for separate accounts.
2. Run **Duplicates** and **Timeline**. Check the dates on identical files before deciding which copy to keep.
3. In **Export**, choose destinations outside your source folders. **Set copy times** is off by default. Enable it to set the modification time of new copies from dated or reviewed capture times with a known UTC offset.
4. Choose **Preview split** to review the eligible count, then **Export and verify**. PhotoSweep checks the restored times and SHA-256 of the copies. Use a file system that preserves those times, such as NTFS.

Original files and embedded tags stay unchanged. A cloud service may use a different date for an upload. Check a small sample before migrating an entire collection.

## Testing and Windows setup

The migration tests use two generated accounts, a shared photo, two different photos with the same name and a video. The Windows workflow verifies English Tesseract and rejects skipped tests. The private setup recipe now checks standalone and inherited 0.8.2 installations before upgrading.

The earlier private 0.8.3 installer passed automated development PC and Windows Server trials. Those results apply only to that build. Production signing and clean Windows 10 and 11 installation and upgrade testing remain pending.

## Download and verify

Download **PhotoSweep-0.8.4-source.zip** and **PhotoSweep-0.8.4-source.zip.sha256** below. The checksum covers this named ZIP only. GitHub's automatic archives differ. Open PowerShell in the download directory and choose a new destination outside your media folders.

~~~powershell
$zip = 'PhotoSweep-0.8.4-source.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
Expand-Archive -LiteralPath $zip -DestinationPath .\PhotoSweep-test
Set-Location .\PhotoSweep-test\PhotoSweep-0.8.4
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

See the [README](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.4/README.md#optional-tools) for optional Tesseract, FFprobe and ExifTool setup. Review proposed matches and dates before exporting. Keep originals and backups separate from export destinations. PhotoSweep does not sign in to cloud accounts.

[GPL-3.0-only](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.4/LICENSE) · [Code signing policy](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.4/CODE_SIGNING_POLICY.md) · [Report a security issue](https://github.com/Shivam7280/PhotoSweep/blob/v0.8.4/SECURITY.md)
