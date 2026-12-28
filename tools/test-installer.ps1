# Exercise the real installers against generated data in a disposable location.
[CmdletBinding()]
param(
    [ValidateSet("Fresh","Upgrade")][string]$Mode = "Fresh",
    [string]$Fixture,
    [string]$SignTool,
    [string]$ExpectedThumbprint,
    [string]$InstallerFolder = (Join-Path $PSScriptRoot "..\dist")
)
$ErrorActionPreference = "Stop"
if ([bool]$SignTool -ne [bool]$ExpectedThumbprint) {throw 'Supply both signing checks'}
$base = (Resolve-Path -LiteralPath $InstallerFolder).Path
$id = "{E4555954-5D55-4C07-91D7-F15A94ECAB45}_is1"
$key = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$id"
foreach ($registry in @($key,"HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$id","HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\$id")) {
    if (Test-Path -LiteralPath $registry) { throw "Existing PhotoSweep installation detected. Use a disposable system." }
}
$run = Join-Path ([IO.Path]::GetTempPath()) ("PhotoSweep-Test-" + [guid]::NewGuid().ToString('N').Substring(0,10))
$target = Join-Path $run "Program"
$sentinel = Join-Path $run "Synthetic-library.txt"
New-Item -ItemType Directory -Path $run | Out-Null
Set-Content -LiteralPath $sentinel -Value "Generated content $Mode"
$original = (Get-FileHash -LiteralPath $sentinel).Hash
Write-Output "Test root $run"
function Invoke-TestProcess([string]$File, [string]$Arguments) {
    $p = Start-Process -FilePath $File -WorkingDirectory $run -ArgumentList $Arguments -PassThru -WindowStyle Hidden
    if (!$p.WaitForExit(600000)) {throw "Timed out waiting for $File"}
    if ($p.ExitCode -ne 0) {throw "Exit $($p.ExitCode) from $File"}
}
function Get-VerifiedSetup([string]$Version) {
    $file = Join-Path $base "PhotoSweep-$Version-Windows-x64-Setup.exe"
    $digest = ((Get-Content -LiteralPath "$file.sha256" -Raw).Trim() -split '\s+')[0]
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $digest) { throw "Checksum mismatch for $Version" }
    return $file
}
function Install-Candidate([string]$Version, [bool]$First) {
    $setup = Get-VerifiedSetup $Version
    $log = Join-Path $run "setup-$Version.log"
    $options = "/VERYSILENT /SUPPRESSMSGBOXES /NOICONS /NORESTART /LOG=`"$log`""
    if ($First) { $options += " /DIR=`"$target`"" }
    elseif ((Get-ItemProperty -LiteralPath $key).InstallLocation.TrimEnd('\') -ne $target) { throw "Unexpected existing install location" }
    Invoke-TestProcess $setup $options
    $registration = Get-ItemProperty -LiteralPath $key
    if ($registration.InstallLocation.TrimEnd('\') -ne $target -or $registration.DisplayVersion -ne $Version) { throw "Incorrect registration for $Version" }
    $app = Join-Path $target "PhotoSweep.exe"
    foreach ($rel in @("LICENSE.txt","THIRD_PARTY.md","notices\LGPL-3.0.txt","notices\components.txt","_internal\photosweep\layout.onnx")) {
        if (!(Test-Path -LiteralPath (Join-Path $target $rel))) {throw "Missing $rel"}
    }
    if ($Version -eq $candidate) {
        foreach ($file in @($app, "$target\unins000.exe", $setup)) {
            if ($SignTool) {
                & "$PSScriptRoot\verify-signature.ps1" -Path $file -SignTool $SignTool -ExpectedThumbprint $ExpectedThumbprint
            } elseif ((Get-AuthenticodeSignature -LiteralPath $file).Status -ne 'NotSigned') { throw 'Supply signing verification parameters' }
        }
        foreach ($part in "ocr\tesseract.exe","ocr\tessdata\eng.traineddata","_internal\python312.dll","MIGRATION.md","PRIVACY.md") {
            if (!(Test-Path -LiteralPath "$target\$part" -PathType Leaf)) {throw "Missing $part"}
        }
    }
    Write-Output "Installed $Version at the expected path"
    Invoke-TestProcess $app "--self-test"
    Write-Output "Installed $Version self-test passed"
}
$fixtures = @{}
function Test-Preservation {
    foreach ($file in $fixtures.Keys) {
        $info=Get-Item -LiteralPath $file
        if (($info.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            $fixtures[$file].hash -ne (Get-FileHash -LiteralPath $file).Hash -or
            $fixtures[$file].modified -ne $info.LastWriteTimeUtc) {throw "Synthetic profile changed"}
    }
}
$oldPath = $env:Path
$oldPython = $env:PYTHONPATH
try {
    $env:Path = "$env:SystemRoot\system32;$env:SystemRoot"
    $env:PYTHONPATH = ""
    $candidate = "1.0.0"
    if ($Mode -eq "Upgrade") {
        $null = Get-VerifiedSetup $candidate
        $pin = "78b8ceebf92194619b0dfbc9eb9944993d363b82f82b8d7d2c3a094d93ecff72"
        if ((Get-FileHash -LiteralPath (Get-VerifiedSetup "0.8.0")).Hash -ne $pin) {throw 'Wrong baseline'}
        Install-Candidate "0.8.0" $true
        $old = (Get-FileHash -LiteralPath (Join-Path $target "PhotoSweep.exe")).Hash
        $marker = Join-Path $target "user-created-test.txt"
        Set-Content -LiteralPath $marker -Value "Preserve this generated file"
        $saved = (Get-FileHash -LiteralPath $marker).Hash
        if ($Fixture) {
            $sample = Join-Path $target 'Test profile'
            New-Item -ItemType Directory -Path $sample | Out-Null
            foreach ($name in 'settings.ini','preferences.json','history.sqlite3','library\Account-A.zip','library\Account-B.zip') {
                $src=Join-Path $Fixture $name
                $dst=Join-Path $sample (Split-Path $name -Leaf)
                Copy-Item -LiteralPath $src -Destination $dst
                $fixtures[$dst]=@{hash=(Get-FileHash -LiteralPath $src).Hash;modified=(Get-Item -LiteralPath $dst).LastWriteTimeUtc}
            }
        }
        Install-Candidate $candidate $false
        Test-Preservation
        if ((Get-FileHash -LiteralPath (Join-Path $target "PhotoSweep.exe")).Hash -eq $old) { throw "Executable did not change" }
        if ((Get-FileHash -LiteralPath $marker).Hash -ne $saved) { throw "Upgrade altered user content" }
        Write-Output "In-place upgrade preserved user content and changed the executable"
    } else {
        Install-Candidate $candidate $true
    }
    if ((Get-ItemProperty -LiteralPath $key).InstallLocation.TrimEnd('\') -ne $target) { throw "Unexpected uninstall location" }
    Invoke-TestProcess (Join-Path $target "unins000.exe") "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
    for ($i=0; $i -lt 60 -and (Test-Path -LiteralPath $key); $i++) { Start-Sleep -Seconds 1 }
    if ((Test-Path -LiteralPath $key) -or (Test-Path -LiteralPath (Join-Path $target "PhotoSweep.exe"))) { throw "Uninstall incomplete" }
    if ((Get-FileHash -LiteralPath $sentinel).Hash -ne $original) { throw "External fixture changed" }
    if ($Mode -eq "Upgrade" -and (Get-FileHash -LiteralPath $marker).Hash -ne $saved) { throw "Uninstaller removed user content" }
    Test-Preservation
    Write-Output "$Mode passed. Registration and executable removed. Synthetic files preserved."
} finally {
    $env:Path = $oldPath
    $env:PYTHONPATH = $oldPython
}
