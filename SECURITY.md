# Security policy

Solasta Save Editor is a free, open-source (MIT) experimental local utility. It uses Python's standard library at runtime, operates offline without network requests or telemetry, and never overwrites existing save files when exporting. Keep independent save backups outside the game's save directory and test edited files in a separate save slot.

## Windows executable, SmartScreen and checksums

- The standalone Windows x64 executable (`SolastaSaveEditor.exe`) is built automatically from this repository's public source code via `.github/workflows/build-windows.yml` (see [docs/BUILD.md](docs/BUILD.md)).
- The Windows executable remains **digitally unsigned** (no Authenticode code-signing certificate). Because it is unsigned, **Windows Defender SmartScreen** may display an unknown-publisher warning when launching it.
- Obtain binaries exclusively from this repository's official [Releases](https://github.com/andersonmary13-wq/solasta-save-editor/releases) page and verify the published SHA-256 checksum (`SHA256SUMS.txt`, e.g. `Get-FileHash SolastaSaveEditor.exe -Algorithm SHA256`), or run the editor directly from the audited Python source.
- A SHA-256 checksum verifies that your copy matches the distributed release file; neither a checksum nor automated static analysis (Black, Ruff, Bandit, `test_safety.py`) constitutes a security certification or an absolute guarantee of absence of vulnerabilities.

## Reporting a vulnerability

Report suspected security vulnerabilities privately through GitHub's private vulnerability reporting feature if enabled on this repository. Otherwise, open an issue requesting a private contact channel without disclosing exploit details, credentials, or personal saves. Never attach private campaign `.sav` files or screenshots containing personal data publicly.

Include the editor version (e.g. `v0.5.5`), operating system, affected component, and a minimal sanitized reproduction. No response-time guarantee is made.
