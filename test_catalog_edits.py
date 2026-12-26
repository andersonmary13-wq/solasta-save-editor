"""In-memory binary edit checks using a locally supplied, untouched save."""

import unittest

import advanced05 as a
import racial_features as rf
import create_item
from editor_core import Save
from inventory import catalog as item_catalog, saved_catalog
from test_support import path_argument

SAVE_PATH = path_argument()


@unittest.skipUnless(SAVE_PATH is not None, "pass a local .sav path")
class CatalogEditTests(unittest.TestCase):
    def setUp(self):
        self.save = Save(SAVE_PATH.read_bytes())
        self.hero = 0

    def test_campaign_level_limits(self):
        from types import SimpleNamespace

        for ceiling, limit, expected in (
            (12, 119999, 12),
            (16, 224999, 16),
            (16, 119999, 12),
            (12, 224999, 12),
            (20, 355000, 16),
        ):
            attrs = {"CharacterLevel": {"max": ceiling}, "Experience": {"max": limit}}
            model = SimpleNamespace(heroes=[{"level": 4, "attrs": attrs}])
            self.assertEqual(a.xp_level_cap(model, 0), expected)
            for bad in (3, expected + 1, False):
                with self.assertRaises(ValueError):
                    a.target_xp(model, 0, bad)
            for n, xp in enumerate((100000, 120000, 140000, 165000, 195000), 12):
                if n <= expected:
                    self.assertEqual(a.target_xp(model, 0, n), xp)

    def test_real_save_xp_does_not_edit_the_class(self):
        cap = a.xp_level_cap(self.save, 0)
        edited = a.level(self.save, 0, cap)
        self.assertEqual(edited.heroes[0]["attrs"]["Experience"]["value"], a.XP[cap])
        self.assertEqual(edited.heroes[0]["level"], self.save.heroes[0]["level"])
        self.assertEqual(a.xp_level_cap(edited, 0), cap)

    def test_foreign_racial_features_create_real_repertoires(self):
        original = rf.racial(self.save, self.hero)
        changed = dict(original)
        changed.update(rf.RACIAL_CAST_SPELL_FEATURES)
        edited = rf.replace_racial(self.save, self.hero, tuple(changed.items()))
        for feature, cantrip in rf.RACIAL_FIRST_CANTRIP.items():
            if feature in original:
                continue
            index = rf._racial_repertoire_index(edited, self.hero, feature)
            self.assertIsNotNone(index)
            spells = a.pairs(
                edited,
                a.repertoires(edited, self.hero)[index],
                "KnownCantripsCount",
                "SpellDefinition.",
            )[0]
            self.assertEqual(list(spells), [cantrip])
            again = rf.change_racial(edited, self.hero, feature, changed[feature], True)
            self.assertEqual(again.raw, edited.raw)
        restored = rf.replace_racial(edited, self.hero, tuple(original.items()))
        self.assertEqual(rf.racial(restored, self.hero), original)
        self.assertEqual(
            a.repertoire_info(restored, self.hero),
            a.repertoire_info(self.save, self.hero),
        )

    def test_equal_racial_bonuses_add_and_remove_individually(self):
        idx = self.hero
        features = rf.racial(self.save, idx)
        candidates = [
            "AttributeModifierElfHighAbilityScoreIncrease",
            "AttributeModifierTieflingAbilityScoreIncreaseInt",
        ]
        initial = rf._modifier_records(self.save, idx, "Intelligence")[-1]
        fresh = [name for name in candidates if name not in features]
        result = self.save
        for offset, name in enumerate(fresh, 1):
            guid = rf.available_racial(())[name]
            result = rf.change_racial(result, idx, name, guid, True)
            effects = rf._modifier_records(result, idx, "Intelligence")[-1]
            self.assertEqual(len(effects), len(initial) + offset)
            self.assertEqual(effects[-1]["tags"], ["02Race"])
            self.assertEqual(effects[-1]["value"], 1)
        for name in fresh:
            result = rf.change_racial(
                result, idx, name, rf.available_racial(())[name], False
            )
        self.assertEqual(
            [r["raw"] for r in rf._modifier_records(result, idx, "Intelligence")[-1]],
            [r["raw"] for r in initial],
        )

    def test_direct_language_skill_and_proficiency_add_remove(self):
        original_languages = a.languages(self.save, self.hero)
        language, guid = next(
            (n, g) for n, g in a.language_defs().items() if n not in original_languages
        )
        edited = a.add_language(self.save, self.hero, language, guid)
        self.assertEqual(a.languages(edited, self.hero)[language], guid)
        edited = a.remove_language(edited, self.hero, language, guid)
        self.assertEqual(a.languages(edited, self.hero), original_languages)

        original_skills = a.skills(self.save, self.hero)
        skill, guid = next(
            (n, g) for n, g in a.skill_defs().items() if n not in original_skills
        )
        edited = a.add_skill(self.save, self.hero, skill, guid)
        self.assertEqual(a.skills(edited, self.hero)[skill], guid)
        edited = a.remove_skill(edited, self.hero, skill, guid)
        self.assertEqual(a.skills(edited, self.hero), original_skills)

        original_features = a.features(self.save, self.hero)
        owned = a.editor_prof(self.save, self.hero)
        proficiency, guid = next(
            (name, item["guid"])
            for name, item in a.proficiency_catalog().items()
            if item["type"] == "Armor"
            and name not in original_features
            and name not in owned
        )
        edited = a.add_armor_category_prof(self.save, self.hero, proficiency, guid)
        self.assertEqual(a.editor_prof(edited, self.hero)[proficiency], guid)
        edited = a.remove_prof(edited, self.hero, proficiency, guid)
        self.assertNotIn(proficiency, a.editor_prof(edited, self.hero))
        self.assertEqual(a.features(self.save, self.hero), original_features)

        invalid = a.proficiency_catalog()["ProficiencyMonkArmor"]
        with self.assertRaises(ValueError):
            a.add_armor_category_prof(
                self.save, self.hero, "ProficiencyMonkArmor", invalid["guid"]
            )

    def test_racial_spell_repertoire_create_extend_remove(self):
        cantrip_guid = a.spell_catalog()["RayOfFrost"]
        edited = rf.add_racial_spell(self.save, self.hero, "RayOfFrost", cantrip_guid)
        edited = rf.add_racial_spell(
            edited, self.hero, "FireBolt", a.spell_catalog()["FireBolt"]
        )
        cantrip_rep = next(
            rep
            for rep, _, race, feature in a.repertoire_info(edited, self.hero)
            if race == "ElfHigh" and feature == "CastSpellElfHigh"
        )
        known = a.pairs(
            edited,
            a.repertoires(edited, self.hero)[cantrip_rep],
            "KnownCantripsCount",
            "SpellDefinition.",
        )[0]
        self.assertEqual(set(known), {"FireBolt", "RayOfFrost"})
        edited = rf.remove_spell(
            edited, self.hero, cantrip_rep, "RayOfFrost", cantrip_guid
        )
        self.assertNotIn(
            "RayOfFrost",
            a.pairs(
                edited,
                a.repertoires(edited, self.hero)[cantrip_rep],
                "KnownCantripsCount",
                "SpellDefinition.",
            )[0],
        )
        edited = rf.remove_spell(
            edited, self.hero, cantrip_rep, "FireBolt", a.spell_catalog()["FireBolt"]
        )
        self.assertNotIn("CastSpellElfHigh", rf.racial(edited, self.hero))

        edited = rf.add_racial_spell(
            self.save, self.hero, "MagicMissile", a.spell_catalog()["MagicMissile"]
        )
        level_rep = next(
            rep
            for rep, _, race, feature in a.repertoire_info(edited, self.hero)
            if race == "Tiefling" and feature == "CastSpellTiefling"
        )
        for key in ("KnownSpellsCount", "PreparedSpellsCount"):
            self.assertIn(
                "MagicMissile",
                a.pairs(
                    edited,
                    a.repertoires(edited, self.hero)[level_rep],
                    key,
                    "SpellDefinition.",
                )[0],
            )
        edited = rf.remove_spell(
            edited,
            self.hero,
            level_rep,
            "MagicMissile",
            a.spell_catalog()["MagicMissile"],
        )
        self.assertNotIn("CastSpellTiefling", rf.racial(edited, self.hero))

    def test_racial_attribute_and_power_effect_ownership(self):
        name = "FeatureSetDragonbornAbilityScoreIncrease"
        guid = rf.available_racial(())[name]
        edited = rf.change_racial(self.save, self.hero, name, guid, True)
        for attribute, operation, value in (
            ("Strength", "Additive", 2.0),
            ("Charisma", "Additive", 1.0),
        ):
            _, _, _, _, records = rf._modifier_records(edited, self.hero, attribute)
            self.assertTrue(
                any(
                    r["operation"] == operation
                    and r["value"] == value
                    and "02Race" in r["tags"]
                    for r in records
                )
            )
        edited = rf.change_racial(edited, self.hero, name, guid, False)
        self.assertNotIn(name, rf.racial(edited, self.hero))

        ancestry = "AncestryDragonbornDraconicBlack"
        edited = rf.change_racial(
            self.save, self.hero, ancestry, rf.available_racial(())[ancestry], True
        )
        powers_path, powers = a._usable_power_definitions(edited, self.hero)
        self.assertTrue(
            any(name == "PowerDragonbornBreathWeaponBlack" for name, *_ in powers)
        )
        edited = rf.change_racial(
            edited, self.hero, ancestry, rf.available_racial(())[ancestry], False
        )
        _, powers = a._usable_power_definitions(edited, self.hero)
        self.assertFalse(
            any(name == "PowerDragonbornBreathWeaponBlack" for name, *_ in powers)
        )

    def test_feat_add_remove_ignores_creation_prerequisites(self):
        name = "FlawlessConcentration"
        guid = a.feat_catalog()[name]
        edited = a.add_feat(self.save, self.hero, name, guid)
        self.assertEqual(a.feats(edited, self.hero)[name], guid)
        edited = a.remove_feat(edited, self.hero, name, guid)
        self.assertNotIn(name, a.feats(edited, self.hero))

    def test_full_caster_profile_uses_existing_class_and_deduplicates(self):
        original_classes = a.hero_classes(self.save, self.hero)
        profile = "CastSpellWizard"
        magic_missile = a.spell_catalog()["MagicMissile"]
        edited = rf.add_class_spell(
            self.save,
            self.hero,
            profile,
            "Rogue",
            "MagicMissile",
            magic_missile,
        )
        edited = Save(edited.raw)
        repertoires = a.repertoire_info(edited, self.hero)
        matches = [row for row in repertoires if row[1:] == ("Rogue", "", profile)]
        self.assertEqual(len(matches), 1)
        rep = matches[0][0]
        for key in ("KnownSpellsCount", "PreparedSpellsCount"):
            self.assertIn(
                "MagicMissile",
                a.pairs(
                    edited,
                    a.repertoires(edited, self.hero)[rep],
                    key,
                    "SpellDefinition.",
                )[0],
            )
        self.assertEqual(a.spellcasting_class_level(edited, self.hero, "Rogue"), 1)
        self.assertEqual(a.hero_classes(edited, self.hero), original_classes)
        self.assertEqual(
            rf._CLASS_GUIDS["Rogue"], a.spellcasting_class_guids()["Rogue"]
        )
        self.assertEqual(
            a.features_for_tag(edited, self.hero, "03ClassEditorSpellcasting")[profile],
            a.spellcasting_profiles()[profile]["guid"],
        )

        edited = rf.add_class_spell(
            edited, self.hero, profile, "Rogue", "Shield", a.spell_catalog()["Shield"]
        )
        edited = rf.add_class_spell(
            edited, self.hero, profile, "Rogue", "MagicMissile", magic_missile
        )
        self.assertEqual(len(a.repertoire_info(edited, self.hero)), len(repertoires))
        self.assertEqual(
            len(
                a.pairs(
                    edited,
                    a.repertoires(edited, self.hero)[rep],
                    "KnownSpellsCount",
                    "SpellDefinition.",
                )[0]
            ),
            2,
        )
        self.assertEqual(
            rf.ensure_class_spell_repertoire(edited, self.hero, profile, "Rogue").raw,
            edited.raw,
        )

        internal = "ProduceFlameHold"
        with self.assertRaises(ValueError):
            rf.add_class_spell(
                edited,
                self.hero,
                profile,
                "Rogue",
                internal,
                a.spell_catalog()[internal],
            )

    def test_permanent_item_reference_uses_a_compatible_inferred_template(self):
        permanent = item_catalog(self.save.data)
        observed = saved_catalog(self.save.data)
        self.assertGreater(len(permanent), 600)
        self.assertLess(len(observed), len(permanent))
        options = create_item.options(self.save, expanded=True, full=True)
        self.assertGreater(len(options), len(observed))
        chain_mail = next(
            item
            for hero in self.save.heroes
            for item in hero["items"]
            if item["name"] == "ChainMail"
        )
        self.assertIn(chain_mail["definition"], options)
        rapier_guid = next(
            guid for guid, name in permanent.items() if name == "Rapier+2"
        )
        self.assertIn(rapier_guid, options)
        mode, (_, _, _, template) = options[rapier_guid]
        self.assertIn("inferido", mode)
        self.assertIn(
            template["name"].split("+")[0].lower(),
            {
                "dagger",
                "shortsword",
                "greatsword",
                "battleaxe",
                "greataxe",
                "handaxe",
                "longsword",
                "rapier",
                "longbow",
                "shortbow",
                "lightcrossbow",
                "heavycrossbow",
                "quarterstaff",
                "mace",
                "maul",
                "warhammer",
                "morningstar",
                "spear",
                "scimitar",
                "club",
            },
        )

        raw, new_guid, _ = create_item.add(
            self.save, self.hero, rapier_guid, expanded=True, full=True
        )
        edited = Save(raw)
        self.assertEqual(self.save.raw, SAVE_PATH.read_bytes())
        self.assertTrue(
            any(
                item["guid"] == new_guid
                and item["definition"] == rapier_guid
                and item["name"] == "Rapier+2"
                for item in edited.heroes[self.hero]["items"]
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
