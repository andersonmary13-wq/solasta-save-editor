"""Casting profiles and subclass lists on the clean level-one laboratory fixture."""

import unittest

import advanced05 as a
import racial_features as rf
import repertoire_removal as removal
import spell_profiles as profiles
import wizard_spellbook as books
from mystic_arcanum import extra_spells
from editor_core import FormatError, Save, field, i, tag
from expansion import scalar
from inventory import child
from test_support import path_argument


BASE = path_argument()
# Feature suffix, knowledge model, native cantrips, leveled spells, supplemental lists.
EXPECTED = {
    "Bard": ("Selection", 8, 52, 1),
    "Cleric": ("WholeList", 8, 57, 10),
    "Druid": ("WholeList", 8, 58, 8),
    "Paladin": ("WholeList", 0, 22, 4),
    "Ranger": ("Selection", 0, 22, 0),
    "Sorcerer": ("Selection", 15, 75, 4),
    "Warlock": ("Selection", 8, 36, 4),
    "Wizard": ("Spellbook", 15, 93, 1),
    "MartialSpellBlade": ("Selection", 9, 58, 0),
    "Shadowcaster": ("Selection", 6, 35, 0),
    "TraditionLight": ("FixedList", 2, 0, 0),
}


class ProfileDefinitions(unittest.TestCase):
    def test_choices_and_subclass_lists(self):
        catalog = a.spellcasting_profiles()
        self.assertEqual(set(catalog), {"CastSpell" + name for name in EXPECTED})
        keys = set()
        for suffix, expected in EXPECTED.items():
            profile = catalog["CastSpell" + suffix]
            cantrips = sum(
                a.spell_definition(n)["level"] == 0 for n in profile["spells"]
            )
            self.assertEqual(
                (
                    profile["spell_knowledge"],
                    cantrips,
                    len(profile["spells"]) - cantrips,
                    len(profile["supplements"]),
                ),
                expected,
                suffix,
            )
            for extra in profile["supplements"]:
                key = (extra["subclass"], extra["feature"])
                self.assertNotIn(key, keys)
                keys.add(key)
                self.assertEqual(extra["class"], profile["class"])
                self.assertTrue(extra["spells"])
                self.assertEqual(len(extra["spells"]), len(set(extra["spells"])))
                for name in extra["spells"]:
                    self.assertTrue(a.spell_definition(name)["selectable"], name)
        self.assertEqual(len(keys), 32)

    def test_delayed_at_will_and_pact_slots(self):
        catalog = a.spellcasting_profiles()
        for suffix, first_level in (
            ("Paladin", 2),
            ("Ranger", 2),
            ("MartialSpellBlade", 3),
            ("Shadowcaster", 3),
        ):
            profile = catalog["CastSpell" + suffix]
            self.assertEqual(profiles.highest(profile, first_level - 1), 0)
            self.assertEqual(profiles.highest(profile, first_level), 1)
        fixed = catalog["CastSpellTraditionLight"]
        self.assertEqual(fixed["slots_recharge"], "AtWill")
        self.assertEqual(set(fixed["spells"]), {"Light_Monk_NoFocus", "Shine"})
        self.assertFalse(any(profiles.highest(fixed, level) for level in range(1, 17)))
        pact = catalog["CastSpellWarlock"]
        self.assertTrue(pact["unique_level_slots"])
        self.assertEqual(pact["slots_recharge"], "ShortRest")
        for level, circle, slots in ((1, 1, 1), (3, 2, 2), (9, 5, 2), (16, 5, 3)):
            self.assertEqual(profiles.highest(pact, level), circle)
            self.assertEqual(sum(profiles.slots(pact, level)), slots)
            self.assertEqual(profiles.slots(pact, level)[circle - 1], slots)


def _record(save, path):
    _, p, _, end = path[-1]
    return save.data[p:end]


def _native_shadowcaster(base):
    """Synthetic subclass-origin record, using the pinned Rogue subclass identifiers."""
    feature = "CastSpellShadowcaster"
    profile = a.spellcasting_profiles()[feature]
    # ClassesAndSubclasses is a string-to-string dictionary in the hero record.
    path = a.path(base.data, ["ClassesAndSubclasses"], a.hero_path(base, 0))
    key, p, start, end = path[-1]
    at = field(base.data, p + len(tag(key)) + 8, start, "Count", 4)
    if start != end or i(base.data, at):
        raise ValueError("Expected a rogue without a subclass")
    owner = a.splice(
        base, path, start, end, tag("Rogue") + tag(profile["subclass"]), [(at, 1)]
    )
    hero = a.hero_path(owner, 0)
    _, count_at, _ = child(owner.data, *hero[-1][2:], "TagsCount")
    count = i(owner.data, count_at)
    insert = child(owner.data, *hero[-1][2:], "TrainedFightingStylesCount")[0]
    group = (
        scalar(f"Tag{count}", "06SubclassRogue3" + profile["subclass"])
        + a.scalar_i(f"FeaturesCount{count}", 1)
        + scalar(f"FeatureDefinition.Tag{count}.0", feature)
        + scalar(f"FeatureDefinition.Tag{count}.0StringGuid", profile["guid"])
    )
    owner = a.splice(owner, hero, insert, insert, group, [(count_at, count + 1)])
    record = rf._template_record(None, "CastSpellDruid")
    for name, value in (
        ("SpellCastingFeature", feature),
        ("SpellCastingFeatureStringGuid", profile["guid"]),
        ("SpellCastingClass", ""),
        ("SpellCastingClassStringGuid", ""),
        ("SpellCastingSubclass", profile["subclass"]),
        ("SpellCastingSubclassStringGuid", profile["subclass_guid"]),
    ):
        record = rf._replace_record_scalar(record, name, value)
    return rf._append_repertoire(owner, 0, record)


@unittest.skipUnless(BASE, "Set SOLASTA_TEST_PATH to the clean level-one laboratory")
class ProfileMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Save(BASE.read_bytes())

    def assert_lists(self, save, idx, rep, profile, names):
        cantrips = {n for n in names if a.spell_definition(n)["level"] == 0}
        spells = set(names) - cantrips
        model = profile["spell_knowledge"]
        known = set() if model == "WholeList" else spells
        if profile["unique_level_slots"]:
            arcana = {n for n in spells if a.spell_definition(n)["level"] > 5}
            known = spells - arcana
            self.assertEqual(
                set(extra_spells(save, idx, rep).get("MysticArcanum", {})), arcana
            )
        prepared = spells if model in ("WholeList", "Spellbook") else set()
        path = a.repertoires(save, idx)[rep]
        for key, expected in (
            ("KnownCantripsCount", cantrips),
            ("KnownSpellsCount", known),
            ("PreparedSpellsCount", prepared),
        ):
            values, _, _, count = a.pairs(save, path, key, "SpellDefinition.")
            self.assertEqual(count, len(expected), key)
            self.assertEqual(
                values, {n: a.spell_definition(n)["guid"] for n in expected}
            )
        inscriptions = []
        for book in books.books(save, idx):
            _, written, _, _, count, _, current, _ = books.book_data(
                save, idx, book["guid"]
            )
            self.assertEqual(len(written), count)
            cost = sum(a.spell_definition(n)["level"] for n in written)
            self.assertEqual(i(save.data, current), 100 - cost)
            inscriptions.extend(written)
        self.assertCountEqual(inscriptions, spells if model == "Spellbook" else [])

    def exercise_batch(self, base, args, scope, expected):
        idx, feature, cls = args
        profile = a.spellcasting_profiles()[feature]
        out = Save(rf.add_catalog_spell_batch(base, *args, scope, -1).raw)
        rep = rf._class_spell_repertoire_index(out, *args)
        self.assertEqual(removal.repertoire_key(out, idx, rep), (feature, cls, ""))
        self.assertEqual(
            a.features_for_tag(out, idx, removal.EDITOR_TAG), {feature: profile["guid"]}
        )
        self.assert_lists(out, idx, rep, profile, expected)
        self.assertEqual(
            rf.add_catalog_spell_batch(out, *args, scope, -1).data, out.data
        )
        self.assertEqual(a.progression_classes(out, idx), {cls})
        self.assertEqual(a.hero_subclasses(out, idx), a.hero_subclasses(base, idx))
        for other in range(len(base.heroes)):
            if other != idx:
                self.assertEqual(
                    _record(out, a.hero_path(out, other)),
                    _record(base, a.hero_path(base, other)),
                )
        for k, earlier in enumerate(a.repertoires(base, idx)):
            self.assertEqual(
                _record(out, a.repertoires(out, idx)[k]), _record(base, earlier)
            )
        clean = Save(removal.remove_editor_repertoire(out, *args).raw)
        # Spellbooks remain inventory items after the casting feature is removed.
        if profile["spell_knowledge"] == "Spellbook":
            self.assertEqual(a.features(clean, idx), a.features(base, idx))
            self.assertEqual(
                a.repertoire_info(clean, idx), a.repertoire_info(base, idx)
            )
            for book in books.books(out, idx):
                _, (p, _, z), _ = a.item_path(out, idx, book["guid"])
                _, (u, _, v), _ = a.item_path(clean, idx, book["guid"])
                self.assertEqual(out.data[p:z], clean.data[u:v])
        else:
            self.assertEqual(clean.data, base.data)

    def test_native_lists_on_another_caster(self):
        for feature, profile in a.spellcasting_profiles().items():
            # Grant to the native druid except when testing the druid profile itself.
            idx, cls = (3, "Sorcerer") if feature == "CastSpellDruid" else (2, "Druid")
            with self.subTest(feature=feature):
                self.exercise_batch(
                    self.base, (idx, feature, cls), "native", profile["spells"]
                )

    def test_mixed_repertoire_menu_note_and_single_bard_alternative(self):
        from unittest.mock import patch
        import repertoire_ui as ui

        single = self.base
        for name in ("FireBolt", "MagicMissile", "Sunburst"):
            single = rf.add_class_spell(
                single,
                0,
                "CastSpellBard",
                "Rogue",
                name,
                a.spell_definition(name)["guid"],
            )
        self.assert_lists(
            single,
            0,
            0,
            a.spellcasting_profiles()["CastSpellBard"],
            {"FireBolt", "MagicMissile", "Sunburst"},
        )
        self.assertEqual(ui.preview_notes(self.base, 0), [])
        self.assertEqual(ui.preview_notes(single, 0), [])
        mixed = rf.ensure_class_spell_repertoire(single, 0, "CastSpellCleric", "Rogue")
        before = bytes(mixed.data)
        for lang, words in (
            ("pt", ("círculos altos", "Bardo", "Carisma")),
            ("en", ("higher spell levels", "Bard", "Charisma")),
        ):
            with self.subTest(lang=lang), patch.object(ui.i18n, "LANG", lang):
                (note,) = ui.preview_notes(mixed, 0)
                self.assertIn("Cast Spell", note)
                for word in words:
                    self.assertIn(word, note)
        self.assertEqual(mixed.data, before)

    def test_subclass_supplements_on_rogue(self):
        for feature, profile in a.spellcasting_profiles().items():
            for extra in profile["supplements"]:
                scope = "supplement/" + extra["subclass"] + "/" + extra["feature"]
                with self.subTest(scope=scope):
                    self.exercise_batch(
                        self.base, (0, feature, "Rogue"), scope, extra["spells"]
                    )

    def test_native_level_and_individual_high_circle_without_slots(self):
        for feature, profile in a.spellcasting_profiles().items():
            with self.subTest(feature=feature):
                args = (0, feature, "Rogue")
                level = a.spellcasting_class_level(self.base, 0, "Rogue")
                self.assertEqual(level, 1)
                limit = profiles.highest(profile, level)
                names = {
                    n
                    for n in profile["spells"]
                    if a.spell_definition(n)["level"] <= limit
                }
                if profile["spell_knowledge"] == "FixedList":
                    fixed = Save(rf.ensure_class_spell_repertoire(self.base, *args).raw)
                    self.assert_lists(
                        fixed, 0, 0, profile, {"Light_Monk_NoFocus", "Shine"}
                    )
                    self.assertEqual(
                        rf.ensure_class_spell_repertoire(fixed, *args).data, fixed.data
                    )
                out = Save(
                    rf.add_catalog_spell_batch(self.base, *args, "native_level", -1).raw
                )
                self.assert_lists(out, 0, 0, profile, names)
                if not limit:
                    self.assertFalse(any(profiles.slots(profile, level)))
                    extra = ("Sunburst", a.spell_definition("Sunburst")["guid"])
                    added = Save(rf.add_class_spell(out, *args, *extra).raw)
                    self.assert_lists(added, 0, 0, profile, names | {"Sunburst"})
                    self.assertEqual(
                        rf.add_class_spell(added, *args, *extra).data, added.data
                    )
                    self.assertEqual(
                        a.spellcasting_class_level(added, 0, "Rogue"), level
                    )
                    self.assertEqual(
                        removal.remove_editor_repertoire(added, *args).data,
                        self.base.data,
                    )

    def test_native_subclass_with_empty_class_field_is_never_adopted(self):
        seed = _native_shadowcaster(self.base)
        feature = "CastSpellShadowcaster"
        key = (feature, "", "RoguishShadowCaster")
        self.assertEqual(removal.repertoire_key(seed, 0, 0), key)
        self.assertEqual(a.repertoire_class(seed, 0, 0), "Rogue")
        self.assertEqual(
            rf.ensure_class_spell_repertoire(seed, 0, feature, "Rogue").data, seed.data
        )
        out = Save(
            rf.add_catalog_spell_batch(seed, 0, feature, "Rogue", "native", -1).raw
        )
        self.assertEqual(removal.repertoire_key(out, 0, 0), key)
        self.assertEqual(len(a.repertoires(out, 0)), 1)
        self.assertFalse(a.features_for_tag(out, 0, removal.EDITOR_TAG))
        profile = a.spellcasting_profiles()[feature]
        self.assert_lists(out, 0, 0, profile, profile["spells"])
        for identity in (key, (feature, "Rogue", "")):
            with self.assertRaises(FormatError):
                removal.remove_editor_repertoire(out, 0, *identity)
        self.exercise_batch(
            out,
            (0, "CastSpellBard", "Rogue"),
            "native",
            a.spellcasting_profiles()["CastSpellBard"]["spells"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
