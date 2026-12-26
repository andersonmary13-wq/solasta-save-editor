"""Catalog and repertoire exports using a private level-one laboratory fixture."""

import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import advanced05 as a
import create_item
import racial_features as rf
import wizard_spellbook as wb
from add_item import path_to_slot
from advanced_ui05 import AdvancedPanel
from editor import App
from editor_core import Save, i, tag
from inventory import catalog, children
from test_support import path_argument

BASE = path_argument()


def record(save, idx, guid):
    _, (start, _, end), _ = a.item_path(save, idx, guid)
    return save.data[start:end]


@unittest.skipUnless(BASE, "Set SOLASTA_TEST_PATH to the level-one laboratory save")
class SpellbookItemTests(unittest.TestCase):
    def setUp(self):
        # Use real queues, preview, export and disk checks, replacing only Tk controls.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dst = Path(tmp.name) / "Books.sav"
        app = self.app = App.__new__(App)
        app.src = Path(tmp.name) / "Base.sav"
        app.src.write_bytes(BASE.read_bytes())
        app.s = Save(app.src.read_bytes())
        app.catalog_items = catalog(app.s.data)
        self.ids = {name: guid for guid, name in app.catalog_items.items()}
        app.creation = create_item.options(app.s, expanded=True, full=True)
        app.ct, app.cat_hero, app.status, app.queue_label = (
            Mock(),
            Mock(),
            Mock(),
            Mock(),
        )
        app.vars, app.coins, app.heals, app.quantities = {}, {}, {}, {}
        app.root, app.advanced = None, Mock()
        app.advanced.get.return_value = False
        app.removals, app.pending_items = [], []
        app.extra = AdvancedPanel.__new__(AdvancedPanel)
        app.extra.app, app.extra.queue = app, []
        app.extra.pending, app.extra.refresh = Mock(), Mock()
        dialogs = patch("editor.messagebox")
        self.dialogs = dialogs.start()
        self.addCleanup(dialogs.stop)
        self.dialogs.askyesno.return_value = True

    def queue(self, name, idx=0):
        guid = self.ids[name]
        self.app.ct.selection.return_value = (guid,)
        self.app.cat_hero.current.return_value = idx
        self.app.queue_item()
        self.assertEqual(self.app.pending_items[-1], (idx, guid))

    def check_book(self, save, idx, item, spells=0):
        self.assertEqual(item["definition"], self.ids["Spellbook"])
        self.assertEqual(item["bearer"], save.heroes[idx]["guid"])
        self.assertEqual(item["area"], "Mochila")
        marker = struct.pack("<I", 17) + tag("Guid") + struct.pack("<Q", item["guid"])
        self.assertEqual(save.data.count(marker), 1)
        _, names, _, _, count, base, current, maximum = wb.book_data(
            save, idx, item["guid"]
        )
        self.assertEqual((len(names), count), (spells, spells))
        # All spells in the starter repertoire cost one page.
        self.assertEqual(
            [i(save.data, p) for p in (base, current, maximum)],
            [100 - spells, 100 - spells, 100],
        )

    def test_mixed_queue_export_backup_and_reopen(self):
        self.assertEqual(
            self.app.creation[self.ids["Spellbook"]][0], "Exp: grimório vazio"
        )
        for name in ("Spellbook", "ChainMail", "Spellbook"):
            self.queue(name)
        with patch("editor.filedialog.asksaveasfilename", return_value=str(self.dst)):
            self.app.export()
        self.dialogs.showerror.assert_not_called()
        source = self.app.s
        self.assertEqual(self.app.src.read_bytes(), source.raw)
        self.assertEqual(self.dst.with_suffix(".original.bak").read_bytes(), source.raw)
        out = Save(self.dst.read_bytes())
        self.assertEqual(out.name, self.dst.stem)
        self.assertEqual(out.coin_values, source.coin_values)
        self.assertEqual(a.hero_classes(out, 0), a.hero_classes(source, 0))
        self.assertEqual(a.repertoire_info(out, 0), a.repertoire_info(source, 0))
        for j in range(1, len(source.heroes)):
            _, _, x, y = a.hero_path(source, j)[-1]
            _, _, u, v = a.hero_path(out, j)[-1]
            self.assertEqual(out.data[u:v], source.data[x:y])
        for item in source.heroes[0]["items"]:
            self.assertEqual(
                record(source, 0, item["guid"]), record(out, 0, item["guid"])
            )
        before = {item["guid"] for item in source.heroes[0]["items"]}
        added = [it for it in out.heroes[0]["items"] if it["guid"] not in before]
        self.assertEqual(
            [it["name"] for it in added], ["Spellbook", "ChainMail", "Spellbook"]
        )
        self.assertEqual(len({it["guid"] for it in added}), 3)
        self.assertEqual(len({it["slot"] for it in added}), 3)
        for item in wb.books(out, 0):
            self.check_book(out, 0, item)

    def test_return_contract_after_removing_earlier_book(self):
        definition = self.ids["Spellbook"]
        raw, first, first_slot = create_item.add(self.app.s, 1, definition)
        raw, second, _ = create_item.add(Save(raw), 1, definition)
        self.app.s = Save(raw)
        self.app.removals = [(1, first)]
        source = Save(self.app.build_export({}, {}))
        self.assertEqual([it["guid"] for it in wb.books(source, 1)], [second])
        raw, new, slot = create_item.add(source, 1, definition)
        self.assertIsInstance(raw, bytes)
        self.assertIsInstance(slot, int)
        self.assertEqual(slot, first_slot)
        self.assertNotIn(new, (first, second))
        out = Save(raw)
        book, older = wb.books(out, 1)
        self.assertEqual((book["guid"], book["slot"]), (new, str(slot)))
        self.assertEqual(older["guid"], second)
        self.assertEqual(record(out, 1, second), record(source, 1, second))
        self.check_book(out, 1, book)

    def test_repertoire_and_catalog_keep_distinct_books(self):
        args = (0, "CastSpellWizard", "Rogue")
        self.app.extra.enqueue(rf.add_wizard_starter, args, "Wizard")
        starter = Save(self.app.build_export({}, {}))
        (original,) = wb.books(starter, 0)
        self.queue("Spellbook")
        out = Save(self.app.build_export({}, {}))
        old, empty = wb.books(out, 0)
        self.assertEqual(
            record(out, 0, old["guid"]), record(starter, 0, original["guid"])
        )
        self.check_book(out, 0, old, spells=6)
        self.check_book(out, 0, empty)
        self.assertEqual(rf.add_wizard_starter(out, *args).data, out.data)

    def test_full_backpack_preserves_queue_and_source(self):
        path, _, _ = path_to_slot(self.app.s, 0)
        slots = list(children(self.app.s.data, *path[-2][2:]))
        occupied = sum(t["area"] == "Mochila" for t in self.app.s.heroes[0]["items"])
        count = len(slots) - occupied + 1
        self.assertLessEqual(count, 20)
        for _ in range(count):
            self.queue("Spellbook")
        pending = self.app.pending_items.copy()
        with patch("editor.filedialog.asksaveasfilename") as choose:
            self.app.export()
        choose.assert_not_called()
        self.dialogs.showerror.assert_called_once()
        error = self.dialogs.showerror.call_args.args[1]
        self.assertIn(f"Item {count}/{count}", error)
        self.assertRegex(error, "Mochila cheia|Backpack full")
        self.assertEqual(self.app.pending_items, pending)
        self.assertEqual(self.app.src.read_bytes(), BASE.read_bytes())
        self.assertEqual(list(self.dst.parent.iterdir()), [self.app.src])


if __name__ == "__main__":
    unittest.main(verbosity=2)
