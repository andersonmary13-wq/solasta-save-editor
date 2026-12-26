import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
from editor import App, Save, ABILITIES
from test_support import path_argument

p = path_argument(required=True)
r = tk.Tk()
a = App(r)
a.src = p
a.s = Save(p.read_bytes())
a.reset()
r.update()
a.all30.invoke()
r.update()
assert a.advanced.get()
assert all(int(float(w.cget("to"))) == 30 for w in a.ability_controls)
assert all(a.vars[j][k].get() == "30" for j in a.vars for k in ABILITIES)
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "Todos 30.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        a.export()
        assert not err.called, err.call_args
    c = Save(dst.read_bytes())
    assert all(
        h["attrs"][k]["value"] == h["attrs"][k]["editable"] == 30
        for h in c.heroes
        for k in ABILITIES
    )
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()
a.fill(20)
assert all(a.vars[j][k].get() == "20" for j in a.vars for k in ABILITIES)
a.reset()
assert not a.advanced.get()
r.destroy()
print("GUI: botão 30, exportação, backup, botão 20 e reset OK")
