import os

os.environ["SOLASTA_LANG"] = "pt"
import sys
import unittest
import tempfile
from pathlib import Path
from editor_core import Save, ABILITIES, FormatError

ROOT = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else Path(".")


class Attributes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = [
            ROOT / n
            for n in (
                "Save 01 - Inicio.sav",
                "Save 02 - IniMOD.sav",
                "Save - 001.sav",
                "Teste DES 24.sav",
            )
        ]
        cls.raw = [p.read_bytes() for p in cls.paths]
        cls.saves = [Save(r) for r in cls.raw]

    def test_all30(self):
        for s in self.saves:
            with self.subTest(save=s.name):
                r = Save(
                    s.edit(
                        {j: {k: 30 for k in ABILITIES} for j in range(len(s.heroes))},
                        advanced=True,
                    )
                )
                for h, o in zip(r.heroes, s.heroes):
                    for k in ABILITIES:
                        a = h["attrs"][k]
                        b = o["attrs"][k]
                        self.assertEqual(
                            (a["value"], a["editable"], a["max"]),
                            (30, 30, b["max"] + 30 - b["editable"]),
                        )
                        self.assertLessEqual(a["base_value"], 30)
                    self.assertEqual(h["items"], o["items"])
                    self.assertEqual(h["attrs"]["Experience"], o["attrs"]["Experience"])
                self.assertEqual(r.coin_values, s.coin_values)

    def test_racial_bonuses(self):
        s = self.saves[0]
        r = Save(
            s.edit({j: {k: 30 for k in ABILITIES} for j in range(4)}, advanced=True)
        )
        for h, o in zip(r.heroes, s.heroes):
            for k in ABILITIES:
                a = h["attrs"][k]
                b = o["attrs"][k]
                self.assertEqual(
                    a["value"] - a["base_value"], b["value"] - b["base_value"]
                )

    def test_existing_manual_cap_preserved(self):
        s = self.saves[-1]
        r = Save(s.edit({3: {"Dexterity": 20}}))
        a = r.heroes[3]["attrs"]["Dexterity"]
        self.assertEqual(
            (a["base_value"], a["value"], a["editable"], a["max"]), (20, 20, 24, 1004)
        )

    def test_existing_effective_30(self):
        s = self.saves[2]
        r = Save(s.edit({1: {"Strength": 30}}, advanced=True))
        a = r.heroes[1]["attrs"]["Strength"]
        self.assertEqual((a["base_value"], a["value"], a["editable"]), (29, 30, 30))

    def test_normal_rejects_advanced(self):
        with self.assertRaises(FormatError):
            self.saves[0].edit({0: {"Strength": 30}})

    def test_originals(self):
        for p, raw in zip(self.paths, self.raw):
            self.assertEqual(p.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
