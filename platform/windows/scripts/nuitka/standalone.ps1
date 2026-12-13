<#
.SYNOPSIS
Build PlainRSS as a standalone Windows folder with Nuitka.

.DESCRIPTION
Runs Nuitka from the Windows project root and writes
build/standalone/main.dist/PlainRSS.exe with its supporting files.
The compiled app keeps its data and logs under %LOCALAPPDATA%, in the folder
named by [tool.plain-rss].app-data-dir in pyproject.toml.

Pass -PythonExecutable to build with an interpreter other than the
Windows project's .venv, for example:
    .\scripts\nuitka\standalone.ps1 -PythonExecutable C:\Python313\python.exe

.PARAMETER Sign
Sign the executable with Microsoft Artifact Signing, for a distribution
build. Without it the build is unsigned.

.PARAMETER ResetRuntimeDefaults
Rename the per-user data folder to a timestamped backup before building so the
smoke test starts with no saved subscriptions or settings.
#>
[CmdletBinding()]
param(
    [string]$PythonExecutable = ".venv/Scripts/python.exe",
    [string]$OutputDirectory = "build/standalone",
    [string]$OutputFilename = "PlainRSS.exe",
    [switch]$ResetRuntimeDefaults,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$projectTitle = "PlainRSS"
Write-Host "Building $projectTitle (standalone)"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
$pythonPath = if ([IO.Path]::IsPathRooted($PythonExecutable)) {
    $PythonExecutable
} else {
    Join-Path $repoRoot $PythonExecutable
}
if (-not (Test-Path $pythonPath)) {
    throw "Python interpreter not found: $pythonPath"
}

Push-Location $repoRoot
try {
    Import-Module (Join-Path $PSScriptRoot 'ReleaseSigning.psm1') -ErrorAction Stop
    $signingArguments = Get-ReleaseSigningArguments -PythonExecutable $pythonPath -Sign:$Sign
    $outputPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
    if ($signingArguments -and ([IO.Path]::GetFileName($OutputFilename) -ne $OutputFilename -or
        [IO.Path]::GetExtension($OutputFilename) -ne '.exe')) {
        throw 'OutputFilename must be an .exe filename without directories for a signed build.'
    }
    $appDataDirName = & $pythonPath -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['tool']['plain-rss']['app-data-dir'])"
    if ($LASTEXITCODE -ne 0) {
        throw "Could not read [tool.plain-rss].app-data-dir from pyproject.toml."
    }
    $metadataCode = @'
import json, sys, tomllib
from pathlib import Path
config = tomllib.loads(Path(sys.argv[1]).read_text("utf-8"))
project = config["project"]
packaging = config["tool"]["plain-rss"]["packaging"]
print(json.dumps(dict(version=project["version"], description=project["description"],
                     title=packaging["title"], company=packaging["company-name"],
                     copyright=packaging["copyright"])))
'@
    $metadataJson = & $pythonPath -X utf8 -c $metadataCode 'pyproject.toml'
    if ($LASTEXITCODE -ne 0) {
        throw "Could not read the version and [tool.plain-rss.packaging] from pyproject.toml."
    }
    $metadata = $metadataJson | ConvertFrom-Json
    if ($metadata.version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$') {
        throw "The project version must have three numeric fields: $($metadata.version)"
    }
    $userDataDir = Join-Path $env:LOCALAPPDATA $appDataDirName
    if (Test-Path $userDataDir) {
        if ($ResetRuntimeDefaults) {
            $backupName = "$appDataDirName.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            try {
                Rename-Item -Path $userDataDir -NewName $backupName
            }
            catch {
                throw "Could not rename $userDataDir. Close any running copies of $projectTitle and try again."
            }
            Write-Warning "Moved existing user data to $(Join-Path $env:LOCALAPPDATA $backupName)."
        }
        else {
            Write-Warning "Existing user data in $userDataDir will be used by smoke tests. Pass -ResetRuntimeDefaults to start clean."
        }
    }

    $nuitkaArguments = @(
        "-m", "nuitka",
        "--standalone",
        "--enable-plugin=pyside6",
        "--windows-console-mode=disable",
        "--windows-icon-from-ico=assets/plain_rss.ico",
        # Version details the app reads back for Settings and feedback, and
        # that Windows shows in the file's Properties.
        "--product-name=$($metadata.title)",
        "--product-version=$($metadata.version)",
        "--file-version=$($metadata.version)",
        "--file-description=$($metadata.title)",
        "--company-name=$($metadata.company)",
        "--copyright=$($metadata.copyright)",
        "--include-data-files=assets/plain_rss.ico=assets/plain_rss.ico",
        "--msvc=latest",
        "--output-filename=$OutputFilename",
        "--output-dir=$OutputDirectory",
        "--assume-yes-for-downloads"
    )
    # Nuitka Commercial protects the program's constants. It lists data-hiding
    # up to 4.3. From 4.4.2 that plug-in is gone and its options belong to
    # protection. Free Nuitka, as on GitHub, builds without these flags.
    $plugins = & $pythonPath -m nuitka --plugin-list 2>&1
    if ($LASTEXITCODE -ne 0) { throw 'Could not query Nuitka plugins in the selected interpreter.' }
    $pluginText = $plugins -join "`n"
    $protectionPlugin = $null
    foreach ($name in 'data-hiding', 'protection') {
        if (-not $protectionPlugin -and $pluginText -match ('(?m)^\s*{0}(?:\s|$)' -f $name)) {
            $protectionPlugin = $name
        }
    }
    $salt = $null
    if ($protectionPlugin) {
        $nuitkaArguments += "--enable-plugin=$protectionPlugin", '--enable-plugin=anti-debugger'
        # The protection plug-in also encrypts tracebacks unless told not to.
        if ($protectionPlugin -eq 'protection') { $nuitkaArguments += '--no-encrypt-tracebacks' }
        $salt = $env:NUITKA_DATA_HIDING_SALT
        if (-not $salt) { $salt = [Environment]::GetEnvironmentVariable('NUITKA_DATA_HIDING_SALT', 'User') }
        if ($salt) {
            if ($salt -notmatch '^[0-9A-Za-z]{16,}$') { throw 'NUITKA_DATA_HIDING_SALT must be at least 16 letters and digits.' }
            $nuitkaArguments += "--data-hiding-salt-value=$salt"
        }
        elseif ($signingArguments) { throw '-Sign needs NUITKA_DATA_HIDING_SALT, your own salt for constant protection. See scripts/nuitka/README.md.' }
        else { Write-Warning "NUITKA_DATA_HIDING_SALT is not set: constants are protected with Nuitka's default salt." }
    }
    else { Write-Warning 'Constants are not encrypted: Nuitka Commercial was not detected.' }
    if ($signingArguments) { $nuitkaArguments += $signingArguments }
    $nuitkaArguments += 'plain_rss/main.py'

    Write-Host "Output directory: $outputPath"
    if ($salt) {
        # Nuitka prints its options, so keep the salt out of the build output.
        & $pythonPath @nuitkaArguments 2>&1 | ForEach-Object { "$_".Replace($salt, '***') }
    }
    else { & $pythonPath @nuitkaArguments }
    if ($LASTEXITCODE -ne 0) {
        throw "Nuitka failed with exit code $LASTEXITCODE."
    }
    if ($signingArguments) {
        Assert-ReleaseSignature -Path (Join-Path (Join-Path $outputPath 'main.dist') $OutputFilename)
    }
}
finally {
    Pop-Location
}
