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
for j, (query, n) in enumerate(
    [
        ("cinturão de gigante do fogo", "BeltOfGiantFire"),
        ("armadura de placas +2", "Plate+2"),
        ("anel de proteção +1", "RingProtection+1"),
        ("poção de cura superior", "PotionOfSuperiorHealing"),
        ("manual de exercícios físicos", "Manual_Of_Gainful_Exercise"),
    ]
):
    a.cat_hero.current(j % 4)
    a.cat_query.set(query)
    a.cat_available.set(True)
    a.catalog_refresh()
    g = next(g for g, v in a.catalog_items.items() if v == n)
    assert a.ct.exists(g)
    a.ct.selection_set(g)
    a.catalog_select()
    assert str(a.cat_create.cget("state")) == "normal"
    if "Manual" in n:
        with patch("editor.messagebox.askyesno", return_value=False):
            a.queue_item()
        assert len(a.pending_items) == j
    with patch("editor.messagebox.askyesno", return_value=True):
        a.queue_item()
assert len(a.pending_items) == 5
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "Teste v0.4.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        a.export()
        assert not err.called, err.call_args
    c = Save(dst.read_bytes())
    assert c.name == "Teste v0.4"
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()
    assert (
        sum(len(h["items"]) for h in c.heroes)
        == sum(len(h["items"]) for h in a.s.heroes) + 5
    )
print("GUI: busca PT, filtro, aviso de livro, cinco criações, exportação e backup OK")
r.destroy()
