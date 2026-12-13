# Installer Build

`build-installer.ps1` packages the PlainRSS standalone build as a Windows
installer with Advanced Installer Professional. It needs PowerShell 7.3 or
newer.

## Before you run it

- Build the payload first with `scripts/nuitka/standalone.ps1`. The installer
  packages `build/standalone/main.dist/` as it is; changing the version or the
  code needs a new standalone build.
- Set `ADVINST_COM` to the installed `AdvancedInstaller.com`, or pass
  `-AdvancedInstaller`.

```powershell
$env:ADVINST_COM = 'C:\Program Files (x86)\Caphyon\Advanced Installer <version>\bin\x86\AdvancedInstaller.com'
.\scripts\nuitka\standalone.ps1
.\scripts\advanced_installer\build-installer.ps1
```

The script runs from any folder. Relative paths you pass are resolved against
`platform/windows/`, not the current folder:

```powershell
& 'H:\path\to\plain_rss\platform\windows\scripts\advanced_installer\build-installer.ps1' -OutputDirectory build/installer-test
```

## What it produces

| Item | Location |
| --- | --- |
| Installer | `build/installer/plain-rss-<version>-setup.exe` |
| Installer project | `dev-docs/build_instructions/advanced_installer/plain-rss.aip` |

The version, product name and publisher come from `pyproject.toml`: `version`
under `[project]`, and `title` and `company-name` under
`[tool.plain-rss.packaging]`.

## Parameters

| Parameter | Default | Purpose |
| --- | --- | --- |
| `-ProjectRoot` | `platform/windows/` | The Windows project to package |
| `-SourceDirectory` | `build/standalone/main.dist` | The standalone payload |
| `-PackagingDirectory` | `dev-docs/build_instructions/advanced_installer` | Where the installer project lives |
| `-OutputDirectory` | `build/installer` | Where the setup file is written |
| `-AdvancedInstaller` | `ADVINST_COM` | Path to `AdvancedInstaller.com` |
| `-PrepareOnly` | off | Create or update the installer project without building |

## What the installer does

- Installs for all users under `Program Files\Plain Text Office\PlainRSS`,
  so it asks for administrator approval. PlainRSS itself runs without it.
- Adds one Start menu shortcut, named PlainRSS, directly in the Start menu
  with no folder.
- Adds no desktop shortcut, file association, startup entry or PATH change.
- Removes an older installed version before installing a newer one.
- Leaves your library alone. Feeds, articles and settings are kept under
  `%LOCALAPPDATA%\plain-rss`, which the installer never writes or removes.

## The installer project

The first run creates `plain-rss.aip`. That file holds the product's upgrade
identity (its UpgradeCode), which is how Windows knows a new installer
replaces an old one. Commit it, and never delete or recreate it once an
installer has been distributed: a new project is a different product to
Windows and will not upgrade the old one.

Later runs refresh the payload, version, package name and icons in the same
project. Review the project's diff after a build before committing it.

## Signing

The executable inside is signed by the Nuitka build with Microsoft Artifact
Signing. The setup file itself is signed with the same service, by this
script, when it is given `-Sign`, and only when the owner says the build is
for distribution:

```powershell
.\scripts\advanced_installer\build-installer.ps1 -Sign
```

The installer project holds no signing settings, so Advanced Installer builds
the setup file unsigned. With `-Sign` the script first checks the signing
tools and the Azure sign-in, builds, signs the finished setup file, and stops
unless the signature is valid, timestamped and from Plain Text Office LLC.
This signs the outer setup file only. The machine setup is in the private
guide `dev-docs/build_instructions/code_signing/SETUP.md`, which is not
published.

The script refuses to build when the project has signing of its own switched
on, and says how to switch it off. It prints the setup file's signature
status at the end and warns when it is unsigned. An unsigned installer is for
testing only.

## Not checked by the script

Building the installer does not test it. Installing, upgrading from an older
version, repairing and uninstalling need a Windows machine without Python,
and are done by hand before a release.
