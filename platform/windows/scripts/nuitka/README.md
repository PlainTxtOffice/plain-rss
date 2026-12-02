# Nuitka Builds

Two PowerShell scripts build Plain RSS with Nuitka. Both run from any folder,
use the repository's `.venv` interpreter by default, and embed
the Windows project's `assets/plain_rss.ico` as the program icon.

| Script | Output |
| --- | --- |
| `onefile.ps1` | `build/onefile/plain-rss-<version>-portable.exe`, the portable download |
| `standalone.ps1` | `build/standalone/main.dist/Plain RSS.exe` plus its supporting files |

```powershell
.\scripts\nuitka\onefile.ps1
.\scripts\nuitka\standalone.ps1 -ResetRuntimeDefaults
.\scripts\nuitka\onefile.ps1 -PythonExecutable C:\Python313\python.exe
```

The onefile script needs `zstandard`; install it with
`python -m pip install "nuitka[onefile]"` in the build interpreter.

## Windows release signing

Builds are unsigned unless you pass `-Sign`, because every signed file is a
metered cloud signing. Build and test unsigned, then make the distribution
build on the configured signing machine:

```powershell
.\scripts\nuitka\standalone.ps1 -Sign
.\scripts\nuitka\onefile.ps1 -Sign
```

With `-Sign`, each script uses the `signtool` plugin of Nuitka Commercial to
sign the main executable. SSL.com eSigner CKA supplies the signing certificate
in the Current User store. Set `WINDOWS_CERTIFICATE_SHA1` to its 40-digit
hexadecimal thumbprint. The scripts read the user environment first, then the
current process environment. A missing certificate or a free Nuitka stops a
`-Sign` build with an error, so it never produces an unsigned file by mistake.

After compilation, the build checks the final executable with
`Get-AuthenticodeSignature`. A successful signed build requires a valid
signature, the configured signer, and a timestamp certificate. A failed check
stops the build. Dependencies retain their existing signatures.

A build without `-Sign` prints one warning that it is unsigned. The
GitHub-hosted Windows workflow uses free Nuitka and produces unsigned build
artifacts. The installer is signed separately; see the
[installer README](../advanced_installer/README.md#signing).

## Where compiled builds keep data

| Build | Data and logs |
| --- | --- |
| Source run | The Windows project's `data/` and `logs/` folders |
| Portable (`onefile.ps1`) | A `plain-rss-data` folder beside the executable |
| Standalone and installed (`standalone.ps1`) | `%LOCALAPPDATA%\plain-rss` |

The portable build carries its library with it, so moving the executable and
its `plain-rss-data` folder together moves the feeds, articles and settings.
The folder name never changes with the version, so a newer portable executable
put in the same place opens the same library. When the folder beside the
executable cannot be written, such as on read-only media, the portable build
uses `%LOCALAPPDATA%\plain-rss` and says so in its log.

The onefile script marks the portable build by bundling an empty
`portable.marker` file. The standalone build must not contain it, and the
installer script refuses a payload that does. The `%LOCALAPPDATA%` folder name
comes from `[tool.plain-rss]` in `pyproject.toml`.

`-ResetRuntimeDefaults` renames the data folders the build's smoke test would
use to timestamped backups before building, so the test starts with no saved
subscriptions or settings. Nothing is deleted.
