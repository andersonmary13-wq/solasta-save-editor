# Validation boundaries

- Player observations: Strength 30 to 32 and level 4 completion using the optional natural cap 40; XP edits followed by resting and level-up; removal and selected additions of items.
- Not established: all items, all DLCs, reaching ability score 40, full campaign progression, all spells, feats and quest edits.
- Public tests: localization and policy checks, syntax compilation; historical fixture-dependent tests are not reproducible without their private fixtures.
- Black formatting was checked against AST equivalence for 34 files. Ruff and Bandit diagnostic runs reported findings; these require triage and are not proof of malware or its absence.
- Windows startup checks confirm a window opens, not gameplay correctness.

See the README and TESTING.md for feature-specific limitations. Never upload personal saves in public reports.

## Diagnostic baseline (2026-12-22)

Run 51203480918: 35 Python files, Black passed, 8 localization/policy tests and 6 safety tests passed. Ruff reported 77 findings. Bandit reported 107 findings, all B101 LOW assertions in test files; no other Bandit findings in this run. This is static analysis, not a malware certification. Windows build run 51203480903 passed. Historical fixture-dependent tests and independent review remain outstanding.
