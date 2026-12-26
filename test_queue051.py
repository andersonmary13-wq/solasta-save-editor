import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
import advanced05 as a
from editor_core import Save, FormatError
from test_support import path_argument

P = path_argument(required=True)


class QueueCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Save(P.read_bytes())

    def test_prof_duplicate(self):
        n, g = next(
            (n, g)
            for n, g in a.prof_defs(self.s).items()
            if n not in a.features(self.s, 0)
        )
        r = a.add_prof(self.s, 0, n, g)
        self.assertEqual(a.add_prof(r, 0, n, g).raw, r.raw)
        self.assertEqual(a.features(r, 0)[n], g)

    def test_existing_prof(self):
        n, g = next(
            (n, g) for n, g in a.prof_defs(self.s).items() if n in a.features(self.s, 0)
        )
        self.assertEqual(a.add_prof(self.s, 0, n, g).raw, self.s.raw)

    def test_skill_duplicate(self):
        n, g = next(
            (n, g)
            for n, g in a.skill_defs(self.s).items()
            if n not in a.skills(self.s, 0)
        )
        r = a.add_skill(self.s, 0, n, g)
        self.assertEqual(a.add_skill(r, 0, n, g).raw, r.raw)

    def test_feat_duplicate(self):
        r = a.add_feat(self.s, 0, "SyntheticFeat", "1" * 32)
        self.assertEqual(a.add_feat(r, 0, "SyntheticFeat", "1" * 32).raw, r.raw)

    def test_spell_duplicate(self):
        g = a.spell_defs(self.s)["FireBolt"][0]
        r = a.add_spell(self.s, 0, 0, "KnownCantripsCount", "FireBolt", g)
        self.assertEqual(
            a.add_spell(r, 0, 0, "KnownCantripsCount", "FireBolt", g).raw, r.raw
        )

    def test_conflict(self):
        n, g = next(iter(a.skills(self.s, 0).items()))
        bad = "0" * 32 if g != "0" * 32 else "1" * 32
        with self.assertRaises(FormatError):
            a.add_skill(self.s, 0, n, bad)

    def test_invalid_prof_guid(self):
        with self.assertRaises(FormatError):
            a.add_prof(self.s, 0, "SyntheticProf", "invalid")


if __name__ == "__main__":
    unittest.main(verbosity=2)
