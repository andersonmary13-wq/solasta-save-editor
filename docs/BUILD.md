# Building the Windows executable

Use Windows x64 and Python 3.12 with Tkinter. From a clean checkout of the desired release tag:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install pyinstaller==6.11.1
.venv\Scripts\python.exe test_i18n.py
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onefile --windowed --name SolastaSaveEditor editor.py
Get-FileHash dist/SolastaSaveEditor.exe -Algorithm SHA256
```

Compare the build workflow at the chosen tag for the exact build steps. The output is unsigned. Independent builds are not guaranteed byte-identical because the toolchain and environment may differ. The release checksum verifies the distributed file, not independent reproducibility.

The application uses Python's standard library; PyInstaller is a build-time dependency. Review the source and workflow before executing an unfamiliar binary.
