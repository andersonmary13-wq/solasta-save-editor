"""Extra tab for explicit, queued experimental operations."""

from i18n import tr, tr_values, tr_filetypes, feature_warning
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path
import advanced05 as a
import racial_features as rf
from editor_core import Save
from catalog_ui import label, norm
from advanced_rules052 import (
    spell_label,
    PROF_NAMES,
    quest_kind,
    quest_label,
    known_nonattune,
)

SKILLS = {
    "Religion": "Religião",
    "Performance": "Atuação",
    "Athletics": "Atletismo",
    "Medecine": "Medicina",
    "History": "História",
    "Insight": "Intuição",
    "Investigation": "Investigação",
    "AnimalHandling": "Adestrar animais",
    "Perception": "Percepção",
    "Survival": "Sobrevivência",
    "Acrobatics": "Acrobacia",
    "Stealth": "Furtividade",
    "Arcana": "Arcanismo",
    "Nature": "Natureza",
    "Persuasion": "Persuasão",
    "Deception": "Enganação",
    "Intimidation": "Intimidação",
    "SleightOfHand": "Prestidigitação",
}


class AdvancedPanel:
    def __init__(self, app, f):
        self.app = app
        self.f = f
        self.donors = []
        self.queue = []
        self.show_internal = tk.BooleanVar(value=False)
        self.auto_spell = tk.BooleanVar(value=True)
        ttk.Label(
            f,
            text=tr(
                "Edição experimental — todas as alterações são aplicadas apenas ao exportar."
            ),
            wraplength=920,
        ).pack(anchor="w")
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=5)
        ttk.Label(bar, text=tr("Personagem:")).pack(side="left")
        self.hero = ttk.Combobox(
            bar, state="readonly", values=[h["name"] for h in app.s.heroes], width=28
        )
        self.hero.current(0)
        self.hero.pack(side="left", padx=5)
        ttk.Button(
            bar, text=tr("Importar definições de outro save"), command=self.import_donor
        ).pack(side="right")
        ttk.Button(bar, text=tr("Maximizar facções"), command=self.max_factions).pack(
            side="right", padx=4
        )
        self.kind = ttk.Combobox(
            f,
            state="readonly",
            values=tr_values(
                [
                    "Reputação",
                    "XP / nível desejado",
                    "Talentos",
                    "Magias",
                    "Proficiências armas / armaduras",
                    "Perícias",
                    "Sintonização direta",
                    "Missões / campanha",
                    "Racial features / Características raciais",
                ]
            ),
            width=40,
        )
        self.kind.current(0)
        self.kind.pack(anchor="w", pady=4)
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        self.query = tk.StringVar()
        ttk.Label(bar, text=tr("Buscar:")).pack(side="left")
        ttk.Entry(bar, textvariable=self.query, width=34).pack(side="left", padx=4)
        ttk.Button(
            bar, text=tr("Adicionar / editar selecionado"), command=self.perform
        ).pack(side="right")
        ttk.Button(bar, text=tr("Informar definição manual"), command=self.manual).pack(
            side="right", padx=4
        )
        actions = ttk.Frame(f)
        actions.pack(fill="x", pady=3)
        ttk.Button(
            actions, text=tr("Aprender todas as perícias"), command=lambda: self.bulk(5)
        ).pack(side="left", padx=2)
        ttk.Button(
            actions,
            text=tr("Adicionar todas as proficiências em armas e armaduras"),
            command=lambda: self.bulk(4),
        ).pack(side="left", padx=2)
        toggles = ttk.Frame(f)
        toggles.pack(fill="x")
        ttk.Checkbutton(
            toggles, text=tr("Repertório automático"), variable=self.auto_spell
        ).pack(side="left")
        ttk.Checkbutton(
            toggles,
            text=tr("Mostrar registros internos de missões"),
            variable=self.show_internal,
            command=self.refresh,
        ).pack(side="left", padx=10)
        ttk.Button(
            toggles,
            text=tr("Limpar sintonizações incompatíveis antigas"),
            command=self.clean_attunements,
        ).pack(side="right")
        body = ttk.Frame(f)
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            body, columns=("name", "state"), show="headings", height=7
        )
        self.tree.heading("name", text=tr("Opção"))
        self.tree.heading("state", text=tr("Estado / valor"))
        self.tree.column("name", width=580)
        self.tree.column("state", width=220)
        sc = ttk.Scrollbar(body, command=self.tree.yview)
        self.tree.config(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.hint = tk.StringVar()
        ttk.Label(f, textvariable=self.hint, wraplength=920).pack(anchor="w", pady=4)
        b = ttk.Frame(f)
        b.pack(fill="x")
        ttk.Label(b, text=tr("Fila de alterações avançadas")).pack(side="left")
        ttk.Button(b, text=tr("Remover da fila"), command=self.unqueue).pack(
            side="right"
        )
        self.pending = tk.Listbox(
            f, height=6, selectmode=tk.EXTENDED, exportselection=False
        )
        self.pending.pack(fill="x")
        self.tree.bind("<Double-1>", lambda e: self.perform())
        self.hero.bind("<<ComboboxSelected>>", self.refresh)
        self.kind.bind("<<ComboboxSelected>>", self.refresh)
        self.query.trace_add("write", self.refresh)
        self.refresh()

    def max_factions(self):
        if not messagebox.askyesno(
            tr("Reputação"),
            tr("Colocar em 100 as facções comerciais e políticas encontradas?"),
            parent=self.f,
        ):
            return
        for n in a.factions(self.app.s):
            if n in a.FACTIONS:
                self.enqueue(
                    a.reputation, (n, 100), f"{tr(a.FACTIONS[n])}: reputação 100"
                )

    def import_donor(self):
        p = filedialog.askopenfilename(
            filetypes=tr_filetypes([("Save Solasta", "*.sav")])
        )
        if p:
            try:
                self.donors.append(Save(Path(p).read_bytes()))
                self.refresh()
            except Exception as e:
                messagebox.showerror(tr("Erro"), tr(str(e)))

    def defs(self, fn):
        out = {}
        for s in [self.app.s] + self.donors:
            out.update(fn(s))
        return out

    def bulk(self, k):
        j = self.hero.current()
        s = self.app.s
        name = s.heroes[j]["name"]
        fn, defs, owned, names = (
            (a.add_skill, a.skill_defs, a.skills, SKILLS)
            if k == 5
            else (a.add_prof, a.prof_defs, a.features, PROF_NAMES)
        )
        ds = self.defs(defs)
        have = owned(s, j)
        pending = {args[1] for f, args, _ in self.queue if f == fn and args[0] == j}
        todo = [(n, g) for n, g in ds.items() if n not in have and n not in pending]
        missing = [tr(v) for n, v in SKILLS.items() if n not in ds] if k == 5 else []
        if not todo:
            messagebox.showinfo(
                tr("Já possui"),
                tr(
                    f"{name}: todas as {len(ds)} definições disponíveis já foram aprendidas ou estão na fila."
                    + ("\nSem GUID: " + ", ".join(missing) if missing else "")
                ),
                parent=self.f,
            )
            return
        if not messagebox.askyesno(
            tr("Adicionar em lote"),
            tr(
                f"{name}: adicionar {len(todo)} de {len(ds)} definições disponíveis?"
                + ("\nSem GUID: " + ", ".join(missing) if missing else "")
            ),
            parent=self.f,
        ):
            return
        for n, g in todo:
            self.enqueue(fn, (j, n, g), f"{name}: {tr(names.get(n,n))}")
        self.app.status.set(tr(f"{name}: {len(todo)} novas definições na fila."))

    def clean_attunements(self):
        s = self.app.s
        j = self.hero.current()
        bad = [
            it
            for it in s.heroes[j]["items"]
            if known_nonattune(it["name"]) and a.attuned_owner(s, j, it["guid"])
        ]
        if not bad:
            return messagebox.showinfo(
                tr("Sintonização"),
                tr("Nenhum vínculo incompatível encontrado neste personagem."),
                parent=self.f,
            )
        if messagebox.askyesno(
            tr("Limpar vínculos"),
            tr(
                f"Remover {len(bad)} vínculos de objetos identificados como incompatíveis? Os itens não serão excluídos. Itens desconhecidos não serão alterados."
            ),
            parent=self.f,
        ):
            for it in bad:
                self.enqueue(
                    a.attune,
                    (j, it["guid"], False),
                    f'{s.heroes[j]["name"]}: limpar vínculo de {label(it["name"])}',
                )

    def refresh(self, *_):
        sel = self.tree.selection()
        oldrow = self.rows.get(sel[0]) if sel and hasattr(self, "rows") else None
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        s = self.app.s
        j = self.hero.current()
        kind = self.kind.current()
        rows = []
        try:
            if kind == 0:
                rows = [
                    (a.FACTIONS.get(n, n), str(v), (n, v))
                    for n, (v, p) in a.factions(s).items()
                    if n in a.FACTIONS
                ]
                hint = "Valores entre -100 e 100. Não altera facções de monstros."
            elif kind == 1:
                rows = [
                    (f"Nível {n}", f"{a.XP[n]:,} XP", (n,))
                    for n in range(s.heroes[j]["level"], 13)
                ]
                hint = "Define o XP necessário; suba os níveis pelo jogo para que habilidades e escolhas sejam concedidas corretamente. Campanha base: até 12."
            elif kind == 2:
                ds = self.defs(
                    lambda x: {
                        n: g
                        for k in range(len(x.heroes))
                        for n, g in a.feats(x, k).items()
                    }
                )
                have = a.feats(s, j)
                rows = [
                    (n, "Já treinado" if n in have else "Importável", (n, g))
                    for n, g in ds.items()
                ]
                hint = "Importe um save com talentos treinados ou informe nome interno e GUID reais. O registro de talento pode precisar também das habilidades concedidas. Sem garantia de efeito."
            elif kind == 3:
                ds = self.defs(a.spell_defs)
                rows = [
                    (spell_label(n), "Truque" if can else "Magia", (n, g, can))
                    for n, (g, can) in ds.items()
                ]
                hint = "Repertório automático prioriza a classe; classes preparadoras recebem a magia nas listas conhecida e preparada. Magias fora da classe e truques continuam experimentais."
            elif kind == 4:
                have = a.features(s, j)
                rows = [
                    (
                        PROF_NAMES.get(n, n),
                        "Já possui" if n in have else "Disponível",
                        (n, g),
                    )
                    for n, g in self.defs(a.prof_defs).items()
                ]
                hint = "Copia a definição de proficiência real para uma nova categoria de habilidades. Paladino fornece armas e armaduras amplas; teste no jogo."
            elif kind == 5:
                have = a.skills(s, j)
                rows = [
                    (
                        SKILLS.get(n, n),
                        "Já treinada" if n in have else "Disponível",
                        (n, g),
                    )
                    for n, g in self.defs(a.skill_defs).items()
                ]
                hint = f"{len(self.defs(a.skill_defs))}/18 definições de perícias conhecidas. O botão inclui todas as disponíveis, não inventa GUIDs. Importe outros saves para completar."
            elif kind == 6:
                rows = []
                for t in s.heroes[j]["items"]:
                    if not a.attunement_eligible(s, j, t):
                        continue
                    owner = a.attuned_owner(s, j, t["guid"])
                    state = ("Sintonizado: " + owner) if owner else "Não sintonizado"
                    rows.append(
                        (
                            label(t["name"]),
                            tr(state) + " | " + tr(t["area"]) + "/" + t["slot"],
                            (t["guid"],),
                        )
                    )
                hint = "Somente equipamentos com exigência de sintonização identificada. Não aumenta o limite global; mais de três vínculos continuam experimentais."
            elif kind == 8:
                have = rf.racial(s, j)
                ds = self.defs(
                    lambda x: {
                        n: g
                        for h in range(len(x.heroes))
                        for n, g in rf.racial(x, h).items()
                    }
                )
                rows = [
                    (
                        n,
                        "Present / Presente" if n in have else "Available / Disponível",
                        (n, g),
                    )
                    for n, g in ds.items()
                ]
                hint = "Experimental: edits 02Race definitions only; appearance and cached modifiers are unchanged. / Edita apenas definições 02Race; aparência e modificadores em cache não mudam."
            else:
                rows = [
                    (
                        quest_label(n),
                        tr(
                            {
                                "Active": "Ativa",
                                "Completed": "Concluída",
                                "Failed": "Falhou",
                            }.get(st, st)
                        )
                        + " | "
                        + tr(quest_kind(n)),
                        (n, st),
                    )
                    for n, (st, _) in a.quests(s).items()
                    if self.show_internal.get()
                    or quest_kind(n) == "Possível missão do diário"
                ]
                hint = "Filtro por nomes internos (não confirmação do diário). Alterar estado não executa scripts, recompensas nem eventos. Marque Mostrar registros internos para ver todos."
            for name, state, args in rows:
                if not all(
                    w in norm(name + " " + tr(name) + " " + str(args[0]))
                    for w in norm(self.query.get()).split()
                ):
                    continue
                state = self.pending_state(kind, j, args, state)
                rid = self.tree.insert("", "end", values=tr_values((name, state)))
                self.rows[rid] = args
                if oldrow == args:
                    self.tree.selection_set(rid)
            self.hint.set(tr(hint) + " " + feature_warning(kind))
        except Exception as e:
            self.hint.set(tr(str(e)))

    def choose(self, title, choices):
        if not choices:
            raise ValueError("Nenhuma opção disponível")
        w = tk.Toplevel(self.f)
        w.title(tr(title))
        w.geometry("650x340")
        w.transient(self.f.winfo_toplevel())
        ls = tk.Listbox(w, exportselection=False)
        ls.pack(fill="both", expand=True, padx=8, pady=8)
        [ls.insert("end", tr(x)) for x in choices]
        ls.selection_set(0)
        result = []

        def ok():
            if ls.curselection():
                result.append(ls.curselection()[0])
                w.destroy()

        ttk.Button(w, text=tr("Confirmar"), command=ok).pack(pady=5)
        ls.bind("<Double-1>", lambda e: ok())
        w.grab_set()
        w.wait_window()
        return result[0] if result else None

    def pending_state(self, k, j, row, state):
        for fn, args, desc in self.queue:
            if k == 0 and fn == a.reputation and args[0] == row[0]:
                return f"Pendente: {args[1]}"
            if (
                k in (2, 4, 5)
                and fn == {2: a.add_feat, 4: a.add_prof, 5: a.add_skill}[k]
                and args[:2] == (j, row[0])
            ):
                return "Na fila"
            if k == 3 and fn == a.add_spell and args[0] == j and args[3] == row[0]:
                return "Na fila (repertório)"
            if k == 6 and fn == a.attune and args[:2] == (j, row[0]):
                return "Na fila: " + ("sintonizar" if args[2] else "dessintonizar")
            if k == 7 and fn in (a.quest_status, a.quest_outcome) and args[0] == row[0]:
                return "Na fila"
        return state

    def queue_key(self, fn, args):
        if fn in (a.add_feat, a.add_prof, a.add_skill, a.attune):
            return (fn, *args[:2])
        if fn == a.add_spell:
            return (fn, *args[:4])
        if fn in (a.reputation, a.quest_status):
            return (fn, args[0])
        if fn == a.quest_outcome:
            return (fn, *args[:2])
        return (fn, *args)

    def enqueue(self, fn, args, desc):
        # Membership edits are idempotent; state edits are last-write-wins.
        s = self.app.s
        if fn in (a.add_feat, a.add_prof, a.add_skill, a.add_spell):
            if fn == a.add_spell:
                j, rep, k, n, g = args
                have = a.pairs(s, a.repertoires(s, j)[rep], k, "SpellDefinition.")[0]
            else:
                j, n, g = args
                have = {
                    a.add_feat: a.feats,
                    a.add_prof: a.features,
                    a.add_skill: a.skills,
                }[fn](s, j)
            if a.existing_definition(have, n, g):
                self.app.status.set(tr(desc + " — já possui; nada acrescentado."))
                return
        if fn == a.attune and args[2]:
            j, g, _ = args
            it = next(t for t in s.heroes[j]["items"] if t["guid"] == g)
            if not a.attunement_eligible(s, j, it):
                raise ValueError("Item incompatível com sintonização")
        key = self.queue_key(fn, args)
        for i, (oldfn, oldargs, olddesc) in enumerate(self.queue):
            if self.queue_key(oldfn, oldargs) != key:
                continue
            if oldargs == args:
                self.app.status.set(tr(desc + " — já está na fila."))
                return
            if fn in (a.add_feat, a.add_prof, a.add_skill, a.add_spell):
                if oldargs[-1].casefold() == args[-1].casefold():
                    return
                raise ValueError(
                    "Definição pendente com GUID diferente; remova a anterior primeiro."
                )
            self.queue[i] = (fn, args, desc)
            self.pending.delete(i)
            self.pending.insert(i, tr(desc))
            self.refresh()
            self.app.status.set(tr("Alteração pendente atualizada."))
            return
        self.queue.append((fn, args, desc))
        self.pending.insert("end", tr(desc))
        self.refresh()
        self.app.status.set(tr("Alteração avançada preparada; exporte uma cópia."))

    def unqueue(self):
        for x in reversed(self.pending.curselection()):
            self.queue.pop(x)
            self.pending.delete(x)
        self.refresh()

    def perform(self):
        sel = self.tree.selection()
        row = self.rows.get(sel[0]) if sel else None
        if not row:
            return
        j = self.hero.current()
        s = self.app.s
        k = self.kind.current()
        n = self.tree.item(sel[0], "values")[0]
        name = s.heroes[j]["name"]
        try:
            if k == 0:
                v = simpledialog.askinteger(
                    tr("Reputação"),
                    tr(n),
                    initialvalue=100,
                    minvalue=-100,
                    maxvalue=100,
                    parent=self.f,
                )
                if v is not None:
                    self.enqueue(a.reputation, (row[0], v), f"{n}: reputação {v}")
            elif k == 1:
                self.app.vars[j]["Experience"].set(str(a.XP[row[0]]))
                self.app.status.set(tr(f"{name}: XP para nível {row[0]}."))
            elif k == 2:
                self.enqueue(a.add_feat, (j, *row), f"{name}: talento {n} (registro)")
            elif k == 3:
                self.spell(j, *row)
            elif k == 4:
                self.enqueue(a.add_prof, (j, *row), f"{name}: {n}")
            elif k == 5:
                self.enqueue(a.add_skill, (j, *row), f"{name}: perícia {n}")
            elif k == 6:
                op = self.choose(
                    tr("Sintonização direta"),
                    tr_values(["Sintonizar", "Remover sintonização"]),
                )
                if op is not None:
                    self.enqueue(
                        a.attune,
                        (j, row[0], op == 0),
                        f'{name}: {"sintonizar" if op==0 else "dessintonizar"} {n}',
                    )
            elif k == 8:
                op = self.choose(
                    "Racial features / Características raciais",
                    [
                        "Add / Adicionar",
                        "Remove / Remover",
                        "Copy all from another hero / Copiar todas de outro herói",
                    ],
                )
                if op == 2:
                    donors = [h for h in range(len(s.heroes)) if h != j]
                    pick = self.choose(
                        "Donor / Doador", [s.heroes[h]["name"] for h in donors]
                    )
                    if pick is not None:
                        self.enqueue(
                            rf.replace_racial,
                            (j, tuple(rf.racial(s, donors[pick]).items())),
                            f"{name}: copy racial definitions",
                        )
                elif op is not None:
                    self.enqueue(
                        rf.change_racial, (j, *row, op == 0), f"{name}: {n} ({op == 0})"
                    )
            else:
                if not messagebox.askyesno(
                    tr("Risco de campanha"),
                    tr("Alterar o registro não executa a lógica da missão. Continuar?"),
                    parent=self.f,
                ):
                    return
                op = self.choose(
                    tr("Alterar missão"),
                    tr_values(
                        [
                            "Ativa",
                            "Concluída",
                            "Falhou",
                            "Alterar resultado de uma etapa",
                        ]
                    ),
                )
                if op is None:
                    return
                if op < 3:
                    self.enqueue(
                        a.quest_status,
                        (row[0], ["Active", "Completed", "Failed"][op]),
                        f'{n}: {tr(["Ativa","Concluída","Falhou"][op])}',
                    )
                else:
                    steps = list(a.outcomes(s, row[0]))
                    p = self.choose(tr("Etapa"), tr_values(steps))
                    if p is not None:
                        v = simpledialog.askinteger(
                            tr("Resultado bruto"),
                            tr("Informe o valor interno (sem interpretação garantida)"),
                            initialvalue=a.outcomes(s, row[0])[steps[p]][0],
                            parent=self.f,
                        )
                        if v is not None:
                            self.enqueue(
                                a.quest_outcome,
                                (row[0], steps[p], v),
                                f"{n}: {steps[p]} = {v}",
                            )
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))

    def spell(self, j, n, g, can):
        s = self.app.s
        info = a.repertoire_info(s, j)
        candidates = a.spell_targets(s, j, n, can) if self.auto_spell.get() else info
        if not candidates:
            raise ValueError(
                "Nenhum repertório de classe adequado; para escolha manual, desmarque Repertório automático."
            )

        def title(r):
            return (r[1] or r[2] or r[3]) + " / " + r[3]

        if len(candidates) == 1 and self.auto_spell.get():
            row = candidates[0]
        else:
            p = self.choose(
                tr("Repertório de destino"), tr_values([title(r) for r in candidates])
            )
            if p is None:
                return
            row = candidates[p]
        rep, cls, race, feature = row
        if self.auto_spell.get():
            keys = a.spell_registration(cls, can)
        elif can:
            keys = ("KnownCantripsCount",)
        else:
            p = self.choose(
                tr("Como registrar a magia"),
                tr_values(["Conhecida", "Preparada", "Conhecida e preparada"]),
            )
            if p is None:
                return
            keys = [
                ("KnownSpellsCount",),
                ("PreparedSpellsCount",),
                ("KnownSpellsCount", "PreparedSpellsCount"),
            ][p]
        labels = {
            "KnownCantripsCount": tr("truque conhecido"),
            "KnownSpellsCount": tr("conhecida"),
            "PreparedSpellsCount": tr("preparada"),
        }
        for k in keys:
            self.enqueue(
                a.add_spell,
                (j, rep, k, n, g),
                f'{s.heroes[j]["name"]}: {spell_label(n)} / {labels[k]} ({cls or race or feature})',
            )

    def manual(self):
        k = self.kind.current()
        j = self.hero.current()
        if k not in (2, 3, 4, 5):
            return messagebox.showinfo(
                tr("Definições"),
                tr("Disponível para talentos, magias e proficiências."),
            )
        n = simpledialog.askstring(
            tr("Nome interno"), tr("Nome exato da definição"), parent=self.f
        )
        if not n:
            return
        g = simpledialog.askstring(
            tr("GUID"), tr("GUID real de 32 caracteres hexadecimais"), parent=self.f
        )
        if not g:
            return
        try:
            if k == 3:
                self.spell(
                    j,
                    n,
                    g,
                    messagebox.askyesno(
                        tr("Truque?"), tr("É um truque de nível zero?")
                    ),
                )
            else:
                self.enqueue(
                    {2: a.add_feat, 4: a.add_prof, 5: a.add_skill}[k],
                    (j, n, g),
                    f"{self.hero.get()}: {n} (definição manual)",
                )
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))
