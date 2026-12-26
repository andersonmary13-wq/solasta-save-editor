"""Optional integration test, using a user-provided compatible save only."""

import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
import i18n
from editor import App, Save
import advanced05 as a
from test_support import path_argument


def main(path):
    i18n.set_language("en")
    root = tk.Tk()
    app = App(root)
    app.src = path
    app.s = Save(path.read_bytes())
    app.reset()
    root.update()
    assert app.notebook.tab(0, "text") == "Characters"
    assert app.notebook.tab(4, "text") == "Advanced / campaign"
    assert app.cat_category["values"][1] == "Weapons"
    app.cat_category.current(1)
    app.cat_query.set("Longsword")
    app.catalog_refresh()
    assert len(app.ct.get_children()) > 0
    app.vars[0]["Experience"].set("2700")
    app.coins[1].set("999")
    app.extra.enqueue(a.reputation, ("Arcaneum", 99), "Arcaneum: reputation 99")
    g = next(g for g, n in app.catalog_items.items() if n == "Longsword+2")
    app.pending_items.append((0, g))
    app.catalog_refresh()
    original = path.read_bytes()
    for index, tab in [(1, "Personagens"), (0, "Characters")]:
        app.lang_choice.current(index)
        app.switch_language()
        root.update()
        assert app.notebook.tab(0, "text") == tab
        assert app.vars[0]["Experience"].get() == "2700" and app.coins[1].get() == "999"
        assert (
            len(app.extra.queue) == 1
            and len(app.pending_items) == 1
            and app.cat_category.current() == 1
        )
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "preview.sav"
        with (
            patch("editor.messagebox.askyesno", return_value=True) as warnings,
            patch("editor.filedialog.asksaveasfilename", return_value=str(dest)),
            patch("editor.messagebox.showinfo"),
            patch("editor.messagebox.showerror") as err,
        ):
            app.export()
            assert not err.called, err.call_args
            assert warnings.call_count >= 2
        result = Save(dest.read_bytes())
        assert result.coin_values[1] == 999
        assert a.factions(result)["Arcaneum"][0] == 99
        assert dest.with_suffix(".original.bak").read_bytes() == original
        assert path.read_bytes() == original
    root.destroy()
    print(
        "EN/PT switch, state preservation, filters, warning, export and backup passed"
    )


if __name__ == "__main__":
    main(path_argument(required=True))
