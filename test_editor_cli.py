"""Startup argument tests; no save or editor state is written."""

import contextlib
import io
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import editor
from test_support import path_argument

SAVE_PATH = path_argument()


class EditorCliTests(unittest.TestCase):
    def test_startup_without_arguments_leaves_manual_open_available(self):
        root = Mock()
        app = Mock()
        with (
            patch("editor.tk.Tk", return_value=root),
            patch("editor.App", return_value=app) as make_app,
        ):
            self.assertEqual(editor.main([]), 0)
        make_app.assert_called_once_with(root)
        app.open.assert_not_called()
        root.mainloop.assert_called_once_with()

    @unittest.skipUnless(SAVE_PATH is not None, "pass a local .sav path")
    def test_valid_save_path_is_opened_on_startup(self):
        root = Mock()
        app = Mock()
        with (
            patch("editor.tk.Tk", return_value=root),
            patch("editor.App", return_value=app),
        ):
            self.assertEqual(editor.main([str(SAVE_PATH)]), 0)
        app.open.assert_called_once_with(SAVE_PATH)
        root.mainloop.assert_called_once_with()

    def test_unknown_options_are_rejected_instead_of_treated_as_paths(self):
        for arguments in (["-v"], ["--unknown-option"]):
            with self.subTest(arguments=arguments):
                stderr = io.StringIO()
                with (
                    contextlib.redirect_stderr(stderr),
                    patch("editor.tk.Tk") as make_root,
                ):
                    with self.assertRaises(SystemExit) as raised:
                        editor.main(arguments)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("usage:", stderr.getvalue())
                make_root.assert_not_called()

    def test_nonexistent_or_non_save_positional_paths_are_rejected(self):
        for path in (Path("missing-editor-save.sav"), Path("not-a-save.txt")):
            with self.subTest(path=path):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as raised:
                        editor.main([str(path)])
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("error:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
