"""In-memory Solasta session with separate downloads and recovery checkpoints."""

from functools import wraps

import advanced05 as a
import advanced_rules052 as rules
import catalog_ui
import create_item
import i18n
import racial_features as rf
from editor_core import ABILITIES, FormatError, Save, need, rename_descriptor
from inventory import child, scalar_str
from permanent_catalogs import catalog

if __package__:
    from . import magic
else:
    import magic


# Keep compressed undo points. Never expose file offsets or trust IDs from the client.
_original = None
_current = None
_history = []
_language = i18n.LANG
_MAX_UNDO = 20
_UNDO_BYTES = 32 * 1024 * 1024
_QUEST_STATES = ("Active", "Completed", "Failed")
_ITEMS = {name: row["guid"] for name, row in catalog("items").items()}
_DEFINITIONS = {
    "feats": a.feat_catalog(),
    "skills": a.skill_defs(),
    "languages": a.language_defs(),
    "proficiencies": a.weapon_armor_prof_defs(),
    "racial": {
        name: guid
        for name, guid in rf.available_racial(()).items()
        if rf.racial_grant_status(name)[0]
    },
}
_WEB_ERRORS_PT = {
    "Invalid save bytes.": "Não foi possível ler o save.",
    "Choose a valid catalog entry.": "Escolha uma opção da lista.",
    "Item not found.": "O item não está mais no inventário.",
    "Attunement verification failed.": "Não foi possível confirmar a sintonização.",
    "Invalid action.": "Ação inválida.",
    "Invalid hero.": "Personagem inválido.",
    "Unknown action.": "Ação desconhecida.",
    "Enter a save name without .sav.": "Digite o nome sem a extensão .sav.",
    "Export verification failed.": "Não foi possível validar a cópia do save.",
    "Unknown item.": "Item desconhecido.",
    "Item verification failed.": "Não foi possível confirmar a inclusão do item.",
    "Choose at least one ability.": "Escolha pelo menos um atributo.",
    "Invalid currency.": "Moeda inválida.",
    "Duplicate currency.": "A mesma moeda aparece duas vezes.",
    "Invalid faction or reputation.": "Facção ou reputação inválida.",
    "Invalid journal quest or status.": "Confira a missão e o estado no diário.",
    "Quest verification failed.": "Não foi possível confirmar a alteração da missão.",
    "Conflicting racial definition.": "Há um conflito entre os traços raciais.",
    "Choose XP or a target level.": "Escolha o valor de XP ou o nível desejado.",
    "Invalid hero": "Personagem inválido.",
    "Invalid repertoire owner": "O repertório não pertence a este personagem.",
    "Select a repertoire": "Escolha um repertório.",
    "Unknown spellcasting profile": "Repertório de conjuração desconhecido.",
    "No character class available for spell progression": "Nenhuma classe do personagem permite configurar a evolução das magias.",
    "Invalid class for spell progression": "Classe inválida para a evolução das magias.",
    "Select at least one spell": "Escolha pelo menos uma magia.",
    "Repertoire not found": "Repertório não encontrado.",
    "Invalid spellbook option": "Opção de grimório inválida.",
    "Spell absent from this list or protected by a spellbook": "A magia está fora da lista ou está protegida pelo grimório.",
    "No next-level forecast available": "Não há previsão de magias para o próximo nível.",
    "Select exactly the forecast cantrips and spells": "Selecione a quantidade indicada de truques e magias para o próximo nível.",
    "Spell forecast changed": "As opções do próximo nível mudaram. Confira a seleção.",
    "Invalid magic action": "Ação de magia inválida.",
    "This repertoire does not use a supported profile": "O editor ainda não oferece suporte a este repertório.",
    "Unknown magic operation": "Ação de magia desconhecida.",
    "Invalid repertoire index": "Repertório inválido.",
    "Repertoire selection changed": "A seleção de repertório mudou.",
    "Ambiguous spell repertoire": "Há mais de um repertório correspondente.",
    "Repertoire owner changed": "O repertório agora pertence a outra classe.",
    "Invalid spell": "Magia inválida.",
    "Select spells for this racial repertoire": "Escolha as magias para este repertório racial.",
    "Select a spell list": "Escolha uma lista de magias.",
    "This profile uses known spells": "Este repertório usa magias conhecidas.",
    "Cantrips are always ready": "Truques estão sempre disponíveis.",
}
_SKILLS_PT = {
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


def catalogs():
    """Return stable definition names, separate from translated display text."""
    return {
        **{kind: sorted(entries) for kind, entries in _DEFINITIONS.items()},
        "abilities": list(ABILITIES),
        "xp": list(a.XP[: a.MAX_PLAYER_LEVEL + 1]),
        "items": sorted(_ITEMS),
        "restrictions": {
            k: list(tags)
            for k, tags in a.armor_restrictions(_DEFINITIONS["proficiencies"]).items()
        },
        "racial_bulk": sorted(
            n for n in _DEFINITIONS["racial"] if rf.racial_bulk_selectable(n)
        ),
        "magic": magic.catalogs(),
    }


def labels(lang):
    """Set the session language and reuse reviewed translations where available."""
    global _language
    i18n.set_language(lang)
    _language = lang
    result = {}

    def put(key, name, description=""):
        result[key] = {"name": name, "description": description}

    for key in ABILITIES:
        put(key, i18n.display_name(key))
    for key, title in a.FACTIONS.items():
        put(key, i18n.tr(title))
    for key in rules.QUEST_NAMES:
        put(key, rules.quest_label(key))
    for key in _DEFINITIONS["skills"]:
        name = i18n.display_internal(key).replace("Medecine", "Medicine")
        put(key, _SKILLS_PT.get(key, name) if lang == "pt" else name)
    for key in _DEFINITIONS["languages"]:
        put(
            key, i18n.display_name(i18n.display_internal(key.removeprefix("Language_")))
        )
    for key, record in a.FEAT_DEFINITIONS.items():
        put(key, i18n.display_internal(key), i18n.feat_description(record))
    for key in _DEFINITIONS["racial"]:
        record = rf.racial_metadata(key)
        parts = [
            i18n.effect_label(record["type"]),
            i18n.display_name(record["content_pack"]),
            i18n.racial_note(rf.racial_grant_status(key)[1]),
        ]
        put(key, i18n.display_internal(key), " · ".join(parts))
    profs = a.proficiency_catalog()
    for key in _DEFINITIONS["proficiencies"]:
        categories = [
            i18n.tr(rules.ARMOR_LABELS.get(n, i18n.display_internal(n)))
            for n in profs[key]["proficiencies"]
        ]
        title = (
            i18n.tr(rules.PROF_NAMES[key])
            if key in rules.PROF_NAMES
            else i18n.display_internal(key)
        )
        put(key, title, ", ".join(categories))
    for key in _ITEMS:
        put(key, catalog_ui.label(key))
    for key in a.spell_catalog():
        put(key, rules.spell_label(key))
    return result


def _factions(save):
    return {
        name: value
        for name, (value, _) in a.factions(save).items()
        if name in a.FACTIONS
    }


def _quests(save):
    # Never expose internal scripts, outcomes, tutorials or compatibility records.
    return {
        name: status
        for name, (status, _) in a.quests(save).items()
        if status in _QUEST_STATES
        and rules.quest_kind(name) == "Possível missão do diário"
    }


def _item(save, idx, item):
    stack = item["stack"] or {}
    owner = a.attuned_owner(save, idx, item["guid"])
    return {
        "guid": str(item["guid"]),
        "name": item["name"],
        "area": "Backpack" if item["area"] == "Mochila" else "Equipped",
        "slot": item["slot"],
        "qty": stack.get("value", 1),
        "max": stack.get("max", 1),
        "editable": bool(stack.get("editable")),
        "attunable": a.attunement_eligible(save, idx, item),
        "attuned": bool(owner),
        "owner": owner,
    }


def _hero(save, idx):
    hero = save.heroes[idx]
    attrs = hero["attrs"]
    xp = attrs["Experience"]
    bounds = a.hero_path(save, idx)[-1][2:4]
    return {
        "name": hero["name"].strip(),
        "race": scalar_str(save.data, *child(save.data, *bounds, "RaceDefinition")),
        "subrace": scalar_str(
            save.data, *child(save.data, *bounds, "SubRaceDefinition")
        ),
        "classes": sorted(a.progression_classes(save, idx)),
        "level": hero["level"],
        "hp": hero["hp"],
        "max_hp": attrs["HitPoints"]["value"],
        "xp": xp["value"],
        "xp_min": xp["min"],
        "xp_max": xp["max"],
        "level_cap": a.xp_level_cap(save, idx),
        "abilities": {key: attrs[key]["value"] for key in ABILITIES},
        "limits": {key: attrs[key]["editable"] for key in ABILITIES},
        "items": [_item(save, idx, item) for item in hero["items"]],
        "feats": sorted(a.feats(save, idx)),
        "skills": sorted(a.skills(save, idx)),
        "languages": sorted(a.languages(save, idx)),
        "proficiencies": sorted(
            a.features(save, idx).keys() & _DEFINITIONS["proficiencies"].keys()
        ),
        "editor_proficiencies": sorted(a.editor_prof(save, idx)),
        "racial": sorted(rf.racial(save, idx)),
        "magic": magic.state(save, idx),
    }


def _snapshot(save, original, undo_count):
    return {
        "name": save.name,
        "campaign": save.campaign,
        "location": save.location,
        "heroes": [_hero(save, i) for i in range(len(save.heroes))],
        "coins": list(save.coin_values),
        "factions": _factions(save),
        "quests": _quests(save),
        "undo": undo_count,
        "dirty": save.data != original.data,
        "warnings": [
            f"{h['name'].strip()} — {i18n.tr(h['inventory_error'])}"
            for h in save.heroes
            if h["inventory_error"]
        ],
    }


def _loaded():
    need(_current is not None, i18n.tr("Escolha um arquivo .sav."))
    return _current


def _commit(save, original, history):
    """Only replace the live session after all readers accept the result."""
    global _current, _original, _history
    snapshot = _snapshot(save, original, len(history))
    _current, _original, _history = save, original, history
    return snapshot


def _localized(operation):
    # Separate worker sessions share the imported i18n and magic modules.
    @wraps(operation)
    def invoke(*args, **kwargs):
        i18n.set_language(_language)
        try:
            return operation(*args, **kwargs)
        except FormatError as error:
            translated = i18n.tr(str(error))
            if _language == "pt":
                translated = _WEB_ERRORS_PT.get(translated, translated)
                if translated.startswith("Invalid flag:"):
                    translated = "Opção inválida."
            if translated == str(error):
                raise
            raise FormatError(translated) from None

    return invoke


@_localized
def load(raw: bytes) -> dict:
    need(isinstance(raw, (bytes, bytearray, memoryview)), "Invalid save bytes.")
    save = Save(bytes(raw))
    return _commit(save, save, [])


@_localized
def state() -> dict:
    return _snapshot(_loaded(), _original, len(_history))


def checkpoint() -> bytes:
    """Keep the compressed file in the tab in case the worker stops."""
    return _loaded().raw


@_localized
def restore(raw: bytes) -> dict:
    """Recover the last applied edit while keeping Reset tied to the original."""
    _loaded()
    return _commit(Save(bytes(raw)), _original, [])


@_localized
def undo() -> dict:
    if not _history:
        return state()
    return _commit(Save(_history[-1]), _original, _history[:-1])


@_localized
def reset() -> dict:
    _loaded()
    return _commit(_original, _original, [])


def _flag(action, key, default=False):
    value = action.get(key, default)
    need(type(value) is bool, f"Invalid flag: {key}")
    return value


def _features(save, idx, action):
    kind = action["type"]
    definitions = _DEFINITIONS[kind]
    names = action.get("names")
    need(
        isinstance(names, list)
        and names
        and all(isinstance(n, str) and n in definitions for n in names),
        "Choose a valid catalog entry.",
    )
    names = list(dict.fromkeys(names))
    remove = _flag(action, "remove")
    if kind == "feats":
        if remove:
            have = a.feats(save, idx)
            return a.remove_feats(save, idx, [n for n in names if n in have])
        return a.add_feats(save, idx, [(n, definitions[n]) for n in names])
    if kind == "racial":
        selected = rf.racial(save, idx)
        for name in names:
            guid = definitions[name]
            need(selected.get(name, guid) == guid, "Conflicting racial definition.")
            if remove:
                selected.pop(name, None)
            else:
                selected[name] = guid
        return rf.replace_racial(save, idx, tuple(selected.items()))
    if kind == "proficiencies":
        owned = a.editor_prof(save, idx)
        metadata = a.proficiency_catalog()
        for name in names:
            if remove:
                if name in owned:
                    save = a.remove_prof(save, idx, name, definitions[name])
            else:
                grant = (
                    a.add_armor_category_prof
                    if metadata[name]["type"] == "Armor"
                    else a.add_weapon_category_prof
                )
                save = grant(save, idx, name, definitions[name])
        return save
    read, grant, revoke = (
        (a.skills, a.add_skill, a.remove_skill)
        if kind == "skills"
        else (a.languages, a.add_language, a.remove_language)
    )
    known = read(save, idx)
    for name in names:
        if remove and name in known:
            save = revoke(save, idx, name, definitions[name])
        elif not remove:
            save = grant(save, idx, name, definitions[name])
    return save


def _inventory(save, idx, action):
    kind = action["type"]
    if kind == "add_item":
        name = action.get("name")
        need(isinstance(name, str) and name in _ITEMS, "Unknown item.")
        raw, guid, _ = create_item.add(
            save, idx, _ITEMS[name], expanded=True, full=True
        )
        result = Save(raw)
        need(
            any(
                t["guid"] == guid and t["name"] == name
                for t in result.heroes[idx]["items"]
            ),
            "Item verification failed.",
        )
        return result
    matches = [
        it for it in save.heroes[idx]["items"] if str(it["guid"]) == action.get("guid")
    ]
    need(len(matches) == 1, "Item not found.")
    guid = matches[0]["guid"]
    if kind == "quantity":
        return Save(save.edit(quantities={(idx, guid): action.get("value")}))
    if kind == "remove_item":
        return a.remove_item(save, idx, guid)
    enable = _flag(action, "enable", None)
    result = a.attune(save, idx, guid, enable)
    expected = save.heroes[idx]["name"].split()[0] if enable else ""
    need(
        a.attuned_owner(result, idx, guid) == expected,
        "Attunement verification failed.",
    )
    return result


def _change(save, action):
    need(
        isinstance(action, dict) and isinstance(action.get("type"), str),
        "Invalid action.",
    )
    idx = action.get("hero", 0)
    need(type(idx) is int and 0 <= idx < len(save.heroes), "Invalid hero.")
    kind = action["type"]
    if kind == "magic":
        return magic.apply(save, idx, action)
    if kind in _DEFINITIONS:
        return _features(save, idx, action)
    if kind in ("add_item", "quantity", "remove_item", "attune"):
        return _inventory(save, idx, action)
    if kind == "heal":
        return Save(save.edit(heal=[idx]))
    if kind == "xp":
        if "level" in action:
            need("value" not in action, "Choose XP or a target level.")
            return a.level(save, idx, action["level"])
        return Save(save.edit({idx: {"Experience": action.get("value")}}))
    values = action.get("values")
    if kind == "abilities":
        need(
            isinstance(values, dict) and values and all(k in ABILITIES for k in values),
            "Choose at least one ability.",
        )
        cap = _flag(action, "cap40")
        return Save(
            save.edit(
                {idx: values},
                advanced=_flag(action, "advanced") or cap,
                natural_cap=40 if cap else None,
            )
        )
    if kind == "coins":
        need(
            isinstance(values, dict)
            and values
            and all(str(k) in ("0", "1", "3", "4") for k in values),
            "Invalid currency.",
        )
        amounts = {int(k): v for k, v in values.items()}
        need(len(amounts) == len(values), "Duplicate currency.")
        return Save(save.edit(coins=amounts))
    name = action.get("name")
    if kind == "reputation":
        value = action.get("value")
        need(
            isinstance(name, str) and name in _factions(save) and type(value) is int,
            "Invalid faction or reputation.",
        )
        return a.reputation(save, name, value)
    if kind == "quest":
        status = action.get("status")
        need(
            isinstance(name, str) and name in _quests(save) and status in _QUEST_STATES,
            "Invalid journal quest or status.",
        )
        result = a.quest_status(save, name, status)
        need(_quests(result).get(name) == status, "Quest verification failed.")
        return result
    raise FormatError("Unknown action.")


@_localized
def apply(action: dict) -> dict:
    save = _loaded()
    result = _change(save, action)
    if result.data == save.data:
        return state()
    history = _history[1 - _MAX_UNDO :] + [save.raw]
    while len(history) > 1 and sum(map(len, history)) > _UNDO_BYTES:
        history.pop(0)
    return _commit(result, _original, history)


@_localized
def export(name: str) -> bytes:
    """Build and reread a separate download without altering the working copy."""
    save = _loaded()
    need(
        isinstance(name, str) and not name.lower().endswith(".sav"),
        "Enter a save name without .sav.",
    )
    result = a.pack(save, rename_descriptor(save.data, name))
    need(
        result.name == name and rename_descriptor(result.data, save.name) == save.data,
        "Export verification failed.",
    )
    return result.raw
