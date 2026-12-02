# Nuitka Builds

Two PowerShell scripts build Plain RSS with Nuitka. Both run from any folder,
use the repository's `.venv` interpreter by default, and embed
the Windows project's `assets/plain_rss.ico` as the program icon.

| Script | Output |
| --- | --- |
| `onefile.ps1` | `build/onefile/Plain RSS.exe`, a single executable |
| `standalone.ps1` | `build/standalone/main.dist/Plain RSS.exe` plus its supporting files |

```powershell
.\scripts\nuitka\onefile.ps1
.\scripts\nuitka\standalone.ps1 -ResetRuntimeDefaults
.\scripts\nuitka\onefile.ps1 -PythonExecutable C:\Python313\python.exe
```

The onefile script needs `zstandard`; install it with
`python -m pip install "nuitka[onefile]"` in the build interpreter.

## Windows release signing

Run either build script on the configured signing machine. Each script detects
Nuitka Commercial in the selected Python installation and uses its `signtool`
plugin to sign the main executable. SSL.com eSigner CKA supplies the signing
certificate in the Current User store. Set `WINDOWS_CERTIFICATE_SHA1` to its
40-digit hexadecimal thumbprint. The scripts read the user environment first,
then the current process environment.

After compilation, the build checks the final executable with
`Get-AuthenticodeSignature`. A successful signed build requires a valid
signature, the configured signer, and a timestamp certificate. A failed check
stops the build. Dependencies retain their existing signatures.

For local test builds, pass `-SkipSigning` to avoid a metered signing.
Free Nuitka and builds without a configured thumbprint produce an unsigned
executable and print a warning. The GitHub-hosted Windows workflow uses free
Nuitka and produces unsigned build artifacts. Plain RSS currently builds a
portable executable and a standalone folder. An installer, when added, will
need its own signature.

## Where compiled builds keep data

Source runs keep using the repository's `data/` and `logs/` folders. Compiled
builds store them under `%LOCALAPPDATA%\plain-rss` instead, so the executable
can be copied anywhere. The folder name comes from `[tool.plain-rss]` in
`pyproject.toml`.

`-ResetRuntimeDefaults` renames that folder to a timestamped backup before
building, so the next smoke test starts with no saved subscriptions or
settings. Nothing is deleted.
