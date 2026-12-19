# Real per-user installations. Use only with an isolated test account.
param([ValidateSet('Fresh','Upgrade')][string]$Mode='Fresh',
      [string]$RuntimePython,
      [ValidatePattern('^PhotoSweep-Phase12-[0-9a-f]{10}$')][string]$ResumeBaseline)
$ErrorActionPreference = 'Stop'
$base = Split-Path $PSScriptRoot -Parent
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{C4B9D929-B060-4DA0-A329-CC950EF0274A}_is1'
if (!$ResumeBaseline -and (Test-Path -LiteralPath $key)) { throw 'Existing Python edition detected' }
$version = '0.8.1'
$file = Join-Path $base "dist\private\PhotoSweep-$version-Windows-x64-Python.exe"
$manifest = Get-Content (Join-Path $base 'build\online\inventory.json') -Raw | ConvertFrom-Json
$hash = (Get-FileHash -LiteralPath $file).Hash
if ($manifest.installer_sha256 -ne $hash -or $hash -ne ((Get-Content "$file.sha256" -Raw) -split '\s+')[0]) { throw 'Wrong installer' }
$label = 'PhotoSweep-Phase12-' + [guid]::NewGuid().ToString('N').Substring(0,10)
if ($ResumeBaseline) {
    if ($Mode -ne 'Upgrade') { throw 'Only an isolated baseline can resume' }
    $label = $ResumeBaseline
}
$root = Join-Path ([IO.Path]::GetTempPath()) $label
$target = Join-Path $root 'App'
if (!$ResumeBaseline) { New-Item -ItemType Directory -Path $root | Out-Null }
Write-Output "Test root $root"
$flags = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'PhotoSweep (Python)\PhotoSweep.lnk'
if (!$ResumeBaseline -and (Test-Path -LiteralPath $shortcut)) { throw 'Existing shortcut detected' }
$dir = ' /DIR="' + $target + '"'
$python = Join-Path $base '.venv\Scripts\python.exe'
if ($RuntimePython) {
    if ($Mode -ne 'Fresh') { throw 'Only fresh installs take an external interpreter' }
    $python = (Resolve-Path -LiteralPath $RuntimePython).Path
}
$launch = '-I -B'
function Invoke-PhaseCheck([string]$Exe, [string]$Arguments, [switch]$Refuse) {
    $job = Start-Process -FilePath $Exe -WorkingDirectory $root -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if (!$job.WaitForExit(900000)) { throw "Timeout running $Exe" }
    if ($Refuse) {
        if ($job.ExitCode -eq 0) { throw 'Unsafe operation accepted' }
    } elseif ($job.ExitCode) { throw "Exit $($job.ExitCode) from $Exe" }
}
function Confirm-Registration([string]$Expected) {
    $reg = Get-ItemProperty -LiteralPath $key
    if ($reg.InstallLocation.TrimEnd('\') -ne $target -or $reg.DisplayVersion -ne $Expected) { throw 'Unexpected installation registration' }
    foreach ($folder in @($root,$target)) {
        if ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unsafe folder' }
    }
}
function Test-InstalledApp {
    Invoke-PhaseCheck $python ($launch + ' "' + $target + '\launcher.py" --self-test')
}
if ($Mode -eq 'Upgrade') {
    $old = Join-Path $base 'dist\private\PhotoSweep-0.8.0-Windows-x64-Online.exe'
    if ((Get-FileHash $old).Hash -ne '3c02f1ec855aa5a29b7495d6115aafd1d2bcf6b516c5abae5d57a2d6b072990f') { throw 'Wrong baseline' }
    if (!$ResumeBaseline) {
        Invoke-PhaseCheck $old ($flags + $dir + ' /DOWNLOAD=YES /LOG="' + $root + '\baseline.log"')
    }
    Confirm-Registration '0.8.0'
    if (!(Select-String -LiteralPath "$root\baseline.log" -SimpleMatch 'Installation process succeeded')) { throw 'Incomplete baseline' }
    $python = (Get-ItemProperty 'HKCU:\Software\Python\PythonCore\3.12\InstallPath' -ErrorAction SilentlyContinue).ExecutablePath
    if (!$python) { $python = (Get-ItemProperty 'HKLM:\Software\Python\PythonCore\3.12\InstallPath').ExecutablePath }
    $launch += ' -S'
    foreach ($line in Get-Content "$base\tools\upgrade-080.txt") {
        $digest,$relative = $line -split '  ',2
        if ((Get-FileHash -LiteralPath (Join-Path $target $relative)).Hash -ne $digest) { throw "Unexpected baseline file $relative" }
    }
    Test-InstalledApp
    $baselineShortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    if ($baselineShortcut.WorkingDirectory -ne $target -or $baselineShortcut.Arguments -notlike '*launcher.py*') {
        throw 'Wrong or missing 0.8.0 shortcut'
    }
    $runtimeFile = Join-Path $target 'runtime\cv2\cv2.pyd'
    $runtimeHash = (Get-FileHash -LiteralPath $runtimeFile).Hash
    Invoke-PhaseCheck $file ($flags + ' /DIR="' + $root + '\redirect"') -Refuse
    if (Test-Path "$root\redirect") { throw 'Upgrade redirected' }
    $conflict = Join-Path $target 'notices\Inno-Setup.txt'
    if (Test-Path $conflict) { throw 'Unrecognised existing notice' }
    Set-Content -LiteralPath $conflict -Value 'Synthetic conflict'
    $conflictHash = (Get-FileHash $conflict).Hash
    Invoke-PhaseCheck $file $flags -Refuse
    if ((Get-FileHash $conflict).Hash -ne $conflictHash) { throw 'Conflict overwritten' }
    Move-Item -LiteralPath $conflict -Destination (Join-Path $root 'saved-conflict.txt')
    Confirm-Registration '0.8.0'
    Test-InstalledApp
    Write-Output 'Previous app still works after both rejected upgrades'
    $options = $flags
} else {
    Invoke-PhaseCheck $file ($flags + $dir) -Refuse
    $withPython = $flags + ' /PYTHON="' + $python + '"'
    Invoke-PhaseCheck $file ($withPython + ' /DIR="' + $root + '"') -Refuse
    if ((Test-Path $target) -or (Test-Path $key)) { throw 'Refused setup left installation' }
    $options = $withPython + $dir
}
$sentinel = Join-Path $root 'synthetic.txt'
$marker = Join-Path $target 'preserve.txt'
Set-Content -LiteralPath $sentinel -Value 'Generated test data only'
$original = (Get-FileHash $sentinel).Hash
if ($Mode -eq 'Upgrade') { Copy-Item $sentinel $marker }
Invoke-PhaseCheck $file ($options + ' /LOG="' + $root + '\install.log"')
Confirm-Registration $version
foreach ($entry in $manifest.payload.PSObject.Properties) {
    if ($entry.Name -in @('tools/preflight.py','tools/upgrade-080.txt')) { continue }
    $relative = ($entry.Name -replace '^src/|^tools/', '') -replace '^licenses/', 'notices/'
    if ((Get-FileHash -LiteralPath (Join-Path $target $relative)).Hash -ne $entry.Value) { throw "Changed payload $relative" }
}
if ($Mode -eq 'Fresh' -and (Test-Path "$target\runtime")) { throw 'Unexpected runtime' }
if ($Mode -eq 'Upgrade' -and (Get-FileHash $runtimeFile).Hash -ne $runtimeHash) { throw 'Runtime changed' }
Invoke-PhaseCheck $file $options -Refuse
Confirm-Registration $version
Test-InstalledApp
if (Test-Path -LiteralPath $shortcut) {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    if ($link.WorkingDirectory -ne $target -or $link.TargetPath -ne (Join-Path (Split-Path $python) 'pythonw.exe') -or $link.Arguments -ne ($launch + ' "' + $target + '\launcher.py"')) { throw 'Shortcut mismatch' }
    Invoke-PhaseCheck $link.TargetPath ($link.Arguments + ' --self-test')
    Write-Output 'Start menu launch command passed'
} else { throw 'Missing Start menu shortcut' }
if ($Mode -eq 'Fresh') {
    $expected = @($manifest.payload.PSObject.Properties | Where-Object {
        $_.Name -notin @('tools/preflight.py','tools/upgrade-080.txt')
    } | ForEach-Object { $_.Name -replace '^src/|^tools/', '' -replace '^licenses/', 'notices/' })
    $installed = @(Get-ChildItem -LiteralPath $target -File -Recurse -Force | ForEach-Object {
        $_.FullName.Substring($target.Length+1).Replace('\','/')
    })
    if (Compare-Object ($expected + @('unins000.exe','unins000.dat')) $installed) { throw 'Unexpected installed payload' }
    Copy-Item -LiteralPath $sentinel -Destination $marker
    Write-Output 'Complete installed file list matched'
}
Write-Output "$Mode $version payload, registration and application self-test passed"
Invoke-PhaseCheck (Join-Path $target 'unins000.exe') '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
foreach ($item in @($key,$shortcut,"$target\launcher.py","$target\runtime")) {
    if (Test-Path -LiteralPath $item) { throw "Incomplete uninstall $item" }
}
foreach ($item in @($sentinel,$marker)) {
    if ((Get-FileHash $item).Hash -ne $original) { throw 'Synthetic data changed' }
}
Write-Output "$Mode uninstall and preservation checks passed"
