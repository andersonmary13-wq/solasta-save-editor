import os

os.environ["SOLASTA_LANG"] = "pt"
import sys
import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
from editor import App, Save
import advanced05 as a

p = Path(sys.argv[1])
root = tk.Tk()
app = App(root)
app.src = p
app.s = Save(p.read_bytes())
app.reset()
root.update()
x = app.extra
x.kind.current(4)
x.refresh()
n, g = next(
    (n, g) for n, g in a.prof_defs(app.s).items() if n not in a.features(app.s, 0)
)
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == n))
x.perform()
x.perform()
x.perform()
assert len(x.queue) == 1
assert x.tree.item(x.tree.selection()[0], "values")[1] == "Na fila"
# Existing entry is not added.
old = next(n for n in a.prof_defs(app.s) if n in a.features(app.s, 0))
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == old))
x.perform()
assert len(x.queue) == 1
x.kind.current(5)
x.refresh()
sk, sg = next(
    (n, g) for n, g in a.skill_defs(app.s).items() if n not in a.skills(app.s, 0)
)
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == sk))
x.perform()
x.perform()
assert len(x.queue) == 2
# Removing from queue updates state.
x.pending.selection_set(1)
x.unqueue()
assert len(x.queue) == 1
assert x.tree.item(x.tree.selection()[0], "values")[1] == "Disponível"
x.perform()
assert len(x.queue) == 2
x.enqueue(a.reputation, ("Arcaneum", 90), "Arcaneum 90")
x.enqueue(a.reputation, ("Arcaneum", 100), "Arcaneum 100")
assert len(x.queue) == 3
# Same prof for a different hero is a different operation if not already owned.
j = next(j for j in range(1, 4) if n not in a.features(app.s, j))
x.enqueue(a.add_prof, (j, n, g), "Other hero")
assert len(x.queue) == 4
# Simulate legacy queue duplicates, test defensive export.
x.queue.append(x.queue[0])
app.vars[0]["Experience"].set("2700")
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "duplicatas.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        app.export()
        assert not err.called, err.call_args
    c = Save(dst.read_bytes())
    assert a.features(c, 0)[n] == g
    assert a.features(c, j)[n] == g
    assert a.skills(c, 0)[sk] == sg
    assert a.factions(c)["Arcaneum"][0] == 100
    assert c.heroes[0]["attrs"]["Experience"]["value"] == 2700
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()
root.destroy()
print(
    "GUI: duplicatas, já possui, atualização da fila, remoção, personagens distintos, exportação combinada e backup OK"
)
