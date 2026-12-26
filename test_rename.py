import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import tempfile
from pathlib import Path
from editor_core import Save, FormatError, rename_descriptor
from create_item import add, catalog
from test_support import path_argument

ROOT = path_argument(required=True)


class RenameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ROOT / "BOTA_TESTE0000000000000.sav"
        cls.s = Save(cls.p.read_bytes())
        cls.latest = Save((ROOT / "ITENS ADD.sav").read_bytes())

    def test_names(self):
        for name in [
            "A",
            "ITENS ADD",
            "Itens mágicos +2",
            "Equipamentos novos para os heróis",
            "é" * 63 + "a",
            self.s.name,
        ]:
            with self.subTest(name=name):
                r = Save(self.s.edit(new_name=name))
                self.assertEqual(r.name, name)
                self.assertEqual(rename_descriptor(r.data, self.s.name), self.s.data)

    def test_bad_names(self):
        for name in [
            "",
            " foo",
            "foo ",
            "foo.",
            "CON",
            "NUL.txt",
            "a/b",
            "a\n",
            "é" * 64,
            "A" * 128,
        ]:
            with self.subTest(name=name), self.assertRaises(FormatError):
                self.s.edit(new_name=name)

    def test_new_save(self):
        self.assertEqual(self.latest.name, "ITENS ADD")
        self.assertTrue(all(not h["inventory_error"] for h in self.latest.heroes))
        self.assertEqual(
            sum(
                "+2" in t["name"] and t["area"] == "Equipado"
                for h in self.latest.heroes
                for t in h["items"]
            ),
            11,
        )
        r = Save(self.latest.edit(new_name="Novo teste de equipamentos"))
        self.assertEqual(rename_descriptor(r.data, self.latest.name), self.latest.data)

    def test_combined(self):
        it = next(
            t
            for t in self.s.heroes[0]["items"]
            if t["name"] == "PotionRemedy" and t["stack"]["editable"]
        )
        kw = dict(coins={1: 999}, quantities={(0, it["guid"]): 18})
        r = Save(self.s.edit(new_name="Itens mágicos", **kw))
        self.assertEqual(
            rename_descriptor(r.data, self.s.name), Save(self.s.edit(**kw)).data
        )
        g = next(g for g, n in catalog(r.data).items() if n == "Longsword+2")
        raw, new, _ = add(r, 0, g)
        c = Save(raw)
        self.assertEqual(c.name, "Itens mágicos")
        self.assertEqual(c.coin_values[1], 999)
        self.assertTrue(any(t["guid"] == new for t in c.heroes[0]["items"]))

    def test_backup(self):
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / "ITENS ADD.sav"
            backup = self.s.export(self.p, dst, coin=333)
            self.assertEqual(backup.read_bytes(), self.s.raw)
            self.assertEqual(Save(dst.read_bytes()).name, "ITENS ADD")
            self.assertEqual(self.p.read_bytes(), self.s.raw)
            with self.assertRaises(FormatError):
                self.s.export(self.p, dst)


if __name__ == "__main__":
    unittest.main(verbosity=2)
