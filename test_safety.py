"""Fixture-free checks of save input and export safety."""

import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from editor_core import FormatError, Save, unpack


class SafetyTests(unittest.TestCase):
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
