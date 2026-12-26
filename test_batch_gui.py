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
g = next(g for g, n in a.catalog_items.items() if n == "Longsword+2")
for j in range(20):
    a.cat_hero.current(j % 4)
    a.catalog_refresh()
    a.ct.selection_set(g)
    a.queue_item()
assert len(a.pending_items) == 20
it = next(
    t
    for t in a.s.heroes[0]["items"]
    if t["name"] == "PotionRemedy" and t["stack"]["editable"]
)
a.quantities[(0, it["guid"])] = 18
a.coins[1].set("99")
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "ITENS ADD.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        a.export()
        assert not err.called, err.call_args
    s = Save(dst.read_bytes())
    assert s.name == "ITENS ADD"
    assert s.coin_values[1] == 99
    assert (
        next(t for t in s.heroes[0]["items"] if t["guid"] == it["guid"])["stack"][
            "value"
        ]
        == 18
    )
    assert [len(h["items"]) for h in s.heroes] == [
        len(h["items"]) + 5 for h in a.s.heroes
    ]
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes() == a.s.raw
print("GUI: lote de 20 itens, alteração de quantidade, ouro, exportação e backup OK")
r.destroy()
