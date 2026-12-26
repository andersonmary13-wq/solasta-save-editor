import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
from editor import App
from editor_core import Save
from unittest.mock import patch
from test_support import path_argument

p = path_argument(required=True)
r = tk.Tk()
a = App(r)
a.src = p
a.s = Save(p.read_bytes())
a.reset()
r.update()
assert len(a.tree.get_children()) == 67
a.filter.set("Javelin")
r.update()
assert len(a.tree.get_children()) == 2
print("GUI: inventário e filtro OK")
assert len(a.ability_controls) == 24 and all(
    int(float(w.cget("to"))) == 20 for w in a.ability_controls
)
a.vars[0]["Strength"].set("22")
a.notebook.select(3)
with patch("editor.messagebox.showerror") as err:
    a.export()
    assert (
        a.s.heroes[0]["name"] in err.call_args.args[1]
        and "Modo avançado" in err.call_args.args[1]
    )
    assert a.notebook.select() == str(a.character_tab)
print("GUI: bloqueio normal, mensagem contextual e retorno à aba OK")
a.advanced.set(True)
a.update_ability_limits()
assert all(int(float(w.cget("to"))) == 30 for w in a.ability_controls)
assert (
    Save(a.s.edit(a.collect_changes(), advanced=True)).heroes[0]["attrs"]["Strength"][
        "value"
    ]
    == 22
)
print("GUI: modo experimental e releitura binária de Força 22 OK")
a.advanced.set(False)
a.update_ability_limits()
assert a.vars[0]["Strength"].get() == "22"
try:
    a.collect_changes()
    raise AssertionError("Esperava bloqueio")
except ValueError:
    pass
a.reset()
assert a.vars[0]["Strength"].get() == "20" and all(
    int(float(w.cget("to"))) == 20 for w in a.ability_controls
)
print("GUI: retorno ao modo normal e restauração OK")
r.destroy()
