param([Parameter(Mandatory)][string]$Compiler,
      [Parameter(Mandatory)][string]$Python,
      [Parameter(Mandatory)][string]$Ocr,
      [Parameter(Mandatory)][string]$OcrManifest,
      [string]$SignWithStore)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PHOTOSWEEP_OCR = (Resolve-Path -LiteralPath $Ocr).Path
$env:PHOTOSWEEP_OCR_MANIFEST = (Resolve-Path -LiteralPath $OcrManifest).Path
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONDONTWRITEBYTECODE = '1'
$trust=Get-AuthenticodeSignature -LiteralPath $Compiler
if ($trust.Status -ne 'Valid' -or $trust.SignerCertificate.Subject -notmatch 'Pyrsys B\.V\.') {throw 'Unexpected Inno compiler'}
if (Test-Path -LiteralPath '.git') {throw 'Use a clean private staging directory outside Git and sync roots'}
if (Test-Path "build\candidate\PhotoSweep") { throw "Use a clean checkout or move the previous build/candidate/PhotoSweep bundle first." }
& $python -m pip check
if ($LASTEXITCODE) { throw "Dependencies are inconsistent." }
& $python -m pytest -q -W error
if ($LASTEXITCODE) { throw "Tests failed." }
& $python tools/freeze.py
if ($LASTEXITCODE) { throw "Application build failed." }
$smoke = Start-Process -FilePath ".\build\candidate\PhotoSweep\PhotoSweep.exe" -ArgumentList "--self-test" -PassThru -Wait -WindowStyle Hidden
if ($smoke.ExitCode) { throw "Packaged application self-test failed." }
$options=@()
if ($SignWithStore) { $options=@('--sign-with-store',$SignWithStore) }
& $Python tools/package_windows.py $Compiler @options
if ($LASTEXITCODE) {throw "Standalone packaging failed"}
& $Python tools/audit_bundle.py build/candidate/PhotoSweep build/bundle-audit.json
if ($LASTEXITCODE) { throw "Bundle inventory failed" }
$setup = Get-Item "dist\PhotoSweep-1.0.0-Windows-x64-Setup.exe"
if ((Get-FileHash -LiteralPath $setup.FullName).Hash -ne ((Get-Content -LiteralPath "$($setup.FullName).sha256" -Raw) -split '\s+')[0]) {throw 'Checksum mismatch'}
