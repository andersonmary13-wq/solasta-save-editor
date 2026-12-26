import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
from create_item import add, options, catalog, Save
from test_support import path_argument

ROOT = path_argument(required=True)


class CreateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Save((ROOT / "TESTE%20ESPADA%20LONGA%20%2B200.sav").read_bytes())
        cls.opts = options(cls.s)
        cls.defs = catalog(cls.s.data)

    def test_confirmed_sword(self):
        self.assertTrue(
            any(
                t["name"] == "Longsword+2"
                and t["guid"] == 2016
                and t["area"] == "Equipado"
                for t in self.s.heroes[0]["items"]
            )
        )

    def test_all_available(self):
        self.assertEqual(len(self.opts), 28)
        for guid in self.opts:
            with self.subTest(item=self.defs[guid]):
                raw, g, slot = add(self.s, 0, guid)
                r = Save(raw)
                self.assertTrue(
                    any(
                        t["guid"] == g and t["definition"] == guid
                        for t in r.heroes[0]["items"]
                    )
                )

    def test_multiple(self):
        s = self.s
        ids = []
        g = next(g for g, n in self.defs.items() if n == "Longsword+2")
        for j in [0, 1, 0]:
            raw, new, slot = add(s, j, g)
            ids.append(new)
            s = Save(raw)
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual(s.coin_values, self.s.coin_values)

    def test_block_complex(self):
        g = next(g for g, n in self.defs.items() if n == "PotionOfHealing")
        self.assertNotIn(g, self.opts)
        self.assertRaises(ValueError, add, self.s, 0, g)

    def test_original_unchanged(self):
        self.assertEqual(
            self.s.raw, (ROOT / "TESTE%20ESPADA%20LONGA%20%2B200.sav").read_bytes()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
