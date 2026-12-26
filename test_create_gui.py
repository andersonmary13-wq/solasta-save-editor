import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
from editor import App, Save
from test_support import path_argument

p = path_argument(required=True)
r = tk.Tk()
a = App(r)
a.src = p
a.s = Save(p.read_bytes())
a.reset()
r.update()
a.cat_query.set("espada longa +2")
r.update()
g = next(g for g, n in a.catalog_items.items() if n == "Longsword+2")
a.ct.selection_set(g)
a.catalog_select()
assert str(a.cat_create.cget("state")) == "normal"
a.queue_item()
a.cat_hero.current(1)
a.catalog_refresh()
a.ct.selection_set(g)
a.queue_item()
assert a.pending_items == [(0, g), (1, g)]
a.coins[1].set("99")
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / ("T" * a.s.name_len + ".sav")
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        a.export()
        assert not err.called, err.call_args
    check = Save(dst.read_bytes())
    assert check.coin_values[1] == 99
    assert dst.with_suffix(".original.bak").read_bytes() == a.s.raw
    assert len(check.heroes[0]["items"]) == len(a.s.heroes[0]["items"]) + 1
    assert len(check.heroes[1]["items"]) == len(a.s.heroes[1]["items"]) + 1
print("GUI: busca, fila de dois heróis, exportação conjunta, backup e releitura OK")
a.reset()
assert not a.pending_items
r.destroy()
