"""Fixture-free integrity checks for shipped game-definition catalogs."""

import json
import re
import unittest
from pathlib import Path

import advanced05 as a
import racial_features as rf
from editor_core import chunk
from inventory import children, scalar_str
from permanent_catalogs import catalog, spellcasting_profiles, class_definition_guids


class PermanentCatalogTests(unittest.TestCase):
    def test_pinned_catalog_counts_and_identifiers(self):
        self.assertEqual(len(a.spell_catalog()), 279)
        self.assertEqual(
            sum(item["level"] == 0 for item in catalog("spells").values()), 28
        )
        self.assertEqual(len(a.prof_defs()), 132)
        self.assertEqual(len(a.skill_defs()), 18)
        self.assertEqual(len(a.language_defs()), 15)
        self.assertEqual(len(rf.available_racial(())), 100)
        self.assertEqual(len(a.feat_catalog()), 48)
        self.assertEqual(len(catalog("items")), 700)
        self.assertEqual(
            sum(item.get("selectable", False) for item in catalog("spells").values()),
            201,
        )
        for definitions in (
            a.spell_catalog(),
            a.prof_defs(),
            a.skill_defs(),
            a.language_defs(),
            rf.available_racial(()),
            a.feat_catalog(),
        ):
            self.assertTrue(
                all(
                    re.fullmatch(r"[0-9a-f]{32}", guid) for guid in definitions.values()
                )
            )

    def test_profession_categories_use_official_metadata(self):
        profiles = a.proficiency_catalog()
        self.assertEqual(profiles["ProficiencyPaladinArmor"]["type"], "Armor")
        self.assertIn(
            "HeavyArmorCategory", profiles["ProficiencyPaladinArmor"]["proficiencies"]
        )
        self.assertEqual(
            len([p for p in profiles.values() if p["type"] == "Weapon"]),
            len(a.weapon_prof_defs(None)),
        )
        self.assertTrue(
            {"Tool", "Skill", "Language"}.issubset(
                {p["type"] for p in profiles.values()}
            )
        )
        self.assertNotIn("ProficiencyMonkArmor", a.weapon_armor_prof_defs())

    def test_spell_variants_and_caster_profiles_are_classified(self):
        spells = catalog("spells")
        self.assertEqual(
            spells["ProduceFlameHold"]["subspell_parents"], ["ProduceFlame"]
        )
        self.assertFalse(spells["ProduceFlameHold"]["selectable"])
        self.assertTrue(spells["ProduceFlame"]["selectable"])

        caster_profiles = spellcasting_profiles()
        self.assertEqual(
            set(caster_profiles),
            {
                "CastSpellBard",
                "CastSpellCleric",
                "CastSpellDruid",
                "CastSpellPaladin",
                "CastSpellRanger",
                "CastSpellWarlock",
                "CastSpellMartialSpellBlade",
                "CastSpellShadowcaster",
                "CastSpellTraditionLight",
                "CastSpellSorcerer",
                "CastSpellWizard",
            },
        )
        self.assertEqual(caster_profiles["CastSpellWizard"]["ability"], "Intelligence")
        self.assertEqual(
            caster_profiles["CastSpellWizard"]["slots_per_levels"][0]["slots"][0],
            2,
        )
        self.assertEqual(len(class_definition_guids()), 12)

    def test_racial_catalog_marks_helpers_without_dropping_real_choices(self):
        self.assertFalse(rf.racial_grant_status("PointPoolElfHighLanguageChoice")[0])
        self.assertFalse(rf.racial_bulk_selectable("FeatureSetElfHighLanguages"))
        ancestry = "AncestryDragonbornDraconicBlack"
        self.assertTrue(rf.racial_grant_status(ancestry)[0])
        self.assertFalse(rf.racial_bulk_selectable(ancestry))

    def test_repertoire_templates_are_sanitized_and_versioned(self):
        path = Path(__file__).with_name("spell_repertoire_templates.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 2)
        self.assertEqual(data["source"]["game_version"], "Solasta 1.5.46.4")
        self.assertEqual(
            set(data["templates"]),
            {"CastSpellElfHigh", "CastSpellTiefling", "CastSpellDruid"},
        )
        for feature in data["templates"]:
            self.assertEqual(
                set(data["templates"][feature]),
                {"SpellCastingClass", "SpellCastingRace"},
            )
            record = rf._template_record(None, feature)
            payload_start, payload_end = chunk(
                record, 0, "SpellRepertoiresItem", len(record)
            )
            fields = list(children(record, payload_start, payload_end))
            self.assertFalse(
                any(name.startswith("SpellDefinition.") for name, *_ in fields)
            )
            feature_field = next(
                field for field in fields if field[0] == "SpellCastingFeature"
            )
            self.assertEqual(
                scalar_str(record, *feature_field[1:]),
                feature,
            )
        self.assertEqual(catalog("spells")["FireBolt"]["level"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
