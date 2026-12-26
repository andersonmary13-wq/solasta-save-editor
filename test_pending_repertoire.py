import unittest
import tkinter as tk
from unittest.mock import patch
from editor import App
from editor_core import Save
import advanced05 as a
import i18n
import racial_features as rf
import wizard_spellbook as wb
from test_support import path_argument

PATH = path_argument()


@unittest.skipUnless(PATH, "local laboratory fixture required")
class PendingRepertoireTest(unittest.TestCase):
    def test_all_profiles_and_direct_spells(self):
        for feature, profile in a.spellcasting_profiles().items():
            with self.subTest(feature=feature):
                root = tk.Tk()
                root.withdraw()
                try:
                    app = App(root)
                    app.open(PATH)
                    panel = app.extra
                    panel.enqueue(
                        rf.ensure_class_spell_repertoire, (0, feature, "Rogue"), feature
                    )
                    for name in ("FireBolt", "MagicMissile"):
                        d = a.spell_definition(name)
                        panel.spell(0, name, d["guid"], d["level"] == 0)
                    result = app.s
                    for fn, args, _ in panel.queue:
                        result = fn(result, *args)
                    result = Save(result.raw)
                    rep = next(
                        r
                        for r, c, race, f in a.repertoire_info(result, 0)
                        if f == feature and c == "Rogue"
                    )
                    target = (
                        "PreparedSpellsCount"
                        if profile["spell_knowledge"] == "WholeList"
                        else "KnownSpellsCount"
                    )
                    for name, kind in [
                        ("FireBolt", "KnownCantripsCount"),
                        ("MagicMissile", target),
                    ]:
                        self.assertIn(
                            name,
                            a.pairs(
                                result,
                                a.repertoires(result, 0)[rep],
                                kind,
                                "SpellDefinition.",
                            )[0],
                        )
                    self.assertEqual(a.hero_classes(result, 0), {"Rogue"})
                finally:
                    root.destroy()

    def test_all_profiles_with_separate_cantrip_and_spell_controls(self):
        self.addCleanup(i18n.set_language, i18n.LANG)
        i18n.set_language("en")
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = App(root)
        for feature, profile in a.spellcasting_profiles().items():
            with self.subTest(feature=feature):
                app.open(PATH)
                panel = app.extra

                def select(kind, name, *options):
                    panel.kind.current(kind)
                    panel.query.set(name)
                    (rid,) = [rid for rid, row in panel.rows.items() if row[0] == name]
                    panel.tree.selection_set(rid)
                    answers = iter(options)
                    with (
                        patch.object(
                            panel,
                            "choose",
                            side_effect=lambda _, choices: choices.index(next(answers)),
                        ) as choose,
                        patch("advanced_ui05.messagebox.showerror") as error,
                    ):
                        panel.perform()
                    error.assert_not_called()
                    self.assertEqual(choose.call_count, len(options))

                wizard = feature == "CastSpellWizard"
                prefix = ["Other options / experimental bulk"] if wizard else []
                select(10, feature, *prefix, "Repertoire only")
                select(3, "FireBolt")
                select(
                    10, feature, *prefix, "Add individual spell", "1 | Magic Missile"
                )
                out = Save(app.build_export({}, {}))
                self.assertEqual(a.repertoire_info(out, 0), [(0, "Rogue", "", feature)])
                (rep,) = a.repertoires(out, 0)
                for key, expected in (
                    (
                        "KnownCantripsCount",
                        (
                            {"FireBolt", "Light_Monk_NoFocus", "Shine"}
                            if profile["spell_knowledge"] == "FixedList"
                            else {"FireBolt"}
                        ),
                    ),
                    (
                        "KnownSpellsCount",
                        (
                            set()
                            if profile["spell_knowledge"] == "WholeList"
                            else {"MagicMissile"}
                        ),
                    ),
                    (
                        "PreparedSpellsCount",
                        (
                            {"MagicMissile"}
                            if profile["spell_readyness"] == "Prepared"
                            else set()
                        ),
                    ),
                ):
                    entries = a.pairs(out, rep, key, "SpellDefinition.")[0]
                    self.assertEqual(set(entries), expected)
                self.assertEqual(wb.contains(out, 0, "MagicMissile"), wizard)
