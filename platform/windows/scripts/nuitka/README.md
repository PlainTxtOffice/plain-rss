# Nuitka Builds

Two PowerShell scripts build PlainRSS with Nuitka. Both run from any folder,
use the repository's `.venv` interpreter by default, and embed
the Windows project's `assets/plain_rss.ico` as the program icon.

| Script | Output |
| --- | --- |
| `standalone.ps1` | `build/standalone/main.dist/PlainRSS.exe` plus its supporting files, the installer payload and the source of the portable zip |

```powershell
.\scripts\nuitka\standalone.ps1 -ResetRuntimeDefaults
.\scripts\nuitka\standalone.ps1 -PythonExecutable C:\Python313\python.exe
```

There is no onefile build. The portable download is the signed release
`main.dist/` folder zipped with `portable.marker`, `README.md`, and `LICENSE`
by the `windows-dev` plugin's `make-portable-zip.ps1` (see its `windows-build`
skill), into `build/portable/plain-rss-<version>-portable.zip`. Smoke-test it
by expanding it into an empty scratch folder outside the repository and running
the executable there; `plain-rss-data` must appear beside it.

## Constant protection

Each build asks `python -m nuitka --plugin-list` which plug-ins the build
interpreter has. With Nuitka Commercial it protects the program's constants
and blocks debuggers: it passes `--enable-plugin=data-hiding` (Nuitka up to
4.3) or `--enable-plugin=protection` (Nuitka 4.4.2 on, where `data-hiding` is
gone), and `--enable-plugin=anti-debugger`. With `protection` it also passes
`--no-encrypt-tracebacks`, so tracebacks stay readable. Free Nuitka builds
without these flags and warns that constants are not encrypted.

Protection uses your own salt when `NUITKA_DATA_HIDING_SALT` is set, in the
session or as a user environment variable: at least 16 letters and digits.
The salt is a secret. The scripts replace it with `***` in the build output,
but a Nuitka crash report can still contain it, so never share one unread. A
`-Sign` build stops without the salt; other builds warn and use Nuitka's
default. Set it once with:

```powershell
[Environment]::SetEnvironmentVariable('NUITKA_DATA_HIDING_SALT', [guid]::NewGuid().ToString('N'), 'User')
```

The `protection` plug-in writes its generated key to `main.dist.key` beside
the output folder: a secret, never shipped or committed.

## Windows release signing

Builds are unsigned unless you pass `-Sign`. Build and test unsigned, then
make the distribution build on the configured signing machine:

```powershell
.\scripts\nuitka\standalone.ps1 -Sign
.\scripts\nuitka\standalone.ps1 -Sign
```

With `-Sign`, each script uses the `signtool` plugin of Nuitka Commercial to
sign the main executable with Microsoft Artifact Signing, as Plain Text
Office LLC. Artifact Signing keeps the certificate at Microsoft, so there is
none in the Windows certificate store. The plugin is given
`artifact-signtool.cmd` as its signtool: it runs `ArtifactSignTool.ps1`,
which calls the real `signtool.exe` with Microsoft's signing library and the
machine's settings file.

The signing machine needs, once:

- the Artifact Signing Client Tools
  (`winget install -e --id Microsoft.Azure.ArtifactSigningClientTools`) and
  the Azure command-line tool (`winget install -e --id Microsoft.AzureCLI`);
- the settings file, a `metadata.json` holding the `Endpoint`,
  `CodeSigningAccountName` and `CertificateProfileName`, with its path in the
  `ARTIFACT_SIGNING_METADATA` user environment variable. It holds no secret;
- an Azure sign-in by the owner, with `az login`. The code signing setup
  guide in the developer documentation has the exact command.

A `-Sign` build checks all of this, and that the sign-in is still good,
before it compiles. A missing piece or a free Nuitka stops the build with an
error, so it never produces an unsigned file by mistake.

After compilation, the build checks the final executable with
`Get-AuthenticodeSignature`. A successful signed build requires a valid
signature whose publisher is Plain Text Office LLC, issued by Microsoft, and
a timestamp certificate. The certificate itself changes every few days, so it
is checked by name, not by thumbprint. A failed check stops the build.
Dependencies retain their existing signatures.

A build without `-Sign` prints one warning that it is unsigned. The
GitHub-hosted Windows workflow uses free Nuitka and produces unsigned build
artifacts. The installer is signed separately; see the
[installer README](../advanced_installer/README.md#signing).

## Where compiled builds keep data

| Build | Data and logs |
| --- | --- |
| Source run | The Windows project's `data/` and `logs/` folders |
| Portable (the unzipped portable zip) | A `plain-rss-data` folder beside the executable |
| Standalone and installed (`standalone.ps1`) | `%LOCALAPPDATA%\plain-rss` |

The portable build carries its library with it, so moving the executable and
its `plain-rss-data` folder together moves the feeds, articles and settings.
The folder name never changes with the version, so a newer portable executable
put in the same place opens the same library. When the folder beside the
executable cannot be written, such as on read-only media, the portable build
uses `%LOCALAPPDATA%\plain-rss` and says so in its log.

The portable zip marks the portable build by adding an empty `portable.marker`
file beside the executable in its copy of the folder. The standalone build must
not contain it, and the installer script refuses a payload that does. The
`%LOCALAPPDATA%` folder name comes from `[tool.plain-rss]` in `pyproject.toml`.

`-ResetRuntimeDefaults` renames the data folders the build's smoke test would
use to timestamped backups before building, so the test starts with no saved
subscriptions or settings. Nothing is deleted.

## Build cleanup

`scripts/clean_builds.ps1` keeps the current and the previous version of
each installer, portable zip (and an older portable executable), Store package
and `release-<version>` folder under `build/` and deletes older ones. The
installer and MSIX scripts run it after a successful build, and so should the
portable zip step. It also lists anything in `build/` that no build script
makes, and deletes those only with `-RemoveLeftovers`. `-WhatIf` shows what
it would delete, and `-Keep` changes how many versions stay.
