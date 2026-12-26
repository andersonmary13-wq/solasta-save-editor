# Changelog

## 1.0.0

- Open and edit a save in the [browser editor](https://andersonmary13-wq.github.io/solasta-save-editor/). A Web Worker runs the Python editor through Pyodide on your device. Export downloads a separate copy.
- Choose from 11 spellcasting profiles and 32 additional subclass lists. Add cantrips separately, pick individual spells or add a batch. The editor tracks known spells, prepared spells, spellbook pages, pact slots and Mystic Arcanum uses.
- Remove a repertoire granted by the editor while preserving native repertoires. New warnings cover level-up choices and missing buttons in **Cast Spell** when a character has several repertoires.
- Select an XP target up to the limit recorded in the save, with support through level 16. Solasta still handles the level-up.
- Correct armor proficiency grants and the handling of overlapping racial bonuses. Add checks for racial spellcasting and the effects of existing ability modifiers.
- Build spellbooks and empty repertoires from readable field definitions. The Windows package includes nine JSON files, and the build checks each one against the source.
- Expand the desktop build checks to 39 tests that need no saves. The browser tests generate their own synthetic input. See [Testing](TESTING.md) and [in-game findings](docs/VALIDATION.md).

## 0.5.5 (2026-12-22)
- Format all 35 tracked Python files with Black and resolve all 77 Ruff (`E4,E7,E9,F`) lint findings without changing approved save-editing behavior.
- Add fixture-free save input and export safety regression tests (`test_safety.py`), covering non-GZIP/truncated GZIP inputs, 128 MiB decompression safety limit, invalid save structures, exclusive export guards, and `.original.bak` preservation on write failure.
- Consolidate GitHub Actions CI/CD into `code-quality.yml` (enforcing Black, Ruff, contextual Bandit checks with zero production findings, and all 14 public tests) and `build-windows.yml` (manual builds and tag-verified `main` release publishing), removing redundant `tests.yml` and temporary `format-python.yml`.
- Add `SECURITY.md`, `docs/BUILD.md`, and `docs/VALIDATION.md`, and update bilingual `README.md`, `FAQ.md`, `TESTING.md`, and `RELEASE_NOTES.md` with clear Windows EXE download instructions, unsigned binary / SmartScreen notices, SHA-256 checksum guidance, and validation boundaries.

## 0.5.4 — experimental public preview (2026-12-22)
- Optional natural cap 40, independent of selected ability scores (editor input remains capped at 30).
- Player validation: Strength 30 to 32 at level 4, successful completion and +11 modifier; XP edits followed by resting and level-up; item removal and selected item additions. Full catalog and later campaign remain unverified.
- Windows x64 standalone executable build with automated startup check and SHA-256 checksum.

## 0.5.3 — public preview
- Added English and Brazilian Portuguese interface selection, English by default.
- Preserve staged edits when switching language.
- Add persistent bilingual warnings and an additional export confirmation for advanced changes, item creation/deletion and XP edits.
- Clarify partial validation and long-term risks for class, spell, feat, skill, proficiency, attunement and quest edits.
- Correct Portuguese faction labels based on the game's displayed names.
- Prepare English public documentation and remove personal save files and screenshots from distribution.

## 0.5.2
- Bulk add available skills and weapon/armor proficiency definitions.
- Translated spell labels and automatic selection of class spell repertoire.
- Quest-name filtering, eligible-equipment attunement filter and cleanup of known incompatible links.

## 0.5.1
- Deduplicate advanced changes; keep pending queue on errors.

## 0.5
- Add full discovered item catalog, item deletion, reputation, target XP, experimental feats, spells, proficiencies, direct attunement and quest state changes.

## 0.4.1 / 0.4
- Bulk ability scores to 30 with raised natural limits; add weapons, armor, accessories, manuals and consumable templates.

## 0.3.x
- Item creation from discovered definitions, batch insertion, free-ID search and variable-length save names.

## 0.2.x / 0.1
- Initial save parsing, ability scores, XP, wealth, inventory stack quantities, HP restoration, catalog and save comparison.
