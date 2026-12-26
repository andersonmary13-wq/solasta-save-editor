"""Fixture-free checks of save input and export safety."""

import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from editor_core import FormatError, Save, chunk, field, i, string_field, tag, unpack
from inventory import child, read_item, scalar_str
from permanent_catalogs import catalog
from wizard_spellbook import _spellbook_record


class SafetyTests(unittest.TestCase):
    def test_synthetic_spellbook_has_no_donor_data(self):
        for names, pages in (([], 100), (["Sunburst", "MagicMissile"], 91)):
            with self.subTest(names=names):
                record = _spellbook_record(7001, 7002, names)
                start, end = chunk(record, 0, "EquipedItem", len(record))
                self.assertEqual(end, len(record))
                item = read_item(record, 0, start, end, "0", "Mochila", 7002)
                self.assertEqual(item["type"], "RulesetItemSpellbook")
                self.assertEqual((item["guid"], item["bearer"]), (7001, 7002))
                self.assertEqual(
                    item["definition"], catalog("items")["Spellbook"]["guid"]
                )
                header = len(tag("EquipedItem")) + 8
                self.assertEqual(
                    string_field(record, header, start, "OwnerName")[2], ""
                )
                _, attributes, limit = child(record, start, end, "Attributes")
                value = attributes + len(tag("ItemSpellbookPages"))
                payload, _ = chunk(record, value, "Value", limit)
                header = value + len(tag("Value")) + 8
                for name in ("BaseValue", "CurrentValue"):
                    self.assertEqual(
                        i(record, field(record, header, payload, name, 4)), pages
                    )
                _, count, _ = child(record, start, end, "ScribedSpellsCount")
                self.assertEqual(i(record, count), len(names))
                for index, name in enumerate(sorted(names)):
                    key = f"Spell.{index}"
                    self.assertEqual(
                        scalar_str(record, *child(record, start, end, key)), name
                    )
                    self.assertEqual(
                        scalar_str(
                            record, *child(record, start, end, key + "StringGuid")
                        ),
                        catalog("spells")[name]["guid"],
                    )

    def test_invalid_spellbook_writes_rejected(self):
        with self.assertRaises(FormatError):
            _spellbook_record(1001, 1002, ["MagicMissile", "MagicMissile"])
        with self.assertRaises(FormatError):
            _spellbook_record(1001, 1002, list(catalog("spells")))

    def test_non_gzip_rejected(self):
        with self.assertRaises(FormatError):
            unpack(b"not a save")

    def test_truncated_gzip_rejected(self):
        with self.assertRaises((EOFError, OSError, FormatError)):
            unpack(gzip.compress(b"test data")[:-5])

    def test_decompression_limit(self):
        with patch("editor_core.LIMIT", 16):
            with self.assertRaises(FormatError):
                unpack(gzip.compress(b"x" * 17))

    def test_invalid_save_structure(self):
        with self.assertRaises(FormatError):
            Save(gzip.compress(b"invalid structure" * 10))

    def test_export_failure_preserves_source_and_backup(self):
        save = Save.__new__(Save)
        save.raw = b"original"
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "source.sav"
            dst = Path(directory) / "edited.sav"
            src.write_bytes(save.raw)
            original_open = Path.open

            def fail_destination(path, *args, **kwargs):
                if path == dst and args and args[0] == "xb":
                    raise OSError("simulated destination failure")
                return original_open(path, *args, **kwargs)

            with patch.object(Save, "edit", return_value=b"edited"):
                with patch.object(Path, "open", fail_destination):
                    with self.assertRaises(OSError):
                        save.export(src, dst)
            self.assertEqual(src.read_bytes(), b"original")
            self.assertEqual(dst.with_suffix(".original.bak").read_bytes(), b"original")
            self.assertFalse(dst.exists())

    def test_export_guards_and_backup(self):
        save = Save.__new__(Save)
        save.raw = b"original"
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "source.sav"
            dst = Path(directory) / "edited.sav"
            src.write_bytes(save.raw)
            with patch.object(Save, "edit", return_value=b"edited"):
                with self.assertRaises(FormatError):
                    save.export(src, src)
                with self.assertRaises(FormatError):
                    save.export(src, dst.with_suffix(".txt"))
                dst.write_bytes(b"existing")
                with self.assertRaises(FormatError):
                    save.export(src, dst)
                self.assertEqual(dst.read_bytes(), b"existing")
                dst.unlink()
                backup = dst.with_suffix(".original.bak")
                backup.write_bytes(b"existing backup")
                with self.assertRaises(FormatError):
                    save.export(src, dst)
                self.assertEqual(backup.read_bytes(), b"existing backup")
                backup.unlink()
                src.write_bytes(b"changed")
                with self.assertRaises(FormatError):
                    save.export(src, dst)
                src.write_bytes(save.raw)
                self.assertEqual(save.export(src, dst), backup)
                self.assertEqual(src.read_bytes(), b"original")
                self.assertEqual(backup.read_bytes(), b"original")
                self.assertEqual(dst.read_bytes(), b"edited")


if __name__ == "__main__":
    unittest.main(verbosity=2)
