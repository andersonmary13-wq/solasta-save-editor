# Security policy

## Where your save goes

The [browser editor](https://andersonmary13-wq.github.io/solasta-save-editor/) downloads its code, fonts, catalogs and Pyodide from the site. A Web Worker processes the files you select in browser memory. The app does not upload saves or send telemetry. Export downloads an edited copy. Keep the original, use a new filename and save your work before closing the tab.

The desktop editor runs offline. It checks that the source still matches the file it opened and creates a new `.sav` and a separate `.original.bak`. If export fails, check for a backup or partial output before retrying with a fresh name. Keep an independent backup outside the Solasta saves folder.

Both versions limit decompressed save data to 128 MiB. A file can pass structural checks and still cause problems later in a campaign. See [what the tests cover](docs/VALIDATION.md).

## Windows downloads

Use the project's [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) page. The Windows x64 executable is unsigned, so Windows SmartScreen may show an unknown publisher warning. Extract the ZIP if needed, then run this command in the folder containing the executable.

```powershell
Get-FileHash .\SolastaSaveEditor.exe -Algorithm SHA256
```

Compare the hash with the entry for `SolastaSaveEditor.exe` in `SHA256SUMS.txt` from the same release. If the values differ, do not run that copy. A match confirms that the bytes agree with the published checksum. It cannot rule out a vulnerability. You can also inspect the [build workflow](.github/workflows/build-windows.yml) or [build the executable yourself](docs/BUILD.md).

## Report a vulnerability

Use GitHub's private vulnerability reporting feature if it is enabled for this repository. Otherwise, open an issue asking for a private contact channel. Leave exploit details, personal information and credentials out of public posts.

Include the editor version, operating system, affected component and a minimal reproduction using synthetic data. For browser issues, include the browser version. Never attach a private save or an unredacted screenshot to a public report. Response times may vary.
