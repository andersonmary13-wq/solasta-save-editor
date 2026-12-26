"""JSON-facing spell operations shared with the desktop save editor.

Keep the save as the single source of truth. Only spell names and repertoire
identities cross the web boundary. Serialized GUIDs come from local catalogs.
"""

import advanced05 as a
import i18n
import progression_check as progression
import racial_features as rf
import repertoire_removal as removal
import spell_profiles as rules
import wizard_spellbook as wb
from editor_core import i, need
from mystic_arcanum import ARCANUM_LEVELS, extra_spells, grant_arcanum
from permanent_catalogs import catalog


def catalogs():
    """Return selectable spell IDs, class profiles and optional subclass lists."""
    fields = (
        "class",
        "origin",
        "ability",
        "spell_knowledge",
        "spell_readyness",
        "focus_type",
        "slots_recharge",
        "unique_level_slots",
        "unlock",
        "restricted_schools",
        "spells",
        "content_pack",
        "slots_per_levels",
    )
    profiles = {}
    for feature, profile in a.spellcasting_profiles().items():
        info = {key: profile[key] for key in fields}
        info["subclass"] = profile.get("subclass", "")
        info["supplements"] = [
            dict(item, scope=f"supplement/{item['subclass']}/{item['feature']}")
            for item in profile["supplements"]
        ]
        profiles[feature] = info
    spells = {
        name: {k: d[k] for k in ("name", "level", "content_pack")}
        for name, d in catalog("spells").items()
        if d["selectable"]
    }
    return {"profiles": profiles, "spells": spells}


def _classes(save, idx):
    return {
        name: a.spellcasting_class_level(save, idx, name)
        for name in sorted(a.progression_classes(save, idx))
    }


def _books(save, idx):
    for book in wb.books(save, idx):
        _, spells, _, _, _, _, current, _ = wb.book_data(save, idx, book["guid"])
        yield {
            "guid": str(book["guid"]),
            "pages": i(save.data, current),
            "spells": list(spells),
        }


def _plan(save, idx, feature, host):
    plan = progression.next_choices(save, idx, feature, host)
    if plan is None:
        return None
    return {
        "level": plan.level,
        "cantrips": plan.cantrips,
        "spells": plan.spells,
        "cantripOptions": list(plan.cantrip_options),
        "options": list(plan.spell_options),
    }


def state(save, idx):
    """Describe actual lists, book inscriptions, spent uses and protected origins."""
    need(type(idx) is int and 0 <= idx < len(save.heroes), "Invalid hero")
    classes = _classes(save, idx)
    books = list(_books(save, idx))
    scribed = sorted({name for book in books for name in book["spells"]})
    paths = a.repertoires(save, idx)
    rows = []
    for rep, cls, race, feature in a.repertoire_info(save, idx):
        path = paths[rep]
        host = cls or a.repertoire_class(save, idx, rep)
        profile = None if race else a.spellcasting_profiles().get(feature)
        level = classes.get(host, 0)
        owned = bool(profile and removal.has_editor_origin(save, idx, feature, host))
        reason = removal.removal_error(save, idx, feature, host)
        lists = [
            list(a.pairs(save, path, k, "SpellDefinition.")[0]) for k in rules.LISTS
        ]
        extras = extra_spells(save, idx, rep)
        rows.append(
            {
                "index": rep,
                "feature": feature,
                "host": host,
                "race": race,
                "source": "editor" if owned else "native",
                "removable": owned and not reason,
                "reason": reason,
                "level": level,
                "slots": list(rules.slots(profile, level)) if profile else [],
                "spent": rules.spent_by_level(save, path),
                "arcanumSpent": rules.spent_by_level(save, path, arcanum=True),
                "prepareLimit": (
                    rules.preparation_estimate(save, idx, profile, level)
                    if profile
                    else 0
                ),
                "cantrips": lists[0],
                "known": lists[1],
                "prepared": lists[2],
                "extras": {tag: list(names) for tag, names in extras.items()},
                "scribed": scribed if feature == "CastSpellWizard" else [],
                "next": _plan(save, idx, feature, host) if owned else None,
            }
        )
    warnings = progression.warnings_for_hero(save, idx, i18n.LANG)
    if len(rows) > 1:
        warnings.append(
            "Com vários repertórios, só o último usa a fileira superior de Cast Spell. Magias de círculos altos dos outros podem ficar sem botão."
            if i18n.LANG == "pt"
            else "Only the last repertoire gets the top row of Cast Spell. Other repertoires may lose buttons for higher spell levels."
        )
    return {
        "classes": classes,
        "repertoires": rows,
        "books": books,
        "warnings": warnings,
    }


def _target(save, idx, action):
    """Resolve an existing owner first, without relying on mutable row order."""
    info = a.repertoire_info(save, idx)
    rep = action.get("rep")
    feature = action.get("feature")
    host = action.get("host") or ""
    need(isinstance(host, str), "Invalid repertoire owner")
    if rep is not None:
        need(type(rep) is int and 0 <= rep < len(info), "Invalid repertoire index")
        need(not feature or feature == info[rep][3], "Repertoire selection changed")
        feature = info[rep][3]
    need(isinstance(feature, str) and feature, "Select a repertoire")
    matches = [r for r, _, _, f in info if f == feature]
    if matches:
        need(len(matches) == 1, "Ambiguous spell repertoire")
        rep = matches[0]
        _, cls, race, _ = info[rep]
        owner = cls or a.repertoire_class(save, idx, rep)
        need(not host or host == owner, "Repertoire owner changed")
        return feature, owner, rep, race

    profile = a.spellcasting_profiles().get(feature)
    need(profile, "Unknown spellcasting profile")
    classes = _classes(save, idx)
    need(classes, "No character class available for spell progression")
    if not host:
        native = profile["class"]
        host = native if native in classes else max(classes, key=classes.get)
    need(host in classes, "Invalid class for spell progression")
    return feature, host, None, ""


def _selection(action):
    names = action.get("names")
    spells = catalog("spells")
    need(isinstance(names, list) and names, "Select at least one spell")
    for name in names:
        need(
            isinstance(name, str) and spells.get(name, {}).get("selectable"),
            "Invalid spell",
        )
    return list(dict.fromkeys(names))


def _forget(save, idx, rep, action):
    need(rep is not None, "Repertoire not found")
    erase = action.get("erase", False)
    need(type(erase) is bool, "Invalid spellbook option")
    names = _selection(action)
    path = a.repertoires(save, idx)[rep]
    prepared = action["op"] == "unprepare"
    kinds = [rules.PREPARED] if prepared else rules.LISTS
    present = {n for k in kinds for n in a.pairs(save, path, k, "SpellDefinition.")[0]}
    feature = a.repertoire_info(save, idx)[rep][3]
    if not prepared and feature == "CastSpellWarlock":
        present.update(extra_spells(save, idx, rep).get("MysticArcanum", {}))
    if not prepared and erase and feature == "CastSpellWizard":
        present.update(n for book in _books(save, idx) for n in book["spells"])
    need(
        set(names) <= present, "Spell absent from this list or protected by a spellbook"
    )
    for name in names:
        guid = a.spell_definition(name)["guid"]
        if prepared:
            save = a.remove_spell(save, idx, rep, rules.PREPARED, name, guid)
        else:
            save = rf.remove_spell(save, idx, rep, name, guid, remove_inscription=erase)
    return save


def _advance(save, idx, feature, host, names):
    plan = progression.next_choices(save, idx, feature, host)
    need(plan is not None, "No next-level forecast available")
    chosen = set(names)
    need(
        len(chosen) == plan.cantrips + plan.spells
        and len(chosen.intersection(plan.cantrip_options)) == plan.cantrips
        and len(chosen.intersection(plan.spell_options)) == plan.spells,
        "Select exactly the forecast cantrips and spells",
    )
    for name in names:
        save = rf.add_class_spell(
            save, idx, feature, host, name, a.spell_definition(name)["guid"]
        )
    check = progression.next_choices(save, idx, feature, host)
    need(
        check is not None and not check.cantrips and not check.spells,
        "Spell forecast changed",
    )
    return save


def apply(save, idx, action):
    """Apply a single operation to an in-memory Save. Never modify the input."""
    need(type(idx) is int and 0 <= idx < len(save.heroes), "Invalid hero")
    need(
        isinstance(action, dict) and action.get("type") == "magic",
        "Invalid magic action",
    )
    op = action.get("op")
    if op == "racial":
        for name in _selection(action):
            save = rf.add_racial_spell(
                save, idx, name, a.spell_definition(name)["guid"]
            )
        return save

    feature, host, rep, race = _target(save, idx, action)
    if op in ("forget", "unprepare"):
        return _forget(save, idx, rep, action)
    if op == "remove":
        need(rep is not None, "Repertoire not found")
        return removal.remove_editor_repertoire(save, idx, feature, host)
    if race:
        need(op == "add", "Select spells for this racial repertoire")
        for name in _selection(action):
            kind = (
                rules.CANTRIPS
                if a.spell_definition(name)["level"] == 0
                else rules.KNOWN
            )
            save = a.add_spell(
                save, idx, rep, kind, name, a.spell_definition(name)["guid"]
            )
        return save

    profile = a.spellcasting_profiles().get(feature)
    need(profile and host, "This repertoire does not use a supported profile")
    if op == "grant":
        return rf.ensure_class_spell_repertoire(save, idx, feature, host)
    if op == "starter":
        return rf.add_wizard_starter(save, idx, feature, host)
    if op == "advance":
        return _advance(save, idx, feature, host, _selection(action))
    if op == "arcanum":
        if action.get("scope") == "native":
            names = [
                n
                for n in profile["spells"]
                if a.spell_definition(n)["level"] in ARCANUM_LEVELS
            ]
        else:
            names = _selection(action)
        return grant_arcanum(save, idx, feature, host, names)

    limit = action.get("prepare", -1)
    if op == "batch":
        scope = action.get("scope")
        need(isinstance(scope, str), "Select a spell list")
        return rf.add_catalog_spell_batch(save, idx, feature, host, scope, limit)

    need(op in ("add", "prepare"), "Unknown magic operation")
    names = _selection(action)
    if op == "prepare":
        need(profile["spell_readyness"] == "Prepared", "This profile uses known spells")
        need(
            all(a.spell_definition(n)["level"] > 0 for n in names),
            "Cantrips are always ready",
        )
        limit = -1
    save = rf.ensure_class_spell_repertoire(save, idx, feature, host)
    rep = rf._class_spell_repertoire_index(save, idx, feature, host)
    level = a.spellcasting_class_level(save, idx, host)
    return rules.merge(save, idx, rep, profile, names, limit, level)
