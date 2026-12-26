import unittest
import advanced05 as a
import racial_features as r
from editor_core import Save
from test_support import path_argument

PATH = path_argument()


@unittest.skipUnless(PATH, "Local save required")
class WizardStarterTest(unittest.TestCase):
    def test_starter(self):
        s = Save(PATH.read_bytes())
        j = next(
            i
            for i, h in enumerate(s.heroes)
            if h["level"] == 1
            and a.hero_classes(s, i) == {"Rogue"}
            and not a.repertoires(s, i)
        )
        o = Save(r.add_wizard_starter(s, j, "CastSpellWizard", "Rogue").raw)
        p = a.repertoires(o, j)[
            r._class_spell_repertoire_index(o, j, "CastSpellWizard", "Rogue")
        ]
        self.assertEqual(
            [
                len(a.pairs(o, p, k, "SpellDefinition.")[0])
                for k in (
                    "KnownCantripsCount",
                    "KnownSpellsCount",
                    "PreparedSpellsCount",
                )
            ],
            [3, 6, 2],
        )
        self.assertEqual(a.hero_classes(s, j), a.hero_classes(o, j))
        self.assertEqual(
            r.add_wizard_starter(o, j, "CastSpellWizard", "Rogue").data, o.data
        )
        for other in range(len(s.heroes)):
            if other != j:
                p, q = a.hero_path(s, other)[-1], a.hero_path(o, other)[-1]
                self.assertEqual(s.data[p[2] : p[3]], o.data[q[2] : q[3]])
