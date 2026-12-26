import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
from editor_core import Save, FormatError
import advanced05 as a
from advanced_rules052 import compatible, spell_label, quest_kind
from test_support import path_argument

P = path_argument(required=True)


class Advanced052(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Save(P.read_bytes())

    def test_spell_names(self):
        self.assertTrue(all(spell_label(n) != n for n in a.spell_defs(self.s)))

    def test_wizard_not_racial(self):
        self.assertEqual(
            a.spell_targets(self.s, 2, "UnseenSpell", False)[0][1], "Wizard"
        )

    def test_paladin_dual(self):
        s = self.s
        g = a.spell_defs(s)["MagicMissile"][0]
        r = a.spell_targets(s, 0, "MagicMissile", False)[0][0]
        for k in a.spell_registration("Paladin", False):
            s = a.add_spell(s, 0, r, k, "MagicMissile", g)
        for k in ("KnownSpellsCount", "PreparedSpellsCount"):
            self.assertIn(
                "MagicMissile",
                a.pairs(s, a.repertoires(s, 0)[r], k, "SpellDefinition.")[0],
            )

    def test_ranger_known_only(self):
        self.assertEqual(a.spell_registration("Ranger", False), ("KnownSpellsCount",))

    def test_cantrip(self):
        self.assertEqual(a.spell_registration("Paladin", True), ("KnownCantripsCount",))

    def test_quest_filter(self):
        self.assertEqual(
            quest_kind("ConjurationForestCompatibilityScenario"),
            "Compatibilidade interna",
        )
        self.assertEqual(quest_kind("Caer_Lem_Quest"), "Possível missão do diário")
        self.assertEqual(quest_kind("Tutorial_01_Quest"), "Tutorial")

    def test_incompatible(self):
        for n in (
            "Backpack",
            "Food_Ration",
            "PotionOfHealing",
            "RingDarkvision",
            "BootsOfElvenKind",
            "Longsword+2",
            "CraftingManualScrollOfFireball",
            "Backpack_Bag_Of_Holding",
        ):
            self.assertFalse(compatible(n), n)
        for it in self.s.heroes[0]["items"]:
            if it["name"] in ("Backpack", "Food_Ration"):
                with self.assertRaises(FormatError):
                    a.attune(self.s, 0, it["guid"], True)

    def test_valid_attune(self):
        item = next(
            it for it in self.s.heroes[0]["items"] if it["name"] == "CloakOfProtection"
        )
        self.assertEqual(
            a.attuned_owner(self.s, 0, item["guid"]),
            self.s.heroes[0]["name"].split()[0],
        )
        r = a.attune(self.s, 0, item["guid"], False)
        self.assertEqual(a.attuned_owner(r, 0, item["guid"]), "")
        r = a.attune(r, 0, item["guid"])
        self.assertEqual(
            a.attuned_owner(r, 0, item["guid"]), self.s.heroes[0]["name"].split()[0]
        )

    def test_class_specific(self):
        self.assertFalse(compatible("CloakOfUbiquity", {"Paladin"}))
        self.assertTrue(compatible("CloakOfUbiquity", {"Warlock"}))

    def test_clear_legacy(self):
        item = next(it for it in self.s.heroes[0]["items"] if it["name"] == "Backpack")
        self.assertEqual(
            a.attuned_owner(self.s, 0, item["guid"]),
            self.s.heroes[0]["name"].split()[0],
        )
        r = a.attune(self.s, 0, item["guid"], False)
        self.assertEqual(a.attuned_owner(r, 0, item["guid"]), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
