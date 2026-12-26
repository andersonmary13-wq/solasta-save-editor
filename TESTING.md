# Testing

Run the commands from the repository root. For a first run, use a clean checkout with Python 3.10 or newer and Tkinter. Leave `SOLASTA_TEST_PATH` unset for the public tests.

## Desktop tests without game files

```sh
python -m unittest test_i18n test_safety test_permanent_catalogs test_profile_matrix.ProfileDefinitions test_progression_check.ChoicePoolTests
python -m compileall -q .
```

The Windows build runs these 39 tests before packaging.

| Suite | Tests | What they check |
| --- | ---: | --- |
| `test_i18n` | 10 | English and Brazilian Portuguese labels, catalog searches, internal names, warnings and eligibility rules |
| `test_safety` | 8 | Invalid or truncated GZIP data, the 128 MiB decompression limit, save structure, backup and export failures, and synthetic spellbooks |
| `test_permanent_catalogs` | 5 | Catalog identifiers, spell variants, proficiency categories, racial choices and empty repertoire definitions |
| `test_profile_matrix.ProfileDefinitions` | 2 | Spellcasting profiles, subclass lists and slot progression |
| `test_progression_check.ChoicePoolTests` | 14 | Available choices at level-up, including shared lists, Magical Secrets and Mystic Arcanum |

For the static checks, see [the code quality workflow](.github/workflows/code-quality.yml). It runs Black 25.11.0 for Python 3.10, Ruff 0.14.8 with `E4,E7,E9,F` and Bandit 1.9.2. The audit reports low-severity `B101` assertions in test files separately. Other findings block the check.

## Browser tests

The Python tests use [synthetic data](tools/sample.py) in memory. They cover independent sessions, undo, reset, validation, export and spellcasting edits across all 11 profiles. The generated sample is for the parser only. Keep it out of your game.

```sh
python -c "import sys, unittest; sys.path.insert(0, 'tools'); unittest.main(module=None)" discover -s web
npm ci --ignore-scripts
npm test
npm run build
python -m http.server --directory dist/site 8000 --bind 127.0.0.1
```

For the automated tests in [GitHub Actions](.github/workflows/pages.yml), leave the local server running. In a second shell at the repository root, run the following commands.

```sh
python -m pip install playwright==1.66.1
python -m playwright install chromium
python -c "import runpy,sys; sys.path[:0]=['web','tools']; runpy.run_path('tools/browser_test.py',run_name='__main__')" http://127.0.0.1:8000/
```

The browser tests use synthetic files at 1366 × 768 and 375 × 812. They verify both languages, check for unapplied edits and compare the downloaded save with the desktop engine. The tests also stop the worker, confirm that the recovered download matches the first one byte for byte and check that Reset restores the original. Unexpected network requests fail the test.

Recovery works while the tab stays open. Restarting the worker clears the undo history. Closing or refreshing the tab clears all open saves, so keep the original and verify the download before leaving.

Open [the local build](http://127.0.0.1:8000/). Try this check with two expendable copies of saves you own.

1. Open both files. Change the gold in one and heal a character in the other.
2. Undo the gold edit. Check that the healing still appears in the other file.
3. Change the interface language and confirm that the values stay the same.
4. Download the edited copy under a fresh name. Reopen it and verify the change.
5. Check the browser's Network panel during editing and export. Expect requests for the application files when the editor initializes. Save contents must stay on your device.

## Tests with your own save

Some integration tests depend on a specific party, inventory, quest state or campaign. The repository excludes private saves. Run individual modules with the required input. Several historical scripts read command-line arguments at import time or set `SOLASTA_LANG=pt`, which makes discovery across the whole repository unreliable.

For the desktop language-switching test, use an early campaign save with the Arcaneum faction, a `Longsword+2` definition, room in the inventory and a valid XP range. The test opens a window and writes to a temporary directory.

```sh
python test_language_gui.py "path/to/copy.sav"
```

## Check the result in Solasta

Keep the original and an independent backup. Load the new slot and verify the specific effect you changed. For a weapon proficiency, equip the weapon and inspect the attack modifier. For a spell, open the inventory and **Cast Spell**, spend a slot, then check it after the appropriate rest. If the edit affects progression, complete the next level-up. Save to a fresh slot, reload and check again.

Record the game version, campaign, difficulty settings and any mods. Describe what the editor accepted separately from what the game did. See [validation results and open questions](docs/VALIDATION.md).
