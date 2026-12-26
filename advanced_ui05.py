"""Extra tab for explicit, queued experimental operations."""

from i18n import tr, tr_values, tr_filetypes, feature_warning
import i18n
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path
import advanced05 as a
import racial_features as rf
import repertoire_ui as rep_ui
from editor_core import Save
from catalog_ui import label, norm
from permanent_catalogs import catalog as permanent_catalog
from advanced_rules052 import (
    spell_label,
    ARMOR_LABELS,
    PROF_NAMES,
    quest_kind,
    quest_label,
    known_nonattune,
)

PROF_ADDS = (a.add_prof, a.add_armor_category_prof, a.add_weapon_category_prof)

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
LANGUAGES = {
    "Language_Abyssal": "Abyssal",
    "Language_Common": "Common",
    "Language_Draconic": "Draconic",
    "Language_Druidic": "Druidic",
    "Language_Dwarvish": "Dwarvish",
    "Language_Elvish": "Elvish",
    "Language_Giant": "Giant",
    "Language_Gnomish": "Gnomish",
    "Language_Goblin": "Goblin",
    "Language_Halfling": "Halfling",
    "Language_Infernal": "Infernal",
    "Language_Orc": "Orc",
    "Language_SpyCode": "Spy Code",
    "Language_Terran": "Terran",
    "Language_Tirmarian": "Tirmarian",
}


def hero_label(index, hero):
    return f"{index + 1}: {hero['name']} (Lv {hero['level']})"


class AdvancedPanel:
    def __init__(self, app, f):
        self.app = app
        self.f = f
        self.donors = []
        self.queue = []
        self._active_spell_profile = None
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
            bar,
            state="readonly",
            values=[hero_label(i, h) for i, h in enumerate(app.s.heroes)],
            width=38,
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
                    "Truques",
                    "Proficiências armas / armaduras",
                    "Perícias",
                    "Sintonização direta",
                    "Missões / campanha",
                    self.racial_text("Racial features", "Características raciais"),
                    "Idiomas aprendidos diretamente",
                    "Repertórios / espaços de magia",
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
        actions = self.general_actions = ttk.Frame(f)
        actions.pack(fill="x", pady=3)
        ttk.Button(
            actions, text=tr("Aprender todas as perícias"), command=lambda: self.bulk(5)
        ).pack(side="left", padx=2)
        ttk.Button(
            actions,
            text=tr("Proficiências em lote (armas e armaduras)"),
            command=lambda: self.bulk(4),
        ).pack(side="left", padx=2)
        ttk.Button(
            actions,
            text=tr("Remover proficiências concedidas pelo editor"),
            command=self.remove_all_editor_profs,
        ).pack(side="left", padx=2)
        self.profile_actions = ttk.Frame(f)
        self.cantrip_actions = ttk.Frame(f)
        for add, en, pt in (
            (True, "Add cantrips", "Adicionar truques selecionados"),
            (False, "Remove cantrips", "Remover truques selecionados"),
        ):
            ttk.Button(
                self.cantrip_actions,
                text=self.racial_text(en, pt),
                command=lambda op=add: self.cantrip_command(op),
            ).pack(side="left", padx=2)
        for en, pt, action in (
            ("Grant repertoire", "Conceder repertório", "only"),
            ("Spells and batches", "Magias e lotes", None),
            ("Details", "Detalhes", "details"),
            ("View saved spells", "Consultar magias no save", "inspect"),
            ("Remove editor repertoire", "Remover repertório do editor", "remove"),
        ):
            ttk.Button(
                self.profile_actions,
                text=self.racial_text(en, pt),
                command=lambda mode=action: self.profile_command(mode),
            ).pack(side="left", padx=2)
        self.racial_actions = ttk.Frame(f)
        for en, pt, mode in (
            ("Add all visible traits", "Adicionar todas as exibidas", "filtered"),
            (
                "Add racial languages",
                "Adicionar concessões raciais de idioma",
                "languages",
            ),
            (
                "Remove all racial traits",
                "Remover todas as características raciais",
                "remove",
            ),
        ):
            ttk.Button(
                self.racial_actions,
                text=self.racial_text(en, pt),
                command=lambda mode=mode: self.bulk_racial(mode),
            ).pack(side="left", padx=2)
        self.racial_actions.pack(fill="x", pady=3)
        self.language_actions = ttk.Frame(f)
        ttk.Button(
            self.language_actions,
            text=tr("Aprender todos os idiomas"),
            command=lambda: self.bulk_languages(False),
        ).pack(side="left", padx=2)
        ttk.Button(
            self.language_actions,
            text=tr("Remover todos os idiomas"),
            command=lambda: self.bulk_languages(True),
        ).pack(side="left", padx=2)
        self.feat_actions = ttk.Frame(f)
        ttk.Button(
            self.feat_actions,
            text=tr("Adicionar todos os talentos"),
            command=lambda: self.bulk_feats(False),
        ).pack(side="left", padx=2)
        ttk.Button(
            self.feat_actions,
            text=tr("Remover todos os talentos"),
            command=lambda: self.bulk_feats(True),
        ).pack(side="left", padx=2)
        toggles = self.toggles = ttk.Frame(f)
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

        self.tree = ttk.Treeview(
            body,
            columns=("name", "state"),
            show="headings",
            height=3,
            selectmode="extended",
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
        hint_label = ttk.Label(f, textvariable=self.hint, wraplength=920)
        hint_label.pack(anchor="w", fill="x", pady=2)
        f.bind(
            "<Configure>",
            lambda e: hint_label.configure(wraplength=max(300, e.width - 24)),
            add="+",
        )
        b = ttk.Frame(f)
        b.pack(fill="x")
        ttk.Label(b, text=tr("Fila de alterações avançadas")).pack(side="left")
        ttk.Button(b, text=tr("Remover da fila"), command=self.unqueue).pack(
            side="right"
        )
        self.pending = tk.Listbox(
            f, height=2, selectmode=tk.EXTENDED, exportselection=False
        )
        self.pending.pack(fill="x")
        body.pack(fill="both", expand=True, before=hint_label)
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
                self.enqueue(a.reputation, (n, 100), f"{a.FACTIONS[n]}: reputação 100")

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

    def pending_prof_adds(self, j):
        return {
            args[1] for fn, args, _ in self.queue if fn in PROF_ADDS and args[0] == j
        }

    def armor_notice(self, j, restrictions, have, owned):
        """Explain what the bulk command skips, including restrictions already present."""
        pending = self.pending_prof_adds(j)
        removing = {
            args[1]
            for fn, args, _ in self.queue
            if fn == a.remove_prof and args[0] == j
        }
        messages = []
        for name, tags in restrictions.items():
            if name in removing:
                status = tr("Remoção pendente") + "."
            elif name in owned:
                status = tr(
                    "Já consta no save. Selecione a linha para remover a concessão do editor."
                )
            elif name in have:
                status = tr("Restrição de outra origem. O editor a preserva.")
            elif name in pending:
                status = tr("Já está na fila. Use Remover da fila para cancelar.")
            else:
                status = tr("Fora do lote. Disponível por seleção individual.")
            messages.append(f"{name} — {tr('Bloqueia')} {', '.join(tags)}. {status}")
        return "\n".join(messages)

    def confirm_armor_restrictions(self, j, names, have):
        restrictions = a.armor_restrictions(
            set(names) - set(have) - self.pending_prof_adds(j)
        )
        if not restrictions:
            return True
        lines = [
            f"{name} — {tr('Bloqueia')} {', '.join(tags)}"
            for name, tags in sorted(restrictions.items())
        ]
        return messagebox.askyesno(
            tr("Restrição de armadura"),
            self.app.s.heroes[j]["name"]
            + "\n"
            + "\n".join(lines)
            + "\n\n"
            + tr(
                "A restrição pode impedir o uso da cota de malha e de escudos de metal mesmo com proficiência. Adicionar a seleção completa?"
            ),
            default=messagebox.NO,
            parent=self.f,
        )

    def bulk(self, k):
        j = self.hero.current()
        s = self.app.s
        name = s.heroes[j]["name"]
        fn, defs, owned, names = (
            (a.add_skill, a.skill_defs, a.skills, SKILLS)
            if k == 5
            else (None, a.weapon_armor_prof_defs, a.features, PROF_NAMES)
        )
        ds = self.defs(defs)
        have = owned(s, j)
        note = ""
        if k == 4:
            # A whole feature also grants its prohibitions. Keep those opt-in.
            restricted = a.armor_restrictions(ds)
            ds = {n: g for n, g in ds.items() if n not in restricted}
            pending = self.pending_prof_adds(j)
            note = self.armor_notice(j, restricted, have, a.editor_prof(s, j))
        else:
            pending = {args[1] for f, args, _ in self.queue if f == fn and args[0] == j}
        todo = [(n, g) for n, g in ds.items() if n not in have and n not in pending]
        missing = [tr(v) for n, v in SKILLS.items() if n not in ds] if k == 5 else []
        if missing:
            note = tr("Sem GUID") + " — " + ", ".join(missing)
        suffix = "\n\n" + note if note else ""
        if not todo:
            messagebox.showinfo(
                tr("Já possui"),
                name
                + " — "
                + tr("Todas as definições do lote já constam no save ou na fila.")
                + suffix,
                parent=self.f,
            )
            return
        if not messagebox.askyesno(
            tr("Adicionar em lote"),
            name
            + " — "
            + tr("Adicionar {count} de {total} definições do lote?").format(
                count=len(todo), total=len(ds)
            )
            + suffix,
            parent=self.f,
        ):
            return
        for n, g in todo:
            add_fn = (
                fn
                if fn
                else (
                    a.add_armor_category_prof
                    if a.proficiency_catalog()[n]["type"] == "Armor"
                    else a.add_weapon_category_prof
                )
            )
            label_text = n if k == 5 else names.get(n, n)
            self.enqueue(add_fn, (j, n, g), f"{name}: adicionar {label_text}")
        self.app.status.set(tr(f"{name}: {len(todo)} novas definições na fila."))

    def remove_all_editor_profs(self):
        j = self.hero.current()
        owned = a.editor_prof(self.app.s, j)
        if not owned:
            return messagebox.showinfo(
                tr("Proficiências"),
                tr("Nenhuma proficiência concedida pelo editor para remover."),
                parent=self.f,
            )
        if not messagebox.askyesno(
            tr("Remover proficiências"),
            tr(
                "Remover as {count} concessões do editor deste save? As outras origens serão preservadas."
            ).format(count=len(owned)),
            parent=self.f,
        ):
            return
        character = self.app.s.heroes[j]["name"]
        for n, g in owned.items():
            self.enqueue(
                a.remove_prof, (j, n, g), f"{character}: remover proficiência {n}"
            )

    def bulk_languages(self, remove):
        j = self.hero.current()
        s = self.app.s
        character = s.heroes[j]["name"]
        catalog = self.defs(a.language_defs)
        have = a.languages(s, j)
        pending_adds = {
            args[1]
            for fn, args, _ in self.queue
            if fn == a.add_language and args[0] == j
        }
        if remove:
            names = set(have) | pending_adds
            if not names:
                return messagebox.showinfo(
                    tr("Idiomas"),
                    tr("Nenhum idioma aprendido ou pendente."),
                    parent=self.f,
                )
            if not messagebox.askyesno(
                tr("Remover idiomas"),
                tr(f"Remover {len(names)} idiomas aprendidos diretamente?"),
                parent=self.f,
            ):
                return
            for name in sorted(names):
                if name in pending_adds:
                    self.cancel_queued(a.add_language, (j, name))
                else:
                    guid = have[name]
                    self.enqueue(
                        a.remove_language,
                        (j, name, guid),
                        f"{character}: remover idioma {i18n.language_source(LANGUAGES.get(name, name))}",
                    )
            return
        todo = [
            (name, guid)
            for name, guid in catalog.items()
            if name not in have and name not in pending_adds
        ]
        if not todo:
            return messagebox.showinfo(
                tr("Idiomas"),
                tr(
                    f"{character}: todos os idiomas do catálogo já foram aprendidos ou estão na fila."
                ),
                parent=self.f,
            )
        if not messagebox.askyesno(
            tr("Aprender idiomas"),
            tr(f"{character}: aprender todos os {len(todo)} idiomas disponíveis?"),
            parent=self.f,
        ):
            return
        for name, guid in todo:
            self.enqueue(
                a.add_language,
                (j, name, guid),
                f"{character}: aprender idioma {i18n.language_source(LANGUAGES.get(name, name))}",
            )

    def cancel_queued(self, fn, args):
        key = self.queue_key(fn, args)
        for index in reversed(range(len(self.queue))):
            old_fn, old_args, _ = self.queue[index]
            if self.queue_key(old_fn, old_args) == key:
                self.queue.pop(index)
                self.pending.delete(index)
                self.refresh()
                return

    def _restore_pending_spell(self, hero, rep, name, guid):
        # Both indices refer to the original save. Only build_export remaps
        # them after deletions. Keep the original lists, book and slot state.
        for fn, args, _ in self.queue:
            if (
                fn == rf.remove_spell
                and args[:3] == (hero, rep, name)
                and args[3].casefold() == guid.casefold()
            ):
                self.cancel_queued(fn, args)
                self.app.status.set(
                    self.racial_text(
                        f"{spell_label(name)} — pending removal canceled.",
                        f"{spell_label(name)} — remoção pendente cancelada.",
                    )
                )
                return True
        return False

    @staticmethod
    def racial_text(en, pt):
        import i18n

        return pt if i18n.LANG == "pt" else en

    def effective_racial(self, j):
        current = rf.racial(self.app.s, j)
        for fn, args, _ in self.queue:
            if args[0] != j:
                continue
            if fn == rf.replace_racial:
                current = dict(args[1])
            elif fn == rf.change_racial:
                _, n, g, add = args
                if add:
                    current[n] = g
                else:
                    current.pop(n, None)
        return current

    def bulk_racial(self, mode):
        t = self.racial_text
        try:
            j = self.hero.current()
            current = self.effective_racial(j)
            candidates = (
                dict(self.rows.values())
                if mode == "filtered"
                else rf.available_racial([self.app.s] + self.donors)
            )
            if mode == "languages":
                candidates = rf.language_features(candidates)
            new, skipped = rf.bulk_plan(current, candidates, remove=mode == "remove")
            if new == current:
                messagebox.showinfo(
                    t("Racial features", "Características raciais"),
                    t("No changes needed.", "Nenhuma alteração necessária."),
                    parent=self.f,
                )
                return
            added = len(new.keys() - current.keys())
            removed = len(current.keys() - new.keys())
            msg = t(
                f"Add {added} and remove {removed}? These edits are experimental. Some effects may conflict.",
                f"Adicionar {added}, remover {removed}. Experimental: efeitos podem conflitar. Continuar?",
            )
            if skipped:
                msg += "\n" + t("Skipped: ", "Ignorados: ") + ", ".join(skipped)
            if messagebox.askyesno(
                t("Edit racial traits", "Edição racial em lote"), msg, parent=self.f
            ):
                self.enqueue(
                    rf.replace_racial,
                    (j, tuple(new.items())),
                    f"{self.app.s.heroes[j]['name']}: lote racial (+{added}/-{removed})",
                )
        except Exception as e:
            messagebox.showerror(tr("Erro"), tr(str(e)), parent=self.f)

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
                    f'{s.heroes[j]["name"]}: limpar vínculo de {it["name"]}',
                )

    def refresh(self, *_):
        sel = self.tree.selection()
        oldrow = self.rows.get(sel[0]) if sel and hasattr(self, "rows") else None
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        s = self.app.s
        j = self.hero.current()
        kind = self.kind.current()
        if (kind in (4, 10)) != getattr(self, "_wide_state", False):
            self._wide_state = kind in (4, 10)
            self.tree.column("name", width=370 if self._wide_state else 580)
            self.tree.column("state", width=430 if self._wide_state else 220)
        shown = {3: self.cantrip_actions, 10: self.profile_actions}.get(
            kind, self.general_actions
        )
        for bar in (self.general_actions, self.profile_actions, self.cantrip_actions):
            if bar != shown:
                bar.pack_forget()
        if not shown.winfo_manager():
            shown.pack(fill="x", pady=3, before=self.toggles)
        if kind == 8:
            if not self.racial_actions.winfo_manager():
                self.racial_actions.pack(fill="x", pady=3, before=self.toggles)
        else:
            self.racial_actions.pack_forget()
        if kind == 9:
            if not self.language_actions.winfo_manager():
                self.language_actions.pack(fill="x", pady=3, before=self.toggles)
        else:
            self.language_actions.pack_forget()
        if kind == 2:
            if not self.feat_actions.winfo_manager():
                self.feat_actions.pack(fill="x", pady=3, before=self.toggles)
        else:
            self.feat_actions.pack_forget()
        self.tree.configure(
            selectmode="extended" if kind in (2, 3, 4, 5, 9, 10) else "browse"
        )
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
                cap = a.xp_level_cap(s, j)
                rows = [
                    (f"Nível {n}", f"{a.XP[n]:,} XP", (n,))
                    for n in range(max(1, s.heroes[j]["level"]), cap + 1)
                ]
                hint = tr(
                    "Limite deste save • nível {cap}. Nas campanhas oficiais, os níveis 13 a 16 exigem jogar a campanha da expansão Palace of Ice. Crown of the Magister e Lost Valley continuam no 12."
                ).format(cap=cap)
            elif kind == 2:
                ds = self.defs(a.feat_catalog)
                have = a.feats(s, j)
                rows = [
                    (
                        n,
                        tr("Já treinado" if n in have else "Disponível")
                        + (
                            " — " + i18n.feat_description(a.FEAT_DEFINITIONS[n])
                            if n in a.FEAT_DEFINITIONS
                            else ""
                        ),
                        (n, g),
                    )
                    for n, g in ds.items()
                ]
                hint = self.racial_text(
                    "48 feats. Prerequisites do not block editing.",
                    "48 talentos. Os pré-requisitos não bloqueiam a edição.",
                )
            elif kind == 3:
                ds = self.defs(a.spell_catalog)
                spell_info = permanent_catalog("spells")
                known = a.spell_defs(s)
                learned = {
                    name
                    for path in a.repertoires(s, j)
                    for name in a.pairs(
                        s, path, "KnownCantripsCount", "SpellDefinition."
                    )[0]
                }
                rows = []
                for n, g in ds.items():
                    metadata = spell_info.get(n)
                    cantrip = (
                        metadata["level"] == 0
                        if metadata
                        else known.get(n, ("", False))[1]
                    )
                    if not cantrip:
                        continue
                    spell_level = tr("Truque")
                    pack = metadata["content_pack"] if metadata else "save"
                    unavailable = ""
                    if metadata and not metadata.get("selectable", False):
                        parents = metadata.get("subspell_parents", ())
                        if parents:
                            unavailable = self.racial_text(
                                f"Learn through {', '.join(parents)}",
                                f"Aprenda por meio de {', '.join(parents)}",
                            )
                        else:
                            unavailable = self.racial_text(
                                "Hidden, unimplemented, or internal definition",
                                "Definição oculta, não implementada ou interna",
                            )
                    rows.append(
                        (
                            spell_label(n),
                            f"{spell_level} | {i18n.display_name(pack)}"
                            + (" | " + tr("conhecida") if n in learned else "")
                            + (" | " + unavailable if unavailable else ""),
                            (n, g, cantrip),
                        )
                    )
                hint = self.racial_text(
                    f"Official catalog of cantrips. For leveled spells, open {tr('Repertórios / espaços de magia')}.",
                    "Catálogo oficial de truques. Para as outras magias, use Repertórios / espaços de magia.",
                )
            elif kind == 4:
                have = a.features(s, j)
                editor_have = a.editor_prof(s, j)
                catalog = a.proficiency_catalog()
                rows = []
                ds = self.defs(a.weapon_armor_prof_defs)
                restrictions = a.armor_restrictions(ds)
                for n, g in ds.items():
                    metadata = catalog[n]
                    origin = (
                        "Concedida pelo editor"
                        if n in editor_have
                        else "Outra origem" if n in have else "Disponível"
                    )
                    title = PROF_NAMES.get(n, n)
                    if n in restrictions:
                        title += f"  ·  {tr('Bloqueia')} {', '.join(restrictions[n])}"
                    categories = ", ".join(
                        tr(ARMOR_LABELS.get(key, key))
                        for key in metadata["proficiencies"]
                    )
                    rows.append(
                        (
                            title,
                            f"{tr(origin)} | {categories} | {i18n.display_name(metadata.get('content_pack', 'save'))}",
                            (n, g),
                        )
                    )
                hint = self.armor_notice(j, restrictions, have, editor_have)
                hint += " " + tr(
                    "O lote usa o catálogo inteiro, mesmo com filtro. A remoção afeta apenas concessões do editor."
                )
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
                hint = self.racial_text(
                    "18 skills. Creation requirements do not block edits.",
                    "18 perícias. Os requisitos de criação não impedem a edição.",
                )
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
                hint = self.racial_text(
                    "Attuning an item here does not raise the limit.",
                    "Sintonizar um item aqui não aumenta o limite do jogo.",
                )
            elif kind == 8:
                have = self.effective_racial(j)
                ds = rf.available_racial([s] + self.donors)
                rows = []
                for n, g in ds.items():
                    metadata = rf.racial_metadata(n)
                    feature_type = metadata.get("type", "ObservedFeature").replace(
                        "FeatureDefinition", ""
                    )
                    pack = metadata.get("content_pack", "ObservedSave")
                    dependencies = metadata.get("children", ())
                    state = (
                        self.racial_text("Present", "Presente")
                        if n in have
                        else self.racial_text("Available", "Disponível")
                    )
                    state += f" | {i18n.effect_label(feature_type)} | {i18n.display_name(pack)}"
                    if n in rf.RACIAL_FIRST_CANTRIP and n not in have:
                        state = (
                            self.racial_text("Initial cantrip ", "Truque inicial ")
                            + spell_label(rf.RACIAL_FIRST_CANTRIP[n])
                            + " | "
                            + state
                        )
                    if dependencies:
                        count = len(dependencies)
                        dependency_label = self.racial_text(
                            "dependency" if count == 1 else "dependencies",
                            "dependência" if count == 1 else "dependências",
                        )
                        state += f" | {count} {dependency_label}"
                    _, selection_note = rf.racial_grant_status(n)
                    state += " | " + i18n.racial_note(selection_note)
                    rows.append((n, state, (n, g)))
                hint = self.racial_text(
                    "Some traits have variable uses or require a choice in the game.",
                    "Poderes com usos variáveis e escolhas internas podem exigir seleção no jogo.",
                )
            elif kind == 9:
                have = a.languages(s, j)
                rows = [
                    (
                        i18n.display_name(
                            LANGUAGES.get(n, n.removeprefix("Language_"))
                        ),
                        tr("Aprendido" if n in have else "Disponível")
                        + f" | {i18n.display_name(permanent_catalog('languages').get(n, {}).get('content_pack', 'save'))}",
                        (n, g),
                    )
                    for n, g in self.defs(a.language_defs).items()
                ]
                hint = self.racial_text(
                    "Characters keep languages they also know from other sources.",
                    "Ao retirar um idioma aprendido, as outras origens são preservadas.",
                )
            elif kind == 10:
                rows = list(rep_ui.rows(s, j))
                hint = self.racial_text(
                    "Class level determines spell slots. See Details for recovery rules.",
                    "Espaços seguem o nível da classe. Veja a recarga em Detalhes.",
                )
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
                hint = self.racial_text(
                    "Changing quest status does not trigger events or grant rewards.",
                    "Mudar o estado da missão não ativa eventos nem concede recompensas.",
                )
            terms = norm(self.query.get()).split()
            for name, state, args in rows:
                if terms:
                    search = name + " " + tr(name) + " " + str(args[0])
                    if kind == 4:
                        search += (
                            " "
                            + state
                            + " "
                            + " ".join(catalog[args[0]]["proficiencies"])
                        )
                    search = norm(search)
                    if not all(word in search for word in terms):
                        continue
                state = self.pending_state(kind, j, args, state)
                rid = self.tree.insert("", "end", values=tr_values((name, state)))
                self.rows[rid] = args
                if oldrow == args:
                    self.tree.selection_set(rid)
            notes = (
                rep_ui.cast_menu_notes(rep_ui.planned_repertoires(self, j), brief=True)
                if kind in (3, 10)
                else []
            )
            self.hint.set(" ".join([*notes, tr(hint), feature_warning(kind)]))
        except Exception as e:
            self.hint.set(tr(str(e)))

    def choose(self, title, choices):
        if not choices:
            raise ValueError("Nenhuma opção disponível")
        w = tk.Toplevel(self.f)
        w.title(tr(title))
        w.geometry("650x340")
        w.transient(self.f.winfo_toplevel())
        labels = [tr(x) for x in choices]
        query = tk.StringVar(w)
        if len(choices) > 10:
            bar = ttk.Frame(w)
            bar.pack(fill="x", padx=8, pady=(8, 0))
            ttk.Label(bar, text=tr("Buscar:")).pack(side="left")
            entry = ttk.Entry(bar, textvariable=query)
            entry.pack(side="left", fill="x", expand=True, padx=5)
            entry.focus_set()
        body = ttk.Frame(w)
        body.pack(fill="both", expand=True, padx=8, pady=8)
        ls = tk.Listbox(body, exportselection=False)
        scroll = ttk.Scrollbar(body, command=ls.yview)
        ls.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        ls.pack(fill="both", expand=True)
        indices = []

        def refresh_choices(*_):
            words = norm(query.get()).split()
            indices.clear()
            ls.delete(0, "end")
            for i, label_text in enumerate(labels):
                if all(word in norm(label_text) for word in words):
                    indices.append(i)
                    ls.insert("end", label_text)
            if indices:
                ls.selection_set(0)

        query.trace_add("write", refresh_choices)
        refresh_choices()
        result = []

        def ok():
            if ls.curselection():
                result.append(indices[ls.curselection()[0]])
                w.destroy()

        ttk.Button(w, text=tr("Confirmar"), command=ok).pack(pady=5)
        ls.bind("<Double-1>", lambda e: ok())
        w.bind("<Return>", lambda e: ok())
        w.bind("<Escape>", lambda e: w.destroy())
        w.grab_set()
        w.wait_window()
        return result[0] if result else None

    def bulk_feats(self, remove):
        j = self.hero.current()
        s = self.app.s
        character = s.heroes[j]["name"]
        catalog = self.defs(a.feat_catalog)
        if remove:
            names = set(a.feats(s, j))
            for fn, args, _ in self.queue:
                if fn == a.add_feat and args[0] == j:
                    names.add(args[1])
                elif fn == a.add_feats and args[0] == j:
                    names.update(name for name, _ in args[1])
            if not names:
                messagebox.showinfo(
                    tr("Talentos"),
                    tr("Nenhum talento está treinado ou pendente."),
                    parent=self.f,
                )
                return
            self.enqueue(
                a.remove_feats,
                (j, tuple(sorted(names))),
                f"{character}: Remover todos os talentos",
            )
            return
        have = a.feats(s, j)
        pending_adds = set()
        pending_removes = set()
        for fn, args, _ in self.queue:
            if fn == a.add_feat and args[0] == j:
                pending_adds.add(args[1])
            elif fn == a.add_feats and args[0] == j:
                pending_adds.update(name for name, _ in args[1])
            elif fn == a.remove_feat and args[0] == j:
                pending_removes.add(args[1])
            elif fn == a.remove_feats and args[0] == j:
                pending_removes.update(args[1])
        todo = tuple(
            (name, guid)
            for name, guid in catalog.items()
            if (name not in have and name not in pending_adds)
            or name in pending_removes
        )
        if not todo:
            messagebox.showinfo(
                tr("Já possui"),
                tr(f"{character}: todos os talentos do catálogo já estão treinados."),
                parent=self.f,
            )
            return
        self.enqueue(
            a.add_feats,
            (j, todo),
            f"{character}: Adicionar todos os talentos ({len(todo)})",
        )

    def perform_feats_selected(self, rows):
        j = self.hero.current()
        s = self.app.s
        character = s.heroes[j]["name"]
        operation = self.choose(
            tr("Adicionar talentos selecionados ou remover"),
            tr_values(
                ["Adicionar talentos selecionados", "Remover talentos selecionados"]
            ),
        )
        if operation is None:
            return
        if operation == 0:
            self.enqueue(
                a.add_feats,
                (j, tuple(rows)),
                f"{character}: Adicionar talentos selecionados ({len(rows)})",
            )
            return
        current = a.feats(s, j)
        names = tuple(
            name
            for name, guid in rows
            if name in current and current[name].casefold() == guid.casefold()
        )
        if not names:
            messagebox.showinfo(
                tr("Talento não treinado"),
                tr("Nenhum dos talentos selecionados está treinado neste personagem."),
                parent=self.f,
            )
            return
        self.enqueue(
            a.remove_feats,
            (j, names),
            f"{character}: Remover talentos selecionados ({len(names)})",
        )

    def cantrip_command(self, add):
        rows = [self.rows[rid] for rid in self.tree.selection()]
        if not rows:
            return messagebox.showinfo(
                tr("Truques"),
                self.racial_text(
                    "Select a cantrip first.", "Selecione um truque primeiro."
                ),
                parent=self.f,
            )
        self.perform_spells_selected(rows, 0 if add else 1)

    def perform_spells_selected(self, rows, operation=None):
        if operation is None:
            operation = self.choose(
                tr("Magias selecionadas"),
                tr_values(["Adicionar", "Remover completamente"]),
            )
        if operation is None:
            return
        j = self.hero.current()
        self._active_spell_profile = None
        self._spell_batch = True
        try:
            for name, guid, cantrip in rows:
                self.spell(j, name, guid, cantrip, add=operation == 0)
        except Exception as error:
            messagebox.showerror(tr("Falha"), tr(str(error)), parent=self.f)
        finally:
            self._active_spell_profile = None
            self._spell_batch = False

    def perform_profs_selected(self, rows):
        operation = self.choose(
            tr("Proficiências selecionadas"),
            tr_values(["Adicionar", "Remover concessões do editor"]),
        )
        if operation is None:
            return
        j = self.hero.current()
        have = a.features(self.app.s, j)
        owned = a.editor_prof(self.app.s, j)
        if operation == 0 and not self.confirm_armor_restrictions(
            j, (name for name, _ in rows), have
        ):
            return
        for name, guid in rows:
            if operation == 0:
                profile = a.proficiency_catalog().get(name, {})
                fn = (
                    a.add_armor_category_prof
                    if profile.get("type") == "Armor"
                    else a.add_weapon_category_prof
                )
                self.enqueue(
                    fn,
                    (j, name, guid),
                    f"{self.app.s.heroes[j]['name']}: adicionar {name}",
                )
            elif name in owned:
                self.enqueue(
                    a.remove_prof,
                    (j, name, guid),
                    f"{self.app.s.heroes[j]['name']}: remover proficiência {name}",
                )
            elif name in have:
                self.app.status.set(
                    tr(
                        f"{name}: outra fonte foi preservada; remova-a pela origem correspondente."
                    )
                )

    def perform_skills_selected(self, rows):
        operation = self.choose(
            tr("Perícias selecionadas"), tr_values(["Aprender", "Remover"])
        )
        if operation is None:
            return
        j = self.hero.current()
        for name, guid in rows:
            fn = a.add_skill if operation == 0 else a.remove_skill
            verb = "adicionar" if operation == 0 else "remover"
            self.enqueue(
                fn, (j, name, guid), f"{self.app.s.heroes[j]['name']}: {verb} {name}"
            )

    def perform_languages_selected(self, rows):
        operation = self.choose(
            tr("Idiomas selecionados"), tr_values(["Aprender", "Remover"])
        )
        if operation is None:
            return
        j = self.hero.current()
        for name, guid in rows:
            fn = a.add_language if operation == 0 else a.remove_language
            self.enqueue(
                fn,
                (j, name, guid),
                f"{self.app.s.heroes[j]['name']}: {'aprender' if operation == 0 else 'remover'} idioma {i18n.language_source(LANGUAGES.get(name, name))}",
            )

    def perform_spell_profiles_selected(self, rows, command=None):
        try:
            rep_ui.perform(self, rows, command)
        except (ValueError, KeyError, IndexError) as error:
            messagebox.showerror(tr("Falha"), tr(str(error)), parent=self.f)

    def profile_command(self, command):
        rows = [self.rows[rid] for rid in self.tree.selection()]
        if not rows:
            return messagebox.showinfo(
                tr("Repertórios"),
                self.racial_text(
                    "Select a repertoire first.", "Selecione um repertório primeiro."
                ),
                parent=self.f,
            )
        self.perform_spell_profiles_selected(rows, command)

    def pending_state(self, k, j, row, state):
        for fn, args, desc in self.queue:
            if k == 0 and fn == a.reputation and args[0] == row[0]:
                return f"Pendente: {args[1]}"
            add_functions = {
                2: (a.add_feat, a.add_feats),
                3: (a.add_spell, rf.add_racial_spell, rf.add_class_spell),
                4: PROF_ADDS,
                5: (a.add_skill,),
                9: (a.add_language,),
            }
            if k in add_functions and fn in add_functions[k] and args[0] == j:
                if (
                    (fn == a.add_feats and any(name == row[0] for name, _ in args[1]))
                    or (len(args) > 1 and args[1] == row[0])
                    or (fn == a.add_spell and args[3] == row[0])
                    or (fn == rf.add_class_spell and args[3] == row[0])
                ):
                    return "Na fila"
            if (
                k == 10
                and args[:2] == (j, row[0])
                and fn == rep_ui.remove_editor_repertoire
            ):
                return "Remoção pendente"
            if k == 10 and fn in rep_ui.GRANTS and args[:2] == (j, row[0]):
                return "Na fila"
            if (
                k in (2, 4, 5, 9)
                and fn
                in {
                    2: (a.remove_feat, a.remove_feats),
                    4: (a.remove_prof,),
                    5: (a.remove_skill,),
                    9: (a.remove_language,),
                }.get(k, ())
                and args[0] == j
                and (args[1] == row[0] or (fn == a.remove_feats and row[0] in args[1]))
            ):
                return "Remoção pendente"
            if k == 3 and fn == rf.remove_spell and args[0] == j and args[2] == row[0]:
                return "Remoção pendente"
            if k == 2 and fn == a.remove_feat and args[:2] == (j, row[0]):
                return "Remoção pendente"
            if k == 2 and fn == a.replace_feat and args[0] == j and args[3] == row[0]:
                return "Substituição pendente"
            if k == 2 and fn == a.add_feats and args[0] == j:
                if any(name == row[0] for name, _ in args[1]):
                    return "Na fila"
            if k == 2 and fn == a.remove_feats and args[0] == j and row[0] in args[1]:
                return "Remoção pendente"
            if k == 3 and fn == a.add_spell and args[0] == j and args[3] == row[0]:
                return "Na fila (repertório)"
            if k == 6 and fn == a.attune and args[:2] == (j, row[0]):
                return (
                    tr("Na fila")
                    + " · "
                    + tr("Sintonizar" if args[2] else "Remover sintonização")
                )
            if k == 7 and fn in (a.quest_status, a.quest_outcome) and args[0] == row[0]:
                return "Na fila"
        return state

    def queue_key(self, fn, args):
        if fn in PROF_ADDS:
            return (a.add_prof, *args[:2])
        if fn in (
            a.add_feat,
            a.remove_feat,
            a.remove_prof,
            a.add_skill,
            a.remove_skill,
            a.add_language,
            a.remove_language,
            a.attune,
        ):
            return (fn, *args[:2])
        if fn == a.replace_feat:
            return (fn, *args[:2])
        if fn in (a.add_spell, a.remove_spell):
            return (fn, *args[:4])
        if fn == rf.add_racial_spell:
            return (fn, args[0], args[1])
        if fn == rf.add_class_spell:
            return (fn, *args)
        if fn == rf.ensure_class_spell_repertoire:
            return (fn, *args)
        if fn == rf.remove_spell:
            return (fn, args[0], args[1], args[2])
        if fn in (a.reputation, a.quest_status):
            return (fn, args[0])
        if fn == a.quest_outcome:
            return (fn, *args[:2])
        return (fn, *args)

    def enqueue(self, fn, args, desc):
        s = self.app.s
        if any(f == rep_ui.remove_editor_repertoire for f, _, _ in self.queue):
            key = rep_ui.queued_profile(s, fn, args)
            if key and any(
                f == rep_ui.remove_editor_repertoire and old[:3] == key
                for f, old, _ in self.queue
            ):
                self.app.status.set(
                    self.racial_text(
                        "Cancel the queued repertoire removal first.",
                        "Cancele primeiro a remoção pendente do repertório.",
                    )
                )
                return
        if fn in (a.add_feat, *PROF_ADDS, a.add_skill, a.add_language):
            j, name, guid = args
            have = {
                a.add_feat: a.feats,
                a.add_prof: a.features,
                a.add_armor_category_prof: a.features,
                a.add_weapon_category_prof: a.features,
                a.add_skill: a.skills,
                a.add_language: a.languages,
            }[fn](s, j)
            if a.existing_definition(have, name, guid):
                self.app.status.set(tr(desc + " — já possui; nada acrescentado."))
                return
        elif fn == a.add_spell:
            j, rep, kind, name, guid = args
            have = a.pairs(s, a.repertoires(s, j)[rep], kind, "SpellDefinition.")[0]
            if a.existing_definition(have, name, guid):
                if self._restore_pending_spell(j, rep, name, guid):
                    return
                self.app.status.set(tr(desc + " — já está no repertório."))
                return
        elif fn == rf.add_racial_spell:
            j, name, guid = args
            definition = a.spell_definition(name)
            cantrip = definition is not None and definition["level"] == 0
            feature_name = "CastSpellElfHigh" if cantrip else "CastSpellTiefling"
            race_name = "ElfHigh" if cantrip else "Tiefling"
            kind = "KnownCantripsCount" if cantrip else "KnownSpellsCount"
            for rep, _, race, feature in a.repertoire_info(s, j):
                if race == race_name and feature == feature_name:
                    have = a.pairs(
                        s, a.repertoires(s, j)[rep], kind, "SpellDefinition."
                    )[0]
                    if a.existing_definition(have, name, guid):
                        if self._restore_pending_spell(j, rep, name, guid):
                            return
                        self.app.status.set(
                            tr(desc + " — já está no repertório racial.")
                        )
                        return
        elif fn == rf.add_class_spell:
            j, feature, class_name, name, guid = args
            rep = rf._class_spell_repertoire_index(s, j, feature, class_name)
            if rep is not None:
                cantrip = (a.spell_definition(name) or {}).get("level") == 0
                kinds = a.spell_registration_for_feature(feature, class_name, cantrip)
                path = a.repertoires(s, j)[rep]
                if all(
                    a.existing_definition(
                        a.pairs(s, path, k, "SpellDefinition.")[0], name, guid
                    )
                    for k in kinds
                ):
                    from wizard_spellbook import contains

                    if cantrip or feature != "CastSpellWizard" or contains(s, j, name):
                        if self._restore_pending_spell(j, rep, name, guid):
                            return
                        self.app.status.set(tr(desc + " — já está no repertório."))
                        return
        elif fn == rf.remove_spell:
            j, rep, name, guid = args[:4]
            feature = a.repertoire_info(s, j)[rep][3]
            lists = (
                ("KnownCantripsCount",)
                if a.spell_definition(name)["level"] == 0
                else ("KnownSpellsCount", "PreparedSpellsCount")
            )
            from wizard_spellbook import contains

            if (
                not any(
                    name
                    in a.pairs(s, a.repertoires(s, j)[rep], key, "SpellDefinition.")[0]
                    for key in lists
                )
                and not (feature == "CastSpellWizard" and contains(s, j, name))
                and not (
                    feature == "CastSpellWarlock"
                    and name in rep_ui.extra_spells(s, j, rep).get("MysticArcanum", {})
                )
            ):
                raise ValueError(
                    self.racial_text(
                        f"That repertoire has no known or prepared spell named {name}.",
                        f"Esse repertório não tem {name} entre as magias conhecidas ou preparadas.",
                    )
                )
            # A queued change from known to prepared can follow an earlier
            # removal. Drop only direct additions to this exact repertoire
            # before deduplicating the new complete removal.
            profile = rep_ui.queued_profile(s, fn, args)
            for add, values, _ in self.queue.copy():
                if (add == a.add_spell and values[:2] == (j, rep)) or (
                    add == rf.add_class_spell and values[:3] == profile
                ):
                    if values[3] == name and values[4].casefold() == guid.casefold():
                        self.cancel_queued(add, values)
        elif fn == a.remove_prof:
            j, name, guid = args
            if a.editor_prof(s, j).get(name, "").casefold() != guid.casefold():
                pending = any(
                    old_fn in PROF_ADDS and old_args[:2] == (j, name)
                    for old_fn, old_args, _ in self.queue
                )
                if not pending:
                    raise ValueError(
                        self.racial_text(
                            f"The editor didn't grant {name}, so it can't remove it.",
                            f"O editor não concedeu {name} e não pode remover essa proficiência.",
                        )
                    )
        elif fn in (a.remove_skill, a.remove_language):
            j, name, guid = args
            have = a.skills(s, j) if fn == a.remove_skill else a.languages(s, j)
            if have.get(name, "").casefold() != guid.casefold():
                add_fn = a.add_skill if fn == a.remove_skill else a.add_language
                pending = any(
                    old_fn == add_fn and old_args[:2] == (j, name)
                    for old_fn, old_args, _ in self.queue
                )
                if not pending:
                    raise ValueError(
                        self.racial_text(
                            f"This character hasn't learned {name}.",
                            f"Este personagem não aprendeu {name}.",
                        )
                    )
        elif fn == a.remove_feat:
            j, name, guid = args
            have = a.feats(s, j)
            if name not in have or have[name].casefold() != guid.casefold():
                raise ValueError(
                    self.racial_text(
                        f"The character lacks {name} or its GUID doesn't match.",
                        f"O personagem não tem o talento {name} ou o GUID não confere.",
                    )
                )
        if fn == a.replace_feat:
            j, old_name, old_guid, new_name, new_guid = args
            have = a.feats(s, j)
            if old_name not in have or have[old_name].casefold() != old_guid.casefold():
                raise ValueError(
                    self.racial_text(
                        f"The character lacks {old_name} or its GUID doesn't match.",
                        f"O personagem não tem o talento {old_name} ou o GUID não confere.",
                    )
                )
            a.validate_feat_reference(new_name, new_guid)
        if fn == a.attune and args[2]:
            j, g, _ = args
            it = next(t for t in s.heroes[j]["items"] if t["guid"] == g)
            if not a.attunement_eligible(s, j, it):
                raise ValueError("Item incompatível com sintonização")
        if fn in (rf.change_racial, rf.replace_racial):
            self.queue.append((fn, args, desc))
            self.pending.insert("end", tr(desc))
            self.refresh()
            return
        key = self.queue_key(fn, args)
        for i, (oldfn, oldargs, olddesc) in enumerate(self.queue):
            if self.queue_key(oldfn, oldargs) != key:
                continue
            if oldargs == args:
                self.app.status.set(tr(desc + " — já está na fila."))
                return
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
        if len(sel) > 1:
            selected = [self.rows[rid] for rid in sel if rid in self.rows]
            handlers = {
                2: self.perform_feats_selected,
                3: self.perform_spells_selected,
                4: self.perform_profs_selected,
                5: self.perform_skills_selected,
                9: self.perform_languages_selected,
                10: self.perform_spell_profiles_selected,
            }
            if k in handlers:
                handlers[k](selected)
                return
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
                    self.enqueue(
                        a.reputation,
                        (row[0], v),
                        f"{a.FACTIONS[row[0]]}: reputação {v}",
                    )
            elif k == 1:
                self.app.vars[j]["Experience"].set(
                    str(a.target_xp(self.app.s, j, row[0]))
                )
                self.app.status.set(tr(f"{name}: XP para nível {row[0]}."))
            elif k == 2:
                operation = self.choose(
                    tr("Escolha uma operação de talento"),
                    tr_values(
                        [
                            "Adicionar talento",
                            "Remover talento",
                            "Substituir talento pelo selecionado",
                        ]
                    ),
                )
                if operation == 0:
                    self.enqueue(
                        a.add_feat, (j, *row), f"{name}: Adicionar talento · {row[0]}"
                    )
                elif operation == 1:
                    if row[0] not in a.feats(s, j):
                        messagebox.showinfo(
                            tr("Talento não treinado"),
                            tr(f"{n} não está treinado neste personagem."),
                            parent=self.f,
                        )
                    else:
                        self.enqueue(
                            a.remove_feat,
                            (j, *row),
                            f"{name}: Remover talento · {row[0]}",
                        )
                elif operation == 2:
                    current = [
                        (feat_name, feat_guid)
                        for feat_name, feat_guid in a.feats(s, j).items()
                        if feat_name != row[0]
                    ]
                    if not current:
                        messagebox.showinfo(
                            tr("Talentos"),
                            tr(
                                "O personagem não possui outro talento treinado para substituir."
                            ),
                            parent=self.f,
                        )
                    else:
                        old_index = self.choose(
                            tr("Escolher talento atual para substituir"),
                            tr_values([feat_name for feat_name, _ in current]),
                        )
                        if old_index is not None:
                            old_name, old_guid = current[old_index]
                            self.enqueue(
                                a.replace_feat,
                                (j, old_name, old_guid, row[0], row[1]),
                                f"{name}: substituir talento {old_name} → {row[0]}",
                            )
            elif k == 3:
                self.spell(j, *row)
            elif k == 4:
                self.perform_profs_selected([row])
            elif k == 5:
                self.perform_skills_selected([row])
            elif k == 6:
                op = self.choose(
                    tr("Sintonização direta"),
                    tr_values(["Sintonizar", "Remover sintonização"]),
                )
                if op is not None:
                    item = next(
                        it for it in s.heroes[j]["items"] if it["guid"] == row[0]
                    )
                    self.enqueue(
                        a.attune,
                        (j, row[0], op == 0),
                        f'{name}: {"sintonizar" if op == 0 else "dessintonizar"} {item["name"]}',
                    )
            elif k == 8:
                op = self.choose(
                    tr("Características raciais"),
                    tr_values(["Adicionar", "Remover"]),
                )
                if op is not None:
                    self.enqueue(
                        rf.change_racial,
                        (j, *row, op == 0),
                        f"{name}: {'adicionar' if op == 0 else 'remover'} {row[0]}",
                    )
            elif k == 9:
                self.perform_languages_selected([row])
            elif k == 10:
                self.perform_spell_profiles_selected([row])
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
                        f'{row[0]}: {["Ativa","Concluída","Falhou"][op]}',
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
                                f"{row[0]}: {steps[p]} = {v}",
                            )
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))

    def spell(self, j, n, g, can, add=True):
        s = self.app.s
        info = a.repertoire_info(s, j)
        if add:
            metadata = a.spell_definition(n)
            if metadata and not metadata.get("selectable", False):
                messagebox.showinfo(
                    tr("Magias"),
                    tr(
                        f"{spell_label(n)} é uma definição interna/auxiliar e não pode ser aprendida diretamente."
                    ),
                    parent=self.f,
                )
                return
            candidates = a.spell_targets(s, j, n, can)
            candidates = [
                row
                for row in candidates
                if row[1]
                or (can and row[2] == "ElfHigh" and row[3] == "CastSpellElfHigh")
            ]
            deleting = {
                args[1:3]
                for fn, args, _ in self.queue
                if fn == rep_ui.remove_editor_repertoire and args[0] == j
            }
            destinations = {
                (r[3], r[1]): r for r in candidates if (r[3], r[1]) not in deleting
            }
            for fn, args, _ in self.queue:
                if fn in rep_ui.GRANTS and args[0] == j and args[1:3] not in deleting:
                    destinations.setdefault(args[1:3], None)
            options = list(destinations)
            key = self._active_spell_profile
            if key is None and (len(options) > 1 or not self.auto_spell.get()):
                labels = [
                    f"{feature} / {cls or destinations[feature, cls][2]}"
                    for feature, cls in options
                ]
                if not self.auto_spell.get():
                    labels.append(
                        self.racial_text(
                            "Create a spellcasting profile",
                            "Criar perfil de conjuração",
                        )
                    )
                selected = self.choose(tr("Repertório de destino"), labels)
                if selected is None:
                    return
                if selected < len(options):
                    key = options[selected]
            elif key is None and options:
                key = options[0]
            row = destinations.get(key)
            if key is not None:
                if getattr(self, "_spell_batch", False):
                    self._active_spell_profile = key
                if row is None:
                    feature, cls = key
                    self.enqueue(
                        rf.add_class_spell,
                        (j, feature, cls, n, g),
                        f"{s.heroes[j]['name']}: adicionar {n} / {feature} ({cls})",
                    )
                    return
            if row is None:
                profile_choice = self._active_spell_profile
                if profile_choice is None:
                    profiles = a.spellcasting_profiles()
                    profile_names = sorted(profiles)
                    selected = self.choose(
                        tr("Progressão de conjuração"),
                        tr_values(
                            [
                                f"{feature} | {tr(profiles[feature]['ability'])} | "
                                f"{rep_ui.knowledge(profiles[feature])} | {rep_ui.recharge(profiles[feature])}"
                                for feature in profile_names
                            ]
                        ),
                    )
                    if selected is None:
                        return
                    classes = sorted(a.progression_classes(s, j))
                    if not classes:
                        raise ValueError(
                            self.racial_text(
                                "This save has no class to link to spell slots.",
                                "Nenhuma classe serializada pode servir de base para os espaços de magia.",
                            )
                        )
                    class_index = (
                        0
                        if len(classes) == 1
                        else self.choose(
                            tr("Classe para progressão de espaços"),
                            tr_values([i18n.class_label(name) for name in classes]),
                        )
                    )
                    if class_index is None:
                        return
                    profile_choice = (profile_names[selected], classes[class_index])
                    if getattr(self, "_spell_batch", False):
                        self._active_spell_profile = profile_choice
                feature, class_name = profile_choice
                self.enqueue(
                    rf.add_class_spell,
                    (j, feature, class_name, n, g),
                    f"{s.heroes[j]['name']}: adicionar {n} / {feature} ({class_name})",
                )
                return
            if not row[1]:
                self.enqueue(
                    rf.add_racial_spell,
                    (j, n, g),
                    f"{s.heroes[j]['name']}: adicionar {n} / repertório racial",
                )
                return
        else:
            candidates = []
            list_names = (
                ("KnownCantripsCount",)
                if can
                else ("KnownSpellsCount", "PreparedSpellsCount")
            )
            from wizard_spellbook import contains

            for candidate in info:
                rep = candidate[0]
                if (candidate[3] == "CastSpellWizard" and contains(s, j, n)) or any(
                    n
                    in a.pairs(s, a.repertoires(s, j)[rep], key, "SpellDefinition.")[0]
                    for key in list_names
                ):
                    candidates.append(candidate)
            if not candidates:
                messagebox.showinfo(
                    tr("Magias"),
                    tr(
                        f"{spell_label(n)} não está conhecida nem preparada neste personagem."
                    ),
                    parent=self.f,
                )
                return
            if len(candidates) == 1:
                row = candidates[0]
            else:
                selected = self.choose(
                    tr("Repertório para remover"),
                    tr_values(
                        [(r[1] or r[2] or r[3]) + " / " + r[3] for r in candidates]
                    ),
                )
                if selected is None:
                    return
                row = candidates[selected]
            rep = row[0]
            self.enqueue(
                rf.remove_spell,
                (j, rep, n, g),
                f"{s.heroes[j]['name']}: remover magia {n}",
            )
            return

        rep, cls, race, feature = row
        if self.auto_spell.get():
            keys = a.spell_registration_for_feature(feature, cls, can)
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
            "KnownCantripsCount": "truque conhecido",
            "KnownSpellsCount": "conhecida",
            "PreparedSpellsCount": "preparada",
        }
        for k in keys:
            if cls and feature in a.spellcasting_profiles():
                active = a.features(s, j)
                already_queued = any(
                    fn == rf.ensure_class_spell_repertoire and args == (j, feature, cls)
                    for fn, args, _ in self.queue
                )
                if feature not in active and not already_queued:
                    self.enqueue(
                        rf.ensure_class_spell_repertoire,
                        (j, feature, cls),
                        f'{s.heroes[j]["name"]}: registrar progressão {feature}',
                    )
            self.enqueue(
                a.add_spell,
                (j, rep, k, n, g),
                f'{s.heroes[j]["name"]}: adicionar {n} / {labels[k]} ({cls or race or feature})',
            )

    def manual(self):
        k = self.kind.current()
        j = self.hero.current()
        if k not in (2, 3, 4, 5, 9):
            return messagebox.showinfo(
                tr("Definições"),
                tr(
                    "Disponível para talentos, magias, proficiências, perícias e idiomas."
                ),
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
                definition = a.spell_definition(n)
                if definition is None or definition["guid"].casefold() != g.casefold():
                    raise ValueError(
                        self.racial_text(
                            "The spell name or GUID doesn't match the catalog.",
                            "O nome ou GUID da magia não corresponde ao catálogo.",
                        )
                    )
                if definition["level"] != 0:
                    section = tr("Repertórios / espaços de magia")
                    raise ValueError(
                        self.racial_text(
                            f"Official catalog of cantrips. For leveled spells, open {section}.",
                            f"Para magias de nível 1 ou superior, abra {section}.",
                        )
                    )
                self.spell(j, n, g, True)
            else:
                if k == 4:
                    a.validate_prof_reference(n, g)
                    if not self.confirm_armor_restrictions(
                        j, [n], a.features(self.app.s, j)
                    ):
                        return
                self.enqueue(
                    {
                        2: a.add_feat,
                        4: a.add_prof,
                        5: a.add_skill,
                        9: a.add_language,
                    }[k],
                    (j, n, g),
                    f"{self.hero.get()}: {n} (definição manual)",
                )
        except Exception as e:
            messagebox.showerror(tr("Falha"), tr(str(e)))
