import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import sys
import struct
from pathlib import Path
import advanced05 as a
from editor_core import Save, FormatError
from create_item import options, add, catalog
from inventory import child

ROOT = Path(sys.argv.pop(1))


class V05(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ROOT / "Save - 001.sav"
        cls.s = Save(cls.p.read_bytes())
        cls.defs = catalog(cls.s.data)

    def test_catalog_all(self):
        self.assertEqual(set(options(self.s, expanded=True, full=True)), set(self.defs))

    def test_catalog_samples(self):
        for name in (
            "LoadedDice",
            "PotionOfFlying",
            "CraftingManualScrollOfFireball",
            "Ingredient_AbyssMoss",
            "BeltOfGiantFire",
        ):
            g = next(g for g, n in self.defs.items() if n == name)
            r, new, slot = add(self.s, 0, g, expanded=True, full=True)
            s = Save(r)
            self.assertTrue(
                any(
                    x["guid"] == new and x["definition"] == g
                    for x in s.heroes[0]["items"]
                )
            )
            self.assertEqual(s.coin_values, self.s.coin_values)

    def test_reputation(self):
        s = a.reputation(self.s, "Arcaneum", 100)
        self.assertEqual(a.factions(s)["Arcaneum"][0], 100)
        self.assertEqual(
            a.factions(s)["Antiquarians"][0], a.factions(self.s)["Antiquarians"][0]
        )

    def test_xp(self):
        s = a.level(self.s, 0, 4)
        self.assertEqual(s.heroes[0]["attrs"]["Experience"]["value"], 2700)
        self.assertEqual(s.heroes[0]["level"], 2)

    def test_skill(self):
        n, g = next(
            (n, g)
            for n, g in a.skill_defs(self.s).items()
            if n not in a.skills(self.s, 0)
        )
        r = a.add_skill(self.s, 0, n, g)
        self.assertEqual(a.skills(r, 0)[n], g)

    def test_feat_serialization_only(self):
        # Artificial test fixture: verifies encoding only, not an actual game definition.
        r = a.add_feat(self.s, 0, "SyntheticTestFeat", "1" * 32)
        self.assertEqual(a.feats(r, 0), {"SyntheticTestFeat": "1" * 32})
        self.assertEqual(a.feats(r, 1), {})

    def test_prof(self):
        r = self.s
        for n in ("ProficiencyPaladinArmor", "ProficiencyPaladinWeapon"):
            g = a.prof_defs(self.s)[n]
            r = a.add_prof(r, 2, n, g)
            self.assertEqual(a.features(r, 2)[n], g)

    def test_spell(self):
        r = a.add_spell(
            self.s,
            0,
            0,
            "KnownCantripsCount",
            "FireBolt",
            a.spell_defs(self.s)["FireBolt"][0],
        )
        self.assertIn(
            "FireBolt",
            a.pairs(
                r, a.repertoires(r, 0)[0], "KnownCantripsCount", "SpellDefinition."
            )[0],
        )
        self.assertEqual(a.spell_defs(r)["FireBolt"], a.spell_defs(self.s)["FireBolt"])

    def test_removal(self):
        for area in ("Mochila", "Equipado"):
            item = next(t for t in self.s.heroes[0]["items"] if t["area"] == area)
            r = a.remove_item(self.s, 0, item["guid"])
            self.assertEqual(
                len(r.heroes[0]["items"]), len(self.s.heroes[0]["items"]) - 1
            )
            self.assertEqual(r.coin_values, self.s.coin_values)

    def test_attune(self):
        r = self.s
        items = [it for it in r.heroes[0]["items"] if a.attunement_eligible(r, 0, it)]
        self.assertTrue(items)
        for item in items:
            r = a.attune(r, 0, item["guid"])
            self.assertEqual(
                a.attuned_owner(r, 0, item["guid"]), self.s.heroes[0]["name"].split()[0]
            )
        r = a.attune(r, 0, item["guid"], False)
        self.assertEqual(a.attuned_owner(r, 0, item["guid"]), "")
        # v0.5.2 intentionally rejects mundane items (the historical test permitted them).
        bad = next(it for it in r.heroes[0]["items"] if it["name"] == "Backpack")
        with self.assertRaises(FormatError):
            a.attune(r, 0, bad["guid"], True)

    def test_quest(self):
        n = "Caer_Lem_Quest"
        r = a.quest_status(self.s, n, "Completed")
        self.assertEqual(a.quests(r)[n][0], "Completed")
        step = next(iter(a.outcomes(r, n)))
        r = a.quest_outcome(r, n, step, 3)
        self.assertEqual(a.outcomes(r, n)[step][0], 3)

    def test_original(self):
        self.assertEqual(self.p.read_bytes(), self.s.raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
