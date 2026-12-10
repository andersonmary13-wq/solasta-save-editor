# Testing

## Public tests

```sh
python test_i18n.py
python -m compileall -q .
```

The fixture-free tests verify localization, internal identifiers, catalog searching, warnings and eligibility policy. For an optional GUI integration test, run `python test_language_gui.py PATH_TO_SAVE`. A suitable save has the early-campaign Arcaneum faction and a Longsword+2 definition, supports item insertion, and permits the test XP change. The test uses temporary output and does not modify the input.

## Historical regression suite

All historical test source files are included for transparency. Some are tightly coupled to specific private early-campaign fixture contents and filenames (original, modified, before/after equipment purchase, and later campaign). These fixtures are not included for privacy. The tests are not claimed to be reproducible with arbitrary saves. Most unit scripts take a directory containing their expected fixtures; others take a specific save path. Read the individual test source for the required fixture state. Legacy GUI and regression scripts select Portuguese to preserve their original assertions. Run fixture-dependent scripts individually rather than `unittest discover`, which would import scripts that consume CLI arguments.

## Scope of evidence

Binary round-trip checks are not an engine test. The public-preview localization was exercised in a Linux virtual display with a compatible save. The game itself and Windows were not executed for this release. Earlier user gameplay observations are summarized in the README. No guarantee of absence of delayed bugs is made. Full campaign completion and every catalog item, spell, feat, skill, quest, DLC and mod combination remain unverified.
