function Get-ReleaseSigningThumbprint {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$PythonExecutable, [switch]$Sign)

    # Signing is opt-in: each signed file is one metered cloud signing.
    if (-not $Sign) {
        Write-Warning 'Building unsigned. Pass -Sign for a distribution build.'
        return
    }

    $plugins = & $PythonExecutable -m nuitka --plugin-list
    if ($LASTEXITCODE -ne 0) {
        throw "Could not inspect the selected Nuitka installation (exit $LASTEXITCODE)."
    }
    if (-not ($plugins -match '^\s*data-hiding(?:\s|$)')) {
        throw '-Sign needs Nuitka Commercial, which provides the signtool plugin.'
    }

    $thumbprint = [Environment]::GetEnvironmentVariable('WINDOWS_CERTIFICATE_SHA1', 'User')
    if (-not $thumbprint) { $thumbprint = $env:WINDOWS_CERTIFICATE_SHA1 }
    if (-not $thumbprint) {
        throw '-Sign needs WINDOWS_CERTIFICATE_SHA1 set to the certificate thumbprint.'
    }
    $thumbprint = $thumbprint -replace '\s', ''
    if ($thumbprint -notmatch '^[a-fA-F0-9]{40}$') {
        throw 'WINDOWS_CERTIFICATE_SHA1 must contain a 40-character hexadecimal certificate thumbprint.'
    }
    if (-not ($plugins -match '^\s*signtool(?:\s|$)')) {
        throw 'The selected Nuitka Commercial installation does not provide the signtool plugin.'
    }
    return $thumbprint
}

function Assert-ReleaseSignature {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$Path, [Parameter(Mandatory)][string]$Thumbprint)

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Expected signed executable was not produced: $Path"
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $Path -ErrorAction Stop
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.Thumbprint -ne $Thumbprint -or
        -not $signature.TimeStamperCertificate) {
        throw "Expected a valid, timestamped signature from the configured publisher on '$Path' (status: $($signature.Status))."
    }
    Write-Host "Verified timestamped signature from $($signature.SignerCertificate.Subject) on '$Path'."
}

Export-ModuleMember -Function Get-ReleaseSigningThumbprint, Assert-ReleaseSignature
