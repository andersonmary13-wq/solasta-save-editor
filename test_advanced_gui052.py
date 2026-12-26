import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
import tempfile
from pathlib import Path
from unittest.mock import patch
from editor import App, Save
import advanced05 as a
import racial_features as rf
from test_support import path_argument

p = path_argument(required=True)
root = tk.Tk()
root.withdraw()
app = App(root)
app.src = p
app.s = Save(p.read_bytes())
app.reset()
root.update()
x = app.extra
x.hero.current(2)
native_druid = a.features_for_tag(app.s, 2, "03ClassDruid1")
assert "ProficiencyDruidArmor" in native_druid
assert not a.editor_prof(app.s, 2)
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
assert not x.rows
x.query.set("raio de fogo")
assert len(x.rows) == 1
assert next(iter(x.rows.values()))[0] == "FireBolt"
x.tree.selection_set(next(iter(x.rows)))


def choose_bard(title, choices):
    return next(
        i for i, label in enumerate(choices) if label.startswith("CastSpellBard |")
    )


with (
    patch.object(x, "choose", side_effect=choose_bard),
    patch("advanced_ui05.messagebox.showerror") as error,
):
    x.perform()
    assert not error.called, error.call_args


def choose_missile(title, choices):
    if title == "Opções do repertório":
        return choices.index("Adicionar magia individual")
    assert title == "Selecionar magia"
    return choices.index("1 | Mísseis mágicos")


x.kind.current(10)
x.query.set("CastSpellBard")
x.tree.selection_set(next(iter(x.rows)))
with (
    patch.object(x, "choose", side_effect=choose_missile),
    patch("advanced_ui05.messagebox.showerror") as error,
):
    x.perform()
    assert not error.called, error.call_args
assert {
    args[3]
    for fn, args, _ in x.queue
    if fn == rf.add_class_spell and args[:3] == (0, "CastSpellBard", "Rogue")
} == {"FireBolt", "MagicMissile"}
x.query.set("")
x.kind.current(7)
x.refresh()
assert all("Compatibility" not in row[0] for row in x.rows.values())
n = len(x.rows)
x.show_internal.set(True)
x.refresh()
assert len(x.rows) >= n
x.kind.current(6)
x.refresh()
items = {it["guid"]: it for it in app.s.heroes[0]["items"]}
assert all(a.attunement_eligible(app.s, 0, items[row[0]]) for row in x.rows.values())
assert all(
    "Sintonizado:" in x.tree.item(r, "values")[1]
    or "Não sintonizado" in x.tree.item(r, "values")[1]
    for r in x.rows
)
with (
    patch("advanced_ui05.messagebox.askyesno", return_value=True),
    patch("advanced_ui05.messagebox.showinfo"),
):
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
    assert set(a.weapon_armor_prof_defs(app.s)) <= set(a.features(c, 2))
    assert a.features_for_tag(c, 2, "03ClassDruid1") == native_druid
    assert "ProficiencyDruidArmor" not in a.editor_prof(c, 2)
    assert "ProficiencyPaladinArmor" in a.editor_prof(c, 2)
    assert a.repertoire_info(c, 0) == [(0, "Rogue", "", "CastSpellBard")]
    repertoire = a.repertoires(c, 0)[0]
    assert (
        "FireBolt"
        in a.pairs(c, repertoire, "KnownCantripsCount", "SpellDefinition.")[0]
    )
    assert (
        "MagicMissile"
        in a.pairs(c, repertoire, "KnownSpellsCount", "SpellDefinition.")[0]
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
