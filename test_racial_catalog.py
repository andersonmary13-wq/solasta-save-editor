"""Fixture-free checks for permanent racial definitions and unrestricted edits."""

import unittest

import racial_features as rf


class RacialCatalogTests(unittest.TestCase):
    def test_catalog_is_independent_of_party(self):
        definitions = rf.available_racial(())
        self.assertEqual(len(definitions), 100)
        self.assertEqual(
            definitions["CastSpellTiefling"], "9775abc21053dc84cb6ff7ea6770f1ce"
        )
        self.assertIn("PowerDragonbornBreathWeaponSilver", definitions)

    def test_batch_add_does_not_apply_creation_rules(self):
        current = {"MoveModeMove5": "move", "AncestryDragonbornDraconicBlack": "black"}
        candidates = {
            "MoveModeMove6": "move6",
            "AncestryDragonbornDraconicBlue": "blue",
            "AttributeModifierDwarfHillToughness": "toughness",
        }
        updated, skipped = rf.bulk_plan(current, candidates)
        self.assertEqual(
            updated,
            {
                **current,
                "MoveModeMove6": "move6",
                "AttributeModifierDwarfHillToughness": "toughness",
            },
        )
        self.assertEqual(skipped, ["AncestryDragonbornDraconicBlue"])

    def test_remove_all_does_not_preserve_movement_artificially(self):
        updated, skipped = rf.bulk_plan(
            {"MoveModeMove5": "move", "SenseDarkvision": "dark"},
            {"SenseDarkvision": "dark"},
            remove=True,
        )
        self.assertEqual(updated, {})
        self.assertEqual(skipped, [])

    def test_catalog_corrects_ability_modifier_metadata(self):
        self.assertEqual(
            rf.RACIAL_ATTRIBUTE_MODIFIERS[
                "AttributeModifierDwarfSnowAbilityScoreIncrease"
            ],
            ("Dexterity", "Additive", 1.0),
        )
        self.assertEqual(
            rf.RACIAL_ATTRIBUTE_MODIFIERS[
                "AttributeModifierHalflingIslandAbilityScoreIncrease"
            ],
            ("Charisma", "Additive", 1.0),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
