# Build Solasta Save Editor 1.0.0

Run these commands from the repository root. Use a clean checkout of the version you want to build. Keep your saves outside the checkout and the output folders.

## Run the desktop editor from source

Use Python 3.10 or newer with Tkinter. The desktop editor uses the standard library. Keep the Python modules and the nine JSON files together.

```sh
python editor.py
```

On Windows you can also use `START_EDITOR.bat` or `ABRIR_EDITOR.bat`. Pick English or Português (Brasil) at the top of the window.

## Build a Windows x64 executable

The [Windows workflow](../.github/workflows/build-windows.yml) uses Python 3.12 x64 and PyInstaller 6.11.1. Run each block in the same PowerShell window. Stop if a command fails.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install pyinstaller==6.11.1
& $python -m unittest test_i18n test_safety test_permanent_catalogs test_profile_matrix.ProfileDefinitions test_progression_check.ChoicePoolTests
```

The editor loads definitions from JSON at runtime. Include all nine files in the executable. The list is explicit so a local file in the same directory cannot enter the build through a wildcard.

```powershell
$env:PYTHONHASHSEED = "0"
$env:SOURCE_DATE_EPOCH = git log -1 --format=%ct
$catalogs = @(
  "feat_catalog.json", "item_catalog.json", "language_catalog.json",
  "proficiency_catalog.json", "racial_feature_catalog.json", "skill_catalog.json",
  "spell_catalog.json", "spell_repertoire_templates.json", "spellcasting_catalog.json"
)
$data = foreach ($file in $catalogs) { "--add-data"; "$($file):." }
& $python -m PyInstaller --clean --noconfirm --onefile --windowed --name SolastaSaveEditor @data editor.py
```

The timestamp command uses Git history. If you unpacked a source archive without `.git`, omit that line. Verify the packaged files and calculate the checksum.

```powershell
& $python -c "from pathlib import Path; from PyInstaller.archive.readers import CArchiveReader; import sys; exe=CArchiveReader('dist/SolastaSaveEditor.exe'); mismatches=[n for n in sys.argv[1:] if exe.extract(n)!=Path(n).read_bytes()]; sys.exit(str(mismatches) if mismatches else 0)" @catalogs
Get-FileHash .\dist\SolastaSaveEditor.exe -Algorithm SHA256
```

For a startup check, run `dist\SolastaSaveEditor.exe` and confirm the title shows `Solasta Save Editor v1.0.0`. The automated check waits up to 60 seconds for a window.

The executable is unsigned. Windows may show an unknown publisher warning. Compare a downloaded executable with `SHA256SUMS.txt` from the same [release](https://github.com/andersonmary13-wq/solasta-save-editor/releases). Python builds, hooks and host tools can change the bytes of an independent build. See the [security policy](../SECURITY.md).

## Build the browser editor

Install Node.js with npm. You also need Python to run the local HTTP server in this example. The browser uses the copy of Pyodide included in the build.

```sh
npm ci --ignore-scripts
npm run build
python -m http.server --directory dist/site 8000 --bind 127.0.0.1
```

Open [the local editor](http://127.0.0.1:8000/). Loading the page over HTTP lets the browser start the worker and fetch the WebAssembly runtime. Press Ctrl+C in the server terminal when you finish.

[The site builder](../tools/build.mjs) copies the editor, its Python modules and catalogs, fonts, licenses and Pyodide into `dist/site`. Only files in that directory need to be served. Keep saves and test output elsewhere. For browser checks, see [Testing](../TESTING.md).

If the build finds unexpected files in `dist/site`, it stops before publication. Move that folder aside and run `npm run build` again. The builder leaves those files intact.
