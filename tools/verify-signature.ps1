# Verify a single embedded publisher signature. This script never signs files.
[CmdletBinding(DefaultParameterSetName='Verify')]
param(
    [Parameter(Mandatory,ParameterSetName='Verify')][string]$Path,
    [Parameter(Mandatory,ParameterSetName='Tool')][switch]$ToolOnly,
    [Parameter(Mandatory,ParameterSetName='Store')][switch]$CheckStore,
    [Parameter(Mandatory)][string]$SignTool,
    [Parameter(Mandatory,ParameterSetName='Verify')]
    [Parameter(ParameterSetName='Store')][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$ExpectedThumbprint
)
$ErrorActionPreference = 'Stop'
$tool = (Resolve-Path -LiteralPath $SignTool).Path
$toolTrust = Get-AuthenticodeSignature -LiteralPath $tool
if ($toolTrust.Status -ne 'Valid' -or $toolTrust.SignerCertificate.Subject -notmatch '(^|, )O=Microsoft Corporation(,|$)' -or
    (Split-Path $tool -Leaf) -ne 'signtool.exe') {
    throw 'Use an authentic Microsoft Windows SDK SignTool.'
}
if ($ToolOnly) { return }
if ($CheckStore) {
    $now = Get-Date
    $eligible = @(Get-ChildItem -LiteralPath Cert:\CurrentUser\My -CodeSigningCert | Where-Object {
        $_.HasPrivateKey -and $_.NotBefore -le $now -and $now -lt $_.NotAfter -and
        $_.Subject -ne $_.Issuer -and $_.EnhancedKeyUsageList.ObjectId -contains '1.3.6.1.5.5.7.3.3'
    })
    Write-Output "Microsoft SignTool verified. CurrentUser\My signing candidates: $($eligible.Count)"
    if (!$ExpectedThumbprint) {
        throw 'An explicitly approved certificate thumbprint is required. No certificate was selected.'
    }
    $selected = @($eligible | Where-Object { $_.Thumbprint -eq $ExpectedThumbprint })
    if ($selected.Count -ne 1) { throw 'Approved code-signing certificate unavailable or ineligible.' }
    if (!$selected[0].Verify()) { throw 'The approved certificate did not pass Windows chain validation.' }
    Write-Output 'Approved code-signing certificate passed the local Windows store check.'
    return
}
$exe = (Resolve-Path -LiteralPath $Path).Path
$sig = Get-AuthenticodeSignature -LiteralPath $exe
if ($sig.Status -ne 'Valid' -or $sig.SignatureType -ne 'Authenticode') {
    throw "An embedded, trusted Authenticode signature is required. Status $($sig.Status)"
}
if ($sig.SignerCertificate.Thumbprint -ne $ExpectedThumbprint) { throw 'Unexpected publisher certificate.' }
if (!$sig.TimeStamperCertificate) { throw 'Missing trusted timestamp.' }

# SignTool returns 2 for warnings. In particular /tw makes a missing timestamp a warning.
$output = & $tool verify /pa /all /tw $exe
if ($LASTEXITCODE -ne 0) { throw "SignTool verification failed or warned ($LASTEXITCODE)." }
if (!($output -match '^\s*0\s+sha256\s+RFC3161\s*$') -or ($output -match '^\s*[1-9]\d*\s+')) {
    throw 'Expected a single SHA-256 RFC 3161 signature in the reviewed SDK output.'
}
Write-Output 'Verified embedded publisher signature and timestamp.'
