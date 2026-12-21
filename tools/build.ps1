param([string]$Compiler = "ISCC.exe")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = ".\.venv\Scripts\python.exe"
if (Test-Path "build\candidate\PhotoSweep") { throw "Use a clean checkout or move the previous build/candidate/PhotoSweep bundle first." }
& $python -m pip check
if ($LASTEXITCODE) { throw "Dependencies are inconsistent." }
& $python -m pytest -q -W error
if ($LASTEXITCODE) { throw "Tests failed." }
& $python tools/freeze.py
if ($LASTEXITCODE) { throw "Application build failed." }
$smoke = Start-Process -FilePath ".\build\candidate\PhotoSweep\PhotoSweep.exe" -ArgumentList "--self-test" -PassThru -Wait -WindowStyle Hidden
if ($smoke.ExitCode) { throw "Packaged application self-test failed." }
& $python tools/audit_bundle.py build/candidate/PhotoSweep build/bundle-audit.json
if ($LASTEXITCODE) { throw "Bundle inventory failed." }
& $Compiler "/Qp" "tools\installer.iss"
if ($LASTEXITCODE) { throw "Installer compilation failed." }
$setup = Get-Item "dist\PhotoSweep-0.8.2-Windows-x64-Setup.exe"
$hash = (Get-FileHash $setup.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $($setup.Name)" | Set-Content -Encoding ascii "$($setup.FullName).sha256"
