"""Open/edit/export GUI smoke test in English and Brazilian Portuguese."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import advanced05 as a
import i18n
import racial_features as rf
from editor import App
from editor_core import Save
from test_support import path_argument

SAVE_PATH = path_argument()


@unittest.skipUnless(SAVE_PATH is not None, "pass a local .sav path")
class GuiV056Tests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.LANG)

    def choose_profile_options(self, panel, feature, *labels):
        panel.kind.current(10)
        panel.query.set(feature)
        (row_id,) = [rid for rid, row in panel.rows.items() if row[0] == feature]
        panel.tree.selection_set(row_id)
        expected = iter(labels)

        def choose(title, choices):
            return choices.index(next(expected))

        with (
            patch.object(panel, "choose", side_effect=choose) as dialogs,
            patch("advanced_ui05.messagebox.showerror") as error,
        ):
            panel.perform()
        self.assertFalse(error.called, error.call_args)
        self.assertEqual(dialogs.call_count, len(labels))

    def test_valid_save_path_opens_in_real_gui(self):
        i18n.set_language("en")
        root = tk.Tk()
        root.withdraw()
        try:
            app = App(root)
            app.open(SAVE_PATH)
            root.update()
            self.assertEqual(app.src, SAVE_PATH)
            self.assertEqual(len(app.s.heroes), 4)
        finally:
            root.destroy()

    def test_open_edit_and_export_in_both_languages(self):
        for language in ("en", "pt"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temp:
                i18n.set_language(language)
                root = tk.Tk()
                root.withdraw()
                try:
                    app = App(root)
                    with patch(
                        "editor.filedialog.askopenfilename",
                        return_value=str(SAVE_PATH),
                    ):
                        app.open()
                    root.update()
                    self.assertEqual(len(app.s.heroes), 4)
                    self.assertGreater(len(app.catalog_items), 600)
                    panel = app.extra

                    chain_mail_guid = next(
                        guid
                        for guid, name in app.catalog_items.items()
                        if name == "ChainMail"
                    )
                    self.assertIn(chain_mail_guid, app.creation)
                    app.cat_hero.current(0)
                    app.catalog_refresh()
                    app.ct.selection_set(chain_mail_guid)
                    app.catalog_select()
                    app.queue_item()
                    self.assertIn((0, chain_mail_guid), app.pending_items)
                    rapier_guid = next(
                        guid
                        for guid, name in app.catalog_items.items()
                        if name == "Rapier+2"
                    )
                    self.assertIn(rapier_guid, app.creation)
                    app.ct.selection_set(rapier_guid)
                    app.catalog_select()
                    with patch(
                        "editor.messagebox.askyesno", return_value=True
                    ) as confirm:
                        app.queue_item()
                    confirm.assert_called_once()
                    self.assertIn((0, rapier_guid), app.pending_items)

                    pt = language == "pt"
                    self.choose_profile_options(
                        panel,
                        "CastSpellWizard",
                        (
                            "Outras opções / lote experimental"
                            if pt
                            else "Other options / experimental bulk"
                        ),
                        "Somente repertório" if pt else "Repertoire only",
                    )
                    self.assertTrue(
                        any(
                            fn == rf.ensure_class_spell_repertoire
                            and args == (0, "CastSpellWizard", "Rogue")
                            for fn, args, _ in panel.queue
                        )
                    )
                    panel.kind.current(3)
                    panel.query.set("")
                    panel.refresh()
                    spell_hint = panel.hint.get()
                    self.assertIn(
                        "Catálogo oficial" if language == "pt" else "Official catalog",
                        spell_hint,
                    )

                    panel.hero.current(0)
                    panel.kind.current(3)
                    panel.query.set("RayOfFrost")
                    panel.refresh()
                    row_id = next(
                        rid for rid, row in panel.rows.items() if row[0] == "RayOfFrost"
                    )
                    panel.tree.selection_set(row_id)
                    with (
                        patch.object(panel, "choose", return_value=0),
                        patch("advanced_ui05.messagebox.showerror") as error,
                    ):
                        panel.perform()
                    self.assertFalse(error.called, error.call_args)
                    self.assertTrue(
                        any(
                            fn in (a.add_spell, rf.add_class_spell, rf.add_racial_spell)
                            for fn, _, _ in panel.queue
                        )
                    )

                    with (
                        patch(
                            "advanced_ui05.a.spell_catalog",
                            return_value={"UncataloguedGuiSpell": "ab" * 16},
                        ),
                        patch(
                            "advanced_ui05.a.spell_defs",
                            return_value={"UncataloguedGuiSpell": ("ab" * 16, True)},
                        ),
                        patch("advanced_ui05.permanent_catalog", return_value={}),
                    ):
                        panel.query.set("UncataloguedGuiSpell")
                        panel.refresh()
                        self.assertTrue(next(iter(panel.rows.values()))[2])
                        row_id = next(iter(panel.rows))
                        panel.tree.selection_set(row_id)
                        with patch.object(panel, "choose", return_value=0):
                            panel.perform()
                    for fn, args, _ in list(panel.queue):
                        if (
                            fn == rf.add_class_spell
                            and args[3] == "UncataloguedGuiSpell"
                        ):
                            panel.cancel_queued(fn, args)

                    panel.hero.current(2)
                    panel.kind.current(9)
                    panel.query.set("Language_SpyCode")
                    panel.refresh()
                    row_id = next(
                        rid
                        for rid, row in panel.rows.items()
                        if row[0] == "Language_SpyCode"
                    )
                    panel.tree.selection_set(row_id)
                    with patch.object(panel, "choose", return_value=0):
                        panel.perform()
                    self.assertTrue(
                        any(fn == a.add_language for fn, _, _ in panel.queue)
                    )
                    with patch("advanced_ui05.messagebox.askyesno", return_value=True):
                        panel.bulk_languages(False)
                    queued_languages = {
                        args[1]
                        for fn, args, _ in panel.queue
                        if fn == a.add_language and args[0] == 2
                    }
                    self.assertEqual(
                        queued_languages,
                        set(a.language_defs()) - set(a.languages(app.s, 2)),
                    )

                    panel.kind.current(9)
                    panel.query.set("")
                    panel.refresh()
                    self.assertEqual(len(panel.rows), 15)

                    panel.hero.current(0)
                    with patch("advanced_ui05.messagebox.askyesno", return_value=True):
                        panel.bulk(5)
                    queued_skills = {
                        args[1]
                        for fn, args, _ in panel.queue
                        if fn == a.add_skill and args[0] == 0
                    }
                    self.assertEqual(
                        queued_skills,
                        set(a.skill_defs()) - set(a.skills(app.s, 0)),
                    )

                    panel.kind.current(4)
                    panel.query.set("ProficiencyPaladinArmor")
                    panel.refresh()
                    row_id = next(iter(panel.rows))
                    panel.tree.selection_set(row_id)
                    with patch.object(panel, "choose", return_value=0):
                        panel.perform()
                    self.assertTrue(
                        any(fn == a.add_armor_category_prof for fn, _, _ in panel.queue)
                    )

                    panel.kind.current(2)
                    panel.query.set("FlawlessConcentration")
                    panel.refresh()
                    row_id = next(iter(panel.rows))
                    panel.tree.selection_set(row_id)
                    with patch.object(panel, "choose", return_value=0):
                        panel.perform()
                    self.assertTrue(any(fn == a.add_feat for fn, _, _ in panel.queue))

                    destination = Path(temp) / f"editor-{language}.sav"
                    exported = self.export_copy(app, destination)
                    self.assertTrue(
                        any(
                            "RayOfFrost"
                            in a.pairs(
                                exported,
                                repertoire,
                                "KnownCantripsCount",
                                "SpellDefinition.",
                            )[0]
                            for repertoire in a.repertoires(exported, 0)
                        )
                    )
                    self.assertIn("Language_SpyCode", a.languages(exported, 2))
                    self.assertGreaterEqual(len(a.languages(exported, 2)), 15)
                    self.assertTrue(set(a.skill_defs()).issubset(a.skills(exported, 0)))
                    self.assertIn(
                        "ProficiencyPaladinArmor",
                        a.editor_prof(exported, 0),
                    )
                    self.assertEqual(
                        [row[1:] for row in a.repertoire_info(exported, 0)],
                        [("Rogue", "", "CastSpellWizard")],
                    )
                    self.assertIn("FlawlessConcentration", a.feats(exported, 0))
                    self.assertTrue(
                        any(
                            item["name"] == "ChainMail"
                            for item in exported.heroes[0]["items"]
                        )
                    )
                    self.assertTrue(
                        any(
                            item["name"] == "Rapier+2"
                            for item in exported.heroes[0]["items"]
                        )
                    )
                    reopened = Save(destination.read_bytes())
                    self.assertEqual(
                        reopened.heroes[0]["name"], app.s.heroes[0]["name"]
                    )
                finally:
                    root.destroy()

    def export_copy(self, app, destination):
        with (
            patch("editor.messagebox.askyesno", return_value=True),
            patch("editor.filedialog.asksaveasfilename", return_value=str(destination)),
            patch("editor.messagebox.showinfo"),
            patch("editor.messagebox.showerror") as error,
        ):
            app.export()
        self.assertFalse(error.called, error.call_args)
        self.assertEqual(app.src.read_bytes(), app.s.raw)
        self.assertEqual(
            destination.with_suffix(".original.bak").read_bytes(), app.s.raw
        )
        return Save(destination.read_bytes())

    def edit_cantrips(self, panel, names, remove=False):
        panel.kind.current(3)
        panel.query.set("")
        rows = {row[0]: rid for rid, row in panel.rows.items()}
        self.assertNotIn("MagicMissile", rows)
        panel.tree.selection_set([rows[n] for n in names])
        with (
            patch.object(panel, "choose", return_value=int(remove)),
            patch("advanced_ui05.messagebox.showerror") as error,
            patch("advanced_ui05.messagebox.showinfo") as info,
        ):
            panel.perform()
        self.assertFalse(error.called, error.call_args)
        self.assertFalse(info.called, info.call_args)

    def check_bard(self, save, cantrips, spells):
        self.assertEqual(
            a.repertoire_info(save, 0), [(0, "Rogue", "", "CastSpellBard")]
        )
        self.assertEqual(
            a.features_for_tag(save, 0, "03ClassEditorSpellcasting")["CastSpellBard"],
            a.spellcasting_profiles()["CastSpellBard"]["guid"],
        )
        repertoire = a.repertoires(save, 0)[0]
        for kind, expected in (
            ("KnownCantripsCount", cantrips),
            ("KnownSpellsCount", spells),
            ("PreparedSpellsCount", set()),
        ):
            names, _, _, count = a.pairs(save, repertoire, kind, "SpellDefinition.")
            self.assertEqual(set(names), expected)
            self.assertEqual(count, len(expected))

    def test_bard_repertoire_spell_add_remove_through_gui(self):
        for language in ("en", "pt"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as temp:
                i18n.set_language(language)
                pt = language == "pt"
                root = tk.Tk()
                root.withdraw()
                try:
                    app = App(root)
                    app.open(SAVE_PATH)
                    panel = app.extra
                    panel.hero.current(0)
                    self.choose_profile_options(
                        panel,
                        "CastSpellBard",
                        "Somente repertório" if pt else "Repertoire only",
                    )
                    self.assertTrue(
                        any(
                            fn == rf.ensure_class_spell_repertoire
                            and args == (0, "CastSpellBard", "Rogue")
                            for fn, args, _ in panel.queue
                        )
                    )
                    # Two cantrips exercise the GUI's multi-selection removal command.
                    cantrips = {"FireBolt", "RayOfFrost"}
                    self.edit_cantrips(panel, cantrips)
                    missile = "1 | Mísseis mágicos" if pt else "1 | Magic Missile"
                    self.choose_profile_options(
                        panel,
                        "CastSpellBard",
                        "Adicionar magia individual" if pt else "Add individual spell",
                        missile,
                    )
                    added_path = Path(temp) / f"bard-added-{language}.sav"
                    added = self.export_copy(app, added_path)
                    self.check_bard(added, cantrips, {"MagicMissile"})

                    app.open(added_path)
                    panel = app.extra
                    self.edit_cantrips(panel, cantrips, remove=True)
                    self.choose_profile_options(
                        panel,
                        "CastSpellBard",
                        "Remover magia individual" if pt else "Remove individual spell",
                        missile,
                    )
                    self.assertEqual(
                        {
                            args[2]
                            for fn, args, _ in panel.queue
                            if fn == rf.remove_spell
                        },
                        cantrips | {"MagicMissile"},
                    )
                    removed_path = Path(temp) / f"bard-removed-{language}.sav"
                    removed = self.export_copy(app, removed_path)
                    self.check_bard(removed, set(), set())
                finally:
                    root.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
