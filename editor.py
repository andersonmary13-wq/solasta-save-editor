"""Interface local, sem dependências externas."""

import argparse
from i18n import tr, tr_values, tr_filetypes, set_language, risk_warning
import i18n
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from editor_core import Save, ABILITIES, FIELDS
from compare import compare
from inventory import catalog
from create_item import options as creation_options, add as create_equipment
from catalog_ui import label as friendly, category, CATEGORIES, matches

VERSION = "v1.0.0"

LABELS = dict(
    zip(
        FIELDS,
        (
            "Força",
            "Destreza",
            "Constituição",
            "Inteligência",
            "Sabedoria",
            "Carisma",
            "Experiência (XP)",
        ),
    )
)
COINS = [
    "Platina (validada)",
    "Ouro (validado)",
    "Campo 3 (oculto; somente leitura)",
    "Prata (validada)",
    "Cobre (validado)",
]
DEFAULT = (
    Path.home() / "AppData" / "LocalLow" / "Tactical Adventures" / "Solasta" / "Saves"
)
NAMES = {
    "Javelin": "Azagaia",
    "Arrow": "Flecha",
    "Bolt": "Virote",
    "PotionOfHealing": "Poção de cura",
    "PotionRemedy": "Poção de remédio",
    "Candle": "Vela",
    "Torch": "Tocha",
    "Food_Ration": "Ração",
    "ScrollRevivify": "Pergaminho de revivificar",
}


def display(name):
    return f"{friendly(name)} ({name})" if friendly(name) != name else name


class App:
    def __init__(self, root):
        self.root = root
        root.title(f"Solasta Save Editor {VERSION}")
        root.geometry("1120x770")
        root.minsize(920, 660)
        self.s = None
        self.src = None
        self.advanced = tk.BooleanVar(value=False)
        self.natural_cap = tk.BooleanVar(value=False)
        self.quantities = {}
        self.ability_controls = []
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Head.TLabel", font=("Segoe UI", 19, "bold"))
        style.configure("TButton", padding=6)
        style.configure("TNotebook.Tab", padding=(12, 7))
        main = ttk.Frame(root, padding=16)
        main.pack(fill="both", expand=True)
        self.main = main
        language = ttk.Frame(main)
        language.pack(fill="x")
        ttk.Label(language, text=tr("Idioma")).pack(side="left")
        self.lang_choice = ttk.Combobox(
            language,
            values=("English", "Português (Brasil)"),
            state="readonly",
            width=20,
        )
        self.lang_choice.current(0 if i18n.LANG == "en" else 1)
        self.lang_choice.pack(side="left", padx=6)
        self.lang_choice.bind("<<ComboboxSelected>>", self.switch_language)
        ttk.Label(
            main, text=f"SOLASTA  /  SAVE EDITOR  {VERSION}", style="Head.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            main,
            text=tr("Crown of the Magister • local • sem mods • edição experimental"),
        ).pack(anchor="w")
        bar = ttk.Frame(main)
        bar.pack(fill="x", pady=10)
        ttk.Button(bar, text=tr("Abrir save"), command=self.open).pack(side="left")
        self.buttons = []
        for label, cmd in [
            ("Restaurar tela", self.reset),
            ("Comparar saves", self.compare),
            ("Exportar novo save + backup", self.export),
        ]:
            btn = ttk.Button(bar, text=tr(label), command=cmd, state="disabled")
            btn.pack(side="right" if "Exportar" in label else "left", padx=4)
            self.buttons.append(btn)
        self.info = tk.StringVar(value=tr("Escolha um arquivo .sav."))
        ttk.Label(main, textvariable=self.info, wraplength=1000).pack(anchor="w")
        self.body = ttk.Frame(main)
        self.body.pack(fill="both", expand=True, pady=8)
        self.status = tk.StringVar(value=tr("O editor mantém o arquivo original."))
        ttk.Label(main, textvariable=self.status, wraplength=1000).pack(anchor="w")
        ttk.Label(
            main,
            text=tr(
                "O modo avançado permite editar atributos até 30. O limite natural de 40 é opcional."
            ),
            wraplength=1050,
        ).pack(anchor="w")
        ttk.Label(
            main, text=risk_warning(), wraplength=1050, foreground="#993300"
        ).pack(anchor="w", pady=(3, 0))

    def switch_language(self, event=None):
        lang = ("en", "pt")[self.lang_choice.current()]
        if lang == i18n.LANG:
            return
        # Rebuild only the presentation, preserving all staged edits and the source bytes.
        source, save = self.src, self.s
        if save is not None:
            state = dict(
                natural_cap=self.natural_cap.get(),
                advanced=self.advanced.get(),
                values={
                    j: {k: v.get() for k, v in vs.items()}
                    for j, vs in self.vars.items()
                },
                heals={j: v.get() for j, v in self.heals.items()},
                coins={j: v.get() for j, v in self.coins.items()},
                quantities=dict(self.quantities),
                items=list(self.pending_items),
                removals=list(self.removals),
                queue=list(self.extra.queue),
                donors=list(self.extra.donors),
                tab=self.notebook.index(self.notebook.select()),
                hero=self.extra.hero.current(),
                kind=self.extra.kind.current(),
                internal=self.extra.show_internal.get(),
                auto=self.extra.auto_spell.get(),
                cat_hero=self.cat_hero.current(),
                cat_category=self.cat_category.current(),
                cat_query=self.cat_query.get(),
                cat_available=self.cat_available.get(),
                filter=self.filter.get(),
                advanced_query=self.extra.query.get(),
            )
        self.main.destroy()
        set_language(lang)
        self.__init__(self.root)
        if save is not None:
            self.src, self.s = source, save
            self.reset()
            self.advanced.set(state["advanced"])
            self.natural_cap.set(state["natural_cap"])
            self.update_ability_limits()
            for j, vs in state["values"].items():
                for k, v in vs.items():
                    self.vars[j][k].set(v)
            for j, v in state["heals"].items():
                self.heals[j].set(v)
            for j, v in state["coins"].items():
                self.coins[j].set(v)
            self.quantities = state["quantities"]
            self.pending_items = state["items"]
            self.removals = state["removals"]
            self.extra.queue = state["queue"]
            self.extra.donors = state["donors"]
            for _, _, desc in self.extra.queue:
                self.extra.pending.insert("end", tr(desc))
            self.extra.hero.current(state["hero"])
            self.extra.kind.current(state["kind"])
            self.extra.show_internal.set(state["internal"])
            self.extra.auto_spell.set(state["auto"])
            self.extra.query.set(state["advanced_query"])
            self.extra.refresh()
            self.cat_hero.current(state["cat_hero"])
            self.cat_category.current(state["cat_category"])
            self.cat_query.set(state["cat_query"])
            self.cat_available.set(state["cat_available"])
            self.catalog_refresh()
            self.filter.set(state["filter"])
            self.inventory_refresh()
            self.queue_label.set(tr(f"Itens pendentes: {len(self.pending_items)}"))
            self.notebook.select(state["tab"])
            [b.config(state="normal") for b in self.buttons]
            self.status.set(
                "Language changed. Pending edits preserved."
                if lang == "en"
                else "Idioma alterado. Alterações pendentes preservadas."
            )

    def open(self, path=None):
        p = path
        if p is None:
            p = filedialog.askopenfilename(
                initialdir=str(DEFAULT if DEFAULT.is_dir() else Path.home()),
                filetypes=tr_filetypes([("Save Solasta", "*.sav")]),
            )
        if not p:
            return
        try:
            s = Save(Path(p).read_bytes())
        except Exception as e:
            messagebox.showerror(tr("Falha ao abrir"), tr(str(e)))
            return
        self.s = s
        self.src = Path(p)
        self.reset()
        [b.config(state="normal") for b in self.buttons]
        self.status.set(tr("Save lido. Nenhum arquivo foi alterado."))

    def reset(self):
        self.advanced.set(False)
        self.natural_cap.set(False)
        self.quantities = {}
        self.pending_items = []
        self.removals = []
        self.draw()

    def draw(self):
        for w in self.body.winfo_children():
            w.destroy()
        s = self.s
        self.vars = {}
        self.heals = {}
        self.coins = {}
        self.ability_controls = []
        self.info.set(
            tr(f"{self.src.name}  |  {len(s.heroes)} heróis  |  {s.location}")
        )
        nb = ttk.Notebook(self.body)
        self.notebook = nb
        nb.pack(fill="both", expand=True)
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text=tr("Personagens"))
        self.character_tab = f
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Checkbutton(
            top,
            text=tr("Modo avançado: até 30"),
            variable=self.advanced,
            command=self.update_ability_limits,
        ).pack(side="left")
        self.all30 = ttk.Button(
            top, text=tr("Todos os atributos em 30"), command=lambda: self.fill(30)
        )
        self.all30.pack(side="right")
        ttk.Button(
            top, text=tr("Todos os atributos em 20"), command=lambda: self.fill(20)
        ).pack(side="right", padx=5)
        ttk.Button(
            top,
            text=tr("Restaurar todos os PV"),
            command=lambda: [v.set(True) for v in self.heals.values()],
        ).pack(side="right", padx=5)
        ttk.Checkbutton(
            f,
            text=tr("Limite natural de 40 para todos os heróis (experimental)"),
            variable=self.natural_cap,
            command=self.enable_natural_cap,
        ).pack(anchor="w")
        grid = ttk.Frame(f)
        grid.pack(fill="x", pady=14)
        ttk.Label(grid, text=tr("Campo")).grid(row=0, column=0, sticky="w")
        for idx, h in enumerate(s.heroes):
            c = idx + 1
            grid.columnconfigure(c, weight=1)
            self.vars[idx] = {}
            ttk.Label(grid, text=tr(h["name"]), font=("Segoe UI", 10, "bold")).grid(
                row=0, column=c, padx=3
            )
            ttk.Label(
                grid,
                text=tr(
                    f'Nível {h["level"]} | PV {h["hp"]}/{h["attrs"]["HitPoints"]["value"]}'
                ),
            ).grid(row=1, column=c)
            for j, k in enumerate(FIELDS, 2):
                a = h["attrs"][k]
                v = tk.StringVar(value=str(a["value"]))
                self.vars[idx][k] = v
                spin = ttk.Spinbox(
                    grid,
                    from_=1 if k in ABILITIES else 0,
                    to=20 if k in ABILITIES else a["max"],
                    textvariable=v,
                    width=10,
                )
                spin.grid(row=j, column=c, pady=5)
                if k in ABILITIES:
                    self.ability_controls.append(spin)
            self.heals[idx] = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                grid, text=tr("Restaurar PV"), variable=self.heals[idx]
            ).grid(row=9, column=c)
        for j, k in enumerate(FIELDS, 2):
            ttk.Label(grid, text=tr(LABELS[k])).grid(
                row=j, column=0, sticky="w", padx=4
            )
        self.limit_text = tk.StringVar()
        ttk.Label(f, textvariable=self.limit_text, wraplength=900).pack(anchor="w")
        self.update_ability_limits()
        ttk.Label(
            f,
            text=tr(
                "XP permite subir de nível no jogo. Exporte a cura de heróis vivos e as mudanças de atributos separadamente.\nO modo avançado preserva os bônus de manuais. Equipamentos podem mudar o valor exibido no jogo."
            ),
            wraplength=900,
        ).pack(anchor="w")
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text=tr("Tesouro"))
        for j, label in enumerate(COINS):
            ttk.Label(f, text=tr(label)).grid(
                row=j, column=0, sticky="w", padx=6, pady=8
            )
            v = tk.StringVar(value=str(s.coin_values[j]))
            self.coins[j] = v
            ttk.Spinbox(
                f,
                from_=0,
                to=1000000,
                textvariable=v,
                width=16,
                state="disabled" if j == 2 else "normal",
            ).grid(row=j, column=1, padx=6)
        ttk.Label(
            f,
            text=tr(
                "Você pode editar ouro, platina, prata e cobre. O campo 3 não corresponde a uma moeda visível."
            ),
            wraplength=800,
        ).grid(row=6, column=0, columnspan=2, sticky="w")
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text=tr("Inventário"))
        self.inventory_tab = f
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        self.filter = tk.StringVar()
        ttk.Label(bar, text=tr("Buscar:")).pack(side="left")
        ent = ttk.Entry(bar, textvariable=self.filter, width=30)
        ent.pack(side="left", padx=5)
        self.filter.trace_add("write", lambda *_: self.inventory_refresh())
        ttk.Button(
            bar, text=tr("Excluir / desfazer exclusão"), command=self.queue_removal
        ).pack(side="right", padx=4)
        ttk.Button(bar, text=tr("Alterar quantidade"), command=self.change_qty).pack(
            side="right"
        )
        ttk.Button(
            bar,
            text=tr("Preencher pilha selecionada"),
            command=lambda: self.change_qty(True),
        ).pack(side="right", padx=4)
        self.tree = ttk.Treeview(
            f,
            columns=("hero", "area", "name", "qty", "max", "status"),
            show="headings",
            selectmode="browse",
        )
        scroll = ttk.Scrollbar(f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        for k, label, width in [
            ("hero", "Herói", 105),
            ("area", "Local / slot", 155),
            ("name", "Item (nome interno)", 300),
            ("qty", "Qtd.", 55),
            ("max", "Limite", 55),
            ("status", "Edição", 100),
        ]:
            self.tree.heading(k, text=tr(label))
            self.tree.column(k, width=width, anchor="w", stretch=k == "name")
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, pady=6)
        self.tree.bind("<Double-1>", lambda e: self.change_qty())
        self.inventory_refresh()
        ttk.Label(
            f,
            text=tr(
                "Excluir remove a instância inteira. Prefira desequipar antes; itens de missão podem bloquear a campanha."
            ),
        ).pack(anchor="w")
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text=tr("Catálogo / itens"))
        self.catalog_tab = f
        self.draw_catalog(f)
        from advanced_ui05 import AdvancedPanel

        f = ttk.Frame(nb, padding=12)
        nb.add(f, text=tr("Avançado / campanha"))
        self.extra = AdvancedPanel(self, f)

    def draw_catalog(self, f):
        self.catalog_items = catalog(self.s.data)
        self.creation = creation_options(self.s, expanded=True, full=True)
        ttk.Label(
            f,
            text=tr(
                "1. Escolha o personagem  •  2. Encontre o item  •  3. Adicione o item e exporte o save"
            ),
            font=("Segoe UI", 11, "bold"),
            wraplength=920,
        ).pack(anchor="w")
        ttk.Label(
            f,
            text=tr(
                "Itens criados com um modelo genérico podem perder cargas ou efeitos especiais."
            ),
            wraplength=920,
        ).pack(anchor="w", pady=(3, 8))
        b = ttk.Frame(f)
        b.pack(fill="x")
        ttk.Label(b, text=tr("Personagem:")).pack(side="left")
        self.cat_hero = ttk.Combobox(
            b, values=[h["name"] for h in self.s.heroes], state="readonly", width=24
        )
        self.cat_hero.current(0)
        self.cat_hero.pack(side="left", padx=5)
        ttk.Label(b, text=tr("Categoria:")).pack(side="left")
        self.cat_category = ttk.Combobox(
            b, values=tr_values(CATEGORIES), state="readonly", width=25
        )
        self.cat_category.current(0)
        self.cat_category.pack(side="left", padx=5)
        b = ttk.Frame(f)
        b.pack(fill="x", pady=5)
        self.cat_query = tk.StringVar()
        ttk.Label(b, text=tr("Pesquisar:")).pack(side="left")
        ttk.Entry(b, textvariable=self.cat_query, width=32).pack(side="left", padx=5)
        self.cat_available = tk.BooleanVar()
        ttk.Checkbutton(
            b,
            text=tr("Só itens disponíveis"),
            variable=self.cat_available,
            command=self.catalog_refresh,
        ).pack(side="left")
        self.cat_count = tk.StringVar()
        ttk.Label(b, textvariable=self.cat_count).pack(side="right")
        listing = ttk.Frame(f)
        listing.pack(fill="both", expand=True)
        self.ct = ttk.Treeview(
            listing,
            columns=("name", "category", "status"),
            show="headings",
            selectmode="browse",
            height=9,
        )
        sc = ttk.Scrollbar(listing, orient="vertical", command=self.ct.yview)
        self.ct.configure(yscrollcommand=sc.set)
        for k, label, w in [
            ("name", "Item (tradução quando disponível)", 400),
            ("category", "Categoria", 175),
            ("status", "Disponibilidade", 225),
        ]:
            self.ct.heading(k, text=tr(label))
            self.ct.column(k, width=w, anchor="w", stretch=k == "name")
        sc.pack(side="right", fill="y")
        self.ct.pack(fill="both", expand=True)
        self.cat_detail = tk.StringVar(value=tr("Selecione um item."))
        ttk.Label(f, textvariable=self.cat_detail, wraplength=930).pack(
            anchor="w", pady=5
        )
        b = ttk.Frame(f)
        b.pack(fill="x")
        self.cat_add = ttk.Button(
            b, text=tr("Adicionar unidades"), command=self.catalog_add, state="disabled"
        )
        self.cat_add.pack(side="left")
        self.cat_create = ttk.Button(
            b, text=tr("Adicionar item novo"), command=self.queue_item, state="disabled"
        )
        self.cat_create.pack(side="left", padx=5)
        self.cat_view = ttk.Button(
            b, text=tr("Ver no inventário"), command=self.catalog_view, state="disabled"
        )
        self.cat_view.pack(side="left", padx=5)
        ttk.Button(
            b, text=tr("Exportar lista técnica (opcional)"), command=self.catalog_export
        ).pack(side="right")
        q = ttk.Frame(f)
        q.pack(fill="x", pady=(6, 0))
        self.queue_label = tk.StringVar(value=tr("Itens pendentes: 0"))
        ttk.Label(q, textvariable=self.queue_label).pack(side="left")
        ttk.Button(q, text=tr("Ver / remover pendentes"), command=self.show_queue).pack(
            side="right"
        )
        self.ct.bind("<<TreeviewSelect>>", self.catalog_select)
        self.cat_hero.bind("<<ComboboxSelected>>", self.catalog_refresh)
        self.cat_category.bind("<<ComboboxSelected>>", self.catalog_refresh)
        self.cat_query.trace_add("write", self.catalog_refresh)
        self.catalog_refresh()

    def queue_item(self):
        sel = self.ct.selection()
        if not sel or sel[0] not in self.creation:
            return
        idx = self.cat_hero.current()
        guid = sel[0]
        if len(self.pending_items) >= 20:
            messagebox.showwarning(tr("Limite"), tr("Exporte até 20 itens por vez."))
            return
        experimental = self.creation[guid][0].casefold()
        if any(
            marker in experimental for marker in ("hipótese", "hypothesis")
        ) and not messagebox.askyesno(
            tr("Modelo experimental"),
            tr(
                "O item pode não funcionar ou impedir que o save abra. Adicionar mesmo assim?"
            ),
            parent=self.root,
        ):
            return
        self.pending_items.append((idx, guid))
        self.queue_label.set(tr(f"Itens pendentes: {len(self.pending_items)}"))
        self.status.set(
            tr(
                f'{friendly(self.catalog_items[guid])} → {self.s.heroes[idx]["name"]}. Exporte novo save para aplicar.'
            )
        )

    def show_queue(self):
        w = tk.Toplevel(self.root)
        w.title(tr("Itens pendentes"))
        w.geometry("600x350")
        ls = tk.Listbox(w)
        ls.pack(fill="both", expand=True, padx=10, pady=10)

        def refresh():
            ls.delete(0, "end")
            for idx, g in self.pending_items:
                ls.insert(
                    "end",
                    tr(
                        f'{self.s.heroes[idx]["name"]} — {friendly(self.catalog_items[g])}'
                    ),
                )
            self.queue_label.set(tr(f"Itens pendentes: {len(self.pending_items)}"))

        def remove():
            for j in reversed(ls.curselection()):
                self.pending_items.pop(j)
            refresh()

        ttk.Button(w, text=tr("Remover selecionado"), command=remove).pack(pady=5)
        refresh()

    def build_export(self, changes, opts, new_name=None):
        result = self.s.edit(changes, new_name=new_name, **opts)
        from advanced05 import remove_item

        for idx, guid in self.removals:
            result = remove_item(Save(result), idx, guid).raw
        import advanced05 as profiles
        import racial_features as rf
        from repertoire_removal import remove_editor_repertoire, repertoire_key

        # Resolve references before deleting class repertoires. A previous edit
        # can also have removed an empty racial record and shifted list indices.
        queue = sorted(
            self.extra.queue, key=lambda op: op[0] == remove_editor_repertoire
        )
        for fn, args, desc in queue:
            try:
                current = Save(result)
                if fn in (rf.remove_spell, profiles.add_spell):
                    hero, index = args[:2]
                    key = repertoire_key(self.s, hero, index)
                    matches = [
                        r
                        for r, _, _, _ in profiles.repertoire_info(current, hero)
                        if repertoire_key(current, hero, r) == key
                    ]
                    if len(matches) != 1:
                        raise ValueError(
                            tr("Repertório ausente ou ambíguo. Confira a fila.")
                        )
                    args = (hero, matches[0], *args[2:])
                result = fn(current, *args).raw
            except Exception as e:
                raise ValueError(f"{desc}: {e}") from e
        # Validate the final racial state, allowing remove-then-add replacements.
        for pos, (idx, guid) in enumerate(self.pending_items, 1):
            try:
                result, _, _ = create_equipment(
                    Save(result), idx, guid, expanded=True, full=True
                )
            except Exception as e:
                raise ValueError(
                    f'Item {pos}/{len(self.pending_items)}: {friendly(self.catalog_items[guid])} — {self.s.heroes[idx]["name"]}\n{e}\nNenhum save exportado. A fila foi preservada.'
                ) from e
        return result

    def catalog_stacks(self, guid):
        idx = self.cat_hero.current()
        out = []
        for it in self.s.heroes[idx]["items"]:
            if it["definition"] != guid or (idx, it["guid"]) in self.removals:
                continue
            a = it["stack"]
            key = (idx, it["guid"])
            value = self.quantities.get(key, a["value"] if a else 1)
            out.append((key, it, value))
        return out

    def catalog_room(self, guid):
        return [
            (key, it, v)
            for key, it, v in self.catalog_stacks(guid)
            if it["stack"] and it["stack"]["editable"] and v < it["stack"]["max"]
        ]

    def catalog_refresh(self, *_):
        sel = self.ct.selection()
        old = sel[0] if sel else None
        self.ct.delete(*self.ct.get_children())
        count = 0
        for guid, name in sorted(
            self.catalog_items.items(), key=lambda x: friendly(x[1]).casefold()
        ):
            if not matches(
                name, self.cat_query.get(), CATEGORIES[self.cat_category.current()]
            ):
                continue
            self.catalog_stacks(guid)
            room = self.catalog_room(guid)
            if self.cat_available.get() and not room and guid not in self.creation:
                continue
            status = (
                ("Aumentar / criar" if room else self.creation[guid][0])
                if guid in self.creation
                else "Pode aumentar" if room else "Somente consulta"
            )
            self.ct.insert(
                "",
                "end",
                iid=guid,
                values=tr_values((friendly(name), category(name), status)),
            )
            count += 1
        self.cat_count.set(tr(f"{count} itens"))
        if old and self.ct.exists(old):
            self.ct.selection_set(old)
        self.catalog_select()

    def catalog_select(self, *_):
        sel = self.ct.selection()
        guid = sel[0] if sel else None
        owned = self.catalog_stacks(guid) if guid else []
        room = self.catalog_room(guid) if guid else []
        self.cat_add.configure(state="normal" if room else "disabled")
        self.cat_view.configure(state="normal" if owned else "disabled")
        self.cat_create.configure(
            state="normal" if guid in self.creation else "disabled"
        )
        if not guid:
            self.cat_detail.set(tr("Selecione um item."))
            return
        name = self.catalog_items[guid]
        if room:
            msg = f'{friendly(name)}: {sum(v for _,_,v in owned)} no personagem. Espaço para mais {sum(it["stack"]["max"]-v for _,it,v in room)} nas pilhas atuais.'
        elif guid in self.creation:
            msg = f"{friendly(name)}: pode criar 1 unidade na mochila ({tr(self.creation[guid][0])}). Exporte uma cópia e teste no jogo."
        elif owned:
            msg = f"{friendly(name)}: já pertence ao personagem. Nenhuma pilha editável com espaço livre."
        else:
            msg = f"{friendly(name)}: o personagem não possui este item. Sem modelo compatível para criar nesta versão."
        self.cat_detail.set(tr(msg))

    def catalog_add(self):
        sel = self.ct.selection()
        guid = sel[0] if sel else None
        room = self.catalog_room(guid) if guid else []
        if not room:
            return
        capacity = sum(it["stack"]["max"] - v for _, it, v in room)
        n = simpledialog.askinteger(
            tr("Adicionar unidades"),
            tr(
                f"{friendly(self.catalog_items[guid])} → {self.cat_hero.get()}\nQuantas unidades deseja acrescentar? (1 a {capacity})"
            ),
            initialvalue=capacity,
            minvalue=1,
            maxvalue=capacity,
            parent=self.root,
        )
        if n is None:
            return
        self.add_units(guid, n)
        self.status.set(tr("Quantidade preparada. Exporte um novo save para aplicar."))

    def add_units(self, guid, n):
        room = self.catalog_room(guid)
        capacity = sum(it["stack"]["max"] - v for _, it, v in room)
        if type(n) is not int or not 1 <= n <= capacity:
            raise ValueError("Quantidade excede o espaço nas pilhas existentes.")
        for key, it, v in room:
            k = min(n, it["stack"]["max"] - v)
            self.quantities[key] = v + k
            n -= k
            if not n:
                break
        self.inventory_refresh()
        self.catalog_refresh()

    def catalog_view(self):
        sel = self.ct.selection()
        if not sel:
            return
        self.filter.set(self.cat_hero.get() + " " + self.catalog_items[sel[0]])
        self.notebook.select(self.inventory_tab)

    def catalog_export(self):
        owned = {it["definition"] for h in self.s.heroes for it in h["items"]}
        self.save_report(
            "\n".join(
                f'{name} | {guid} | {tr("no grupo" if guid in owned else "referência externa")}'
                for guid, name in sorted(
                    self.catalog_items.items(), key=lambda x: x[1].lower()
                )
            )
        )

    def enable_natural_cap(self):
        if self.natural_cap.get():
            self.advanced.set(True)
        self.update_ability_limits()

    def selected_natural_cap(self):
        return 40 if self.advanced.get() and self.natural_cap.get() else None

    def update_ability_limits(self):
        if not self.advanced.get():
            self.natural_cap.set(False)
        limit = 30 if self.advanced.get() else 20
        for spin in self.ability_controls:
            spin.configure(to=limit)
        self.limit_text.set(
            tr(
                f"Limite de edição: {limit}. "
                + (
                    "Modo avançado: eleva os limites naturais quando necessário."
                    if limit == 30
                    else "Marque o modo avançado antes de digitar valores acima de 20."
                )
            )
        )

    def collect_changes(self):
        changes = {}
        for idx, vals in self.vars.items():
            hero = self.s.heroes[idx]
            changes[idx] = {}
            for k, var in vals.items():
                a = hero["attrs"][k]
                label = f'{hero["name"]} — {tr(LABELS[k])}'
                try:
                    target = int(var.get())
                except ValueError:
                    raise ValueError(f"{label}: informe um número inteiro.") from None
                if target == a["value"] and not (
                    k in ABILITIES
                    and self.advanced.get()
                    and max(target, self.selected_natural_cap() or 0) > a["editable"]
                ):
                    continue
                if k in ABILITIES:
                    limit = 30 if self.advanced.get() else 20
                    if not 1 <= target <= limit:
                        hint = (
                            " Marque “Modo avançado”."
                            if 20 < target <= 30 and limit == 20
                            else ""
                        )
                        raise ValueError(
                            f"{label}: valor {target} fora do intervalo 1–{limit}."
                            + hint
                        )
                    try:
                        self.s.ability_plan(
                            a, target, self.advanced.get(), self.selected_natural_cap()
                        )
                    except ValueError as e:
                        raise ValueError(f"{label}: {e}") from e
                changes[idx][k] = target
        return changes

    def fill(self, n):
        if n == 30:
            self.advanced.set(True)
            self.update_ability_limits()
        for vs in self.vars.values():
            for k in ABILITIES:
                vs[k].set(str(n))

    def inventory_refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.row_items = {}
        query = self.filter.get().casefold()
        for idx, h in enumerate(self.s.heroes):
            if h["inventory_error"]:
                self.tree.insert(
                    "",
                    "end",
                    values=tr_values(
                        (
                            h["name"],
                            "",
                            "Não suportado: " + h["inventory_error"],
                            "",
                            "",
                            "",
                        )
                    ),
                )
                continue
            for it in h["items"]:
                label = (
                    friendly(it["name"]) + " (" + it["name"] + ")"
                    if friendly(it["name"]) != it["name"]
                    else it["name"]
                )
                area = tr(it["area"]) + "/" + it["slot"]
                a = it["stack"]
                key = (idx, it["guid"])
                v = self.quantities.get(key, a["value"] if a else 1)
                mx = a["max"] if a else 1
                editable = bool(a and a["editable"])
                if not all(
                    w in (h["name"] + " " + label + " " + area).casefold()
                    for w in query.split()
                ):
                    continue
                rid = self.tree.insert(
                    "",
                    "end",
                    values=tr_values(
                        (
                            h["name"].split()[0],
                            area,
                            label,
                            v,
                            mx,
                            (
                                "Excluir"
                                if key in self.removals
                                else (
                                    "Alterado"
                                    if key in self.quantities
                                    else "Editável" if editable else "Leitura"
                                )
                            ),
                        )
                    ),
                )
                self.row_items[rid] = (key, it)

    def queue_removal(self):
        sel = self.tree.selection()
        row = self.row_items.get(sel[0]) if sel else None
        if not row:
            return
        key, it = row
        if key in self.removals:
            self.removals.remove(key)
        elif messagebox.askyesno(
            tr("Excluir item inteiro"),
            tr(
                f'{friendly(it["name"])}: excluir a instância e toda a pilha? Itens equipados ou de missão podem ter referências externas.'
            ),
            parent=self.root,
        ):
            self.removals.append(key)
            self.quantities.pop(key, None)
        self.inventory_refresh()
        self.catalog_refresh()

    def change_qty(self, maximum=False):
        sel = self.tree.selection()
        row = self.row_items.get(sel[0]) if sel else None
        if not row:
            return
        key, it = row
        a = it["stack"]
        if key in self.removals:
            return
        if not a or not a["editable"]:
            messagebox.showinfo(tr("Somente leitura"), tr("Esta pilha não é editável."))
            return
        n = (
            a["max"]
            if maximum
            else simpledialog.askinteger(
                tr("Quantidade"),
                tr(f'{display(it["name"])} — 1 a {a["max"]}'),
                initialvalue=self.quantities.get(key, a["value"]),
                minvalue=1,
                maxvalue=a["max"],
                parent=self.root,
            )
        )
        if n is not None:
            if n == a["value"]:
                self.quantities.pop(key, None)
            else:
                self.quantities[key] = n
            self.inventory_refresh()
            self.catalog_refresh()

    def compare(self):
        p = filedialog.askopenfilename(
            initialdir=str(self.src.parent),
            filetypes=tr_filetypes([("Save Solasta", "*.sav")]),
        )
        if not p:
            return
        try:
            report = compare(self.s, Save(Path(p).read_bytes()))
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))
            return
        w = tk.Toplevel(self.root)
        w.title(tr("Comparação de saves"))
        w.geometry("800x600")
        t = tk.Text(w, wrap="word")
        t.pack(fill="both", expand=True)
        t.insert("1.0", report)
        t.config(state="disabled")
        ttk.Button(
            w, text=tr("Salvar relatório TXT"), command=lambda: self.save_report(report)
        ).pack(pady=6)

    def save_report(self, report):
        p = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=tr_filetypes([("Texto", "*.txt")])
        )
        if p:
            try:
                with Path(p).open("x", encoding="utf-8") as f:
                    f.write(report)
            except Exception as e:
                messagebox.showerror(tr("Falha"), tr(str(e)))

    def export(self):
        try:
            changes = self.collect_changes()
        except ValueError as e:
            self.notebook.select(self.character_tab)
            messagebox.showerror(tr("Valores inválidos"), tr(str(e)))
            return
        try:
            coins = {
                j: int(v.get())
                for j, v in self.coins.items()
                if j != 2 and int(v.get()) != self.s.coin_values[j]
            }
            heal = [idx for idx, v in self.heals.items() if v.get()]
            opts = dict(
                coins=coins,
                quantities=self.quantities,
                heal=heal,
                advanced=self.advanced.get(),
                natural_cap=self.selected_natural_cap(),
            )
            preview = Save(self.build_export(changes, opts))
        except Exception as e:
            messagebox.showerror(tr("Valores inválidos"), tr(str(e)))
            return
        details = (
            [
                f'{self.s.heroes[j]["name"]}: {tr(LABELS[k])} {self.s.heroes[j]["attrs"][k]["value"]} -> {v}'
                for j, vs in changes.items()
                for k, v in vs.items()
            ]
            + [
                f"{tr(COINS[j])}: {self.s.coin_values[j]} -> {v}"
                for j, v in coins.items()
            ]
            + [f'{self.s.heroes[j]["name"]}: restaurar PV' for j in heal]
            + [
                f'{self.s.heroes[j]["name"]}: {next(it["name"] for it in self.s.heroes[j]["items"] if it["guid"]==g)} -> {v}'
                for (j, g), v in self.quantities.items()
            ]
        )
        details += [
            f'{self.s.heroes[j]["name"]}: limite de {tr(LABELS[k])} {self.s.heroes[j]["attrs"][k]["editable"]} -> {max(v,self.selected_natural_cap() or 0)}'
            for j, vs in changes.items()
            for k, v in vs.items()
            if k in ABILITIES
            and self.advanced.get()
            and max(v, self.selected_natural_cap() or 0)
            > self.s.heroes[j]["attrs"][k]["editable"]
        ]
        details += [
            f"{self.s.heroes[idx]['name']} · {tr('Excluir item ')}{guid}"
            for idx, guid in self.removals
        ] + [desc for _, _, desc in self.extra.queue]
        import racial_features as racial_data
        import re

        for j, hero in enumerate(preview.heroes):
            if not any(
                n == "MoveModeElfSylvanMoveSpeed"
                or re.fullmatch(r"MoveModeMove[1-9][0-9]*", n)
                for n in racial_data.racial(preview, j)
            ):
                details.insert(
                    0,
                    f"{hero['name']}: "
                    + self.extra.racial_text(
                        "Without a movement trait, this character may be unable to move.",
                        "Sem um modo de movimento, o personagem pode ficar imóvel.",
                    ),
                )
        import advanced05 as spell_data
        from progression_check import warnings_for_hero
        from repertoire_ui import preview_notes

        for j, hero in enumerate(preview.heroes):
            if set(changes.get(j, ())).intersection(ABILITIES) and (
                spell_data.feats(self.s, j) != spell_data.feats(preview, j)
                or racial_data.racial(self.s, j) != racial_data.racial(preview, j)
            ):
                details.insert(
                    0,
                    hero["name"]
                    + " — "
                    + self.extra.racial_text(
                        "Ability scores change first. Feats and ancestry bonuses can change the final score.",
                        "Os atributos mudam primeiro. Talentos e bônus raciais podem alterar o resultado.",
                    ),
                )
            profiles = [
                feature
                for _, _, race, feature in spell_data.repertoire_info(preview, j)
                if not race and feature in spell_data.spellcasting_profiles()
            ]
            if profiles:
                for warning in preview_notes(preview, j) + warnings_for_hero(
                    preview, j, i18n.LANG
                ):
                    details.insert(0, f"{hero['name']}: {warning}")
            if len(profiles) > 1:
                details.insert(
                    0,
                    f"{hero['name']}: "
                    + self.extra.racial_text(
                        "Multiple class repertoires may block level-up.",
                        "Com múltiplos repertórios de classe, a evolução pode travar.",
                    ),
                )
        details += [
            f'{self.s.heroes[idx]["name"]}: adicionar {friendly(self.catalog_items[g])}'
            for idx, g in self.pending_items
        ]
        if (
            self.selected_natural_cap()
            or self.extra.queue
            or self.removals
            or self.pending_items
            or any("Experience" in v for v in changes.values())
        ) and not messagebox.askyesno(
            tr("Risco de campanha"), risk_warning(), parent=self.root
        ):
            return
        if not messagebox.askyesno(
            tr("Confirmar exportação"),
            tr(
                "\n".join(details[:25])
                + (
                    f"\n... mais {len(details)-25} alterações"
                    if len(details) > 25
                    else ""
                )
                + "\n\nNovo save e backup. Teste no jogo."
            ),
        ):
            return
        proposal = self.src.stem[:40] + tr(" - Editado")
        p = filedialog.asksaveasfilename(
            title=tr("Salvar cópia editada (escolha um novo nome)"),
            initialdir=str(self.src.parent),
            initialfile=proposal + ".sav",
            defaultextension=".sav",
            filetypes=tr_filetypes([("Save Solasta", "*.sav")]),
        )
        if not p:
            return
        try:
            dst = Path(p)
            backup = dst.with_suffix(".original.bak")
            if (
                dst.resolve() == self.src.resolve()
                or dst.suffix.lower() != ".sav"
                or dst.exists()
                or backup.exists()
            ):
                raise ValueError("Escolha um novo arquivo .sav, sem backup existente.")
            if self.src.read_bytes() != self.s.raw:
                raise ValueError("O arquivo original mudou; reabra o save.")
            result = self.build_export(changes, opts, dst.stem)
            with backup.open("xb") as f:
                f.write(self.s.raw)
            with dst.open("xb") as f:
                f.write(result)
            if dst.read_bytes() != result or backup.read_bytes() != self.s.raw:
                raise ValueError("Falha na verificação em disco.")
            self.status.set(tr(f"Exportado: {Path(p).name} | Backup: {backup.name}"))
            messagebox.showinfo(
                tr("Concluído"),
                tr(
                    "Save exportado e relido.\n"
                    + p
                    + "\nBackup: "
                    + str(backup)
                    + "\nTeste no jogo."
                ),
            )
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Open and edit a local Solasta save.")
    parser.add_argument(
        "save",
        nargs="?",
        help="optional .sav file to open on startup",
    )
    args = parser.parse_args(argv)
    save_path = Path(args.save) if args.save else None
    if save_path is not None:
        if save_path.suffix.lower() != ".sav":
            parser.error("save path must have a .sav extension")
        if not save_path.is_file():
            parser.error(f"save file does not exist: {save_path}")

    root = tk.Tk()
    app = App(root)
    if save_path is not None:
        app.open(save_path)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
