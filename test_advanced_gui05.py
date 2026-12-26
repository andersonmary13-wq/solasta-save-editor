import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
from editor import App, Save
import advanced05 as a
from test_support import path_argument

p = path_argument(required=True)
root = tk.Tk()
app = App(root)
app.src = p
app.s = Save(p.read_bytes())
app.reset()
root.update()
x = app.extra
assert len(app.creation) == len(app.catalog_items)
x.kind.current(0)
x.refresh()
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == "Arcaneum"))
with patch("advanced_ui05.simpledialog.askinteger", return_value=100):
    x.perform()
x.kind.current(1)
x.refresh()
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == 4))
x.perform()
assert app.vars[0]["Experience"].get() == "2700"
item = next(t for t in app.s.heroes[0]["items"] if t["area"] == "Mochila")
rid = next(r for r, (k, t) in app.row_items.items() if k == (0, item["guid"]))
app.tree.selection_set(rid)
with patch("editor.messagebox.askyesno", return_value=True):
    app.queue_removal()
app.cat_query.set("LoadedDice")
app.catalog_refresh()
g = next(g for g, n in app.catalog_items.items() if n == "LoadedDice")
app.ct.selection_set(g)
with patch("editor.messagebox.askyesno", return_value=True):
    app.queue_item()
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "v05.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        app.export()
        assert not err.called, err.call_args
    c = Save(dst.read_bytes())
    assert a.factions(c)["Arcaneum"][0] == 100
    assert c.heroes[0]["attrs"]["Experience"]["value"] == 2700
    assert not any(t["guid"] == item["guid"] for t in c.heroes[0]["items"])
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()
root.destroy()
print(
    "GUI: catálogo integral, XP, reputação, exclusão, inserção, exportação e backup OK"
)
