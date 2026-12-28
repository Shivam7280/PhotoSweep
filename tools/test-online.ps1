# Real per-user installations. Use only with an isolated test account.
param([ValidateSet('Fresh','Upgrade','Upgrade081','Chain081','Upgrade082','Chain082','Upgrade083','Chain083','Upgrade084','Chain084','Upgrade085','Chain085')][string]$Mode='Fresh',
      [string]$RuntimePython,
      [string]$EmptyPython,
      [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$PreviousSHA256,
      [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$Baseline082SHA256,
      [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$Baseline083SHA256,
      [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$Baseline084SHA256,
      [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$Baseline085SHA256,
      [string]$SignTool,
      [ValidatePattern('^[0-9a-fA-F]{40}$')][string]$ExpectedThumbprint,
      [ValidatePattern('^PhotoSweep-Phase26-[0-9a-f]{10}$')][string]$ResumeBaseline)
$ErrorActionPreference = 'Stop'
$legacy = $Mode -eq 'Upgrade' -or $Mode -like 'Chain*'
$prior = '0.8.0'
$baselines = [ordered]@{
    '0.8.1' = $PreviousSHA256
    '0.8.2' = $Baseline082SHA256
    '0.8.3' = $Baseline083SHA256
    '0.8.4' = $Baseline084SHA256
    '0.8.5' = $Baseline085SHA256
}
foreach ($release in $baselines.Keys) {
    $code = $release.Replace('.','')
    $selected = $Mode -in "Upgrade$code", "Chain$code"
    if ($selected -ne [bool]$baselines[$release]) {
        throw "Only Upgrade$code and Chain$code require the independently reviewed $release setup SHA-256"
    }
    if ($selected) { $prior = $release }
}
$intermediate = $baselines.Contains($prior)
$hasProfile = $prior -in '0.8.2','0.8.3','0.8.4','0.8.5'
$ownsGuide = $prior -in '0.8.4','0.8.5'
$setupOnly = @('tools/preflight.py','tools/upgrade-080.txt','tools/upgrade-081.txt',
               'tools/upgrade-082.txt','tools/upgrade-083.txt','tools/upgrade-084.txt','tools/upgrade-085.txt')
if ($legacy -and ($RuntimePython -or $EmptyPython)) { throw 'Legacy upgrades use the registered interpreter' }
$base = Split-Path $PSScriptRoot -Parent
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{C4B9D929-B060-4DA0-A329-CC950EF0274A}_is1'
if (!$ResumeBaseline -and (Test-Path -LiteralPath $key)) { throw 'Existing Python edition detected' }
$version = '0.8.6'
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
$label = 'PhotoSweep-Phase26-' + [guid]::NewGuid().ToString('N').Substring(0,10)
if ($ResumeBaseline) {
    if (!$legacy) { throw 'Only an isolated baseline can resume' }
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
    $python = (Resolve-Path -LiteralPath $RuntimePython).Path
}
$launch = '-I -B'
$refusals = [ordered]@{}
$processCodes = [Collections.Generic.List[object]]::new()
function Invoke-PhaseCheck([string]$Exe, [string]$Arguments, [string]$Refusal, [string]$Action) {
    $step = if ($Action) { $Action } elseif ($Refusal) { $Refusal } else { Split-Path -Leaf $Exe }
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
    # Unsupported versions stop in InitializeSetup. Other refusals are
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
function Confirm-PreviousPayload([string]$Suffix) {
    foreach ($line in Get-Content -LiteralPath "$base\tools\upgrade-$Suffix.txt") {
        $digest,$relative = $line -split '  ',2
        if ((Get-FileHash -LiteralPath (Join-Path $target $relative)).Hash -ne $digest) { throw "Unexpected baseline file $relative" }
    }
}
if ($intermediate) {
    $suffix = $prior.Replace('.','')
    $pin = $baselines[$prior]
    $previous = Join-Path $base "dist\private\PhotoSweep-$prior-Windows-x64-Python.exe"
    if ((Get-FileHash -LiteralPath $previous).Hash -ne $pin) { throw "Wrong $prior installer" }
    $info = (Get-Item -LiteralPath $previous).VersionInfo
    if ($info.ProductName.TrimEnd() -cne 'PhotoSweep' -or $info.ProductVersion.TrimEnd() -ne $prior) {
        throw "Unexpected $prior metadata"
    }
}
if ($legacy) {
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
    Confirm-PreviousPayload '080'
    Test-InstalledApp
    $baselineShortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    if ($baselineShortcut.WorkingDirectory -ne $target -or $baselineShortcut.Arguments -notlike '*launcher.py*') {
        throw 'Wrong or missing 0.8.0 shortcut'
    }
    $runtimeFile = Join-Path $target 'runtime\cv2\cv2.pyd'
    $runtimeHash = (Get-FileHash -LiteralPath $runtimeFile).Hash
    $options = $flags
} else {
    $withPython = $flags + ' /PYTHON="' + $python + '"'
    $options = $withPython
}
if ($intermediate) {
    $initial = if ($legacy) { $flags } else { $withPython + $dir }
    Invoke-PhaseCheck $previous $initial
    Confirm-Registration $prior
    Confirm-PreviousPayload $suffix
    Test-InstalledApp
    $oldLink = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    if ($oldLink.WorkingDirectory -ne $target -or $oldLink.TargetPath -ne (Join-Path (Split-Path $python) 'pythonw.exe') -or
        $oldLink.Arguments -ne ($launch + ' "' + $target + '\launcher.py"')) { throw "Wrong $prior shortcut" }
}
$sentinel = Join-Path $root 'synthetic.txt'
$marker = Join-Path $target 'preserve.txt'
New-Item -ItemType File -Path $sentinel -Value 'Generated test data only' | Out-Null
$original = (Get-FileHash -LiteralPath $sentinel).Hash
$modified = (Get-Item -LiteralPath $sentinel).LastWriteTimeUtc
$fixtureFiles = @()
if ($hasProfile) {
    $trial = $launch + ' "' + $PSScriptRoot + '\trial_data.py" '
    Invoke-PhaseCheck $python ($trial + 'seed "' + $root + '"') -Action 'seed_profile'
    $fixtureFiles = @(Get-ChildItem -LiteralPath "$target\Synthetic Profile" -Recurse -File)
    if ($fixtureFiles.Count -ne 5) { throw 'Incomplete generated profile' }
    $fixtureHashes = @{}
    foreach ($sample in $fixtureFiles) {
        $fixtureHashes[$sample.FullName] = (Get-FileHash -LiteralPath $sample.FullName).Hash
    }
}
function Confirm-Preservation {
    foreach ($sample in $fixtureFiles) {
        $current = Get-Item -LiteralPath $sample.FullName
        if (($current.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            $current.LastWriteTimeUtc -ne $sample.LastWriteTimeUtc -or
            (Get-FileHash -LiteralPath $current.FullName).Hash -ne $fixtureHashes[$current.FullName]) {
            throw 'Synthetic database, preferences or inputs changed'
        }
    }
    foreach ($item in @($sentinel,$marker)) {
        if ((Get-FileHash -LiteralPath $item).Hash -ne $original -or (Get-Item -LiteralPath $item).LastWriteTimeUtc -ne $modified) {
            throw 'Synthetic data changed'
        }
    }
}
if ($Mode -ne 'Fresh') {
    if (Test-Path -LiteralPath $marker) { throw 'Unexpected existing marker' }
    Copy-Item -LiteralPath $sentinel -Destination $marker
    $tracked = @($shortcut,"$target\unins000.exe","$target\unins000.dat")
    $before = (Get-FileHash -LiteralPath $tracked).Hash -join ','
}
if (!$legacy) {
    Invoke-PhaseCheck $file ($flags + $dir) -Refusal 'missing_interpreter'
    if ($EmptyPython) {
        $empty = (Resolve-Path -LiteralPath $EmptyPython).Path
        if ($empty -eq $python -or !(Test-Path -LiteralPath (Join-Path (Split-Path $empty) 'pythonw.exe'))) {
            throw 'Use a separate empty Python environment'
        }
        Invoke-PhaseCheck $file ($flags + $dir + ' /PYTHON="' + $empty + '"') -Refusal 'missing_dependencies'
    }
}
if ($Mode -ne 'Fresh') {
    Invoke-PhaseCheck $file ($options + ' /DIR="' + $root + '\redirect"') -Refusal 'redirect'
    if (Test-Path "$root\redirect") { throw 'Upgrade redirected' }
    if ($signed) {
        $message = Join-Path $target 'unins000.msg'
        if (Test-Path -LiteralPath $message) { throw 'Unexpected uninstaller messages on baseline' }
        Set-Content -LiteralPath $message -Value 'Synthetic message conflict'
        $saved = (Get-FileHash -LiteralPath $message).Hash
        Invoke-PhaseCheck $file $options -Refusal 'message_conflict'
        if ((Get-FileHash -LiteralPath $message).Hash -ne $saved) { throw 'Message conflict overwritten' }
        Move-Item -LiteralPath $message -Destination (Join-Path $root 'saved-message.txt')
    }
    $guide = Join-Path $target 'MIGRATION.md'
    if ($ownsGuide) {
        # The registered payload owns this exact file. Test refusals
        # against the temporary installation only, then restore a plain copy.
        $savedGuide = Join-Path $root 'original-guide.md'
        Move-Item -LiteralPath $guide -Destination $savedGuide
        Invoke-PhaseCheck $file $options -Refusal 'missing_guide'
        if (Test-Path -LiteralPath $guide) { throw 'Missing guide silently recreated' }
        New-Item -ItemType HardLink -Path $guide -Target $savedGuide | Out-Null
        Invoke-PhaseCheck $file $options -Refusal 'linked_guide'
        Move-Item -LiteralPath $guide -Destination (Join-Path $root 'rejected-guide-link.md')
    } elseif (Test-Path -LiteralPath $guide) { throw 'Unexpected existing guide' }
    New-Item -ItemType File -Path $guide -Value 'Synthetic user notes' | Out-Null
    $guideHash = (Get-FileHash -LiteralPath $guide).Hash
    Invoke-PhaseCheck $file $options -Refusal 'guide_conflict'
    if ((Get-FileHash -LiteralPath $guide).Hash -ne $guideHash) { throw 'Existing guide overwritten' }
    Move-Item -LiteralPath $guide -Destination (Join-Path $root 'preserved-guide.md')
    if ($ownsGuide) {
        Copy-Item -LiteralPath $savedGuide -Destination $guide
        Confirm-PreviousPayload $suffix
    }
    $conflict = Join-Path $target 'notices\Inno-Setup.txt'
    $savedNotice = Join-Path $root 'original-notice.txt'
    if ($intermediate) { Move-Item -LiteralPath $conflict -Destination $savedNotice }
    if (Test-Path $conflict) { throw 'Unrecognised existing notice' }
    Set-Content -LiteralPath $conflict -Value 'Synthetic conflict'
    $conflictHash = (Get-FileHash $conflict).Hash
    Invoke-PhaseCheck $file $options -Refusal 'notice_conflict'
    if ((Get-FileHash $conflict).Hash -ne $conflictHash) { throw 'Conflict overwritten' }
    Move-Item -LiteralPath $conflict -Destination (Join-Path $root 'saved-conflict.txt')
    if ($intermediate) { Move-Item -LiteralPath $savedNotice -Destination $conflict }
    Confirm-Registration $prior
    # A genuine edit to a baseline file must never be silently replaced.
    $readme = Join-Path $target 'README.md'
    $backup = Join-Path $root 'original-readme.md'
    Move-Item -LiteralPath $readme -Destination $backup
    Set-Content -LiteralPath $readme -Value 'Synthetic edited installation file'
    $edited = (Get-FileHash -LiteralPath $readme).Hash
    Invoke-PhaseCheck $file $options -Refusal 'changed_file'
    if ((Get-FileHash -LiteralPath $readme).Hash -ne $edited) { throw 'Edited baseline file was replaced' }
    Move-Item -LiteralPath $readme -Destination (Join-Path $root 'saved-edit.md')
    Move-Item -LiteralPath $backup -Destination $readme
    Confirm-Registration $prior
    Test-InstalledApp
    if ($intermediate) { Confirm-PreviousPayload $suffix } else { Confirm-PreviousPayload '080' }
    if (((Get-FileHash -LiteralPath $tracked).Hash -join ',') -ne $before) { throw 'Previous installation metadata changed' }
    Confirm-Preservation
    Write-Output "$prior still works after rejected redirection, notice conflict and changed file"
} else {
    Invoke-PhaseCheck $file ($withPython + ' /DIR="' + $root + '"') -Refusal 'existing_directory'
    if ((Test-Path $target) -or (Test-Path $key)) { throw 'Refused setup left installation' }
    $options = $withPython + $dir
}
Invoke-PhaseCheck $file ($options + ' /LOG="' + $root + '\install.log"')
Confirm-Registration $version
$uninstaller = Join-Path $target 'unins000.exe'
Confirm-Executable $uninstaller
if ($signed -and !(Test-Path -LiteralPath "$target\unins000.msg" -PathType Leaf)) {
    throw 'Missing signed uninstaller message file'
}
foreach ($entry in $manifest.payload.PSObject.Properties) {
    if ($entry.Name -in $setupOnly) { continue }
    $relative = ($entry.Name -replace '^src/|^tools/', '') -replace '^licenses/', 'notices/'
    if ((Get-FileHash -LiteralPath (Join-Path $target $relative)).Hash -ne $entry.Value) { throw "Changed payload $relative" }
}
if (!$legacy -and (Test-Path "$target\runtime")) { throw 'Unexpected runtime' }
if ($legacy -and (Get-FileHash $runtimeFile).Hash -ne $runtimeHash) { throw 'Runtime changed' }
Invoke-PhaseCheck $file $options -Refusal 'same_version'
Confirm-Registration $version
Test-InstalledApp
if (Test-Path -LiteralPath $shortcut) {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    if ($link.WorkingDirectory -ne $target -or $link.TargetPath -ne (Join-Path (Split-Path $python) 'pythonw.exe') -or $link.Arguments -ne ($launch + ' "' + $target + '\launcher.py"')) { throw 'Shortcut mismatch' }
    Invoke-PhaseCheck $link.TargetPath ($link.Arguments + ' --self-test')
    Write-Output 'Start menu launch command passed'
} else { throw 'Missing Start menu shortcut' }
if ($hasProfile) {
    Confirm-Preservation
    Invoke-PhaseCheck $python ($trial + 'exercise "' + $root + '"') -Action 'verify_migration'
    Write-Output 'Verified two Takeout accounts, exact duplicate, restored copy times and two export manifests'
}
if ($Mode -ne 'Fresh') { Confirm-Preservation }
if ($Mode -eq 'Fresh') {
    $expected = @($manifest.payload.PSObject.Properties | Where-Object {
        $_.Name -notin $setupOnly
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
if (!$legacy) {
    # After uninstall there is no registered location. Always target the
    # occupied test directory, even when the upgrade itself omitted /DIR.
    Invoke-PhaseCheck $file ($withPython + $dir) -Refusal 'preserved_directory'
    if ((Test-Path $key) -or (Test-Path $shortcut)) { throw 'Refused reinstall left registration' }
    if (!(Test-Path $python)) { throw 'External interpreter removed' }
}
Confirm-Preservation
$left = @(Get-ChildItem -LiteralPath $target -Recurse -Force -File)
if ($left.Count -ne (1 + $fixtureFiles.Count) -or $marker -notin $left.FullName) { throw 'Unexpected files after uninstall' }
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
if ($legacy) { $record.baseline_setup_sha256 = (Get-FileHash -LiteralPath $old).Hash.ToLowerInvariant() }
if ($hasProfile) {
    $record["baseline${suffix}_sha256"] = $pin.ToLowerInvariant()
    $record.preserved_fixture_files = $fixtureFiles.Count
    $record.migration = 'verified'
}
if ($prior -eq '0.8.1') { $record.previous_setup_sha256 = $PreviousSHA256.ToLowerInvariant() }
$folder = Join-Path $base 'build\online\checks'
New-Item -ItemType Directory -Path $folder -Force | Out-Null
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $folder "$label-$Mode.json") -Encoding ASCII
