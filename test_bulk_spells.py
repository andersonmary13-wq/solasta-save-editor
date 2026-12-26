import unittest
from editor_core import Save
import advanced05 as a
import racial_features as rf
from test_support import path_argument

PATH = path_argument()


@unittest.skipUnless(PATH, "Local save required")
class BulkSpellTests(unittest.TestCase):
    def test_profiles_and_modes(self):
        s = Save(PATH.read_bytes())
        j = next(
            i
            for i, h in enumerate(s.heroes)
            if h["level"] == 1
            and a.hero_classes(s, i) == {"Rogue"}
            and not a.repertoires(s, i)
        )
        cls = next(iter(a.hero_classes(s, j)))
        for feature, profile in a.spellcasting_profiles().items():
            for scope, limit in [("level", 3), ("all", -1), ("level", 0)]:
                with self.subTest(feature=feature, scope=scope, limit=limit):
                    out = rf.add_catalog_spell_batch(s, j, feature, cls, scope, limit)
                    out = Save(out.raw)
                    rep = rf._class_spell_repertoire_index(out, j, feature, cls)
                    lists = [
                        a.pairs(out, a.repertoires(out, j)[rep], k, "SpellDefinition.")[
                            0
                        ]
                        for k in (
                            "KnownCantripsCount",
                            "KnownSpellsCount",
                            "PreparedSpellsCount",
                        )
                    ]
                    self.assertIn("FireBolt", lists[0])
                    leveled = scope == "all" or any(
                        profile["slots_per_levels"][0]["slots"]
                    )
                    whole = profile["spell_knowledge"] == "WholeList"
                    self.assertEqual("MagicMissile" in lists[1], leveled and not whole)
                    if whole:
                        self.assertFalse(lists[1])
                    if profile["spell_readyness"] == "Prepared":
                        expected = 175 if limit == -1 else (limit if leveled else 0)
                        self.assertEqual(len(lists[2]), expected)
                        if limit == -1:
                            self.assertIn("MagicMissile", lists[2])
                    else:
                        self.assertFalse(lists[2])
                    self.assertEqual(a.hero_classes(out, j), a.hero_classes(s, j))
                    self.assertEqual(
                        rf.add_catalog_spell_batch(
                            out, j, feature, cls, scope, limit
                        ).data,
                        out.data,
                    )
                    for other in range(len(s.heroes)):
                        if other != j:
                            p, q = (
                                a.hero_path(s, other)[-1],
                                a.hero_path(out, other)[-1],
                            )
                            self.assertEqual(s.data[p[2] : p[3]], out.data[q[2] : q[3]])


if __name__ == "__main__":
    unittest.main()
