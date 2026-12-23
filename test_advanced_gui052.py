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
x.hero.current(2)
x.kind.current(5)
x.refresh()
with (
    patch("advanced_ui05.messagebox.askyesno", return_value=True),
    patch("advanced_ui05.messagebox.showinfo"),
):
    x.bulk(5)
    x.bulk(4)
    n = len(x.queue)
    x.bulk(5)
    x.bulk(4)
    assert len(x.queue) == n
assert n > 0
x.hero.current(0)
x.kind.current(3)
x.query.set("misseis magicos")
x.refresh()
assert len(x.rows) == 1
x.tree.selection_set(next(iter(x.rows)))
x.perform()
assert any(
    fn == a.add_spell and args[2] == "PreparedSpellsCount" for fn, args, d in x.queue
)
x.query.set("")
x.kind.current(7)
x.refresh()
assert all("Compatibility" not in row[0] for row in x.rows.values())
n = len(x.rows)
x.show_internal.set(True)
x.refresh()
assert len(x.rows) > n
x.kind.current(6)
x.refresh()
items = {it["guid"]: it for it in app.s.heroes[0]["items"]}
assert all(a.attunement_eligible(app.s, 0, items[row[0]]) for row in x.rows.values())
assert all(
    "Sintonizado:" in x.tree.item(r, "values")[1]
    or "Não sintonizado" in x.tree.item(r, "values")[1]
    for r in x.rows
)
with patch("advanced_ui05.messagebox.askyesno", return_value=True):
    x.clean_attunements()
with tempfile.TemporaryDirectory() as d:
    dst = Path(d) / "teste052.sav"
    with (
        patch("editor.messagebox.askyesno", return_value=True),
        patch("editor.filedialog.asksaveasfilename", return_value=str(dst)),
        patch("editor.messagebox.showinfo"),
        patch("editor.messagebox.showerror") as err,
    ):
        app.export()
        assert not err.called, err.call_args
    c = Save(dst.read_bytes())
    assert a.skills(c, 2) == a.skill_defs(app.s)
    assert set(a.prof_defs(app.s)) <= set(a.features(c, 2))
    assert (
        "MagicMissile"
        in a.pairs(
            c, a.repertoires(c, 0)[0], "PreparedSpellsCount", "SpellDefinition."
        )[0]
    )
    assert (
        a.attuned_owner(
            c,
            0,
            next(it["guid"] for it in c.heroes[0]["items"] if it["name"] == "Backpack"),
        )
        == ""
    )
    assert c.coin_values == app.s.coin_values
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()
root.destroy()
print(
    "GUI v0.5.2: lotes, duplicatas, busca traduzida, repertório, missões, sintonização, exportação e backup OK"
)
