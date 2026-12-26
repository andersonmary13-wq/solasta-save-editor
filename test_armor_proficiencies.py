"""Local armor regression checks. Use the clean level-one laboratory with Tk."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import advanced05 as a
import i18n
from editor import App, Save
from inventory import child
from test_support import path_argument

BASE = path_argument()
DRUID = "ProficiencyDruidArmor"
PALADIN = "ProficiencyPaladinArmor"


def coverage(names):
    definitions = a.proficiency_catalog()
    return {
        (definitions[n]["type"], category)
        for n in names
        if n in definitions
        for category in definitions[n]["proficiencies"]
    }


def hero_data(save, j, field=None):
    _, _, start, end = a.hero_path(save, j)[-1]
    if field:
        _, start, end = child(save.data, start, end, field)
    return save.data[start:end]


def items(save, j):
    return [
        (t["name"], t["guid"], t["bearer"], t["area"], t["slot"])
        for t in save.heroes[j]["items"]
    ]


class ArmorMetadataTests(unittest.TestCase):
    def test_restrictions_and_full_coverage(self):
        catalog = a.proficiency_catalog()
        armor = [d for d in catalog.values() if d["type"] == "Armor"]
        self.assertEqual(len(armor), 19)
        for definition in armor:
            self.assertIsInstance(definition["forbiddenItemTags"], list)
        self.assertEqual(a.armor_restrictions(catalog), {DRUID: ("Metal",)})
        choices = set(a.weapon_armor_prof_defs())
        self.assertEqual(len(choices), 42)
        self.assertIn(DRUID, choices)
        self.assertNotIn("ProficiencyMonkArmor", choices)
        self.assertEqual(coverage(choices - {DRUID}), coverage(choices))
        self.assertIn(("Armor", "HeavyArmorCategory"), coverage([PALADIN]))
        self.assertTrue(coverage([DRUID]) <= coverage([PALADIN]))


@unittest.skipUnless(BASE, "Set SOLASTA_TEST_PATH to the clean level-one laboratory")
class ArmorPanelTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.LANG)
        i18n.set_language("pt")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.app = App(root)
        self.src = self.folder / "Base.sav"
        self.src.write_bytes(BASE.read_bytes())
        self.open_panel(self.src)
        self.base = self.app.s
        self.assertEqual(a.hero_classes(self.base, 0), {"Rogue"})
        self.assertFalse(a.editor_prof(self.base, 0))
        self.assertIn(DRUID, a.features_for_tag(self.base, 2, "03ClassDruid1"))

    def open_panel(self, path, j=0):
        self.app.open(path)
        panel = self.app.extra
        panel.hero.current(j)
        panel.kind.current(4)
        panel.refresh()
        return panel

    def select(self, *names, remove=False):
        panel = self.app.extra
        ids = {row[0]: rid for rid, row in panel.rows.items()}
        panel.tree.selection_set([ids[name] for name in names])
        with patch.object(panel, "choose", return_value=int(remove)):
            panel.perform()

    def export(self, name, j=0):
        dest = self.folder / (name + ".sav")
        source = self.app.src
        before = self.app.s
        with (
            patch("editor.filedialog.asksaveasfilename", return_value=str(dest)),
            patch("editor.messagebox.askyesno", return_value=True),
            patch("editor.messagebox.showinfo"),
            patch("editor.messagebox.showerror") as errors,
        ):
            self.app.export()
        errors.assert_not_called()
        self.assertEqual(source.read_bytes(), before.raw)
        self.assertEqual(dest.with_suffix(".original.bak").read_bytes(), before.raw)
        out = Save(dest.read_bytes())
        self.assertEqual(out.name, name)
        self.assertEqual(out.coin_values, before.coin_values)
        self.assertEqual(a.feats(out, j), a.feats(before, j))
        self.assertEqual(
            hero_data(out, j, "ClassesHistory"), hero_data(before, j, "ClassesHistory")
        )
        for attr in ("Strength", "Experience"):
            self.assertEqual(
                out.heroes[j]["attrs"][attr]["value"],
                before.heroes[j]["attrs"][attr]["value"],
            )
        self.assertEqual(out.heroes[j]["level"], before.heroes[j]["level"])
        for k in range(len(before.heroes)):
            if k != j:
                self.assertEqual(hero_data(out, k), hero_data(before, k))
        self.open_panel(dest, j)
        return self.app.s

    def test_chain_mail_control_bulk_explicit_restriction_and_removal(self):
        app = self.app
        (guid,) = [g for g, n in app.catalog_items.items() if n == "ChainMail"]
        app.cat_hero.current(0)
        app.ct.selection_set(guid)
        app.queue_item()
        control = self.export("Control")
        (chain,) = [it for it in items(control, 0) if it[0] == "ChainMail"]
        self.assertEqual(chain[2:4], (control.heroes[0]["guid"], "Mochila"))
        self.select(PALADIN)
        single = self.export("Paladin")
        self.assertEqual(set(a.editor_prof(single, 0)), {PALADIN})

        panel = self.open_panel(self.folder / "Control.sav")
        panel.query.set(DRUID)  # A filter must not narrow or override the batch.
        with patch("advanced_ui05.messagebox.askyesno", return_value=True) as confirm:
            panel.bulk(4)
        self.assertIn("39 de 41", confirm.call_args.args[1])
        self.assertIn("Bloqueia Metal", confirm.call_args.args[1])
        with patch("advanced_ui05.messagebox.showinfo") as info:
            panel.bulk(4)
            info.assert_called_once()
        self.assertEqual(len(panel.queue), 39)
        bulk = self.export("Bulk")
        choices = set(a.weapon_armor_prof_defs())
        self.assertEqual(
            set(a.editor_prof(bulk, 0)), choices - {DRUID} - set(a.features(control, 0))
        )
        self.assertFalse(a.armor_restrictions(a.features(bulk, 0)))
        self.assertEqual(
            coverage(choices & set(a.features(bulk, 0))), coverage(choices)
        )
        with patch("advanced_ui05.messagebox.askyesno", return_value=True) as confirm:
            self.select(DRUID)
            self.assertIn("cota de malha", confirm.call_args.args[1])
        restricted = self.export("Restricted")
        self.assertEqual(len(a.editor_prof(restricted, 0)), 40)
        self.assertEqual(
            a.armor_restrictions(a.features(restricted, 0)), {DRUID: ("Metal",)}
        )
        with patch("advanced_ui05.messagebox.showinfo") as info:
            app.extra.bulk(4)
            self.assertIn("Já consta no save", info.call_args.args[1])
        self.assertFalse(app.extra.queue)
        self.select(DRUID, remove=True)
        filtered = self.export("Selective")
        self.assertEqual(a.editor_prof(filtered, 0), a.editor_prof(bulk, 0))
        self.assertEqual(a.features(filtered, 0), a.features(bulk, 0))
        self.open_panel(self.folder / "Restricted.sav")
        with patch("advanced_ui05.messagebox.askyesno", return_value=True):
            app.extra.remove_all_editor_profs()
        removed = self.export("Removed")
        self.assertFalse(a.editor_prof(removed, 0))
        self.assertEqual(a.features(removed, 0), a.features(control, 0))
        for case in (single, bulk, restricted, filtered, removed):
            self.assertEqual(items(case, 0), items(control, 0))

    def test_native_druid_survives_add_and_both_removal_commands(self):
        panel = self.open_panel(self.src, 2)
        self.assertIn("outra origem", panel.hint.get())
        with patch("advanced_ui05.messagebox.askyesno", return_value=True):
            panel.bulk(4)
        self.assertEqual(len(panel.queue), 40)
        bulk = self.export("DruidBulk", 2)
        self.assertNotIn(DRUID, a.editor_prof(bulk, 2))
        self.assertIn(PALADIN, a.editor_prof(bulk, 2))
        self.select(DRUID, remove=True)
        self.assertFalse(self.app.extra.queue)
        with patch("advanced_ui05.messagebox.askyesno", return_value=True):
            self.app.extra.remove_all_editor_profs()
        clean = self.export("DruidClean", 2)
        self.assertEqual(a.features(clean, 2), a.features(self.base, 2))
        self.assertFalse(a.editor_prof(clean, 2))
        for case in (bulk, clean):
            self.assertEqual(
                a.armor_restrictions(a.features(case, 2)), {DRUID: ("Metal",)}
            )
            self.assertEqual(items(case, 2), items(self.base, 2))
            self.assertEqual(
                a.features_for_tag(case, 2, "03ClassDruid1"),
                a.features_for_tag(self.base, 2, "03ClassDruid1"),
            )

    def test_manual_catalog_alias_rejected_before_queueing(self):
        panel = self.app.extra
        guid = a.proficiency_catalog()[DRUID]["guid"]
        for name in (DRUID.lower(), " " + DRUID, PALADIN):
            with (
                patch("advanced_ui05.simpledialog.askstring", side_effect=[name, guid]),
                patch("advanced_ui05.messagebox.showerror") as error,
            ):
                panel.manual()
            self.assertIn("GUID", error.call_args.args[1])
            self.assertFalse(panel.queue)
        a.validate_prof_reference(DRUID, guid.upper())
        a.validate_prof_reference("CustomProficiency", "ab" * 16)

    def test_cancel_manual_multiselect_and_switch_language(self):
        app = self.app
        for lang, warning in ((0, "chain mail"), (1, "cota de malha")):
            app.lang_choice.current(lang)
            app.switch_language()
            panel = app.extra
            self.assertEqual(panel.kind.current(), 4)
            self.assertIn(
                "Blocks Metal" if lang == 0 else "Bloqueia Metal", panel.hint.get()
            )
            for term in ("HeavyArmorCategory", "Heavy" if lang == 0 else "Pesada"):
                panel.query.set(term)
                self.assertIn(PALADIN, {row[0] for row in panel.rows.values()})
                self.assertNotIn(DRUID, {row[0] for row in panel.rows.values()})
            panel.query.set("")
            with patch(
                "advanced_ui05.messagebox.askyesno", return_value=False
            ) as confirm:
                self.select(PALADIN, DRUID)
                self.assertIn(warning, confirm.call_args.args[1])
                self.assertEqual(confirm.call_args.kwargs["default"], "no")
                with patch(
                    "advanced_ui05.simpledialog.askstring",
                    side_effect=[DRUID, a.proficiency_catalog()[DRUID]["guid"]],
                ):
                    panel.manual()
                self.assertEqual(confirm.call_count, 2)
                self.assertFalse(panel.queue)
        with patch("advanced_ui05.messagebox.askyesno", return_value=True):
            self.select(DRUID)
            panel.bulk(4)
        self.assertEqual(len(panel.queue), 40)
        self.assertEqual(sum(args[1] == DRUID for _, args, _ in panel.queue), 1)
        app.lang_choice.current(0)
        app.switch_language()
        self.assertEqual(app.extra.queue, panel.queue)
        self.assertIn("Already queued", app.extra.hint.get())
        self.assertTrue(
            any("Paladin — armor" in s for s in app.extra.pending.get(0, "end"))
        )
        app.extra.pending.selection_set(0)
        app.extra.unqueue()
        self.assertNotIn(DRUID, app.extra.pending_prof_adds(0))
        self.assertEqual(len(app.extra.queue), 39)


if __name__ == "__main__":
    unittest.main(verbosity=2)
