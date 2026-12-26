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
x.choose = lambda title, choices: 0  # Add / learn through the current dialogs.
x.kind.current(4)
x.refresh()
n, g = next(
    (n, g)
    for n, g in a.weapon_armor_prof_defs(app.s).items()
    if n not in a.features(app.s, 0)
    and n not in a.armor_restrictions([n])
    and any(n not in a.features(app.s, i) for i in range(1, 4))
)
x.tree.selection_set(next(r for r, t in x.rows.items() if t[0] == n))
x.perform()
x.perform()
x.perform()
assert len(x.queue) == 1
assert x.tree.item(x.tree.selection()[0], "values")[1] == "Na fila"
# Existing entry is not added.
old = next(n for n in a.weapon_armor_prof_defs(app.s) if n in a.features(app.s, 0))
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
faction = "Arcaneum" if "Arcaneum" in a.factions(app.s) else "NeutralMonsters"
x.enqueue(a.reputation, (faction, 90), faction + " 90")
x.enqueue(a.reputation, (faction, 100), faction + " 100")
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
    assert a.factions(c)[faction][0] == 100
    assert c.heroes[0]["attrs"]["Experience"]["value"] == 2700
    assert dst.with_suffix(".original.bak").read_bytes() == p.read_bytes()


def spell_pair(name):
    return name, a.spell_definition(name)["guid"]


def check_spell_queue():
    # Construct the LM01 combination in memory so the same test also runs
    # with the clean laboratory fixture. Keep another class on the same hero.
    original = Save(p.read_bytes())
    cls = sorted(a.progression_classes(original, 0))[0]
    pact = (0, "CastSpellWarlock", cls)
    bard = (0, "CastSpellBard", cls)
    spell = spell_pair("ExpeditiousRetreat")
    trick = spell_pair("EldritchBlast")
    racial = spell_pair("FireBolt")
    seed = rf.add_class_spell(original, *pact, *spell)
    seed = rf.add_class_spell(seed, *pact, *trick)
    seed = rf.add_racial_spell(seed, 0, *racial)
    seed = rf.add_class_spell(seed, *bard, *spell)
    seed = rf.add_class_spell(seed, *bard, *trick)
    app.s = Save(seed.raw)
    app.reset()
    panel = app.extra
    rp = rf._class_spell_repertoire_index(app.s, *pact)
    rb = rf._class_spell_repertoire_index(app.s, *bard)
    rr = next(
        r
        for r, _, race, f in a.repertoire_info(app.s, 0)
        if race == "ElfHigh" and f == "CastSpellElfHigh"
    )

    def result():
        assert panel.pending.size() == len(panel.queue)
        return Save(app.build_export({}, {})).data

    for pair, fn, args in (
        (spell, rf.add_class_spell, (*pact, *spell)),
        (trick, a.add_spell, (0, rp, "KnownCantripsCount", *trick)),
    ):
        remove = (0, rp, *pair)
        panel.enqueue(rf.remove_spell, remove, "remover")
        assert result() == rf.remove_spell(seed, *remove).data
        panel.enqueue(fn, args, "restaurar")
        panel.enqueue(fn, args, "duplicada")
        assert result() == seed.data and not panel.queue
        panel.enqueue(rf.remove_spell, remove, "remover outra vez")
        assert result() == rf.remove_spell(seed, *remove).data
        panel.enqueue(fn, args, "restaurar outra vez")
        assert result() == seed.data and not panel.queue

    # A requested registration in another list is a real addition. A later
    # complete removal must supersede it even if a removal was already queued.
    panel.enqueue(rf.remove_spell, (0, rp, *spell), "remover conhecida")
    prepared = (0, rp, "PreparedSpellsCount", *spell)
    panel.enqueue(a.add_spell, prepared, "apenas preparada")
    removed = rf.remove_spell(seed, 0, rp, *spell)
    assert result() == a.add_spell(removed, *prepared).data
    panel.enqueue(rf.remove_spell, (0, rp, *spell), "remover também preparada")
    assert result() == removed.data
    panel.enqueue(rf.add_class_spell, (*pact, *spell), "restaurar conhecida")
    assert result() == seed.data and not panel.queue
    panel.enqueue(rf.remove_spell, (0, rr, *racial), "remover truque racial")
    panel.enqueue(rf.add_racial_spell, (0, *racial), "restaurar truque racial")
    assert result() == seed.data and not panel.queue

    # The later class changes index after the racial repertoire is dropped.
    # Re-adding its spell must leave the identically named pact removal alone.
    panel.enqueue(rf.remove_spell, (0, rr, *racial), "remover racial")
    panel.enqueue(rf.remove_spell, (0, rp, *spell), "remover bruxo")
    panel.enqueue(rf.remove_spell, (0, rb, *spell), "remover bardo")
    panel.enqueue(rf.add_class_spell, (*bard, *spell), "restaurar bardo")
    expected = rf.remove_spell(seed, 0, rp, *spell)
    expected = rf.remove_spell(expected, 0, rr, *racial)
    assert result() == expected.data and len(panel.queue) == 2
    panel.enqueue(rf.remove_spell, (0, rb, *spell), "remover bardo de novo")
    shifted = rf._class_spell_repertoire_index(expected, *bard)
    assert result() == rf.remove_spell(expected, 0, shifted, *spell).data
    assert app.s.data == seed.data and p.read_bytes() == original.raw


check_spell_queue()
root.destroy()
print(
    "GUI: duplicatas, restauração de magias e truques, reindexação, remoção, personagens distintos, exportação e backup OK"
)
