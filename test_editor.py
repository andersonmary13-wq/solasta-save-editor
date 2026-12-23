import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import sys
import tempfile
import gzip
import hashlib
import struct
from pathlib import Path
from editor_core import Save, FormatError, ABILITIES, FIELDS

SAMPLE = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else None


class EditorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if SAMPLE is None:
            raise RuntimeError(
                'Uso: python test_editor.py "caminho para Save 01 - Inicio.sav"'
            )
        cls.raw = SAMPLE.read_bytes()
        cls.s = Save(cls.raw)

    def test_01_original(self):
        self.assertEqual(len(self.s.heroes), 4)
        self.assertEqual(len({h["guid"] for h in self.s.heroes}), 4)
        self.assertEqual(self.s.coin_values, [0, 120, 0, 0, 0])

    def test_02_roundtrip(self):
        self.assertEqual(gzip.decompress(self.s.edit()), self.s.data)

    def test_03_abilities(self):
        c = {j: {k: 20 for k in ABILITIES} for j in range(4)}
        result = Save(self.s.edit(c))
        for h, orig in zip(result.heroes, self.s.heroes):
            for k in ABILITIES:
                a = h["attrs"][k]
                o = orig["attrs"][k]
                self.assertEqual(a["value"], 20)
                self.assertEqual(
                    a["value"] - a["base_value"], o["value"] - o["base_value"]
                )

    def test_04_experience(self):
        r = Save(self.s.edit({2: {"Experience": 300}}))
        self.assertEqual(r.heroes[2]["attrs"]["Experience"]["value"], 300)
        self.assertEqual(r.heroes[2]["level"], 1)

    def test_05_currency(self):
        r = Save(self.s.edit(coin=1000))
        self.assertEqual(r.coin_values, [0, 1000, 0, 0, 0])
        self.assertEqual(r.data[: self.s.coins[1]], self.s.data[: self.s.coins[1]])
        self.assertEqual(
            r.data[self.s.coins[1] + 4 :], self.s.data[self.s.coins[1] + 4 :]
        )

    def test_06_invalid_values(self):
        for c in (
            {0: {"Strength": 21}},
            {0: {"Strength": 0}},
            {0: {"Experience": 999999}},
            {0: {"CharacterLevel": 12}},
            {4: {"Strength": 20}},
            {0: {"Strength": 20.0}},
        ):
            with self.subTest(c=c), self.assertRaises(FormatError):
                self.s.edit(c)
        with self.assertRaises(FormatError):
            self.s.edit(coin=-1)

    def test_07_rename(self):
        r = Save(self.s.edit(new_name="Save 01 - IniMOD"))
        self.assertEqual(r.name, "Save 01 - IniMOD")
        self.assertEqual(
            Save(self.s.edit(new_name="longer save filename")).name,
            "longer save filename",
        )

    def test_08_corrupt(self):
        for raw in (b"not a save", self.raw[:-25]):
            with self.assertRaises(Exception):
                Save(raw)
        b = bytearray(self.s.data)
        struct.pack_into("<I", b, 22, 13)
        with self.assertRaises(FormatError):
            Save(gzip.compress(b))

    def test_09_export(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "Save 01 - Inicio.sav"
            src.write_bytes(self.raw)
            dst = Path(d) / "Save 01 - IniMOD.sav"
            backup = self.s.export(src, dst, {0: {"Strength": 20}}, 1000)
            self.assertEqual(src.read_bytes(), self.raw)
            self.assertEqual(backup.read_bytes(), self.raw)
            self.assertEqual(Save(dst.read_bytes()).coin_values[1], 1000)
            with self.assertRaises(FormatError):
                self.s.export(src, dst)
            with self.assertRaises(FormatError):
                self.s.export(src, src)

    def test_10_only_allowed_offsets(self):
        h = self.s.heroes[0]
        a = h["attrs"]["Strength"]
        r = Save(self.s.edit({0: {"Strength": 20}}))
        allowed = (
            set(range(a["base"], a["base"] + 4))
            | set(range(a["current"], a["current"] + 4))
            | {x["flag"] for x in h["attrs"].values()}
        )
        self.assertTrue(
            {i for i, (x, y) in enumerate(zip(self.s.data, r.data)) if x != y}
            <= allowed
        )
        self.assertEqual(len(r.data), len(self.s.data))

    def test_11_source_unchanged(self):
        self.assertEqual(SAMPLE.read_bytes(), self.raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
