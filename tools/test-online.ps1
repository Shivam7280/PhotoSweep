# Real per-user installations. Use only with an isolated test account.
param([ValidateSet('Fresh','Upgrade')][string]$Mode='Fresh',
      [string]$RuntimePython,
      [string]$SignTool,
      [ValidatePattern('^[0-9a-fA-F]{40}$')][string]$ExpectedThumbprint,
      [ValidatePattern('^PhotoSweep-Phase15-[0-9a-f]{10}$')][string]$ResumeBaseline)
$ErrorActionPreference = 'Stop'
$base = Split-Path $PSScriptRoot -Parent
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{C4B9D929-B060-4DA0-A329-CC950EF0274A}_is1'
if (!$ResumeBaseline -and (Test-Path -LiteralPath $key)) { throw 'Existing Python edition detected' }
$version = '0.8.2'
$file = Join-Path $base "dist\private\PhotoSweep-$version-Windows-x64-Python.exe"
$manifest = Get-Content (Join-Path $base 'build\online\inventory.json') -Raw | ConvertFrom-Json
$hash = (Get-FileHash -LiteralPath $file).Hash
if ($manifest.installer_sha256 -ne $hash -or $hash -ne ((Get-Content "$file.sha256" -Raw) -split '\s+')[0]) { throw 'Wrong installer' }
$info = (Get-Item -LiteralPath $file).VersionInfo
if ($info.ProductName.TrimEnd() -cne 'PhotoSweep' -or $info.ProductVersion.TrimEnd() -ne $version) { throw 'Unexpected installer product metadata' }
$signed = $manifest.signing -eq 'store'
if (!$signed -and $manifest.signing -ne 'unsigned') { throw 'Build a candidate with explicit signing metadata' }
if ($signed -and (!$SignTool -or !$ExpectedThumbprint)) { throw 'A signed build requires SDK SignTool and the approved signer thumbprint' }
if (!$signed -and ($SignTool -or $ExpectedThumbprint)) { throw 'Refusing unsigned build for signed validation' }
function Confirm-Executable([string]$Path) {
    if ($signed) {
        & "$PSScriptRoot\verify-signature.ps1" -Path $Path -SignTool $SignTool -ExpectedThumbprint $ExpectedThumbprint
    } elseif ((Get-AuthenticodeSignature -LiteralPath $Path).Status -ne 'NotSigned') {
        throw 'Signature state disagrees with private unsigned build'
    }
}
Confirm-Executable $file
$label = 'PhotoSweep-Phase15-' + [guid]::NewGuid().ToString('N').Substring(0,10)
if ($ResumeBaseline) {
    if ($Mode -ne 'Upgrade') { throw 'Only an isolated baseline can resume' }
    $label = $ResumeBaseline
}
$root = Join-Path ([IO.Path]::GetTempPath()) $label
$target = Join-Path $root 'App'
if (!$ResumeBaseline) { New-Item -ItemType Directory -Path $root | Out-Null }
if (!$env:PHOTOSWEEP_HOSTED) { Write-Output "Test root $root" }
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
$refusals = [ordered]@{}
$processCodes = [Collections.Generic.List[object]]::new()
function Invoke-PhaseCheck([string]$Exe, [string]$Arguments, [string]$Refusal) {
    $step = if ($Refusal) { $Refusal } else { Split-Path -Leaf $Exe }
    $expected = if (!$Refusal) { 0 } elseif ($Refusal -eq 'same_version') { 1 } else { 7 }
    $limit = 1200
    if ($env:PHOTOSWEEP_HOSTED) {
        $limit = if ($step -like '*-Online.exe') { 540 } else { 120 }
        Write-Output "$Mode starting $step expected $expected limit $limit seconds"
    }
    $started = [DateTime]::UtcNow.ToString('o')
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $job = Start-Process -FilePath $Exe -WorkingDirectory $root -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if ($env:PHOTOSWEEP_HOSTED) { Write-Output "$Mode $step started pid $($job.Id)" }
    while (!$job.WaitForExit(15000)) {
        $elapsed = [int]$timer.Elapsed.TotalSeconds
        if ($env:PHOTOSWEEP_HOSTED) { Write-Output "$Mode $step pid $($job.Id) running after $elapsed seconds" }
        if ($elapsed -ge $limit) { throw "Timeout running $step" }
    }
    # Same-version installs stop in InitializeSetup. Other refusals are
    # deliberate PrepareToInstall failures. An arbitrary failure is not a pass.
    $processCodes.Add([ordered]@{
        step=$step; exit_code=$job.ExitCode; expected=$expected
        started_utc=$started; duration_ms=$timer.ElapsedMilliseconds
    })
    if ($env:PHOTOSWEEP_HOSTED) { Write-Output "$Mode $step exit $($job.ExitCode) expected $expected" }
    if ($job.ExitCode -ne $expected) {
        throw "Expected exit $expected from $Exe for [$Refusal], received $($job.ExitCode)"
    }
    if ($Refusal) { $refusals[$Refusal] = $job.ExitCode }
}
function Wait-PhaseRemoval([switch]$Empty) {
    # The temporary Inno cleanup process can outlive the original process.
    # Wait for Windows to remove only installer-owned paths. Never delete leftovers.
    $owned = @($key, $shortcut, "$target\unins000.exe", "$target\unins000.dat",
               "$target\launcher.py", "$target\runtime")
    if ($signed) { $owned += "$target\unins000.msg" }
    if ($Empty) { $owned += $target }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    do {
        $remaining = @($owned | Where-Object { Test-Path -LiteralPath $_ })
        if (!$remaining.Count) { return }
        Start-Sleep -Milliseconds 250
    } while ($watch.Elapsed.TotalSeconds -lt 60)
    throw "Incomplete uninstall after 60 seconds ($($remaining.Count) paths still present)"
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
    Invoke-PhaseCheck $file ($flags + ' /DIR="' + $root + '\redirect"') -Refusal 'redirect'
    if (Test-Path "$root\redirect") { throw 'Upgrade redirected' }
    if ($signed) {
        $message = Join-Path $target 'unins000.msg'
        if (Test-Path -LiteralPath $message) { throw 'Unexpected uninstaller messages on baseline' }
        Set-Content -LiteralPath $message -Value 'Synthetic message conflict'
        $saved = (Get-FileHash -LiteralPath $message).Hash
        Invoke-PhaseCheck $file $flags -Refusal 'message_conflict'
        if ((Get-FileHash -LiteralPath $message).Hash -ne $saved) { throw 'Message conflict overwritten' }
        Move-Item -LiteralPath $message -Destination (Join-Path $root 'saved-message.txt')
    }
    $conflict = Join-Path $target 'notices\Inno-Setup.txt'
    if (Test-Path $conflict) { throw 'Unrecognised existing notice' }
    Set-Content -LiteralPath $conflict -Value 'Synthetic conflict'
    $conflictHash = (Get-FileHash $conflict).Hash
    Invoke-PhaseCheck $file $flags -Refusal 'notice_conflict'
    if ((Get-FileHash $conflict).Hash -ne $conflictHash) { throw 'Conflict overwritten' }
    Move-Item -LiteralPath $conflict -Destination (Join-Path $root 'saved-conflict.txt')
    Confirm-Registration '0.8.0'
    # A genuine edit to a baseline file must never be silently replaced.
    $readme = Join-Path $target 'README.md'
    $backup = Join-Path $root 'original-readme.md'
    Move-Item -LiteralPath $readme -Destination $backup
    Set-Content -LiteralPath $readme -Value 'Synthetic edited installation file'
    $edited = (Get-FileHash -LiteralPath $readme).Hash
    Invoke-PhaseCheck $file $flags -Refusal 'changed_file'
    if ((Get-FileHash -LiteralPath $readme).Hash -ne $edited) { throw 'Edited baseline file was replaced' }
    Move-Item -LiteralPath $readme -Destination (Join-Path $root 'saved-edit.md')
    Move-Item -LiteralPath $backup -Destination $readme
    Confirm-Registration '0.8.0'
    Test-InstalledApp
    Write-Output 'Previous app still works after rejected redirection, notice conflict and changed file'
    $options = $flags
} else {
    Invoke-PhaseCheck $file ($flags + $dir) -Refusal 'missing_interpreter'
    $withPython = $flags + ' /PYTHON="' + $python + '"'
    Invoke-PhaseCheck $file ($withPython + ' /DIR="' + $root + '"') -Refusal 'existing_directory'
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
$uninstaller = Join-Path $target 'unins000.exe'
Confirm-Executable $uninstaller
if ($signed -and !(Test-Path -LiteralPath "$target\unins000.msg" -PathType Leaf)) {
    throw 'Missing signed uninstaller message file'
}
foreach ($entry in $manifest.payload.PSObject.Properties) {
    if ($entry.Name -in @('tools/preflight.py','tools/upgrade-080.txt')) { continue }
    $relative = ($entry.Name -replace '^src/|^tools/', '') -replace '^licenses/', 'notices/'
    if ((Get-FileHash -LiteralPath (Join-Path $target $relative)).Hash -ne $entry.Value) { throw "Changed payload $relative" }
}
if ($Mode -eq 'Fresh' -and (Test-Path "$target\runtime")) { throw 'Unexpected runtime' }
if ($Mode -eq 'Upgrade' -and (Get-FileHash $runtimeFile).Hash -ne $runtimeHash) { throw 'Runtime changed' }
Invoke-PhaseCheck $file $options -Refusal 'same_version'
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
    if ($signed) { $expected += 'unins000.msg' }
    if (Compare-Object ($expected + @('unins000.exe','unins000.dat')) $installed) { throw 'Unexpected installed payload' }
    Write-Output 'Complete installed file list matched'
    # The first fresh cycle has no internal marker, so the same path should be reusable.
    Invoke-PhaseCheck $uninstaller '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
    Wait-PhaseRemoval -Empty
    Invoke-PhaseCheck $file $options
    Confirm-Registration $version
    Confirm-Executable $uninstaller
    Test-InstalledApp
    if (!(Test-Path $shortcut)) { throw 'Reinstall did not restore shortcut' }
    Copy-Item -LiteralPath $sentinel -Destination $marker
    Write-Output 'Same-directory reinstall and self-test passed'
}
Write-Output "$Mode $version payload, registration and application self-test passed"
Invoke-PhaseCheck $uninstaller '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
Wait-PhaseRemoval
if ($Mode -eq 'Fresh') {
    Invoke-PhaseCheck $file $options -Refusal 'preserved_directory'
    if ((Test-Path $key) -or (Test-Path $shortcut)) { throw 'Refused reinstall left registration' }
    if (!(Test-Path $python)) { throw 'External interpreter removed' }
}
foreach ($item in @($sentinel,$marker)) {
    if ((Get-FileHash $item).Hash -ne $original) { throw 'Synthetic data changed' }
}
Write-Output "$Mode uninstall and preservation checks passed"

if ((Get-FileHash $file).Hash -ne $hash) { throw 'Installer changed while testing' }
# Do not record paths, names, host IDs, certificate identity or media details.
$record = [ordered]@{
    version = $version
    mode = $Mode
    installer_sha256 = $hash.ToLowerInvariant()
    os_build = [Environment]::OSVersion.Version.Build
    utc = [DateTime]::UtcNow.ToString('o')
    signing = $manifest.signing
    result = 'passed'
    scope = 'automated-only'
    refusal_codes = $refusals
    processes = $processCodes
}
$folder = Join-Path $base 'build\online\checks'
New-Item -ItemType Directory -Path $folder -Force | Out-Null
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $folder "$label-$Mode.json") -Encoding ASCII
