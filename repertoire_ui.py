"""Bilingual commands for class and subclass spell repertoires."""

from tkinter import messagebox, simpledialog
import i18n
from i18n import tr
import advanced05 as a
from advanced_rules052 import spell_label
import racial_features as rf
from spell_profiles import (
    LISTS,
    batch_names,
    highest,
    slots,
    preparation_estimate,
    spent_by_level,
)
from permanent_catalogs import catalog
from repertoire_removal import EDITOR_TAG, removal_error, remove_editor_repertoire
from mystic_arcanum import grant_arcanum, extra_spells, ARCANUM_LEVELS
import wizard_spellbook as wb


GRANTS = (
    rf.ensure_class_spell_repertoire,
    rf.add_catalog_spell_batch,
    rf.add_wizard_starter,
    rf.add_class_spell,
    grant_arcanum,
)
_ABILITIES_PT = {
    en: pt
    for pt, en in i18n.TRANSLATIONS.items()
    if en in ("Intelligence", "Wisdom", "Charisma")
}
_SCHOOLS_PT = {
    "Abjuration": "Abjuração",
    "Conjuration": "Conjuração",
    "Divination": "Adivinhação",
    "Enchantment": "Encantamento",
    "Evocation": "Evocação",
    "Illusion": "Ilusão",
    "Necromancy": "Necromancia",
    "Transmutation": "Transmutação",
}


def text(pt, en):
    return pt if i18n.LANG == "pt" else en


def casting_label(profile):
    key = profile["ability"]
    return text(_ABILITIES_PT.get(key, key), key)


def title(feature):
    profile = a.spellcasting_profiles().get(feature)
    if not profile:
        return feature
    name = i18n.class_label(profile["class"])
    if profile["origin"] == "Subclass":
        name += " / " + i18n.display_internal(profile["subclass"])
    return f"{name} · {feature}"


def recharge(profile):
    return {
        "AtWill": text("à vontade", "at will"),
        "LongRest": text("descanso longo", "long rest"),
        "ShortRest": text("descanso curto", "short rest"),
    }[profile["slots_recharge"]]


def knowledge(profile):
    return {
        "FixedList": text("truques fixos", "fixed cantrips"),
        "Spellbook": text("grimório e preparação", "spellbook and preparation"),
        "WholeList": text("lista completa e preparação", "whole list and preparation"),
        "Selection": text("magias conhecidas", "known spells"),
    }[profile["spell_knowledge"]]


def planned_repertoires(panel, j):
    """Project class grants and removals for the hint without applying the queue."""
    s = panel.app.s
    keys = {
        (feature, race or cls or a.repertoire_class(s, j, rep))
        for rep, cls, race, feature in a.repertoire_info(s, j)
    }
    for fn, args, _ in panel.queue:
        if (fn in GRANTS or fn == remove_editor_repertoire) and args[0] == j:
            key = tuple(args[1:3])
            if fn == remove_editor_repertoire:
                keys.discard(key)
            else:
                keys.add(key)
    return keys


def cast_menu_notes(repertoires, *, brief=False):
    # SpellSelectionPanel.Bind gives its row for higher levels to the last entry.
    if len(repertoires) < 2:
        return []
    note = text(
        "Com vários repertórios, magias de círculos altos podem aparecer na ficha sem botão de conjuração em Cast Spell.",
        "With multiple repertoires, your sheet may show higher spell levels that are missing from Cast Spell.",
    )
    if not brief:
        note += text(
            " Só o último usa a fileira de cima. Se reunir as magias no Bardo, todas usarão Carisma e os mesmos espaços.",
            " Only the last repertoire gets the top row. Spells grouped under Bard share its slots and use Charisma.",
        )
    return [note]


def slot_text(profile, level):
    return "  ".join(
        f"{n}º×{count}" if i18n.LANG == "pt" else f"L{n}×{count}"
        for n, count in enumerate(slots(profile, level), 1)
        if count
    ) or text("sem espaços", "no slots")


def spent_text(s, path, *, arcanum=False):
    used = spent_by_level(s, path, arcanum=arcanum)
    if used is None:
        return text("dados indisponíveis", "unavailable")
    return "  ".join(
        text(f"{rank}º×{amount}", f"L{rank}×{amount}")
        for rank, amount in sorted(used.items())
        if amount
    ) or text("nenhum", "none")


def rows(s, j):
    profiles = a.spellcasting_profiles()
    existing = a.repertoire_info(s, j)
    represented = set()
    owned = a.features_for_tag(s, j, EDITOR_TAG)
    for rep, cls, race, feature in existing:
        cls = cls or a.repertoire_class(s, j, rep)
        profile = profiles.get(feature)
        if not profile or race or not cls:
            yield feature, (race or cls or "—") + " · " + text(
                "existente", "existing"
            ), (feature, cls)
            continue
        level = a.spellcasting_class_level(s, j, cls)
        source = (
            text("Editor", "Editor") if feature in owned else text("Nativo", "Native")
        )
        state = f"{source} · {i18n.class_label(cls)} {level} · {slot_text(profile, level)} · {recharge(profile)}"
        yield title(feature), state, (feature, cls)
        represented.add(feature)
    for feature, p in profiles.items():
        if feature not in represented:
            state = f"{casting_label(p)} · {knowledge(p)} · {recharge(p)}"
            yield title(feature), state, (feature, None)


def details(panel, feature, cls):
    s, j = panel.app.s, panel.hero.current()
    profile = a.spellcasting_profiles()[feature]
    level = a.spellcasting_class_level(s, j, cls)
    n = profile["unlock"]
    focus = profile["focus_type"]
    if i18n.LANG == "pt":
        focus = {
            "MusicalInstrument": "instrumento musical",
            "Divine": "divino",
            "Druidic": "druídico",
            "Arcane": "arcano",
            "None": "nenhum",
        }.get(focus, focus)
    lines = [
        title(feature),
        f"{casting_label(profile)} · {knowledge(profile)} · {recharge(profile)}",
        text("Foco da classe", "Class focus") + " · " + focus,
        text(
            f"Progressão de {i18n.class_label(cls)} (nível {level}). Na classe de origem, o repertório começa no nível {n}.",
            f"{cls} progression (level {level}). The original class unlocks this repertoire at level {n}.",
        ),
        text("Espaços básicos por círculo", "Base slots by spell level")
        + "  ·  "
        + slot_text(profile, level),
    ]
    if profile["spell_readyness"] == "Prepared":
        cap = preparation_estimate(s, j, profile, level)
        lines.append(
            text(
                f"Limite estimado de magias preparadas sem bônus · {cap}",
                f"Estimated preparation limit before bonuses · {cap}",
            )
        )
    if profile["restricted_schools"]:
        schools = (key.removeprefix("School") for key in profile["restricted_schools"])
        lines.append(
            text("Escolas da lista nativa", "Native schools")
            + " · "
            + ", ".join(text(_SCHOOLS_PT.get(name, name), name) for name in schools)
        )
    if profile["unique_level_slots"]:
        lines.append(
            text(
                "O descanso curto recupera os espaços compartilhados das magias de pacto. Os Arcanos Místicos do 6º ao 8º círculo exigem um descanso longo.",
                "A short rest restores shared pact slots. Level 6–8 Mystic Arcanum uses return after a long rest.",
            )
        )
    if profile["origin"] == "Subclass" and not a.hero_subclasses(s, j).get(cls):
        lines.append(
            text(
                "Sem subclasse, este repertório pode travar a evolução. Remova-o antes de subir de nível.",
                "Without a subclass, this repertoire may block level-up. Remove it before leveling up.",
            )
        )
    rep = rf._class_spell_repertoire_index(s, j, feature, cls)
    if rep is not None:
        path = a.repertoires(s, j)[rep]
        counts = [len(a.pairs(s, path, k, "SpellDefinition.")[0]) for k in LISTS]
        if profile["slots_recharge"] != "AtWill":
            usage = (
                text("Espaços gastos no save", "Slots spent in save")
                + " · "
                + spent_text(s, path)
            )
            if profile["unique_level_slots"]:
                usage += (
                    "\n"
                    + text("Arcanos gastos", "Arcana spent")
                    + " · "
                    + spent_text(s, path, arcanum=True)
                )
            lines.append(usage)
        lines.append(
            text(
                "No save · truques / conhecidas / preparadas",
                "Saved · cantrips / known / prepared",
            )
            + "  "
            + " / ".join(map(str, counts))
        )
        if profile["spell_knowledge"] == "Spellbook":
            books = wb.books(s, j)
            names = {n for b in books for n in wb.book_data(s, j, b["guid"])[1]}
            lines.append(
                text(
                    f"Grimórios · {len(books)}   Magias distintas inscritas · {len(names)}",
                    f"Spellbooks · {len(books)}   Unique spells inscribed · {len(names)}",
                )
            )
        if profile["unique_level_slots"]:
            names = extra_spells(s, j, rep).get("MysticArcanum", {})
            lines.append(
                text("Arcanos Místicos", "Mystic Arcanum")
                + " · "
                + (", ".join(map(spell_label, names)) or "—")
            )
    lines.extend(cast_menu_notes(planned_repertoires(panel, j)))
    lines.append(
        text(
            "O jogo calcula os espaços restantes. Os valores acima ainda não incluem as alterações da fila.",
            "The game computes remaining slots. Pending edits are not included.",
        )
    )
    messagebox.showinfo(tr("Repertórios"), "\n\n".join(lines), parent=panel.f)


def queued_profile(s, fn, args):
    """Match a pending edit to the original repertoire, including cantrip list edits."""
    if fn in GRANTS or fn == remove_editor_repertoire:
        return args[:3]
    if fn in (a.add_spell, rf.remove_spell):
        j, rep = args[:2]
        _, cls, race, feature = a.repertoire_info(s, j)[rep]
        if not race:
            return j, feature, cls or a.repertoire_class(s, j, rep)
    return None


def inspect_spells(panel, key):
    """Search what was read from disk, including native extras and book entries."""
    j, feature, cls = key
    s = panel.app.s
    rep = rf._class_spell_repertoire_index(s, *key)
    labels = {}
    if rep is not None:
        path = a.repertoires(s, j)[rep]
        for kind, label in zip(
            LISTS,
            (
                text("truque", "cantrip"),
                text("conhecida", "known"),
                text("preparada", "prepared"),
            ),
        ):
            for n in a.pairs(s, path, kind, "SpellDefinition.")[0]:
                labels.setdefault(n, []).append(label)
        for group, names in extra_spells(s, j, rep).items():
            for n in names:
                labels.setdefault(n, []).append(group)
        if feature == "CastSpellWizard":
            for n in {
                n
                for book in wb.books(s, j)
                for n in wb.book_data(s, j, book["guid"])[1]
            }:
                labels.setdefault(n, []).append(text("inscrita", "scribed"))
    if not labels:
        return messagebox.showinfo(
            tr("Repertórios"),
            text(
                "O save ainda não tem magias neste repertório. Exporte e reabra a cópia para conferir as alterações da fila.",
                "No spells stored in this repertoire. Export and reopen the copy to verify queued changes.",
            ),
            parent=panel.f,
        )
    lines = [
        f"{(a.spell_definition(n) or {}).get('level', '?')} | {spell_label(n)} · {', '.join(tags)}"
        for n, tags in labels.items()
    ]
    panel.choose(
        text("Magias no save", "Saved spells") + f" · {feature} ({len(lines)})",
        sorted(lines),
    )


def queue_removal(panel, j, feature, cls):
    s = panel.app.s
    key = (j, feature, cls)
    pending = [
        i
        for i, (fn, args, _) in enumerate(panel.queue)
        if queued_profile(s, fn, args) == key
    ]
    if any(panel.queue[i][0] == remove_editor_repertoire for i in pending):
        return
    present = rf._class_spell_repertoire_index(s, j, feature, cls) is not None
    if present:
        reason = removal_error(s, *key)
        if reason:
            return messagebox.showinfo(tr("Repertórios"), reason, parent=panel.f)
    elif not pending:
        return messagebox.showinfo(
            tr("Repertórios"),
            text("Repertório ausente.", "Repertoire not present."),
            parent=panel.f,
        )
    action = (
        text("Remover repertório do editor", "Remove editor repertoire")
        if present
        else text("Cancelar concessão pendente", "Cancel queued grant")
    )
    prompt = f"{s.heroes[j]['name']} · {title(feature)}\n\n"
    if present:
        prompt += text(
            "Remover este repertório, suas listas de magias e o registro de usos? Os grimórios e os outros repertórios serão preservados.",
            "Remove this repertoire, its spell lists and its usage records? Spellbooks and other repertoires will be kept.",
        )
    if pending:
        prompt += text(
            f"\nDescartar também as {len(pending)} operações pendentes deste perfil?",
            f"\nDiscard the {len(pending)} pending operations for this profile?",
        )
    if not messagebox.askyesno(action, prompt, default=messagebox.NO, parent=panel.f):
        return
    for i in reversed(pending):
        panel.queue.pop(i)
        panel.pending.delete(i)
    if present:
        panel.enqueue(
            remove_editor_repertoire,
            key,
            f"{s.heroes[j]['name']}: remover repertório {feature}",
        )
    else:
        panel.refresh()


def pick_spell(panel, levels=None, available=None):
    entries = sorted(
        (
            d
            for d in catalog("spells").values()
            if d["selectable"]
            and d["level"] > 0
            and (levels is None or d["level"] in levels)
            and (available is None or d["name"] in available)
        ),
        key=lambda d: (d["level"], d["name"]),
    )
    if not entries:
        messagebox.showinfo(
            tr("Repertórios"),
            text(
                "Esta lista não tem magias de 1º círculo ou superior.",
                "No leveled spells in this list.",
            ),
            parent=panel.f,
        )
        return None
    pick = panel.choose(
        text("Selecionar magia", "Select spell"),
        [f'{d["level"]} | {spell_label(d["name"])}' for d in entries],
    )
    return None if pick is None else entries[pick]


def individual(panel, key, remove):
    j, feature, cls = key
    s = panel.app.s
    available = None
    arcana = {}
    if remove:
        rep = rf._class_spell_repertoire_index(s, *key)
        if rep is None:
            return messagebox.showinfo(
                tr("Repertórios"),
                text(
                    "Reabra o save exportado ou cancele a adição na fila.",
                    "Reopen the exported save or cancel the queued addition.",
                ),
                parent=panel.f,
            )
        path = a.repertoires(s, j)[rep]
        available = {
            n for k in LISTS[1:] for n in a.pairs(s, path, k, "SpellDefinition.")[0]
        }
        if feature == "CastSpellWizard":
            available.update(
                n for b in wb.books(s, j) for n in wb.book_data(s, j, b["guid"])[1]
            )
        if feature == "CastSpellWarlock":
            arcana = extra_spells(s, j, rep).get("MysticArcanum", {})
            available.update(arcana)
    d = pick_spell(panel, available=available)
    if not d:
        return
    name, guid = d["name"], d["guid"]
    desc = f"{s.heroes[j]['name']}: {name} / {feature}"
    if not remove:
        if feature == "CastSpellWarlock" and d["level"] in ARCANUM_LEVELS:
            return confirm_arcanum(panel, key, (name,))
        panel.enqueue(rf.add_class_spell, (*key, name, guid), desc)
        return
    if name in arcana and not messagebox.askyesno(
        "Mystic Arcanum",
        text(
            f"Remover {spell_label(name)} deste repertório e dos Arcanos Místicos? Pode ser uma escolha nativa.",
            f"Remove {spell_label(name)} from this repertoire and Mystic Arcanum? It may be a native choice.",
        ),
        default=messagebox.NO,
        parent=panel.f,
    ):
        return
    args = (j, rep, name, guid)
    if feature == "CastSpellWizard" and wb.contains(s, j, name):
        erase = messagebox.askyesnocancel(
            tr("Repertórios"),
            text(
                "Apagar esta magia de todos os grimórios do herói? Isso pode excluir uma inscrição original. Escolha Não para manter a magia nos grimórios.",
                "Erase this spell from all the hero's spellbooks? This may erase a native inscription. Choose No to keep the spell in the books.",
            ),
            default=messagebox.NO,
            parent=panel.f,
        )
        if erase is None:
            return
        if not erase and not any(
            name in a.pairs(s, path, k, "SpellDefinition.")[0] for k in LISTS[1:]
        ):
            return
        args += (erase,)
    panel.enqueue(
        rf.remove_spell,
        args,
        f"{s.heroes[j]['name']}: remover magia {name} / {feature}",
    )


def arcanum(panel, key):
    mode = panel.choose(
        "Mystic Arcanum",
        [
            text("Uma magia de 6º a 8º círculo", "One level 6–8 spell"),
            text(
                "Todos os arcanos da lista de bruxo", "All arcana on the warlock list"
            ),
        ],
    )
    if mode is None:
        return
    if mode == 0:
        d = pick_spell(panel, ARCANUM_LEVELS)
        if not d:
            return
        names = (d["name"],)
    else:
        names = tuple(
            n
            for n in a.spellcasting_profiles()[key[1]]["spells"]
            if a.spell_definition(n)["level"] in ARCANUM_LEVELS
        )
    confirm_arcanum(panel, key, names)


def confirm_arcanum(panel, key, names):
    if messagebox.askyesno(
        "Mystic Arcanum",
        text(
            "Adicionar Arcanos Místicos? Cada círculo tem um uso por descanso longo, sem gastar espaços de pacto. Esgotar as opções pode travar a evolução do bruxo nos níveis 11, 13 ou 15.",
            "Add Mystic Arcanum? Each spell level grants one use per long rest without spending pact slots. Running out of choices may block Warlock progression at levels 11, 13 or 15.",
        ),
        parent=panel.f,
    ):
        panel.enqueue(
            grant_arcanum,
            (*key, names),
            f"{panel.app.s.heroes[key[0]]['name']}: Mystic Arcanum · {len(names)}",
        )


def prepare(panel, profile):
    whole = profile["spell_knowledge"] == "WholeList"
    options = [
        (
            text(
                "Manter as magias preparadas e adicionar apenas truques",
                "Keep prepared spells and add only cantrips",
            )
            if whole
            else text(
                "Apenas aprender e inscrever no grimório", "Learn and scribe only"
            )
        ),
        text(
            "Preparar automaticamente até um total escolhido",
            "Automatically prepare up to a chosen total",
        ),
        text("Preparar todas (experimental)", "Prepare all (experimental)"),
        text(
            "Preparar pelo atributo e nível, sem bônus adicionais",
            "Prepare by ability and level before extra bonuses",
        ),
    ]
    choice = panel.choose(text("Preparação", "Preparation"), options)
    if choice is None:
        return None
    if choice == 1:
        return simpledialog.askinteger(
            text("Preparação", "Preparation"),
            text(
                "Total de magias preparadas, incluindo as existentes",
                "Total prepared spells including existing ones",
            ),
            minvalue=0,
            maxvalue=len(catalog("spells")),
            parent=panel.f,
        )
    return [0, None, -1, "auto"][choice]


def batch(panel, key, scope):
    j, feature, cls = key
    s = panel.app.s
    profile = a.spellcasting_profiles()[feature]
    level = a.spellcasting_class_level(s, j, cls)
    if scope == "supplement":
        extras = profile["supplements"]
        pick = panel.choose(
            text("Lista adicional de subclasse", "Additional subclass list"),
            [f"{x['subclass']} · {x['feature']} ({len(x['spells'])})" for x in extras],
        )
        if pick is None:
            return
        row = extras[pick]
        scope = "supplement/" + row["subclass"] + "/" + row["feature"]
    names = batch_names(profile, level, scope)
    if not names:
        return messagebox.showinfo(
            tr("Repertórios"),
            text(
                "Nenhuma magia atende a este filtro. Escolha a lista completa para incluir círculos mais altos.",
                "No spells for this filter. Choose the full list to include future levels.",
            ),
            parent=panel.f,
        )
    can = sum(a.spell_definition(n)["level"] == 0 for n in names)
    limit = 0
    if profile["spell_readyness"] == "Prepared" and len(names) > can:
        limit = prepare(panel, profile)
        if limit is None:
            return
    source_id = (
        "Catálogo global"
        if scope in ("level", "all")
        else "Lista nativa" if scope.startswith("native") else row["feature"]
    )
    source = tr(source_id)
    summary = [
        f"{s.heroes[j]['name']} · {feature} · {source}",
        text(
            f"Truques · {can}   Magias · {len(names) - can}. As magias já preparadas serão mantidas.",
            f"Cantrips · {can}   Spells · {len(names) - can}. Already prepared spells will be kept.",
        ),
    ]
    if scope.startswith("supplement/"):
        summary.append(
            text(
                "Copiar as magias não concede a subclasse nem a preparação automática.",
                "Copying the spells does not grant the subclass or automatic preparation.",
            )
        )
    if profile["spell_knowledge"] == "WholeList":
        summary.append(
            text(
                "A classe já conhece a lista nativa. O editor grava apenas as magias preparadas. Com limite zero, só acrescenta truques.",
                "The class knows its native list. The editor saves prepared spells only. A zero limit adds only cantrips.",
            )
        )
    if not highest(profile, level) and len(names) > can:
        summary.append(
            text(
                "Este repertório ainda não tem espaços de magia. Adicionar magias não libera espaços.",
                "This repertoire has no slots yet. Adding spells will not unlock slots.",
            )
        )
    leveled = names[can:]
    if profile["unique_level_slots"] and any(
        a.spell_definition(n)["level"] in ARCANUM_LEVELS for n in leveled
    ):
        summary.append(
            text(
                "As magias do 6º ao 8º círculo entram como Arcanos Místicos, com um uso por círculo a cada descanso longo. Esgotar as opções pode travar a evolução do bruxo.",
                "6th–8th level spells become Mystic Arcanum with one use per level per long rest. Exhausting choices can block warlock level-up.",
            )
        )
    summary.extend(casting_notes(profile, can, leveled))
    planned = planned_repertoires(panel, j) | {(feature, cls)}
    summary.extend(cast_menu_notes(planned, brief=True))
    summary.append(text("Adicionar à fila?", "Add to the queue?"))
    if messagebox.askyesno(
        text("Magias em lote", "Bulk spells"), "\n\n".join(summary), parent=panel.f
    ):
        panel.enqueue(
            rf.add_catalog_spell_batch,
            (*key, scope, limit),
            f"{s.heroes[j]['name']}: {feature} / {source_id} · {len(names)}",
        )


def plan_next(panel, key):
    """Preview, select in separate lists, then enqueue normal additions together."""
    from editor_core import Save
    from progression_check import next_choices

    j, feature, cls = key
    heading = text("Antecipar escolhas do próximo nível", "Plan next-level choices")

    def explain(pt, en):
        messagebox.showinfo(heading, text(pt, en), parent=panel.f)

    if any(
        fn in (rf.remove_spell, remove_editor_repertoire)
        and queued_profile(panel.app.s, fn, args) == key
        for fn, args, _ in panel.queue
    ):
        return explain(
            "Primeiro, conclua ou cancele a remoção pendente neste repertório.",
            "Finish or cancel the pending removal for this repertoire first.",
        )
    preview = Save(panel.app.build_export({}, {}))
    plan = next_choices(preview, *key)
    if plan is None:
        return explain(
            "Não foi possível prever as escolhas deste repertório. Você ainda pode adicionar magias individualmente ou em lote.",
            "Could not predict this repertoire’s choices. You can still add spells individually or in batches.",
        )
    if not (plan.cantrips or plan.spells):
        return explain(
            "Segundo a estimativa, você não precisará escolher novos truques ou magias neste repertório.",
            "No additional cantrip or spell choices are expected for this repertoire.",
        )
    if plan.cantrips > len(plan.cantrip_options) or plan.spells > len(
        plan.spell_options
    ):
        return explain(
            "A lista não tem opções suficientes. Revise os repertórios antes de evoluir.",
            "The spell list has too few options. Review repertoires before leveling up.",
        )
    names = []
    definitions = catalog("spells")
    for kind, count, choices in (
        (text("Truques", "Cantrips"), plan.cantrips, plan.cantrip_options),
        (text("Magias", "Spells"), plan.spells, plan.spell_options),
    ):
        remaining = list(choices)
        for step in range(count):
            labels = [
                (f'{definitions[n]["level"]} | ' if definitions[n]["level"] else "")
                + spell_label(n)
                for n in remaining
            ]
            picked = panel.choose(
                f"{kind} · {step+1}/{count} · {title(feature)}", labels
            )
            if picked is None:
                return
            names.append(remaining.pop(picked))
    who = preview.heroes[j]["name"]
    prompt = text(
        f"{who} · nível {plan.level}. Adicionar agora as escolhas à fila?",
        f"{who} · level {plan.level}. Add these choices to the queue now?",
    )
    prompt += "\n\n" + ", ".join(spell_label(n) for n in names)
    prompt += text(
        "\n\nO nível e os espaços atuais serão mantidos. Suba de nível no jogo.",
        "\n\nCurrent level and slots stay unchanged. Level up in the game.",
    )
    if not messagebox.askyesno(heading, prompt, parent=panel.f):
        return
    before = list(panel.queue)
    try:
        for n in names:
            panel.enqueue(
                rf.add_class_spell,
                (*key, n, definitions[n]["guid"]),
                f"{who} · {feature} · {spell_label(n)}",
            )
        check = next_choices(Save(panel.app.build_export({}, {})), *key)
        if check is None or check.cantrips or check.spells:
            raise ValueError(
                text(
                    "A previsão mudou. A fila anterior foi mantida.",
                    "The forecast changed. Your original queue was kept.",
                )
            )
    except Exception:
        panel.queue[:] = before
        panel.pending.delete(0, "end")
        for _, _, desc in before:
            panel.pending.insert("end", tr(desc))
        panel.refresh()
        raise


def options(panel, key, profile):
    j, feature, cls = key
    if (
        feature == "CastSpellWizard"
        and a.spellcasting_class_level(panel.app.s, j, cls) == 1
    ):
        starter = panel.choose(
            text("Mago nível 1", "Wizard level 1"),
            [
                text(
                    "Repertório inicial com 3 truques, 6 magias conhecidas e limite normal de preparação",
                    "Starter repertoire with 3 cantrips, 6 known spells and the usual preparation limit",
                ),
                text(
                    "Outras opções / lote experimental",
                    "Other options / experimental bulk",
                ),
            ],
        )
        if starter != 1:
            return "starter" if starter == 0 else None
    items = {
        "only": text("Somente repertório", "Repertoire only"),
        "level": text(
            "Catálogo global até o círculo atual",
            "Global catalog through the current spell level",
        ),
        "all": text(
            "Catálogo global completo, incluindo truques",
            "Full global catalog including cantrips",
        ),
        "add": text("Adicionar magia individual", "Add individual spell"),
        "forget": text("Remover magia individual", "Remove individual spell"),
        "native_level": text(
            "Lista nativa até o círculo atual",
            "Native list through the current spell level",
        ),
        "native": text(
            "Lista nativa completa, incluindo truques",
            "Full native list including cantrips",
        ),
    }
    if profile["supplements"]:
        items["supplement"] = text(
            "Lista adicional de subclasse", "Additional subclass list"
        )
    if profile["unique_level_slots"]:
        items["arcanum"] = "Mystic Arcanum"
    if profile["spell_knowledge"] in ("Selection", "WholeList"):
        items["plan"] = text(
            "Antecipar escolhas do próximo nível", "Plan next-level choices"
        )
    items["details"] = text("Detalhes do repertório", "Repertoire details")
    items["inspect"] = text("Consultar magias no save", "View saved spells")
    items["remove"] = text("Remover repertório do editor", "Remove editor repertoire")
    choice = panel.choose(
        text("Opções do repertório", "Repertoire options"), list(items.values())
    )
    return list(items)[choice] if choice is not None else None


def perform(panel, selected, command=None):
    j = panel.hero.current()
    s = panel.app.s
    classes = sorted(a.progression_classes(s, j))
    if not classes:
        return messagebox.showerror(
            tr("Falha"),
            tr("Nenhuma classe serializada para vincular a progressão de magia."),
            parent=panel.f,
        )
    for feature, cls in selected:
        profile = a.spellcasting_profiles().get(feature)
        if not profile or cls == "":
            messagebox.showinfo(
                tr("Repertórios"),
                tr(
                    "Este repertório não usa um perfil de conjuração gerenciado pelo editor."
                ),
                parent=panel.f,
            )
            continue
        if not cls:
            pending = [
                args[2]
                for fn, args, _ in panel.queue
                if fn in GRANTS and args[:2] == (j, feature)
            ]
            if pending:
                cls = pending[0]
            elif len(classes) == 1:
                cls = classes[0]
            else:
                chosen = panel.choose(
                    tr("Classe para progressão de espaços"),
                    [i18n.class_label(c) for c in classes],
                )
                if chosen is None:
                    continue
                cls = classes[chosen]
        key = j, feature, cls
        mode = command or options(panel, key, profile)
        if mode is None:
            continue
        if mode == "details":
            details(panel, feature, cls)
        elif mode == "inspect":
            inspect_spells(panel, key)
        elif mode == "plan":
            plan_next(panel, key)
        elif mode == "remove":
            queue_removal(panel, j, feature, cls)
        elif mode in ("add", "forget"):
            individual(panel, key, mode == "forget")
        elif mode == "arcanum":
            arcanum(panel, key)
        elif mode in ("only", "starter"):
            op = (
                rf.add_wizard_starter
                if mode == "starter"
                else rf.ensure_class_spell_repertoire
            )
            desc = f"{s.heroes[j]['name']}: {feature} / {cls}"
            if mode == "starter":
                desc += " · inicial"
            panel.enqueue(op, key, desc)
        else:
            batch(panel, key, mode)


def casting_notes(profile, cantrips, leveled):
    """Runtime caveats shared by the batch dialog and final export preview."""
    notes = []
    if cantrips and not any(
        a.spell_definition(n)["level"] == 0 for n in profile["spells"]
    ):
        notes.append(
            text(
                "A barra desta classe oculta truques. Para usá-los, adicione-os a um repertório que aceite truques.",
                "This class hides cantrips on its action bar. Add them to a profile supporting cantrips.",
            )
        )
    if profile["spell_knowledge"] == "WholeList" and set(leveled).difference(
        profile["spells"]
    ):
        notes.append(
            text(
                "Magias fora da lista nativa podem falhar em reações ou sumir na próxima preparação.",
                "Off-list preparations may fail in reactions or disappear when preparing again.",
            )
        )
    if profile["slots_recharge"] == "AtWill" and leveled:
        notes.append(
            text(
                "Este perfil de truques não oferece espaços de magia.",
                "This cantrip profile grants no spell slots.",
            )
        )
    return notes


def preview_notes(s, idx):
    notes = []
    paths = a.repertoires(s, idx)
    for rep, _, race, feature in a.repertoire_info(s, idx):
        profile = a.spellcasting_profiles().get(feature)
        if race or not profile:
            continue
        cantrips, known, prepared = (
            a.pairs(s, paths[rep], key, "SpellDefinition.")[0] for key in LISTS
        )
        for note in casting_notes(
            profile,
            cantrips,
            prepared if profile["spell_readyness"] == "Prepared" else known,
        ):
            notes.append(f"{feature} — {note}")
    notes.extend(cast_menu_notes(paths))
    return notes
