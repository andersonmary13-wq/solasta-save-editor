# Building the Windows executable

Official release binaries are built automatically from the corresponding public release tag via [`.github/workflows/build-windows.yml`](../.github/workflows/build-windows.yml).

To build locally, use Windows x64 and Python 3.12 (or 3.10+) with Tkinter. From a clean checkout of the desired release tag (such as `v0.5.5`):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install pyinstaller==6.11.1
.venv\Scripts\python.exe test_i18n.py
.venv\Scripts\python.exe test_safety.py
.venv\Scripts\python.exe -m compileall -q .
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onefile --windowed --name SolastaSaveEditor editor.py
Get-FileHash dist/SolastaSaveEditor.exe -Algorithm SHA256
```

Compare `.github/workflows/build-windows.yml` at the chosen tag for the exact CI build, GUI startup smoke test, and packaging steps.

- **Unsigned output & SmartScreen:** The resulting `SolastaSaveEditor.exe` is not digitally signed, so Windows SmartScreen may show an unknown-publisher warning.
- **Reproducibility & checksums:** Independent builds are not guaranteed to be byte-identical because Python minor builds, timestamps, and host environments may differ. The published `SHA256SUMS.txt` in GitHub Releases verifies the integrity of the official distributed binary, not byte-for-byte independent reproducibility.
- **Dependencies:** At runtime, the application uses only Python's standard library; `pyinstaller` is a build-time packaging dependency only. Review the public source code and workflow before executing any unfamiliar binary.
