# Validation boundaries

- Player observations: Strength 30 to 32 and level 4 completion using the optional natural cap 40; XP edits followed by resting and level-up; removal and selected additions of items.
- Not established: all items, all DLCs, reaching ability score 40, full campaign progression, all spells, feats and quest edits.
- Public tests: localization and policy checks, syntax compilation; historical fixture-dependent tests are not reproducible without their private fixtures.
- Black formatting was checked against AST equivalence for 34 files. Ruff and Bandit diagnostic runs reported findings; these require triage and are not proof of malware or its absence.
- Windows startup checks confirm a window opens, not gameplay correctness.

See the README and TESTING.md for feature-specific limitations. Never upload personal saves in public reports.

## Diagnostic baseline (2026-12-22)

Run 51203480918: 35 Python files, Black passed, 8 localization/policy tests and 6 safety tests passed. Ruff reported 77 findings. Bandit reported 107 findings, all B101 LOW assertions in test files; no other Bandit findings in this run. This is static analysis, not a malware certification. Windows build run 51203480903 passed. Historical fixture-dependent tests and independent review remain outstanding.

## Player regression check (2026-12-22)

Player confirmed the Windows preview from build 51203480903 worked. Screenshots show save loading, platinum changed to 123, equipment removal, Battleaxe +2 and diamond creation, and successful loading in game. Full backpack rejection preserved the pending queue and prevented export; redirecting additions to another hero succeeded. XP and faction reputation edits were staged; their final values were not shown in this regression check. Strength was requested as 20 and displayed as 22 in game; modifier recalculation is a hypothesis, not a confirmed cause. Full catalog and long-term campaign compatibility remain unverified.

Follow-up player confirmation: XP/level progression succeeded. A subsequent in-game screenshot confirms Antiquarians reputation at 0 while the other five displayed factions remain at +100. The exact final XP value and later campaign progression were not independently verified.

## Final candidate acceptance

The owner reported successful testing and approved the Windows candidate built from `d36c2640a837703f47c34368fe073cafd8b37a40` (Actions run 51222181632, artifact 17615922376). The exact individual test cases in this final session were not separately enumerated. Independent review remains outstanding; this approval is not a substitute for it.
