# Only run in a disposable GitHub-hosted Windows VM. No credentials are passed to setup.
param([Parameter(Mandatory)][string]$Python, [string]$ExpectedSid)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

function Invoke-StandardTrial {
    Write-Output 'Checking standard account token'
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    if ($identity.User.Value -ne $ExpectedSid -or
        $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) -or
        'S-1-5-32-544' -in $identity.Groups.Value -or
        'S-1-5-32-545' -notin $identity.Groups.Value -or $env:GH_TOKEN) {
        throw 'Expected an isolated local standard user'
    }
    if ($env:GITHUB_TOKEN -or $env:ACTIONS_RUNTIME_TOKEN) { throw 'Unexpected token in trial process' }
    $env:PHOTOSWEEP_HOSTED = '1'
    $env:QT_QPA_PLATFORM = 'offscreen'
    $env:USERPROFILE = [Environment]::GetFolderPath('UserProfile')
    $env:APPDATA = [Environment]::GetFolderPath('ApplicationData')
    $env:LOCALAPPDATA = [Environment]::GetFolderPath('LocalApplicationData')
    if (!$env:USERPROFILE -or !$env:APPDATA -or !$env:LOCALAPPDATA) { throw 'Profile not loaded' }
    $env:TEMP = $env:TMP = Join-Path $root 'temp'
    New-Item -ItemType Directory -Path $env:TEMP | Out-Null
    $env:Path = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:PYTHONPATH = $env:PYTHONHOME = ''
    Write-Output "Standard user verified. No Administrators SID. Windows build $([Environment]::OSVersion.Version.Build)"
    $key = 'HKCU:\Software\Python\PythonCore\3.12\InstallPath'
    if (Test-Path $key) { throw 'Unexpected Python registration' }
    New-Item -Path $key -Force | Out-Null
    New-ItemProperty -Path $key -Name ExecutablePath -Value $Python | Out-Null
    $runtime = Join-Path $root 'runtime'
    Write-Output 'Preparing Python environment'
    & $Python -I -B -m venv $runtime
    if ($LASTEXITCODE) { throw 'venv failed' }
    $exe = Join-Path $runtime 'Scripts\python.exe'
    Write-Output 'Installing locked runtime'
    & $exe -I -B -m pip --isolated --timeout 25 --retries 2 --disable-pip-version-check --no-cache-dir --no-input install -q --no-index --only-binary=:all: --require-hashes --no-compile -r "$PSScriptRoot\windows-runtime.txt"
    if ($LASTEXITCODE) { throw 'Pinned dependency installation failed' }
    & $exe -I -B -m pip check
    if ($LASTEXITCODE) { throw 'Dependency check failed' }
    & $exe -I -B -c 'import sys, av, cv2, imagehash, numpy, onnxruntime, pywt, scipy.fftpack; from PIL import Image; from PySide6 import QtWidgets, QtSvgWidgets; assert sys.version_info[:2] == (3,12) and sys.maxsize > 2**32; print("Native dependency imports passed", sys.version.split()[0])'
    if ($LASTEXITCODE) { throw 'Native import check failed' }
    $empty = Join-Path $root 'empty-runtime'
    & $Python -I -B -m venv --without-pip $empty
    if ($LASTEXITCODE) { throw 'Empty venv failed' }
    $pin = Join-Path $root 'dist\private\PhotoSweep-0.8.2-Windows-x64-Python.exe.sha256'
    foreach ($mode in 'Fresh','Upgrade082','Upgrade','Chain082') {
        Write-Output "Starting $mode trial"
        $options = @{}
        if ($mode -in 'Fresh','Upgrade082') {
            $options.RuntimePython = $exe
            $options.EmptyPython = Join-Path $empty 'Scripts\python.exe'
        }
        if ($mode -in 'Upgrade082','Chain082') {
            $options.Baseline082SHA256 = (Get-Content -LiteralPath $pin -Raw).Trim()
        }
        & "$PSScriptRoot\test-online.ps1" -Mode $mode @options
        $records = @(Get-ChildItem -LiteralPath "$root\build\online\checks" -Filter "*-$mode.json")
        if ($records.Count -ne 1) { throw 'Missing test record' }
        $row = Get-Content -LiteralPath $records[0].FullName -Raw | ConvertFrom-Json
        if ($row.mode -ne $mode -or $row.result -ne 'passed') { throw 'Invalid test record' }
        $row | ConvertTo-Json -Compress -Depth 6
    }
}

if ($ExpectedSid) {
    try {
        Invoke-StandardTrial *>&1 | ForEach-Object {
            [IO.File]::AppendAllText("$root\trial.log", ([string]$_ + [Environment]::NewLine))
        }
        'Finished all four trials' | Add-Content -LiteralPath "$root\trial.log"
        exit 0
    } catch {
        $line = $_.InvocationInfo.ScriptLineNumber
        "Trial failed at line $line. $($_.Exception.Message)" | Add-Content -LiteralPath "$root\trial.log"
        exit 1
    }
}

if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:GITHUB_ACTIONS -ne 'true' -or
    !$env:VALIDATION_REPOSITORY -or $env:GITHUB_REPOSITORY -cne $env:VALIDATION_REPOSITORY -or
    $env:GITHUB_EVENT_NAME -ne 'workflow_dispatch' -or $env:GH_TOKEN) {
    throw 'Private manual GitHub-hosted execution only'
}
Write-Output 'Preparing isolated trial workspace'
$label = 'PSweep' + [guid]::NewGuid().ToString('N').Substring(0,10)
$work = Join-Path $env:SystemDrive "$label"
New-Item -ItemType Directory -Path $work | Out-Null
foreach ($item in 'tools','dist','build') {
    Copy-Item -LiteralPath "$root\$item" -Destination $work -Recurse
}
$temporaryPassphrase = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(36)) + 'aA1!'
$pass = ConvertTo-SecureString -String $temporaryPassphrase -AsPlainText -Force
$temporaryPassphrase = $null
Write-Output 'Creating temporary local account'
$user = New-LocalUser -Name $label -Password $pass
try {
    Write-Output 'Configuring standard user and trial directory permissions'
    $group = Get-LocalGroup -SID 'S-1-5-32-545'
    try { Add-LocalGroupMember -Group $group -Member $user }
    catch { if ($_.FullyQualifiedErrorId -notlike 'MemberExists*') { throw } }
    Write-Output 'Applying workspace permissions'
    & icacls.exe $work /grant "*$($user.SID.Value):(OI)(CI)M" | Out-Null
    if ($LASTEXITCODE) { throw 'Cannot grant trial folder access' }
    $arguments = '-NoProfile -NonInteractive -WindowStyle Hidden -File "' + $work +
        '\tools\hosted_validation.ps1" -Python "' + $Python + '" -ExpectedSid ' + $user.SID.Value
    Write-Output 'Checking Windows Secondary Logon service'
    $service = Get-Service -Name seclogon
    if ($service.Status -ne 'Running') { Start-Service -Name seclogon }
    Write-Output 'Starting limited process with its own profile'
    $login = [PSCredential]::new("$env:COMPUTERNAME\$label", $pass)
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $process = Start-Process -FilePath "$PSHOME\pwsh.exe" -ArgumentList $arguments -Credential $login -LoadUserProfile -WorkingDirectory $work -WindowStyle Hidden -PassThru
    Write-Output 'Process started. Waiting for account verification.'
    $printed = 0
    $nextReport = 30
    do {
        $finished = $process.WaitForExit(2000)
        if (Test-Path -LiteralPath "$work\trial.log") {
            $lines = @(Get-Content -LiteralPath "$work\trial.log")
            while ($printed -lt $lines.Count) {
                Write-Output ("trial | " + $lines[$printed])
                $printed++
            }
        }
        if ($clock.Elapsed.TotalSeconds -ge $nextReport) {
            Write-Output "Elapsed $nextReport seconds. Trial messages received $printed"
            $nextReport += 30
        }
        if (!$finished -and (($printed -eq 0 -and $clock.Elapsed.TotalSeconds -gt 60) -or $clock.Elapsed.TotalMinutes -ge 13)) {
            $process.Kill($true)
            throw 'Trial exceeded startup or runtime limit'
        }
    } until ($finished)
    if ($process.ExitCode -ne 0 -or !$printed -or $lines[-1] -ne 'Finished all four trials') {
        throw "Standard trial failed ($($process.ExitCode))"
    }
    "Private automated Windows Server trial passed under a standard account. Clean consumer Windows remains pending." >> $env:GITHUB_STEP_SUMMARY
} finally {
    Remove-LocalUser -SID $user.SID
    $pass.Dispose()
}
