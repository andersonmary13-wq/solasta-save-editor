# Validation results

## Version 1.0.0

The desktop tests cover code and file structure. The in-game findings below come from the preceding local 0.5.6 integration on Solasta 1.5.46 for Windows, tested on December 25–26, 2026. The browser uses the same Python save routines. Browser tests exercise a separate interface and synthetic data.

### A save exported from the web editor

We opened a real campaign in a local build of the 1.0.0 website, edited a level 1 rogue in the browser and downloaded a copy. The Windows game loaded that exact file in a separate test session. We verified the file hash before loading. The inventory showed 1,357 gold and the character retained the rogue class with Strength 18. The game recognized all 18 skill proficiencies and calculated +6 for Athletics. The spell screen showed Fire Bolt and Shield. Shield was inscribed and prepared, with both level 1 slots available.

This check covered loading and character screens. It did not repeat the combat tests below. The campaign file and the local test harness stay out of the public build. The [automated browser tests](../tools/browser_test.py) use synthetic input and compare downloaded data with the desktop engine.

### What the game showed

| Area | Observed result | Limit or follow-up |
| --- | --- | --- |
| Ability scores | All 24 scores in a four-character party reached 30. With the optional cap of 40, Strength rose through 32, 34, 36 and 38 to 40 at level 16 and stayed at 40 after reload. | Direct entry stops at 30. A feat may impose a lower cap. |
| Armor and weapons | Chain mail required proficiency. At Strength 12 it reduced movement from 5 to 3. At 13 the character kept 5. Martial weapon training allowed a greataxe. | Check the actual equipment, restrictions and movement after loading. |
| Feats | At least one effect was observed for each of 48 feats, through 29 events or behaviors and 19 game calculations. Equipping a shield after Raise Shield increased AC from 16 to 18. | The additional +3 reaction from Raise Shield remains unconfirmed. The half-cover result for Uncanny Accuracy came from the attack preview. |
| Racial traits | The review covered 87 selectable traits, including native traits and grouped grants. High elf and tiefling bonuses each raised Intelligence from 13 to 14. Together they raised it to 15. Removing the bonuses one at a time restored 14 and then 13. | Some checks used several traits together. The tests did not isolate every effect. |
| Skills and languages | Persuasion went from −1 to +1 with proficiency and to +3 with both proficiency and Manipulator. The engine knew 15 languages. The sheet displayed 14, omitting Abyssal. | Repeating the same proficiency does not grant expertise. |
| Inventory and attunement | The game kept the original of two identical daggers when the other was removed. An attuned Cloak of Protection raised AC from 16 to 17. Removing the item or breaking attunement restored 16. Drinking one of two healing potions left one after reload. | Many of the 700 catalog entries still need individual game checks. Some use inferred item templates. |
| Campaign | The game loaded edited coin balances and faction values. A post-tutorial quest changed between active and completed. | The test recorded quest state only. Later dialogue, scripts, rewards and campaign completion remain unverified. |

The game tests used a local automation session and copies of the input saves. The game controlled the enemies. In battle, other party members passed their turns. A few tests started at the game's hit or damage resolution step. For example, Blessing of the Elements offered a reaction, spent a use and reduced fire damage from 2 to 1. That test bypassed the enemy's choice of attack.

### Spells and leveling up

Eight class profiles ran from level 1 to 12. Three subclass profiles started on a level 3 rogue and reached 12. The game completed 115 level-ups, 126 inventory checks, 47 preparation changes and 114 recharge checks. The tests supplied XP one level at a time and used the game's own rest and level-up commands.

Of 132 temporary native references, 124 had a comparable repertoire. All 124 matched the rules checked. Six pairs also had a visual comparison using matching ancestry, background and initial scores.

The level 12 series recorded 89 casts across 37 distinct spells. The sample included at least two spells per spell level from 1 through 6 across the profiles as a group. After the editor removed its grants, the game reloaded all 11 copies. The wizard case retained four spellbooks and 93 inscriptions.

A partial Warlock list on a rogue lost three new choices when level-up finished. The full list and **Plan next-level choices** each avoided that loss in separate runs. A full list can still exhaust a different character's choices. Check the warning for the character you are editing.

In a level 1 Warlock test, Eldritch Blast was a cantrip. Expeditious Retreat spent the single pact slot, and a short rest restored it. In a separate racial spell test, Darkness spent a level 2 slot and left level 1 untouched. A long rest restored the spent slot.

### Four repertoires on one level 16 rogue

Each of the Bard, Cleric, Sorcerer and Wizard repertoires contributed one cantrip and one spell of each level from 1 through 8. The test used 36 distinct choices with spell components disabled in the game's difficulty options.

- The inventory showed four tabs titled **Rogue Spells**. In exploration, **Cast Spell** showed four cantrips, four level 1 spells and only the Wizard's seven higher-level spells. That left 21 choices without a button.
- Putting the same 36 choices in a single Bard repertoire made all 36 visible in exploration. They shared Charisma and the Bard's slots. Combat with that single list was outside the completed run.
- With four repertoires, Heroism, Shield of Faith, Expeditious Retreat and Grease each used one level 1 slot from the correct pool. All four pools went from 4 to 3, stayed at 3 after a short rest and returned to 4 after a long rest.
- The preparation screen opened on the Wizard tab. Both Wizard and Cleric allowed selection of their eight spells. The game's preparation command accepted seven, then the eighth alone, then all eight for each repertoire. The other lists and spellbook stayed intact. The run did not confirm both lists successively by hand through the camp dialog.
- In combat the menu showed 13 main actions and two bonus actions. Fourteen casts completed with the expected costs. Mind Twist had no target in range. A completed cast counts even when the target resists.

### Desktop packaging and automated checks

The 1.0.0 desktop copy passed 39 public tests and 65 additional checks with a private laboratory save. The synthetic spellbook writer produced byte-identical output in 12 comparisons with the previous writer. All three empty repertoire definitions reproduced the original bytes. Private saves and the original binary book template stay out of the package.

Black and Ruff passed across the 60 desktop Python files. Bandit reported 131 low-severity `B101` assertions, all in test files. The Windows package inspection found all 21 application modules and verified all nine data files against their sources. These checks cover the desktop package. See [Testing](../TESTING.md) for the browser procedures.

Keep a backup outside the game folder. Check the specific action you changed, then save and reload the copy before continuing your campaign.

## Earlier versions

### Diagnostic baseline (2026-12-22)

Run 51203480918: 35 Python files, Black passed, 8 localization/policy tests and 6 safety tests passed. Ruff reported 77 findings prior to cleanup. Bandit reported 107 findings, all B101 LOW assertions in test files; no other Bandit findings in this run. This is static analysis, not a malware certification. Windows build run 51203480903 passed.

### Player regression check (2026-12-22)

Player confirmed the Windows preview from build 51203480903 worked. Screenshots show save loading, platinum changed to 123, equipment removal, Battleaxe +2 and diamond creation, and successful loading in game. Full backpack rejection preserved the pending queue and prevented export; redirecting additions to another hero succeeded. XP and faction reputation edits were staged; their final values were not shown in this regression check. Strength was requested as 20 and displayed as 22 in game while returning previously elevated scores toward 20; non-racial active modifiers (such as level-up ASI with raised `MaxValue`) remain intact by design, and no ability-score regression was confirmed. Full catalog and long-term campaign compatibility remain unverified.

Follow-up player confirmation: XP/level progression succeeded. A subsequent in-game screenshot confirms Antiquarians reputation at 0 while the other five displayed factions remain at +100. The exact final XP value and later campaign progression were not independently verified.

### Final candidate acceptance

The owner reported successful testing and approved the Windows candidate built from `d36c2640a837703f47c34368fe073cafd8b37a40` (Actions run 51222181632, artifact 17615922376). The exact individual test cases in this final session were not separately enumerated.

### v0.5.5 independent review and consolidation (2026-12-22)

An independent technical review audited the full diff between `main` (`13c1506`), the owner-approved build commit (`d36c264`), and `quality/safe-hardening` (`be59134`) across all 35 Python files, scripts, workflows, and docs:

- Confirmed functional and structural equivalence across all 12 production modules (no broken indirect imports, no shadowing, intact `children()` validation side effects, bounded 128 MiB GZIP decompression, and exclusive `"xb"`/`"x"` file creation preserving `.original.bak` and original saves).
- Confirmed 0 Ruff (`E4,E7,E9,F`) findings, Black compliance across all 35 Python files, 0 Bandit findings in production code, and 14/14 passing public tests (`test_i18n.py` and `test_safety.py`).
- Consolidated GitHub Actions workflows into `code-quality.yml` (blocking on Black, Ruff, actionable Bandit findings, and public tests) and `build-windows.yml` (manual `workflow_dispatch` and verified `main`-ancestor `v*` release tag builds), removing redundant `tests.yml` and obsolete `format-python.yml`.
- Post-approval Python source changes for `v0.5.5` were strictly limited to updating the two UI version display strings in `editor.py` (`0.5.4` → `0.5.5`), preserving the owner-approved functional logic.
