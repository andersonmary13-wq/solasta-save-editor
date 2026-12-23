import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import sys
import hashlib
import tempfile
import gzip
from pathlib import Path
from editor_core import Save, FormatError, ABILITIES
from inventory import catalog
from compare import compare

ROOT = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else Path(".")


class V02(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = [
            ROOT / n
            for n in (
                "Save 01 - Inicio.sav",
                "Save 01 - IniMOD.sav",
                "Save 02 - IniMOD.sav",
            )
        ]
        cls.raw = [p.read_bytes() for p in cls.paths]
        cls.original, cls.middle, cls.latest = [Save(r) for r in cls.raw]

    def test_all_inventory(self):
        for s in (self.original, self.middle, self.latest):
            self.assertTrue(all(h["inventory_error"] is None for h in s.heroes))
        self.assertEqual(sum(len(h["items"]) for h in self.latest.heroes), 67)

    def test_gold_isolated(self):
        a, b = self.middle, self.latest
        self.assertEqual(a.coin_values, [0, 158, 0, 6, 0])
        self.assertEqual(b.coin_values, [0, 1581, 0, 6, 0])
        self.assertEqual(sum(x != y for x, y in zip(a.data, b.data)), 3)
        self.assertEqual(
            a.edit(coin=1581, new_name=b.name), gzip.compress(b.data, mtime=0)
        )

    def test_roundtrip_all(self):
        for s in (self.original, self.middle, self.latest):
            self.assertEqual(Save(s.edit()).data, s.data)

    def test_stack(self):
        s = self.latest
        it = next(
            x
            for x in s.heroes[0]["items"]
            if x["name"] == "Javelin" and x["area"] == "Mochila"
        )
        a = it["stack"]
        self.assertEqual((a["value"], a["max"]), (4, 5))
        r = Save(s.edit(quantities={(0, it["guid"]): 5}))
        self.assertEqual(
            next(x for x in r.heroes[0]["items"] if x["guid"] == it["guid"])["stack"][
                "value"
            ],
            5,
        )
        self.assertTrue(
            {p for p, (x, y) in enumerate(zip(s.data, r.data)) if x != y}
            <= set(range(a["base"], a["base"] + 4))
            | set(range(a["current"], a["current"] + 4))
        )

    def test_multiple_stacks(self):
        s = self.latest
        q = {
            (idx, it["guid"]): it["stack"]["max"]
            for idx, h in enumerate(s.heroes)
            for it in h["items"]
            if it["stack"] and it["stack"]["editable"]
        }
        r = Save(s.edit(quantities=q))
        self.assertTrue(
            all(
                it["stack"]["value"] == q[idx, it["guid"]]
                for idx, h in enumerate(r.heroes)
                for it in h["items"]
                if (idx, it["guid"]) in q
            )
        )
        self.assertEqual(r.coin_values, s.coin_values)

    def test_bad_stack(self):
        s = self.latest
        it = next(
            x
            for x in s.heroes[0]["items"]
            if x["name"] == "Javelin" and x["area"] == "Mochila"
        )
        for q in (0, -1, 6, 1.5, True):
            with self.subTest(q=q), self.assertRaises(FormatError):
                s.edit(quantities={(0, it["guid"]): q})
        with self.assertRaises(FormatError):
            s.edit(quantities={(0, 9999999): 2})

    def test_unstackable(self):
        s = self.latest
        it = next(x for x in s.heroes[0]["items"] if not x["stack"])
        with self.assertRaises(FormatError):
            s.edit(quantities={(0, it["guid"]): 2})

    def test_heal(self):
        s = self.latest
        r = Save(s.edit(heal=(0, 1, 2, 3)))
        self.assertEqual([h["hp"] for h in r.heroes], [15, 13, 11, 15])
        self.assertEqual(r.coin_values, s.coin_values)
        with self.assertRaises(FormatError):
            s.edit({0: {"Strength": 19}}, heal=(0,))

    def test_coins(self):
        s = self.latest
        r = Save(s.edit(coins={0: 1, 1: 2222, 3: 8, 4: 9}))
        self.assertEqual(r.coin_values, [1, 2222, 0, 8, 9])
        with self.assertRaises(FormatError):
            s.edit(coins={2: 1})
        with self.assertRaises(FormatError):
            s.edit(coin=1, coins={1: 2})

    def test_advanced(self):
        s = self.latest
        r = Save(s.edit({0: {"Strength": 30}}, advanced=True))
        self.assertEqual(r.heroes[0]["attrs"]["Strength"]["value"], 30)
        for v, adv in ((21, False), (31, True)):
            with self.assertRaises(FormatError):
                s.edit({0: {"Strength": v}}, advanced=adv)

    def test_catalog(self):
        c = catalog(self.latest.data)
        self.assertEqual(len(c), 654)
        self.assertIn("AdamantinePlateArmor", c.values())
        self.assertIn("Longsword+1", c.values())
        self.assertTrue(
            all(it["definition"] in c for h in self.latest.heroes for it in h["items"])
        )

    def test_compare(self):
        t = compare(self.middle, self.latest)
        self.assertIn("Moeda 2: 158 -> 1581", t)
        self.assertIn("Bytes diferentes (descompactados): 3", t)

    def test_export(self):
        s = self.latest
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "input.sav"
            src.write_bytes(s.raw)
            dst = Path(d) / ("T" * s.name_len + ".sav")
            backup = s.export(src, dst, coins={1: 999}, heal=(0,))
            self.assertEqual(backup.read_bytes(), s.raw)
            self.assertEqual(src.read_bytes(), s.raw)
            self.assertEqual(Save(dst.read_bytes()).coin_values[1], 999)
            with self.assertRaises(FormatError):
                s.export(src, dst)

    def test_originals_untouched(self):
        for p, r in zip(self.paths, self.raw):
            self.assertEqual(p.read_bytes(), r)


if __name__ == "__main__":
    unittest.main(verbosity=2)
