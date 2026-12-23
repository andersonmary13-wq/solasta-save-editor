# Testing

## Public tests

```sh
python test_i18n.py
python test_safety.py
python -m compileall -q .
```

The 14 fixture-free public tests require no game files or private saves:

- `test_i18n.py` (8 tests): verifies English/Portuguese translation switching, preservation of internal identifiers and GUIDs, catalog search matching, friendly labels, risk warnings, attunement eligibility, and quest classification rules.
- `test_safety.py` (6 tests): verifies rejection of non-GZIP and truncated GZIP inputs, enforcement of the 128 MiB decompression safety limit (`LIMIT`), rejection of invalid save structures, exclusive export guards (`.sav` extension, distinct path, non-existing destination and `.original.bak`, unchanged source check), and preservation of both source and backup files when destination creation fails.

For an optional GUI integration test with a compatible save you own locally, run `python test_language_gui.py PATH_TO_SAVE` (expects an early-campaign save containing the Arcaneum faction and a `Longsword+2` definition, with free inventory capacity and valid XP range; writes temporary output only and never modifies the input file).

## Historical regression suite

All 21 additional historical `test_*.py` source files are retained in the repository for transparency. They are tightly coupled to specific private early-campaign `.sav` fixture filenames and contents (original, modified, before/after equipment purchase, and later campaign snapshots). Those private saves are intentionally **not distributed** for privacy, so those scripts are not executed in public CI and are not claimed to pass against arbitrary saves. Run fixture-dependent scripts individually rather than via `unittest discover`, because several legacy scripts read CLI arguments at import time and set `SOLASTA_LANG=pt` to preserve historical assertions.

## Scope of evidence

Automated static checks (Black, Ruff, Bandit), binary round-trip assertions, and the Windows x64 GUI startup smoke test verify structural invariants and application launch — they do **not** run the Solasta game engine or constitute an absolute guarantee of absence of vulnerabilities or delayed campaign bugs. In-game player validation observations and remaining unverified boundaries are documented in [README.md](README.md) and [docs/VALIDATION.md](docs/VALIDATION.md). Full campaign completion and every catalog item, spell, feat, skill, quest, DLC, and mod combination remain unverified.
