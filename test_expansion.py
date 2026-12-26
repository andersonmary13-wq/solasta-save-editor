import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest

import struct
from create_item import Save, options, add, catalog
from expansion import BOOKS, BELTS, HEAL
from inventory import child, children, scalar_str
from editor_core import tag, chunk, FormatError
from test_support import path_argument

ROOT = path_argument(required=True)


class ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ROOT / "ITENS ADD.sav"
        cls.s = Save(cls.p.read_bytes())
        cls.defs = catalog(cls.s.data)
        cls.opts = options(cls.s, expanded=True)

    def find(self, n):
        return next(g for g, x in self.defs.items() if x == n)

    def test_legacy_subset(self):
        self.assertTrue(set(options(self.s)) <= set(self.opts))
        self.assertGreater(len(self.opts), len(options(self.s)))

    def test_profiles(self):
        for n in (
            BOOKS
            | BELTS
            | HEAL
            | {"AmuletOfHealth", "RingProtection+1", "Plate+2", "Greatsword+2"}
        ):
            self.assertIn(self.find(n), self.opts, n)
        self.assertNotIn(self.find("LoadedDice"), self.opts)
        self.assertNotIn(self.find("PotionOfFlying"), self.opts)

    def test_every_option(self):
        for g, (mode, t) in self.opts.items():
            with self.subTest(n=self.defs[g], mode=mode):
                raw, new, slot = add(self.s, 0, g, expanded=True)
                check = Save(raw)
                item = next(x for x in check.heroes[0]["items"] if x["guid"] == new)
                self.assertEqual(item["definition"], g)
                self.assertEqual(item["name"], self.defs[g])
                self.assertEqual(item["stack"]["value"] if item["stack"] else 1, 1)
                if "poção" in mode or "manual" in mode:
                    b = check.data
                    pat = struct.pack("<I", 17) + tag("Guid") + struct.pack("<Q", new)
                    pos = b.index(pat)
                    p = b.rfind(tag("EquipedItem"), 0, pos)
                    a, z = chunk(b, p, "EquipedItem", len(b))
                    _, fa, fe = child(b, a, z, "UsableFunctions")
                    funcs = list(children(b, fa, fe))
                    self.assertEqual(len(funcs), 1 if "manual" in mode else 2)
                    for _, _, x, y in funcs:
                        self.assertEqual(
                            scalar_str(b, *child(b, x, y, "UsableItemDefinition")),
                            self.defs[g],
                        )
                        self.assertEqual(
                            scalar_str(
                                b, *child(b, x, y, "UsableItemDefinitionStringGuid")
                            ),
                            g,
                        )
                self.assertEqual(check.coin_values, self.s.coin_values)
        print("Individualmente:", len(self.opts), "opções")

    def test_mixed(self):
        s = self.s
        ids = []
        for j, n in enumerate(
            [
                "Plate+2",
                "BeltOfGiantFire",
                "AmuletOfHealth",
                "RingProtection+1",
                "PotionOfSuperiorHealing",
                "Manual_Of_Gainful_Exercise",
                "Tome_Of_Understanding",
                "PotionOfHealing",
            ]
        ):
            raw, g, _ = add(s, j % 4, self.find(n), expanded=True)
            ids.append(g)
            s = Save(raw)
        self.assertEqual(len(set(ids)), 8)
        self.assertEqual(s.coin_values, self.s.coin_values)
        self.assertEqual(
            [len(h["items"]) for h in s.heroes],
            [len(h["items"]) + 2 for h in self.s.heroes],
        )
        self.assertEqual(self.p.read_bytes(), self.s.raw)

    def test_requires_opt_in_api(self):
        with self.assertRaises(FormatError):
            add(self.s, 0, self.find("Manual_Of_Gainful_Exercise"))

    def test_block_unsupported(self):
        with self.assertRaises(FormatError):
            add(self.s, 0, self.find("PotionOfFlying"), expanded=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
