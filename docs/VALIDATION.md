# Validation boundaries

- **Player observations:** Strength 30 to 32 and level 4 completion using the optional natural cap 40; XP edits followed by resting and level-up; selective faction reputation changes; removal and selected additions of items; currency edits; full-backpack queue preservation.
- **Not established:** every catalog item (many rely on inferred templates), all DLCs, reaching ability score 40, full campaign completion, all spells, feats, proficiencies, attunement combinations, and quest edits. Always keep independent backups of original saves.
- **Public tests (14 fixture-free tests):** 8 localization and policy checks (`test_i18n.py`), 6 save input, 128 MiB GZIP decompression-limit, and exclusive-export/backup safety checks (`test_safety.py`), plus bytecode syntax compilation (`python -m compileall -q .`). Historical fixture-dependent `test_*.py` scripts are retained for transparency but cannot be executed without their private `.sav` fixtures, which are intentionally excluded for privacy.
- **Static & security analysis:** Black formatting was verified with AST equivalence across the 34 pre-existing Python files and passes `--check` across all 35 tracked Python files. All 77 original Ruff (`E4,E7,E9,F`) findings were resolved (0 findings remaining). Bandit reports 0 findings across all 12 production modules (the 107 historical `B101` `LOW` `assert` findings occur exclusively in `test_*.py`). Automated analysis and checksums do **not** constitute a malware certification or an absolute guarantee of absence of vulnerabilities.
- **Windows build & startup check:** PyInstaller Windows x64 build and GUI startup smoke tests confirm the unsigned executable launches and opens the main window; they do not prove full-campaign gameplay correctness.

See [README.md](../README.md), [TESTING.md](../TESTING.md), and [SECURITY.md](../SECURITY.md) for feature-specific limitations. Never upload personal saves in public reports.

## Diagnostic baseline (2026-12-22)

Run 51203480918: 35 Python files, Black passed, 8 localization/policy tests and 6 safety tests passed. Ruff reported 77 findings prior to cleanup. Bandit reported 107 findings, all B101 LOW assertions in test files; no other Bandit findings in this run. This is static analysis, not a malware certification. Windows build run 51203480903 passed.

## Player regression check (2026-12-22)

Player confirmed the Windows preview from build 51203480903 worked. Screenshots show save loading, platinum changed to 123, equipment removal, Battleaxe +2 and diamond creation, and successful loading in game. Full backpack rejection preserved the pending queue and prevented export; redirecting additions to another hero succeeded. XP and faction reputation edits were staged; their final values were not shown in this regression check. Strength was requested as 20 and displayed as 22 in game while returning previously elevated scores toward 20; non-racial active modifiers (such as level-up ASI with raised `MaxValue`) remain intact by design, and no ability-score regression was confirmed. Full catalog and long-term campaign compatibility remain unverified.

Follow-up player confirmation: XP/level progression succeeded. A subsequent in-game screenshot confirms Antiquarians reputation at 0 while the other five displayed factions remain at +100. The exact final XP value and later campaign progression were not independently verified.

## Final candidate acceptance

The owner reported successful testing and approved the Windows candidate built from `d36c2640a837703f47c34368fe073cafd8b37a40` (Actions run 51222181632, artifact 17615922376). The exact individual test cases in this final session were not separately enumerated.

## v0.5.5 independent review and consolidation (2026-12-22)

An independent technical review audited the full diff between `main` (`13c1506`), the owner-approved build commit (`d36c264`), and `quality/safe-hardening` (`be59134`) across all 35 Python files, scripts, workflows, and docs:

- Confirmed functional and structural equivalence across all 12 production modules (no broken indirect imports, no shadowing, intact `children()` validation side effects, bounded 128 MiB GZIP decompression, and exclusive `"xb"`/`"x"` file creation preserving `.original.bak` and original saves).
- Confirmed 0 Ruff (`E4,E7,E9,F`) findings, Black compliance across all 35 Python files, 0 Bandit findings in production code, and 14/14 passing public tests (`test_i18n.py` and `test_safety.py`).
- Consolidated GitHub Actions workflows into `code-quality.yml` (blocking on Black, Ruff, actionable Bandit findings, and public tests) and `build-windows.yml` (manual `workflow_dispatch` and verified `main`-ancestor `v*` release tag builds), removing redundant `tests.yml` and obsolete `format-python.yml`.
- Post-approval Python source changes for `v0.5.5` were strictly limited to updating the two UI version display strings in `editor.py` (`0.5.4` → `0.5.5`), preserving the owner-approved functional logic.

## v0.5.6 experimental racial editing — player validation

Player testing confirmed addition, removal, donor import, appearance preservation, movement and Perception proficiency changes, persistence after saving/reloading and leveling up, and prevention and recovery of missing racial movement. Individual ability-score bonuses, resistances and spell effects have not all been fully tested. Keep a valid movement feature.

Edição racial experimental: testes no jogo confirmaram adição, remoção, importação por doador, preservação da aparência, movimento, proficiência em Percepção, persistência após salvar/recarregar e subir de nível, além de prevenção e recuperação da perda de movimento. Alguns efeitos individuais, incluindo bônus de atributos, resistências e magias, ainda não foram integralmente testados.
