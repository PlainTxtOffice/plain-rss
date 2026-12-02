<#
.SYNOPSIS
Build Plain RSS as a portable single Windows executable with Nuitka.

.DESCRIPTION
Runs Nuitka from the Windows project root and writes
build/onefile/plain-rss-<version>-portable.exe, with the version read from
pyproject.toml. The portable app keeps its data and logs in a plain-rss-data
folder beside the executable. When that location is read-only it uses the
folder under %LOCALAPPDATA% named by [tool.plain-rss].app-data-dir instead.

Pass -PythonExecutable to build with an interpreter other than the
Windows project's .venv, for example:
    .\scripts\nuitka\onefile.ps1 -PythonExecutable C:\Python313\python.exe

.PARAMETER Sign
Sign the executable with the company's cloud certificate, for a distribution
build. Without it the build is unsigned: each signed file is a metered signing.

.PARAMETER ResetRuntimeDefaults
Rename the per-user data folder, and a portable data folder left in the output
directory, to timestamped backups before building so the smoke test starts
with no saved subscriptions or settings.
#>
[CmdletBinding()]
param(
    [string]$PythonExecutable = ".venv/Scripts/python.exe",
    [string]$OutputDirectory = "build/onefile",
    [string]$OutputFilename,
    [switch]$ResetRuntimeDefaults,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$projectTitle = "Plain RSS"
Write-Host "Building $projectTitle (onefile)"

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
    $thumbprint = Get-ReleaseSigningThumbprint -PythonExecutable $pythonPath -Sign:$Sign
    $outputPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
    & $pythonPath -c "import zstandard" 2>$null
    if ($LASTEXITCODE -ne 0) {
        # Compressed onefile builds need zstandard from Nuitka[onefile].
        throw "zstandard is not installed. Run: $pythonPath -m pip install 'nuitka[onefile]'"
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
    # The download name carries the version, so no renamed copy is needed.
    if (-not $OutputFilename) {
        $OutputFilename = "$appDataDirName-$($metadata.version)-portable.exe"
    }
    if ([IO.Path]::GetFileName($OutputFilename) -ne $OutputFilename -or
        [IO.Path]::GetExtension($OutputFilename) -ne '.exe') {
        throw 'OutputFilename must be an .exe filename without directories.'
    }
    # The portable app writes beside the executable, and falls back to the
    # per-user folder, so either can carry old data into a smoke test.
    $dataFolders = @(
        (Join-Path $outputPath "$appDataDirName-data"),
        (Join-Path $env:LOCALAPPDATA $appDataDirName)
    )
    foreach ($dataFolder in $dataFolders) {
        if (-not (Test-Path -LiteralPath $dataFolder)) { continue }
        if ($ResetRuntimeDefaults) {
            $backupName = "$(Split-Path -Leaf $dataFolder).bak-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            try {
                Rename-Item -LiteralPath $dataFolder -NewName $backupName
            }
            catch {
                throw "Could not rename $dataFolder. Close any running copies of $projectTitle and try again."
            }
            Write-Warning "Moved existing user data to $(Join-Path (Split-Path -Parent $dataFolder) $backupName)."
        }
        else {
            Write-Warning "Existing user data in $dataFolder may be used by smoke tests. Pass -ResetRuntimeDefaults to start clean."
        }
    }
    # An empty bundled file tells the app it is the portable build. It stays a
    # plain data file so the app finds it with and without Nuitka Commercial.
    $inputDirectory = Join-Path $repoRoot 'build/nuitka-inputs'
    [IO.Directory]::CreateDirectory($inputDirectory) | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $inputDirectory 'portable.marker'), [byte[]]@())

    $nuitkaArguments = @(
        "-m", "nuitka",
        "--onefile",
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
        "--include-data-files=build/nuitka-inputs/portable.marker=portable.marker",
        "--msvc=latest",
        "--output-filename=$OutputFilename",
        "--output-dir=$OutputDirectory",
        "--assume-yes-for-downloads"
    )
    if ($thumbprint) {
        $nuitkaArguments += '--enable-plugin=signtool', "--windows-certificate-sha1=$thumbprint"
    }
    $nuitkaArguments += 'plain_rss/main.py'

    Write-Host "Output directory: $outputPath"
    & $pythonPath @nuitkaArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Nuitka failed with exit code $LASTEXITCODE."
    }
    if ($thumbprint) {
        Assert-ReleaseSignature -Path (Join-Path $outputPath $OutputFilename) -Thumbprint $thumbprint
    }
}
finally {
    Pop-Location
}
