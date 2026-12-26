"""Experimental structural edits; never writes originals. v0.5."""

import gzip
import json
import struct
import re
from pathlib import Path
from editor_core import Save, tag, chunk, field, need, i, u, string_field
from inventory import children, child, scalar_str
from expansion import block, header_integer, scalar
from advanced_rules052 import compatible, PREPARED_CLASSES, CLASS_ONLY
from permanent_catalogs import (
    catalog as permanent_catalog,
    spellcasting_profiles as permanent_spellcasting_profiles,
    class_definition_guids,
)

MAX_PLAYER_LEVEL = 16
XP = (
    0,
    0,
    300,
    900,
    2700,
    6500,
    14000,
    23000,
    34000,
    48000,
    64000,
    85000,
    100000,
    120000,
    140000,
    165000,
    195000,
    225000,
    265000,
    305000,
    355000,
)
FACTIONS = {
    "Antiquarians": "Antiquaristas",
    "Arcaneum": "Arcaneum",
    "ChurchOfEinar": "Igreja de Einar",
    "CircleOfDanantar": "Círculo de Danantar",
    "Principality": "Principado de Masgarth",
    "Scavengers": "Catadores",
    "TowerOfKnowledge": "Torre do Conhecimento",
}

_FEAT_CATALOG_DATA = json.loads(
    Path(__file__).with_name("feat_catalog.json").read_text(encoding="utf-8")
)
need(
    _FEAT_CATALOG_DATA.get("feat_count") == len(_FEAT_CATALOG_DATA.get("feats", {}))
    and _FEAT_CATALOG_DATA.get("source", {}).get("content_pack") == "BaseGame",
    "Permanent feat catalog is incomplete or has an unsupported source",
)


def _feat_summary(data):
    effects = (
        ", ".join(
            kind.removeprefix("FeatureDefinition") for kind in data["feature_types"]
        )
        or "No direct feature types recorded"
    )
    requirements = data["prerequisites"]
    notes = []
    if requirements["compatible_classes"]:
        notes.append(
            "classes compativeis: " + ", ".join(requirements["compatible_classes"])
        )
    if requirements["must_cast_spells"]:
        notes.append("exige conjuracao")
    if requirements["compatible_races"]:
        notes.append(
            "racas compativeis: " + ", ".join(requirements["compatible_races"])
        )
    if requirements["minimal_ability_score"]:
        score = requirements["minimal_ability_score"]
        notes.append(f'atributo minimo: {score["name"]} {score["value"]}+')
    if requirements["armor_proficiency"]:
        notes.append(
            "proficiencia de armadura: " + requirements["armor_proficiency"]["category"]
        )
    if requirements["known_feats"]:
        notes.append("talentos exigidos: " + ", ".join(requirements["known_feats"]))
    if requirements["family_tag"]:
        notes.append("familia exclusiva: " + requirements["family_tag"])
    prerequisite_text = "Requisitos originais de criacao (apenas informativos): " + (
        ", ".join(notes) if notes else "nenhum registrado"
    )
    return f"Tipos de efeitos: {effects}. {prerequisite_text}."


FEAT_DEFINITIONS = {
    name: {
        "guid": feat["guid"],
        "features": tuple((item["name"], item["guid"]) for item in feat["features"]),
        "powers": tuple((item["name"], item["guid"]) for item in feat["powers"]),
        "power_specs": tuple(feat["powers"]),
        "feature_types": tuple(feat["feature_types"]),
        "dependencies": tuple(feat["dependencies"]),
        "prerequisites": feat["prerequisites"],
        "must_cast_spells": feat["prerequisites"]["must_cast_spells"],
        "summary": _feat_summary(feat),
    }
    for name, feat in _FEAT_CATALOG_DATA["feats"].items()
}


def path(b, names, root=()):
    out = list(root)
    a, z = out[-1][2:4] if out else (0, len(b))
    for k in names:
        p, a, z = child(b, a, z, k)
        out.append((k, p, a, z))
    return out


def hero_path(s, idx):
    b = s.data
    out = path(b, ["Game", "Campaign", "Party", "CharactersList"])
    hs = list(children(b, *out[-1][2:4]))
    need(0 <= idx < len(hs), "Herói inválido")
    out.append(hs[idx])
    return path(b, ["RulesetCharacter"], out)


def pack(s, b):
    result = gzip.compress(bytes(b), mtime=0)
    check = Save(result)
    need(
        check.data == bytes(b) and all(not h["inventory_error"] for h in check.heroes),
        "Releitura inválida",
    )
    return check


def splice(s, parents, p, z, new, patches=()):
    b = bytearray(s.data)
    d = len(new) - (z - p)
    for k, q, a, e in parents:
        need(a <= p <= z <= e, "Ancestral inválido")
        at = q + len(tag(k))
        struct.pack_into("<I", b, at, u(b, at) + d)
    for at, v in patches:
        struct.pack_into("<i", b, at, v)
    b[p:z] = new
    return pack(s, b)


def scalar_i(k, v):
    return block(k, payload=struct.pack("<i", v))


def text(b, a, z):
    n = b[a]
    need(a + 1 + n <= z and n < 128, "Texto inválido")
    return b[a + 1 : a + 1 + n].decode("utf-8"), a + 1 + n


def pairs(s, path_, countkey, prefix):
    b = s.data
    entries = list(children(b, *path_[-1][2:4]))
    j = next(j for j, x in enumerate(entries) if x[0] == countkey)
    _, p, a, z = entries[j]
    need(z - a == 4, "Count inválido")
    n = i(b, a)
    need(0 <= n <= 1000, "Contagem inválida")
    out = {}
    end = z
    for k in range(n):
        x, y = entries[j + 1 + 2 * k : j + 3 + 2 * k]
        need(
            x[0] == f"{prefix}{k}" and y[0] == f"{prefix}{k}StringGuid",
            "Lista de definições incompatível",
        )
        name = scalar_str(b, *x[1:])
        g = scalar_str(b, *y[1:])
        out[name] = g
        end = y[3]
    return out, a, end, n


def existing_definition(old, name, guid):
    need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "GUID inválido")
    if name not in old:
        return False
    need(
        old[name].casefold() == guid.casefold(),
        "Definição existente com GUID diferente",
    )
    return True


def add_pair(s, path_, countkey, prefix, name, guid):
    old, at, end, n = pairs(s, path_, countkey, prefix)
    if existing_definition(old, name, guid):
        return s
    new = scalar(f"{prefix}{n}", name) + scalar(f"{prefix}{n}StringGuid", guid)
    return splice(s, path_, end, end, new, [(at, n + 1)])


def _remove_pair(s, path_, countkey, prefix, name, guid):
    old, _, _, n = pairs(s, path_, countkey, prefix)
    if name not in old:
        return s
    existing_definition(old, name, guid)
    need(len(old) == n, "Duplicate definition entries are not supported")
    entries = list(children(s.data, *path_[-1][2:4]))
    count_index = next(
        (j for j, entry in enumerate(entries) if entry[0] == countkey), None
    )
    need(count_index is not None, f"Missing feat list: {countkey}")
    pairs_to_keep = []
    removed = False
    for j in range(n):
        name_entry = entries[count_index + 1 + j * 2]
        guid_entry = entries[count_index + 2 + j * 2]
        need(
            name_entry[0] == f"{prefix}{j}"
            and guid_entry[0] == f"{prefix}{j}StringGuid",
            "Definition list is not sequential",
        )
        current_name = scalar_str(s.data, *name_entry[1:])
        current_guid = scalar_str(s.data, *guid_entry[1:])
        if current_name == name:
            need(
                current_guid.casefold() == guid.casefold(),
                f"Trained feat exists with a different GUID: {name}",
            )
            removed = True
        else:
            pairs_to_keep.append((current_name, current_guid))
    need(removed, f"Trained feat not found: {name}")
    start = entries[count_index][1]
    end = entries[count_index + 2 * n][3]
    payload = scalar_i(countkey, len(pairs_to_keep))
    for j, (current_name, current_guid) in enumerate(pairs_to_keep):
        payload += scalar(f"{prefix}{j}", current_name)
        payload += scalar(f"{prefix}{j}StringGuid", current_guid)
    delta = len(payload) - (end - start)
    result = splice(s, path_, start, end, payload)
    updated_path = [(k, p, a, z + delta) for k, p, a, z in path_]
    updated = pairs(result, updated_path, countkey, prefix)[0]
    need(
        name not in updated and updated == dict(pairs_to_keep),
        "Feat removal verification failed",
    )
    return result


def factions(s):
    b = s.data
    pp = path(b, ["Game", "GameFactionManager", "FactionRelations"])
    k, p, a, z = pp[-1]
    n = i(b, field(b, p + len(tag(k)) + 8, a, "Count", 4))
    out = {}
    for _ in range(n):
        name, a = text(b, a, z)
        out[name] = (i(b, a), a)
        a += 4
    need(a == z, "Mapa de facções inválido")
    return out


def reputation(s, name, v):
    need(-100 <= v <= 100, "Reputação fora de -100 a 100")
    old, p = factions(s)[name]
    b = bytearray(s.data)
    struct.pack_into("<i", b, p, v)
    out = pack(s, b)
    need(factions(out)[name][0] == v, "Reputação divergente")
    return out


def xp_level_cap(s, idx):
    """Respect the loaded campaign's two ceilings without modifying either one."""
    attrs = s.heroes[idx]["attrs"]
    top = min(attrs["CharacterLevel"]["max"], MAX_PLAYER_LEVEL)
    return max(
        (n for n in range(1, top + 1) if XP[n] <= attrs["Experience"]["max"]), default=0
    )


def target_xp(s, idx, n):
    need(
        type(n) is int and 1 <= n <= xp_level_cap(s, idx),
        "Nível fora dos limites deste save.",
    )
    need(n >= s.heroes[idx]["level"], "Não reduz níveis já adquiridos")
    return XP[n]


def level(s, idx, n):
    return Save(s.edit({idx: {"Experience": target_xp(s, idx, n)}}))


def skills(s, idx):
    return pairs(s, hero_path(s, idx), "TrainedSkillsCount", "Skills.")[0]


def skill_defs(saves=()):
    out = {
        name: definition["guid"]
        for name, definition in permanent_catalog("skills").items()
    }
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for idx in range(len(save.heroes)):
            for name, guid in skills(save, idx).items():
                need(
                    name not in out or out[name].casefold() == guid.casefold(),
                    f"Conflicting skill GUID: {name}",
                )
                out[name] = guid
    return dict(sorted(out.items()))


def add_skill(s, idx, name, guid):
    _validate_catalog_guid("skills", name, guid)
    return add_pair(s, hero_path(s, idx), "TrainedSkillsCount", "Skills.", name, guid)


def remove_skill(s, idx, name, guid):
    _validate_catalog_guid("skills", name, guid)
    return _remove_pair(
        s, hero_path(s, idx), "TrainedSkillsCount", "Skills.", name, guid
    )


def languages(s, idx):
    return pairs(s, hero_path(s, idx), "TrainedLanguagesCount", "Feats.")[0]


def language_defs(saves=()):
    out = {
        name: definition["guid"]
        for name, definition in permanent_catalog("languages").items()
    }
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for idx in range(len(save.heroes)):
            for name, guid in languages(save, idx).items():
                need(
                    name not in out or out[name].casefold() == guid.casefold(),
                    f"Conflicting language GUID: {name}",
                )
                out[name] = guid
    return dict(sorted(out.items()))


def add_language(s, idx, name, guid):
    _validate_catalog_guid("languages", name, guid)
    return add_pair(s, hero_path(s, idx), "TrainedLanguagesCount", "Feats.", name, guid)


def remove_language(s, idx, name, guid):
    _validate_catalog_guid("languages", name, guid)
    return _remove_pair(
        s, hero_path(s, idx), "TrainedLanguagesCount", "Feats.", name, guid
    )


def _validate_catalog_guid(catalog_name, name, guid):
    definitions = permanent_catalog(catalog_name)
    if name in definitions:
        need(
            definitions[name]["guid"].casefold() == guid.casefold(),
            f"GUID does not match the permanent catalog: {name}",
        )


def feats(s, idx):
    return pairs(s, hero_path(s, idx), "TrainedFeatsCount", "Feats.")[0]


def feat_catalog(saves=()):
    """Permanent feat IDs plus real trained feats observed in supplied saves."""
    out = {name: definition["guid"] for name, definition in FEAT_DEFINITIONS.items()}
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for idx in range(len(save.heroes)):
            for name, guid in feats(save, idx).items():
                need(
                    name not in out or out[name].casefold() == guid.casefold(),
                    f"Conflicting feat GUID: {name}",
                )
                out[name] = guid
    return dict(sorted(out.items()))


def validate_feat_reference(name, guid):
    need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "GUID de talento inválido")
    definition = FEAT_DEFINITIONS.get(name)
    if definition is not None:
        need(
            definition["guid"].casefold() == guid.casefold(),
            f"GUID de talento não corresponde ao catálogo: {name}",
        )


def validate_feat_prerequisites(s, idx, name):
    """Return original creation constraints as information; never gate save edits."""
    definition = FEAT_DEFINITIONS.get(name)
    return definition["prerequisites"] if definition else {}


def _usable_power_record(name, guid, max_uses=1, remaining_uses=None):
    need(
        re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None,
        "Usable power GUID is invalid",
    )
    if remaining_uses is None:
        remaining_uses = max_uses
    need(
        type(max_uses) is int
        and type(remaining_uses) is int
        and max_uses >= 0
        and 0 <= remaining_uses <= max_uses,
        "Usable power charges are invalid",
    )
    header = header_integer("MaxUses", max_uses)
    header += header_integer("RemainingUses", remaining_uses)
    payload = (
        scalar("PowerDefinition", name)
        + scalar("PowerDefinitionStringGuid", guid)
        + scalar("OriginClass", "")
        + scalar("OriginClassStringGuid", "")
        + scalar("OriginRace", "")
        + scalar("OriginRaceStringGuid", "")
    )
    return block("UsablePowersItem", header=header, payload=payload)


def _usable_power_path(s, idx):
    return path(s.data, ["UsablePowers"], hero_path(s, idx))


def _usable_power_definitions(s, idx):
    powers_path = _usable_power_path(s, idx)
    out = []
    for item in children(s.data, *powers_path[-1][2:4]):
        name, start, a, z = item
        need(name == "UsablePowersItem", "UsablePowersItem inválido")
        power = scalar_str(s.data, *child(s.data, a, z, "PowerDefinition"))
        guid = scalar_str(s.data, *child(s.data, a, z, "PowerDefinitionStringGuid"))
        out.append((power, guid, start, z))
    return powers_path, out


def _usable_power_has_nonfeat_origin(s, idx, name, guid):
    powers_path = _usable_power_path(s, idx)
    for item_name, _, a, z in children(s.data, *powers_path[-1][2:4]):
        need(item_name == "UsablePowersItem", "UsablePowersItem inválido")
        power = scalar_str(s.data, *child(s.data, a, z, "PowerDefinition"))
        existing_guid = scalar_str(
            s.data, *child(s.data, a, z, "PowerDefinitionStringGuid")
        )
        if power != name:
            continue
        need(
            existing_guid.casefold() == guid.casefold(),
            f"Usable power exists with a different GUID: {name}",
        )
        values = {
            field_name: scalar_str(s.data, *child(s.data, a, z, field_name))
            for field_name in ("OriginClass", "OriginRace")
        }
        if values["OriginClass"] or values["OriginRace"]:
            return True
    active_features = features(s, idx)
    return active_features.get(name, "").casefold() == guid.casefold()


def _add_usable_power(s, idx, name, guid, max_uses=1):
    powers_path, items = _usable_power_definitions(s, idx)
    matches = [
        (power, existing_guid) for power, existing_guid, _, _ in items if power == name
    ]
    need(len(matches) <= 1, f"Duplicate usable power: {name}")
    if matches:
        need(
            matches[0][1].casefold() == guid.casefold(),
            f"Usable power exists with a different GUID: {name}",
        )
        return s
    _, parent, a, z = powers_path[-1]
    count_field = field(s.data, parent + len(tag("UsablePowers")) + 8, a, "Count", 4)
    count = i(s.data, count_field)
    need(count == len(items), "UsablePowers count mismatch")
    return splice(
        s,
        powers_path,
        z,
        z,
        _usable_power_record(name, guid, max_uses),
        [(count_field, count + 1)],
    )


def _remove_usable_power(s, idx, name, guid):
    powers_path, items = _usable_power_definitions(s, idx)
    matches = [
        (power, existing_guid) for power, existing_guid, _, _ in items if power == name
    ]
    for _, existing_guid in matches:
        need(
            existing_guid.casefold() == guid.casefold(),
            f"Usable power exists with a different GUID: {name}",
        )
    if not matches:
        return s
    _, parent, a, z = powers_path[-1]
    count_field = field(s.data, parent + len(tag("UsablePowers")) + 8, a, "Count", 4)
    count = i(s.data, count_field)
    need(count == len(items), "UsablePowers count mismatch")
    # Rebuild from untouched item records so max-use state and unrelated powers survive.
    keep = [(start, end) for power, _, start, end in items if power != name]
    begin = items[0][2]
    end = items[-1][3]
    payload = b"".join(s.data[start:stop] for start, stop in keep)
    return splice(
        s, powers_path, begin, end, payload, [(count_field, count - len(matches))]
    )


def add_feat(s, idx, name, guid):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    validate_feat_reference(name, guid)
    result = add_pair(s, hero_path(s, idx), "TrainedFeatsCount", "Feats.", name, guid)
    for power in FEAT_DEFINITIONS.get(name, {}).get("power_specs", ()):
        need(
            power["uses_determination"] == "Fixed",
            f'Unsupported power use determination for feat power: {power["name"]}',
        )
        max_uses = power["fixed_uses_per_recharge"]
        need(
            type(max_uses) is int and max_uses > 0,
            f'Invalid fixed uses for feat power: {power["name"]}',
        )
        result = _add_usable_power(result, idx, power["name"], power["guid"], max_uses)
    return result


def remove_feat(s, idx, name, guid):
    """Remove a trained feat and its feat-owned serialized usable powers."""
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    validate_feat_reference(name, guid)
    old = feats(s, idx)
    if name not in old:
        result = s
    else:
        need(
            old[name].casefold() == guid.casefold(),
            f"Trained feat exists with a different GUID: {name}",
        )
        result = _remove_pair(
            s, hero_path(s, idx), "TrainedFeatsCount", "Feats.", name, guid
        )
    remaining = feats(result, idx)
    for power, power_guid in FEAT_DEFINITIONS.get(name, {}).get("powers", ()):
        still_granted = any(
            (power, power_guid) in FEAT_DEFINITIONS.get(other, {}).get("powers", ())
            for other in remaining
        )
        if not still_granted and not _usable_power_has_nonfeat_origin(
            result, idx, power, power_guid
        ):
            result = _remove_usable_power(result, idx, power, power_guid)
    return result


def replace_feat(s, idx, old_name, old_guid, new_name, new_guid):
    """Replace one trained feat without leaving its tracked feature powers behind."""
    need(old_name != new_name, "Replacement feat must be different")
    validate_feat_reference(old_name, old_guid)
    validate_feat_reference(new_name, new_guid)
    current = feats(s, idx)
    if old_name not in current:
        if current.get(new_name, "").casefold() == new_guid.casefold():
            return s
        raise ValueError(f"Trained feat not found for replacement: {old_name}")
    need(
        current[old_name].casefold() == old_guid.casefold(),
        f"Trained feat exists with a different GUID: {old_name}",
    )
    result = remove_feat(s, idx, old_name, old_guid)
    return add_feat(result, idx, new_name, new_guid)


def add_feats(s, idx, definitions):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Herói inválido")
    result = s
    for name, guid in definitions:
        result = add_feat(result, idx, name, guid)
    return result


def add_all_feats(s, idx):
    return add_feats(s, idx, feat_catalog(s).items())


def remove_feats(s, idx, names=None):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Herói inválido")
    current = feats(s, idx)
    catalog = feat_catalog(s)
    selected = (
        list(current.items())
        if names is None
        else [
            (name, current.get(name, catalog.get(name)))
            for name in names
            if name in current or name in catalog
        ]
    )
    result = s
    for name, guid in selected:
        result = remove_feat(result, idx, name, guid)
    return result


def remove_all_feats(s, idx):
    return remove_feats(s, idx)


def features(s, idx):
    b = s.data
    hp = hero_path(s, idx)
    list(children(b, *hp[-1][2:4]))
    out = {}
    n = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    for j in range(n):
        vals, at, end, c = pairs(
            s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}."
        )
        out.update(vals)
    return out


def features_for_tag(s, idx, target):
    hp = hero_path(s, idx)
    b = s.data
    count = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    matches = []
    for j in range(count):
        if scalar_str(b, *child(b, *hp[-1][2:4], f"Tag{j}")) == target:
            matches.append(
                pairs(s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.")[0]
            )
    need(len(matches) <= 1, f"Duplicate feature tag: {target}")
    return matches[0] if matches else {}


def add_tagged_feature(s, idx, target, name, guid):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    need(target.startswith("03Class"), "Tag de característica inválida")
    need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "GUID inválido")
    current = features(s, idx)
    if name in current:
        existing_definition(current, name, guid)
        return s

    hp = hero_path(s, idx)
    b = s.data
    count = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    for j in range(count):
        if scalar_str(b, *child(b, *hp[-1][2:4], f"Tag{j}")) == target:
            return add_pair(
                s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.", name, guid
            )

    _, count_at, _ = child(b, *hp[-1][2:4], "TagsCount")
    insert_at, _, _ = child(b, *hp[-1][2:4], "TrainedFightingStylesCount")
    new = (
        scalar(f"Tag{count}", target)
        + scalar_i(f"FeaturesCount{count}", 1)
        + scalar(f"FeatureDefinition.Tag{count}.0", name)
        + scalar(f"FeatureDefinition.Tag{count}.0StringGuid", guid)
    )
    result = splice(s, hp, insert_at, insert_at, new, [(count_at, count + 1)])
    need(
        features_for_tag(result, idx, target).get(name, "").casefold()
        == guid.casefold(),
        "Tagged feature was not serialized",
    )
    return result


def proficiency_catalog():
    return permanent_catalog("proficiencies")


def prof_defs(saves=()):
    out = {name: item["guid"] for name, item in proficiency_catalog().items()}
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for idx in range(len(save.heroes)):
            for name, guid in features(save, idx).items():
                if name.startswith("Proficiency"):
                    need(
                        name not in out or out[name].casefold() == guid.casefold(),
                        f"Conflicting proficiency GUID: {name}",
                    )
                    out[name] = guid
    return dict(sorted(out.items()))


def weapon_armor_prof_defs(saves=()):
    metadata = proficiency_catalog()
    return {
        name: guid
        for name, guid in prof_defs(saves).items()
        if metadata.get(name, {}).get("type") in ("Armor", "Weapon")
        and metadata.get(name, {}).get("proficiencies")
    }


def armor_restrictions(names):
    """Material restrictions attached to the given armor features, by definition."""
    catalog = proficiency_catalog()
    return {
        name: tuple(catalog[name]["forbiddenItemTags"])
        for name in names
        if catalog.get(name, {}).get("type") == "Armor"
        and catalog[name]["forbiddenItemTags"]
    }


def validate_prof_reference(name, guid):
    """Allow custom definitions, but never alias a catalog GUID under a different name."""
    need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "GUID inválido")
    catalog = proficiency_catalog()
    if name in catalog:
        valid = guid.casefold() == catalog[name]["guid"]
    else:
        valid = all(guid.casefold() != entry["guid"] for entry in catalog.values())
    need(valid, "O nome e o GUID da proficiência não correspondem ao catálogo.")


def armor_prof_defs(s):
    """Definitions whose official FeatureDefinitionProficiency type is Armor."""
    return {
        name: definition["guid"]
        for name, definition in proficiency_catalog().items()
        if definition["type"] == "Armor" and definition.get("proficiencies")
    }


def weapon_prof_defs(s):
    """Definitions whose official FeatureDefinitionProficiency type is Weapon."""
    return {
        name: definition["guid"]
        for name, definition in proficiency_catalog().items()
        if definition["type"] == "Weapon" and definition.get("proficiencies")
    }


def add_armor_category_prof(s, idx, name, guid):
    """Add an armor proficiency by the game feature, not by a visual-name guess."""
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    definition = proficiency_catalog().get(name, {})
    need(
        definition.get("type") == "Armor" and definition.get("proficiencies"),
        "Definição não é de armadura",
    )
    need(
        re.fullmatch("[0-9a-fA-F]{32}", guid) is not None,
        "GUID de proficiência inválido",
    )
    _validate_catalog_guid("proficiencies", name, guid)
    return add_prof(s, idx, name, guid)


def add_weapon_category_prof(s, idx, name, guid):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    definition = proficiency_catalog().get(name, {})
    need(
        definition.get("type") == "Weapon" and definition.get("proficiencies"),
        "Definição não é de arma",
    )
    _validate_catalog_guid("proficiencies", name, guid)
    return add_prof(s, idx, name, guid)


def add_prof(s, idx, name, guid):
    validate_prof_reference(name, guid)
    definition = proficiency_catalog().get(name, {})
    if definition.get("type") in ("Armor", "Weapon"):
        need(
            definition.get("proficiencies"),
            f"Proficiency has no applicable categories: {name}",
        )
    hp = hero_path(s, idx)
    b = s.data
    if existing_definition(features(s, idx), name, guid):
        return s
    _, a, z = child(b, *hp[-1][2:4], "TagsCount")
    n = i(b, a)
    p, _, _ = child(b, *hp[-1][2:4], "TrainedFightingStylesCount")
    new = (
        scalar(f"Tag{n}", "03ClassEditorProficiency")
        + scalar_i(f"FeaturesCount{n}", 1)
        + scalar(f"FeatureDefinition.Tag{n}.0", name)
        + scalar(f"FeatureDefinition.Tag{n}.0StringGuid", guid)
    )
    # Reuse a dedicated tag for further grants, rather than create duplicate tags.
    for j in range(n):
        if (
            scalar_str(b, *child(b, *hp[-1][2:4], f"Tag{j}"))
            == "03ClassEditorProficiency"
        ):
            return add_pair(
                s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.", name, guid
            )
    return splice(s, hp, p, p, new, [(a, n + 1)])


def editor_prof(s, idx):
    hp = hero_path(s, idx)
    b = s.data
    count = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    for j in range(count):
        if (
            scalar_str(b, *child(b, *hp[-1][2:4], f"Tag{j}"))
            == "03ClassEditorProficiency"
        ):
            return pairs(s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.")[0]
    return {}


def remove_prof(s, idx, name, guid):
    _validate_catalog_guid("proficiencies", name, guid)
    hp = hero_path(s, idx)
    b = s.data
    count = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    for j in range(count):
        if (
            scalar_str(b, *child(b, *hp[-1][2:4], f"Tag{j}"))
            == "03ClassEditorProficiency"
        ):
            owned, _, _, _ = pairs(
                s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}."
            )
            if name in owned:
                return _remove_pair(
                    s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.", name, guid
                )
    raise ValueError(f"{name}: no editor-owned proficiency grant to remove")


def repertoires(s, idx):
    hp = path(s.data, ["SpellRepertoires"], hero_path(s, idx))
    return [hp + [r] for r in children(s.data, *hp[-1][2:4])]


def repertoire_info(s, idx):
    out = []
    for r, rp in enumerate(repertoires(s, idx)):
        a, z = rp[-1][2:4]
        vals = {
            k: scalar_str(s.data, *child(s.data, a, z, k))
            for k in ("SpellCastingFeature", "SpellCastingClass", "SpellCastingRace")
        }
        out.append(
            (
                r,
                vals["SpellCastingClass"],
                vals["SpellCastingRace"],
                vals["SpellCastingFeature"],
            )
        )
    return out


def hero_subclasses(s, idx):
    """Read the game's class-to-subclass map without changing class identity."""
    b = s.data
    p, start, end = child(b, *hero_path(s, idx)[-1][2:], "ClassesAndSubclasses")
    count = i(b, field(b, p + len(tag("ClassesAndSubclasses")) + 8, start, "Count", 4))
    result = {}
    need(0 <= count <= 100, "Invalid subclass count")
    for _ in range(count):
        cls, start = text(b, start, end)
        subclass, start = text(b, start, end)
        need(cls and cls not in result, "Ambiguous subclass owner")
        result[cls] = subclass
    need(start == end, "Invalid class/subclass map")
    return result


def repertoire_class(s, idx, rep):
    """Resolve a native subclass the way ComputeSubclassLevel resolves its owner."""
    path = repertoires(s, idx)[rep][-1]
    cls = scalar_str(s.data, *child(s.data, *path[2:], "SpellCastingClass"))
    if cls:
        return cls
    sub = scalar_str(s.data, *child(s.data, *path[2:], "SpellCastingSubclass"))
    if not sub:
        return ""
    owners = [c for c, n in hero_subclasses(s, idx).items() if n == sub]
    need(len(owners) <= 1, "Ambiguous subclass owner")
    return owners[0] if owners else ""


def progression_classes(s, idx):
    """Only a class in ClassesHistory may supply a hero's actual casting level."""
    _, x, z = child(s.data, *hero_path(s, idx)[-1][2:], "ClassesHistory")
    return {
        scalar_str(s.data, p, a, e)
        for key, p, a, e in children(s.data, x, z)
        if key == "ClassesHistoryItem"
    }


def hero_classes(s, idx):
    # Repertoire classes are sufficient for these class-specific magical accessories;
    # noncasters may also have the class in the hero's class list.
    classes = {c for _, c, _, _ in repertoire_info(s, idx) if c}
    return classes | progression_classes(s, idx)


def spell_targets(s, idx, name, can):
    """Prefer a class repertoire already containing the spell, then class over ancestry.
    Multiple candidate class repertoires are left for the UI to disambiguate.
    Returns (index, class, race, feature) candidates."""
    info = [
        (r, cls or repertoire_class(s, idx, r), race, feature)
        for r, cls, race, feature in repertoire_info(s, idx)
    ]
    keys = (
        ("KnownCantripsCount",) if can else ("KnownSpellsCount", "PreparedSpellsCount")
    )

    def knows(row):
        return any(
            name in pairs(s, repertoires(s, idx)[row[0]], k, "SpellDefinition.")[0]
            for k in keys
        )

    existing = [r for r in info if knows(r)]
    classes = [r for r in info if r[1]]
    # A spell can be learned independently in more than one repertoire.
    return list(dict.fromkeys(existing + classes + (info if can else [])))


def spell_registration(cls, can):
    if can:
        return ("KnownCantripsCount",)
    if cls in PREPARED_CLASSES:
        return ("KnownSpellsCount", "PreparedSpellsCount")
    return ("KnownSpellsCount",)


def spell_registration_for_feature(feature_name, cls, can):
    if can:
        return ("KnownCantripsCount",)
    profile = spellcasting_profiles().get(feature_name)
    if profile:
        if profile["spell_knowledge"] == "WholeList":
            return ("PreparedSpellsCount",)
        if profile["spell_readyness"] == "Prepared":
            return ("KnownSpellsCount", "PreparedSpellsCount")
        return ("KnownSpellsCount",)
    return spell_registration(cls, False)


def spell_defs(s):
    out = {}
    for j in range(len(s.heroes)):
        for rp in repertoires(s, j):
            for k in ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount"):
                for n, g in pairs(s, rp, k, "SpellDefinition.")[0].items():
                    out[n] = (g, k == "KnownCantripsCount")
    return out


def spell_catalog(saves=()):
    """Permanent real spell names/GUIDs plus any additional save references."""
    out = {
        name: definition["guid"]
        for name, definition in permanent_catalog("spells").items()
    }
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for name, (guid, _) in spell_defs(save).items():
            need(
                name not in out or out[name].casefold() == guid.casefold(),
                f"Conflicting spell GUID: {name}",
            )
            out[name] = guid
    return dict(sorted(out.items()))


def spell_definition(name):
    return permanent_catalog("spells").get(name)


def spellcasting_profiles():
    return permanent_spellcasting_profiles()


def spellcasting_class_guids():
    return class_definition_guids()


def spellcasting_class_level(s, idx, class_name):
    hp = hero_path(s, idx)
    history = child(s.data, *hp[-1][2:4], "ClassesHistory")
    return sum(
        scalar_str(s.data, p, a, z) == class_name
        for name, p, a, z in children(s.data, history[1], history[2])
        if name == "ClassesHistoryItem"
    )


def add_spell(s, idx, rep, kind, name, guid):
    need(
        kind in ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount"),
        "Tipo de magia inválido",
    )
    definition = spell_definition(name)
    if definition is not None:
        need(
            definition["guid"].casefold() == guid.casefold(),
            f"GUID does not match the permanent spell catalog: {name}",
        )
        need(
            definition.get("selectable", True),
            f"Spell is an internal, hidden, or unimplemented definition: {name}",
        )
        need(
            (kind == "KnownCantripsCount") == (definition["level"] == 0),
            f"Spell level does not match the selected repertoire list: {name}",
        )
    rp = repertoires(s, idx)[rep]
    result = add_pair(s, rp, kind, "SpellDefinition.", name, guid)
    if (
        kind != "KnownCantripsCount"
        and repertoire_info(result, idx)[rep][3] == "CastSpellWizard"
        and definition is not None
    ):
        from wizard_spellbook import add_starter_book

        result = add_starter_book(result, idx, [name])
    return result


def remove_spell(s, idx, rep, kind, name, guid):
    need(
        kind in ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount"),
        "Tipo de magia inválido",
    )
    definition = spell_definition(name)
    if definition is not None:
        need(
            definition["guid"].casefold() == guid.casefold(),
            f"GUID does not match the permanent spell catalog: {name}",
        )
        need(
            (kind == "KnownCantripsCount") == (definition["level"] == 0),
            f"Spell level does not match the selected repertoire list: {name}",
        )
    return _remove_pair(
        s, repertoires(s, idx)[rep], kind, "SpellDefinition.", name, guid
    )


def item_path(s, idx, guid):
    b = s.data
    hp = path(b, ["CharacterInventory"], hero_path(s, idx))
    hero = s.heroes[idx]
    it = next(t for t in hero["items"] if t["guid"] == guid)
    if it["area"] == "Mochila":
        pp = path(b, ["PersonalContainer", "InventorySlots"], hp)
        pp.append(list(children(b, *pp[-1][2:4]))[int(it["slot"]) - 1])
        return pp, child(b, *pp[-1][2:4], "EquipedItem"), it
    pp = path(b, ["InventorySlotsByName"], hp)
    a, z = pp[-1][2:4]
    while a < z:
        key, p = text(b, a, z)
        x, y = chunk(b, p, "Value", z)
        if key == it["slot"]:
            pp.append(("Value", p, x, y))
            return pp, child(b, x, y, "EquipedItem"), it
        a = y
    raise ValueError("Slot não encontrado")


def remove_item(s, idx, guid):
    pp, (p, a, z), it = item_path(s, idx, guid)
    new = block("EquipedItem", struct.pack("<I", 10) + tag("Null") + b"\x01")
    out = splice(s, pp, p, z, new)
    need(
        not any(t["guid"] == guid for t in out.heroes[idx]["items"]),
        "Item não removido",
    )
    return out


def attuned_owner(s, idx, guid):
    pp, (p, a, z), it = item_path(s, idx, guid)
    return string_field(
        s.data, p + len(tag("EquipedItem")) + 8, a, "AttunedToCharacter"
    )[2]


def attunement_eligible(s, idx, it):
    return compatible(
        it["name"], hero_classes(s, idx) if it["name"] in CLASS_ONLY else ()
    )


def attune(s, idx, guid, enable=True):
    pp, (p, a, z), it = item_path(s, idx, guid)
    need(
        not enable or attunement_eligible(s, idx, it),
        "Item incompatível com sintonização",
    )
    b = s.data
    h = p + len(tag("EquipedItem")) + 8
    pos, n, old = string_field(b, h, a, "AttunedToCharacter")
    name = s.heroes[idx]["name"].split()[0] if enable else ""
    enc = name.encode("utf-8")
    fp = pos - 1 - len(tag("AttunedToCharacter")) - 4
    delta = len(enc) - n
    header = bytearray(b[h:a])
    struct.pack_into("<I", header, fp - h, u(b, fp) + delta)
    header[pos - 1 - h : pos + n - h] = bytes([len(enc)]) + enc
    rec = block("EquipedItem", header, b[a:z])
    return splice(s, pp, p, z, rec)


def quests(s):
    b = s.data
    pp = path(b, ["Game", "GameQuestManager", "AllQuests"])
    a, z = pp[-1][2:4]
    out = {}
    while a < z:
        name, p = text(b, a, z)
        x, y = chunk(b, p, "Value", z)
        status = string_field(b, p + len(tag("Value")) + 8, x, "Status")[2]
        out[name] = (status, ("Value", p, x, y))
        a = y
    return out


def quest_status(s, name, status):
    need(status in ("Active", "Completed", "Failed"), "Estado inválido")
    pp = path(s.data, ["Game", "GameQuestManager", "AllQuests"])
    _, (_, p, a, z) = quests(s)[name]
    b = s.data
    h = p + len(tag("Value")) + 8
    pos, n, old = string_field(b, h, a, "Status")
    enc = status.encode()
    fp = pos - 1 - len(tag("Status")) - 4
    header = bytearray(b[h:a])
    struct.pack_into("<I", header, fp - h, u(b, fp) + len(enc) - n)
    header[pos - 1 - h : pos + n - h] = bytes([len(enc)]) + enc
    return splice(s, pp, p, z, block("Value", header, b[a:z]))


def outcomes(s, name):
    b = s.data
    _, (_, p, a, z) = quests(s)[name]
    q, x, y = child(b, a, z, "OutcomeTrack")
    out = {}
    while x < y:
        k, x = text(b, x, y)
        out[k] = (i(b, x), x)
        x += 4
    need(x == y, "Outcomes inválidos")
    return out


def quest_outcome(s, name, step, value):
    old, p = outcomes(s, name)[step]
    b = bytearray(s.data)
    struct.pack_into("<i", b, p, value)
    return pack(s, b)
