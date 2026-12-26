import os

os.environ["SOLASTA_LANG"] = "pt"
import tkinter as tk
from editor import App
from editor_core import Save
from catalog_ui import label, matches
from unittest.mock import patch
from test_support import path_argument

p = path_argument(required=True)
r = tk.Tk()
a = App(r)
a.src = p
a.s = Save(p.read_bytes())
a.reset()
r.update()
assert len(a.ct.get_children()) == 654
assert label("Longsword+2") == "Espada longa +2"
assert matches("PotionOfHealing", "pocao de cura", "Poções e consumíveis")
a.cat_query.set("espada longa")
r.update()
assert {a.catalog_items[g] for g in a.ct.get_children()} == {
    "Longsword",
    "Longsword+1",
    "Longsword+2",
}
print("Catálogo: 654 itens e busca em português sem acentos OK")
g = next(g for g, n in a.catalog_items.items() if n == "Longsword+2")
a.ct.selection_set(g)
a.catalog_select()
assert str(a.cat_add.cget("state")) == "disabled"
assert str(a.cat_create.cget("state")) == "normal"
assert "pode criar" in a.cat_detail.get()
print("Catálogo: criação de variante disponível OK")
a.cat_query.set("azagaia")
a.cat_category.set("Armas")
a.catalog_refresh()
g = next(g for g, n in a.catalog_items.items() if n == "Javelin")
a.ct.selection_set(g)
a.catalog_select()
assert str(a.cat_add.cget("state")) == "normal"
with patch("editor.simpledialog.askinteger", return_value=1):
    a.catalog_add()
assert sum(a.quantities.values()) > 0
assert sum(v for _, _, v in a.catalog_stacks(g)) == 6
check = Save(a.s.edit(quantities=a.quantities))
assert (
    sum(
        it["stack"]["value"]
        for it in check.heroes[0]["items"]
        if it["name"] == "Javelin"
    )
    == 6
)
print("Catálogo: acrescentar unidade e reler save OK")
a.ct.selection_set(g)
a.catalog_view()
assert a.notebook.select() == str(a.inventory_tab)
assert len(a.tree.get_children()) == 2
print("Catálogo: navegação ao inventário OK")
a.cat_hero.current(1)
a.catalog_refresh()
a.cat_available.set(True)
a.catalog_refresh()
assert all(a.catalog_room(g) or g in a.creation for g in a.ct.get_children())
assert all(key[0] == 0 for key in a.quantities)
print("Catálogo: seleção de herói e filtro de itens editáveis OK")
a.reset()
assert not a.quantities
print("Catálogo: restauração de alterações OK")
r.destroy()
