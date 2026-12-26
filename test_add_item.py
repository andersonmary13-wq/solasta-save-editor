import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import tempfile
from pathlib import Path
from editor_core import Save, FormatError
from add_item import add_boot, export_boot, BOOT
from test_support import path_argument

ROOT = path_argument(required=True)


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = ROOT / "SEM BOTA DE SEIS LEGUAS.sav"
        cls.s = Save(cls.src.read_bytes())

    def test_each_hero(self):
        for idx in range(4):
            raw, g, slot = add_boot(self.s, idx, "T" * self.s.name_len)
            s = Save(raw)
            self.assertEqual(g, 1759)
            self.assertEqual(s.coin_values, self.s.coin_values)
            self.assertTrue(
                any(
                    t["guid"] == g and t["name"] == BOOT and t["slot"] == str(slot)
                    for t in s.heroes[idx]["items"]
                )
            )

    def test_existing_boot(self):
        s = Save((ROOT / "COM BOTA DE SEIS LEGUAS.sav").read_bytes())
        r, g, slot = add_boot(s, 3, "T" * s.name_len)
        self.assertEqual(sum(t["name"] == BOOT for t in Save(r).heroes[3]["items"]), 2)

    def test_missing_template(self):
        s = Save((ROOT / "Save 01 - Inicio.sav").read_bytes())
        self.assertRaises(FormatError, add_boot, s, 0, "T" * s.name_len)

    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / ("T" * self.s.name_len + ".sav")
            g, j, b = export_boot(self.s, self.src, dst, 3)
            self.assertEqual(b.read_bytes(), self.s.raw)
            self.assertEqual(self.src.read_bytes(), self.s.raw)
            self.assertRaises(FormatError, export_boot, self.s, self.src, dst, 3)

    def test_invalid_hero(self):
        self.assertRaises(FormatError, add_boot, self.s, 4, "T" * self.s.name_len)


if __name__ == "__main__":
    unittest.main(verbosity=2)
