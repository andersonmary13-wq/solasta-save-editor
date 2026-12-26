"""Editing of 02Race features and their persistent dependent effects."""

from collections import Counter
import json
import spell_profiles as profiles
from advanced05 import hero_path, pairs, scalar_i, splice, pack
from editor_core import ABILITIES, need, i, tag, chunk, field, string_field, u
from expansion import block, header_integer, scalar
from inventory import child, scalar_str, children
from permanent_catalogs import (
    catalog as permanent_catalog,
    spellcasting_profiles as permanent_spellcasting_profiles,
    class_definition_guids,
)
import re
import struct
from pathlib import Path
from racial_catalog import CATALOG


_OBSERVED_ATTRIBUTE_MODIFIERS = {
    "AttributeModifierDwarfAbilityScoreIncrease": ("Constitution", "Additive", 2.0),
    "AttributeModifierDwarfHillAbilityScoreIncrease": ("Wisdom", "Additive", 1.0),
    "AttributeModifierDwarfHillToughness": ("HitPointBonusPerLevel", "Additive", 1.0),
    "AttributeModifierDwarfSnowAbilityScoreIncrease": ("Strength", "Additive", 1.0),
    "AttributeModifierElfAbilityScoreIncrease": ("Dexterity", "Additive", 2.0),
    "AttributeModifierElfHighAbilityScoreIncrease": ("Intelligence", "Additive", 1.0),
    "AttributeModifierElfSylvanAbilityScoreIncrease": ("Wisdom", "Additive", 1.0),
    "AttributeModifierGnomeAbilityScoreIncreaseInt": ("Intelligence", "Additive", 1.0),
    "AttributeModifierGnomeShadowAbilityScoreIncreaseDex": (
        "Dexterity",
        "Additive",
        1.0,
    ),
    "AttributeModifierHalflingAbilityScoreIncrease": ("Dexterity", "Additive", 2.0),
    "AttributeModifierHalflingIslandAbilityScoreIncrease": (
        "Dexterity",
        "Additive",
        2.0,
    ),
    "AttributeModifierHalflingMarshAbilityScoreIncrease": (
        "Constitution",
        "Additive",
        1.0,
    ),
    "AttributeModifierHumanAbilityScoreIncrease": ("AllAbilityScore", "Additive", 1.0),
    "AttributeModifierTieflingAbilityScoreIncreaseCha": ("Charisma", "Additive", 2.0),
    "AttributeModifierTieflingAbilityScoreIncreaseInt": (
        "Intelligence",
        "Additive",
        1.0,
    ),
}
_RACIAL_CATALOG = permanent_catalog("racial")
_RACIAL_FEATURES = _RACIAL_CATALOG["features"]
_CASTER_PROFILES = permanent_spellcasting_profiles()
_CLASS_GUIDS = class_definition_guids()
RACIAL_ATTRIBUTE_MODIFIERS = {
    name: (
        definition["attribute_modifier"]["attribute"],
        definition["attribute_modifier"]["operation"],
        float(definition["attribute_modifier"]["value"]),
    )
    for name, definition in _RACIAL_FEATURES.items()
    if "attribute_modifier" in definition
}
for _name, _mapping in _OBSERVED_ATTRIBUTE_MODIFIERS.items():
    RACIAL_ATTRIBUTE_MODIFIERS.setdefault(_name, _mapping)


def _modifier_targets(attribute):
    return ABILITIES if attribute == "AllAbilityScore" else (attribute,)


def _attribute_effects(definitions):
    # A leaf reached through its parent and directly is still one definition.
    # Distinct leaves can grant identical bonuses. Each needs its own record.
    effects = Counter()
    seen = set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        definition = _RACIAL_FEATURES.get(name, {})
        modifier = definition.get("attribute_modifier")
        if modifier:
            for target in _modifier_targets(modifier["attribute"]):
                effects[target, modifier["operation"], float(modifier["value"])] += 1
        if definition.get("mode") == "Union":
            for child_ref in definition.get("children", ()):
                visit(child_ref["name"])

    for name in definitions:
        visit(name)
    return effects


def _power_specs(definitions):
    specs = {}
    seen = set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        definition = _RACIAL_FEATURES.get(name, {})
        if "power" in definition:
            specs[name] = (
                definition["guid"],
                definition["power"],
            )
        if definition.get("mode") == "Union":
            for child_ref in definition.get("children", ()):
                visit(child_ref["name"])

    for name in definitions:
        visit(name)
        if name.startswith("AncestryDragonbornDraconic"):
            color = name.removeprefix("AncestryDragonbornDraconic")
            power_name = f"PowerDragonbornBreathWeapon{color}"
            power = _RACIAL_FEATURES.get(power_name)
            if power and "power" in power:
                specs[power_name] = (power["guid"], power["power"])
    return specs


def race_group(s, idx):
    hp = hero_path(s, idx)
    b = s.data
    bounds = hp[-1][2:4]
    n = i(b, child(b, *bounds, "TagsCount")[1])
    groups = [
        j for j in range(n) if scalar_str(b, *child(b, *bounds, f"Tag{j}")) == "02Race"
    ]
    need(len(groups) == 1, "Expected exactly one 02Race group")
    j = groups[0]
    values, at, end, count = pairs(
        s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}."
    )
    need(len(values) == count, "Duplicate racial definitions")
    return hp, j, values, at, end


def racial(s, idx):
    return race_group(s, idx)[2]


def replace_racial(s, idx, definitions, *, initialize_casting=True):
    hp, j, old, _, end = race_group(s, idx)
    new = dict(definitions)
    need(
        len(new) == len(definitions) and len(new) <= 1000, "Invalid racial definitions"
    )
    for name in new.keys() - old.keys():
        selectable, _ = racial_grant_status(name)
        need(selectable, f"Definition is an internal racial choice/helper: {name}")
    if new == old:
        return s
    p = child(s.data, *hp[-1][2:4], f"FeaturesCount{j}")[0]
    payload = scalar_i(f"FeaturesCount{j}", len(new))
    for k, (name, guid) in enumerate(new.items()):
        need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "Invalid GUID")
        prefix = f"FeatureDefinition.Tag{j}.{k}"
        payload += scalar(prefix, name) + scalar(prefix + "StringGuid", guid)
    old_attributes = _attribute_effects(old)
    new_attributes = _attribute_effects(new)
    old_powers = _power_specs(old)
    new_powers = _power_specs(new)
    out = splice(s, hp, p, end, payload)
    need(racial(out, idx) == new, "Racial list verification failed")
    for effect in sorted(old_attributes.keys() | new_attributes.keys()):
        delta = new_attributes[effect] - old_attributes[effect]
        if delta:
            out = _sync_racial_modifier(out, idx, effect, delta, new_attributes[effect])
    for name in old.keys() - new.keys():
        if name in RACIAL_CAST_SPELL_FEATURES:
            bounds = hero_path(out, idx)[-1][2:4]
            native = {
                scalar_str(out.data, *child(out.data, *bounds, key))
                for key in ("RaceDefinition", "SubRaceDefinition")
            }
            need(
                _RACIAL_REPERTOIRE[name] not in native,
                "A conjuração da raça original deve ser preservada.",
            )
            out = _remove_racial_repertoire(out, idx, name)
    if initialize_casting:
        for name in new:
            if name not in old and name in RACIAL_CAST_SPELL_FEATURES:
                out = _initialize_racial_casting(out, idx, name)
    for power_name, (power_guid, spec) in old_powers.items():
        if power_name in new_powers:
            continue
        if not _racial_power_still_granted(out, idx, power_name, power_guid, new):
            if not __import__("advanced05")._usable_power_has_nonfeat_origin(
                out, idx, power_name, power_guid
            ):
                out = __import__("advanced05")._remove_usable_power(
                    out, idx, power_name, power_guid
                )
    for power_name, (power_guid, spec) in new_powers.items():
        if power_name in old_powers or spec.get("uses_determination") != "Fixed":
            continue
        uses = spec.get("fixed_uses_per_recharge")
        if type(uses) is int and uses > 0:
            out = __import__("advanced05")._add_usable_power(
                out, idx, power_name, power_guid, uses
            )
    return out


def change_racial(s, idx, name, guid, add, *, initialize_casting=True):
    new = racial(s, idx)
    if add:
        selectable, _ = racial_grant_status(name)
        need(selectable, f"Definition is an internal racial choice/helper: {name}")
        need(name not in new or new[name] == guid, "Conflicting GUID")
        new[name] = guid
    else:
        need(new.get(name) == guid, "Racial definition not present")
        del new[name]
    if (
        add
        and initialize_casting
        and name in RACIAL_CAST_SPELL_FEATURES
        and name in racial(s, idx)
    ):
        return _initialize_racial_casting(s, idx, name)
    return replace_racial(
        s, idx, tuple(new.items()), initialize_casting=initialize_casting
    )


def _modifier_records(s, idx, attribute_name):
    """Read serialized RulesetAttributeModifier records from an attribute."""
    hp = hero_path(s, idx)
    b = s.data
    ra, re = hp[-1][2:4]
    ap, aa, ae = child(b, ra, re, "Attributes")
    pos = aa
    va = ve = None
    while pos < ae:
        n = b[pos]
        need(0 < n < 128 and pos + 1 + n <= ae, "Nome de atributo inválido")
        key = b[pos + 1 : pos + 1 + n].decode("ascii")
        v = pos + 1 + n
        va, ve = chunk(b, v, "Value", ae)
        if key == attribute_name:
            break
        pos = ve
    need(
        va is not None and pos < ae and key == attribute_name,
        "Atributo racial não encontrado",
    )
    vp = hp + [
        ("Attributes", ap, aa, ae),
        ("Value", v, va, ve),
    ]
    mp, ma, me = child(b, va, ve, "ActiveModifiers")
    count_field = mp + len(tag("ActiveModifiers")) + 8
    count_pos = field(b, count_field, ma, "Count", 4)
    count = i(b, count_pos)
    records = []
    x = ma
    for _ in range(count):
        ia, ie = chunk(b, x, "ActiveModifiersItem", me)
        ih = x + len(tag("ActiveModifiersItem")) + 8
        operation = string_field(b, ih, ia, "Operation")[2]
        value = struct.unpack_from("<f", b, field(b, ih, ia, "Value", 4))[0]
        ta, te = chunk(b, ia, "Tags", ie)
        tags = []
        for name, _, aa, zz in children(b, ta, te):
            if name == "TagsItem":
                tags.append(scalar_str(b, ta, aa, zz))
        records.append(
            {
                "start": x,
                "end": ie,
                "operation": operation,
                "value": value,
                "tags": tags,
                "raw": bytes(b[x:ie]),
            }
        )
        x = ie
    need(x == me, "Lista de modificadores inconsistente")
    return vp, mp, ma, me, records


def _racial_modifier_template(raw):
    a, z = chunk(raw, 0, "ActiveModifiersItem", len(raw))
    tags_block, _, _ = child(raw, a, z, "Tags")
    # BinarySerializer reads a list's Count from its attribute header. A Count
    # in the payload silently loses the 02Race tag when Solasta saves again.
    count = struct.pack("<I", 14) + tag("Count") + struct.pack("<i", 1)
    replacement = block("Tags", header=count, payload=scalar("TagsItem", "02Race"))
    raw = bytearray(raw)
    tags_size = len(tag("Tags"))
    tags_end = tags_block + tags_size + u(raw, tags_block + tags_size)
    raw[tags_block:tags_end] = replacement
    tag_size = len(tag("ActiveModifiersItem"))
    struct.pack_into("<I", raw, tag_size, len(raw) - tag_size)
    return bytes(raw)


def _find_modifier_template(s, attribute_name, operation, value):
    from editor_core import ABILITIES

    fallback = None
    for idx in range(len(s.heroes)):
        for candidate in (*ABILITIES, "HitPointBonusPerLevel"):
            try:
                _, _, _, _, records = _modifier_records(s, idx, candidate)
            except (ValueError, KeyError, IndexError):
                continue
            for record in records:
                if record["operation"] == operation and record["value"] == value:
                    if "02Race" in record["tags"]:
                        return _racial_modifier_template(record["raw"])
                    fallback = fallback or record["raw"]
    return _racial_modifier_template(fallback) if fallback else None


def _modifier_payload_for_attribute(s, idx, attribute_name, operation, value):
    return [
        (name, _find_modifier_template(s, name, operation, value))
        for name in _modifier_targets(attribute_name)
    ]


def _sync_racial_modifier(s, idx, effect, delta, remaining):
    """Apply only the change in racial grants, leaving other sources intact."""
    target, operation, value = effect
    vp, mp, ma, me, records = _modifier_records(s, idx, target)
    count_pos = field(s.data, mp + len(tag("ActiveModifiers")) + 8, ma, "Count", 4)
    size_pos = mp + len(tag("ActiveModifiers"))
    if delta > 0:
        template = _find_modifier_template(s, target, operation, value)
        if template is None:
            raise ValueError(f"No serialized template for racial modifier {effect}")
        payload = s.data[ma:me] + template * delta
    else:
        # Legacy exports could collapse equal bonuses into one record. Retain
        # that record for any surviving grant. Never infer ownership of an
        # untagged modifier or delete more than the number of removed grants.
        matches = [
            n
            for n, r in enumerate(records)
            if r["operation"] == operation
            and r["value"] == value
            and r["tags"] == ["02Race"]
        ]
        remove = min(-delta, len(matches) - remaining)
        if remove <= 0:
            return s
        delta = -remove
        removed = set(matches[-remove:])
        payload = b"".join(r["raw"] for n, r in enumerate(records) if n not in removed)
    size = u(s.data, size_pos) + len(payload) - (me - ma)
    out = splice(
        s, vp, ma, me, payload, [(count_pos, len(records) + delta), (size_pos, size)]
    )
    b = bytearray(out.data)
    for name in (target, "HitPoints"):
        if name in out.heroes[idx]["attrs"]:
            b[out.heroes[idx]["attrs"][name]["flag"]] = 0
    return pack(out, b)


def add_racial_attribute_modifiers(s, idx, name, guid):
    """Add a real 02Race feature and matching serialized active modifiers."""
    need(
        name in RACIAL_ATTRIBUTE_MODIFIERS,
        "Racial attribute modifier mapping not supported",
    )
    return change_racial(s, idx, name, guid, True)


def remove_racial_attribute_modifiers(s, idx, name, guid):
    """Remove one 02Race feature and only its matching active modifier records."""
    need(
        name in RACIAL_ATTRIBUTE_MODIFIERS,
        "Racial attribute modifier mapping not supported",
    )
    return change_racial(s, idx, name, guid, False)


RACIAL_CAST_SPELL_FEATURES = {
    name: definition["guid"]
    for name, definition in _RACIAL_FEATURES.items()
    if name in ("CastSpellElfHigh", "CastSpellTiefling", "CastSpellGnomeShadow")
}
_SPELLS = permanent_catalog("spells")
RACIAL_CANTRIPS = {
    name: definition["guid"]
    for name, definition in _SPELLS.items()
    if definition["level"] == 0
}
RACIAL_LEVEL_SPELLS = {
    name: definition["guid"]
    for name, definition in _SPELLS.items()
    if definition["level"] > 0
}
_RACIAL_REPERTOIRE = {
    "CastSpellElfHigh": "ElfHigh",
    "CastSpellTiefling": "Tiefling",
    "CastSpellGnomeShadow": "GnomeShadow",
}
RACIAL_FIRST_CANTRIP = {
    "CastSpellElfHigh": "AcidSplash",
    "CastSpellTiefling": "ProduceFlame",
    "CastSpellGnomeShadow": "AnnoyingBee",
}


def _initialize_racial_casting(s, idx, name):
    """PostLoad does not create missing racial repertoires for foreign races."""
    import advanced05 as a

    race = _RACIAL_REPERTOIRE[name]
    feature_guid = RACIAL_CAST_SPELL_FEATURES[name]
    race_guid = next(r["guid"] for r in _RACIAL_CATALOG["races"] if r["name"] == race)
    need(
        racial(s, idx)[name].lower() == feature_guid.lower(),
        "Origem de conjuração divergente.",
    )
    matches = [
        r for r, _, rn, fn in a.repertoire_info(s, idx) if rn == race or fn == name
    ]
    if matches:
        need(
            len(matches) == 1 and _racial_repertoire_index(s, idx, name) == matches[0],
            "Repertório racial ambíguo.",
        )
        return s
    record = _template_record(
        None, "CastSpellElfHigh" if name == "CastSpellGnomeShadow" else name
    )
    for field_name, value in (
        ("SpellCastingFeature", name),
        ("SpellCastingFeatureStringGuid", feature_guid),
        ("SpellCastingRace", race),
        ("SpellCastingRaceStringGuid", race_guid),
    ):
        record = _replace_record_scalar(record, field_name, value)
    record = _replace_spell_list(
        record, "KnownCantripsCount", [RACIAL_FIRST_CANTRIP[name]]
    )
    if name == "CastSpellTiefling":
        level = s.heroes[idx]["level"]
        spells = [
            spell
            for n, spell in ((3, "HellishRebukeTiefling"), (5, "Darkness"))
            if level >= n
        ]
        for kind in ("KnownSpellsCount", "PreparedSpellsCount"):
            record = _replace_spell_list(record, kind, spells)
    out = _append_repertoire(s, idx, record)
    need(
        _racial_repertoire_index(out, idx, name) is not None,
        "Falha ao criar repertório racial.",
    )
    return out


def _empty_repertoire(feature, spec):
    """Construct an empty version-3 repertoire from public definition references."""
    cls = spec["SpellCastingClass"]
    race = spec["SpellCastingRace"]
    profile = _CASTER_PROFILES.get(feature) or _RACIAL_FEATURES.get(feature)
    race_guids = {row["name"]: row["guid"] for row in _RACIAL_CATALOG["races"]}
    need(
        profile is not None
        and set(spec) == {"SpellCastingClass", "SpellCastingRace"}
        and (
            (feature == "CastSpellDruid" and cls == "Druid" and not race)
            or (
                feature in _RACIAL_REPERTOIRE
                and race == _RACIAL_REPERTOIRE[feature]
                and not cls
            )
        ),
        "Invalid repertoire origin",
    )
    header = header_integer("RulesetSpellRepertoire.Version", 3)
    references = (
        ("SpellCastingFeature", feature, profile["guid"]),
        ("SpellCastingClass", cls, _CLASS_GUIDS[cls] if cls else ""),
        ("SpellCastingRace", race, race_guids[race] if race else ""),
        ("SpellCastingSubclass", "", ""),
    )
    payload = b"".join(
        scalar(key, name) + scalar(key + "StringGuid", guid)
        for key, name, guid in references
    )
    payload += b"".join(scalar_i(key, 0) for key in profiles.LISTS)
    # Extra spells use a key list followed by a separate value count.
    empty = header_integer("Count", 0)
    payload += block("K", empty) + scalar_i("Count", 0)
    payload += block("UsedSpellsSlots", empty) + block("UsedMysticArcanum", empty)
    return block("SpellRepertoiresItem", header, payload)


def _template_record(template, feature_name):
    if isinstance(template, (bytes, bytearray)):
        record = bytes(template)
    elif template is not None and hasattr(template, "heroes"):
        import advanced05 as a

        record = None
        for hero_index in range(len(template.heroes)):
            for rp in a.repertoires(template, hero_index):
                if (
                    scalar_str(
                        template.data,
                        *child(template.data, *rp[-1][2:4], "SpellCastingFeature"),
                    )
                    == feature_name
                ):
                    _, start, _, end = rp[-1]
                    record = template.data[start:end]
                    break
            if record is not None:
                break
        need(record is not None, f"Repertoire template not found: {feature_name}")
    else:
        templates = json.loads(
            Path(__file__)
            .with_name("spell_repertoire_templates.json")
            .read_text(encoding="utf-8")
        )
        need(
            templates.get("schema_version") == 2
            and templates.get("source", {}).get("game_version") == "Solasta 1.5.46.4",
            "Unsupported spell repertoire template version",
        )
        try:
            record = _empty_repertoire(
                feature_name, templates["templates"][feature_name]
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"No bundled spell repertoire template: {feature_name}"
            ) from error
    _, end = chunk(record, 0, "SpellRepertoiresItem", len(record))
    need(end == len(record), "Invalid spell repertoire template block")
    return record


def _replace_spell_list(record, count_name, spell_names):
    import advanced05 as a

    payload_start, payload_end = chunk(record, 0, "SpellRepertoiresItem", len(record))
    entries = list(children(record, payload_start, payload_end))
    count_index = next(
        (index for index, entry in enumerate(entries) if entry[0] == count_name),
        None,
    )
    need(count_index is not None, f"Repertoire template lacks {count_name}")
    count_entry = entries[count_index]
    count = i(record, count_entry[2])
    end_index = count_index + count * 2
    need(end_index < len(entries), f"Invalid spell list in template: {count_name}")
    if count:
        last_name, _, _, _ = entries[end_index - 1]
        last_guid, _, _, end = entries[end_index]
        need(
            last_guid.endswith("StringGuid")
            and last_name.startswith("SpellDefinition."),
            f"Invalid spell list in template: {count_name}",
        )
    else:
        end = count_entry[3]
    payload = a.scalar_i(count_name, len(spell_names))
    for index, name in enumerate(spell_names):
        definition = _SPELLS.get(name)
        need(definition is not None, f"Unknown permanent spell: {name}")
        payload += scalar(f"SpellDefinition.{index}", name)
        payload += scalar(f"SpellDefinition.{index}StringGuid", definition["guid"])
    start = count_entry[1]
    record = bytearray(record)
    record[start:end] = payload
    outer_q = len(tag("SpellRepertoiresItem"))
    struct.pack_into("<I", record, outer_q, len(record) - outer_q)
    return bytes(record)


def _append_repertoire(s, idx, record):
    import advanced05 as a

    list_path = a.path(s.data, ["SpellRepertoires"], hero_path(s, idx))
    _, parent, start, end = list_path[-1]
    count_field = field(
        s.data, parent + len(tag("SpellRepertoires")) + 8, start, "Count", 4
    )
    count = i(s.data, count_field)
    items = list(children(s.data, start, end))
    need(count == len(items), "SpellRepertoires count mismatch")
    return splice(s, list_path, end, end, record, [(count_field, count + 1)])


def _replace_record_scalar(record, name, value):
    payload_start, payload_end = chunk(record, 0, "SpellRepertoiresItem", len(record))
    p, _, end = child(record, payload_start, payload_end, name)
    replacement = scalar(name, value)
    result = bytearray(record)
    result[p:end] = replacement
    header = len(tag("SpellRepertoiresItem"))
    struct.pack_into("<I", result, header, len(result) - header)
    return bytes(result)


def _class_spell_repertoire_index(s, idx, feature_name, class_name):
    import advanced05 as a

    matches = [
        r
        for r, _, race, feature in a.repertoire_info(s, idx)
        if feature == feature_name and not race
    ]
    need(len(matches) <= 1, f"Ambiguous spell repertoire: {feature_name}")
    if not matches:
        return None
    rep = matches[0]
    need(
        a.repertoire_class(s, idx, rep) == class_name,
        f"Different or missing repertoire owner: {feature_name}",
    )
    path = a.repertoires(s, idx)[rep][-1]
    for key, catalog in (
        ("SpellCastingFeature", {feature_name: _CASTER_PROFILES[feature_name]["guid"]}),
        ("SpellCastingClass", _CLASS_GUIDS),
        (
            "SpellCastingSubclass",
            {
                _CASTER_PROFILES[feature_name]
                .get("subclass"): _CASTER_PROFILES[feature_name]
                .get("subclass_guid")
            },
        ),
    ):
        name = scalar_str(s.data, *child(s.data, *path[2:], key))
        guid = scalar_str(s.data, *child(s.data, *path[2:], key + "StringGuid"))
        need(
            (not name and not guid) or (name and catalog.get(name) == guid.casefold()),
            f"Invalid repertoire reference: {key}",
        )
    return rep


def _ensure_class_spell_repertoire(s, idx, feature_name, class_name):
    import advanced05 as a

    profile = _CASTER_PROFILES.get(feature_name)
    need(profile is not None, f"Unsupported spellcasting profile: {feature_name}")
    class_guid = _CLASS_GUIDS.get(class_name)
    need(class_guid is not None, f"Unsupported spellcasting class: {class_name}")
    need(
        class_name in a.progression_classes(s, idx),
        f"Spellcasting level must use one of this character's classes: {class_name}",
    )
    existing = _class_spell_repertoire_index(s, idx, feature_name, class_name)
    if existing is not None:
        # Never adopt an existing class or subclass record into the editor tag.
        return s

    # An orphaned native feature is not proof that we own its future record.
    current = a.features(s, idx)
    need(
        feature_name not in current
        and profile["guid"].casefold() not in {g.casefold() for g in current.values()},
        "A característica de conjuração já existe sem um repertório correspondente.",
    )
    s = a.add_tagged_feature(
        s, idx, "03ClassEditorSpellcasting", feature_name, profile["guid"]
    )
    # An unrelated subclass has no level on the target. GetSpellcastingLevel
    # uses the real class first. Never write a fictitious ClassesAndSubclasses.
    record = _template_record(None, "CastSpellDruid")
    for name, value in (
        ("SpellCastingFeature", feature_name),
        ("SpellCastingFeatureStringGuid", profile["guid"]),
        ("SpellCastingClass", class_name),
        ("SpellCastingClassStringGuid", class_guid),
        ("SpellCastingRace", ""),
        ("SpellCastingRaceStringGuid", ""),
        ("SpellCastingSubclass", ""),
        ("SpellCastingSubclassStringGuid", ""),
    ):
        record = _replace_record_scalar(record, name, value)
    if profile["spell_knowledge"] == "FixedList":
        for kind in (profiles.CANTRIPS, profiles.KNOWN):
            names = [
                n
                for n in profile["spells"]
                if (_SPELLS[n]["level"] == 0) == (kind == profiles.CANTRIPS)
            ]
            record = _replace_spell_list(record, kind, names)
    result = _append_repertoire(s, idx, record)
    need(
        _class_spell_repertoire_index(result, idx, feature_name, class_name)
        is not None,
        "Class-based spell repertoire was not serialized",
    )
    return result


def ensure_class_spell_repertoire(s, idx, feature_name, class_name):
    """Create one real class-based repertoire, without changing character classes."""
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    result = _ensure_class_spell_repertoire(s, idx, feature_name, class_name)
    if _CASTER_PROFILES[feature_name]["spell_knowledge"] == "Spellbook":
        from wizard_spellbook import add_starter_book

        result = add_starter_book(result, idx, [])
    return result


def add_class_spell(s, idx, feature_name, class_name, name, guid):
    """Add a spell with the same knowledge, preparation and book rules as a batch."""
    import advanced05 as a

    profile = _CASTER_PROFILES.get(feature_name)
    need(profile is not None, f"Unsupported spellcasting profile: {feature_name}")
    definition = permanent_catalog("spells").get(name)
    need(definition is not None, f"Spell is not in the permanent catalog: {name}")
    need(
        definition["guid"].casefold() == guid.casefold(),
        f"Spell does not match the permanent catalog: {name}",
    )
    need(
        definition.get("selectable", False),
        f"Spell is an internal, hidden, or unimplemented definition: {name}",
    )
    result = ensure_class_spell_repertoire(s, idx, feature_name, class_name)
    rep = _class_spell_repertoire_index(result, idx, feature_name, class_name)
    need(rep is not None, "Class-based spell repertoire was not found")
    level = a.spellcasting_class_level(result, idx, class_name)
    return profiles.merge(result, idx, rep, profile, [name], -1, level)


def add_wizard_starter(s, idx, feature_name, class_name):
    """Conservative level-one wizard starter; leave room for level-up choices."""
    import advanced05 as a

    need(feature_name == "CastSpellWizard", "Wizard starter only")
    need(
        a.spellcasting_class_level(s, idx, class_name) == 1,
        "Wizard starter requires class level 1",
    )
    result = ensure_class_spell_repertoire(s, idx, feature_name, class_name)
    rep = _class_spell_repertoire_index(result, idx, feature_name, class_name)
    path = a.repertoires(result, idx)[rep]
    groups = ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount")
    existing = [a.pairs(result, path, k, "SpellDefinition.")[0] for k in groups]
    cantrips = ("FireBolt", "RayOfFrost", "ChillTouch")
    spells = (
        "MagicMissile",
        "Shield",
        "MageArmor",
        "Sleep",
        "Thunderwave",
        "BurningHands",
    )
    cap = max(1, 1 + (result.heroes[idx]["attrs"]["Intelligence"]["value"] - 10) // 2)
    prepared = spells[:cap]
    for old, allowed in zip(existing, (cantrips, spells, prepared)):
        need(
            set(old).issubset(allowed),
            "Starter requires an empty or matching repertoire; existing spells preserved",
        )
    for kind, names in zip(groups, (cantrips, spells, prepared)):
        for name in names:
            d = permanent_catalog("spells")[name]
            rep = _class_spell_repertoire_index(result, idx, feature_name, class_name)
            result = a.add_spell(result, idx, rep, kind, name, d["guid"])
    from wizard_spellbook import add_starter_book

    return add_starter_book(result, idx, spells)


def add_catalog_spell_batch(s, idx, feature_name, class_name, scope, prepare_limit):
    """Merge a native, global or subclass list without replacing existing resources."""
    import advanced05 as a

    profile = _CASTER_PROFILES[feature_name]
    level = a.spellcasting_class_level(s, idx, class_name)
    names = profiles.batch_names(profile, level, scope)
    result = ensure_class_spell_repertoire(s, idx, feature_name, class_name)
    rep = _class_spell_repertoire_index(result, idx, feature_name, class_name)
    return profiles.merge(result, idx, rep, profile, names, prepare_limit, level)


def _racial_repertoire_index(s, idx, feature_name):
    import advanced05 as a

    expected_race = _RACIAL_REPERTOIRE[feature_name]
    for rep, _, race, feature in a.repertoire_info(s, idx):
        if race == expected_race and feature == feature_name:
            return rep
    return None


def _add_racial_spell(s, idx, spell_names, cantrip, template=None):
    import advanced05 as a

    feature_name = "CastSpellElfHigh" if cantrip else "CastSpellTiefling"
    feature_guid = RACIAL_CAST_SPELL_FEATURES[feature_name]
    kind = "KnownCantripsCount" if cantrip else "KnownSpellsCount"
    normalized = list(dict.fromkeys(spell_names))
    need(normalized, "Select at least one spell")
    for name in normalized:
        definition = _SPELLS.get(name)
        need(definition is not None, f"Unknown permanent spell: {name}")
        need(
            definition.get("selectable", False),
            f"Spell is an internal, hidden, or unimplemented definition: {name}",
        )
        need(
            (definition["level"] == 0) == cantrip,
            f"Spell does not belong in this repertoire: {name}",
        )

    # Here the user chose the spells explicitly. Keep that exact selection.
    s = change_racial(
        s, idx, feature_name, feature_guid, True, initialize_casting=False
    )
    rep = _racial_repertoire_index(s, idx, feature_name)
    if rep is not None:
        result = s
        for name in normalized:
            result = a.add_spell(result, idx, rep, kind, name, _SPELLS[name]["guid"])
            rep = _racial_repertoire_index(result, idx, feature_name)
        if not cantrip:
            rep = _racial_repertoire_index(result, idx, feature_name)
            for name in normalized:
                result = a.add_spell(
                    result, idx, rep, "PreparedSpellsCount", name, _SPELLS[name]["guid"]
                )
                rep = _racial_repertoire_index(result, idx, feature_name)
        return result

    record = _template_record(template, feature_name)
    if cantrip:
        record = _replace_spell_list(record, "KnownCantripsCount", normalized)
    else:
        record = _replace_spell_list(record, "KnownCantripsCount", [])
        record = _replace_spell_list(record, "KnownSpellsCount", normalized)
        record = _replace_spell_list(record, "PreparedSpellsCount", normalized)
    result = _append_repertoire(s, idx, record)
    rep = _racial_repertoire_index(result, idx, feature_name)
    need(rep is not None, "Racial spell repertoire was not serialized")
    lists = (
        ("KnownCantripsCount",)
        if cantrip
        else ("KnownSpellsCount", "PreparedSpellsCount")
    )
    for list_name in lists:
        found = a.pairs(
            result, a.repertoires(result, idx)[rep], list_name, "SpellDefinition."
        )[0]
        need(set(normalized).issubset(found), f"Spells not serialized: {list_name}")
    return result


def add_racial_cantrip_repertoire(s, template, idx, cantrips):
    """Create or extend a real racial cantrip repertoire without donor saves."""
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    return _add_racial_spell(s, idx, cantrips, True, template)


def add_racial_level_spell_repertoire(s, template, idx, spells):
    """Create or extend a real racial level-spell repertoire without donor saves."""
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    return _add_racial_spell(s, idx, spells, False, template)


def add_racial_spell(s, idx, name, guid):
    definition = _SPELLS.get(name)
    need(
        definition is not None and definition["guid"].casefold() == guid.casefold(),
        f"Spell does not match the permanent catalog: {name}",
    )
    return _add_racial_spell(s, idx, [name], definition["level"] == 0)


def _remove_racial_repertoire(s, idx, feature_name):
    import advanced05 as a

    target = _RACIAL_REPERTOIRE.get(feature_name)
    if target is None:
        return s
    for rep, _, race, feature in reversed(a.repertoire_info(s, idx)):
        if race != target or feature != feature_name:
            continue
        repertoires_path = a.path(s.data, ["SpellRepertoires"], hero_path(s, idx))
        items = list(children(s.data, *repertoires_path[-1][2:4]))
        _, parent, start, end = repertoires_path[-1]
        count_field = field(
            s.data,
            parent + len(tag("SpellRepertoires")) + 8,
            start,
            "Count",
            4,
        )
        count = i(s.data, count_field)
        need(count == len(items), "SpellRepertoires count mismatch")
        entry = items[rep]
        from repertoire_removal import _check_effects

        _check_effects(s.data, s.heroes[idx]["guid"], rep)
        out = splice(
            s, repertoires_path, entry[1], entry[3], b"", [(count_field, count - 1)]
        )
        s = out
    return s


def remove_empty_racial_repertoire(s, idx, rep):
    import advanced05 as a

    info = a.repertoire_info(s, idx)[rep]
    feature_name = info[3]
    if feature_name not in _RACIAL_REPERTOIRE:
        return s
    # Removing a spell must never implicitly strip the character's own race.
    bounds = hero_path(s, idx)[-1][2:4]
    if info[2] in {
        scalar_str(s.data, *child(s.data, *bounds, key))
        for key in ("RaceDefinition", "SubRaceDefinition")
    }:
        return s
    rp = a.repertoires(s, idx)[rep]
    lists = (
        "KnownCantripsCount",
        "KnownSpellsCount",
        "PreparedSpellsCount",
    )
    if any(a.pairs(s, rp, key, "SpellDefinition.")[0] for key in lists):
        return s
    s = _remove_racial_repertoire(s, idx, feature_name)
    return change_racial(
        s, idx, feature_name, RACIAL_CAST_SPELL_FEATURES[feature_name], False
    )


def _racial_power_still_granted(s, idx, power_name, power_guid, racial_definitions):
    import advanced05 as a

    if power_name in _power_specs(racial_definitions):
        return True
    if a.features(s, idx).get(power_name, "").casefold() == power_guid.casefold():
        return True
    for feat_name in a.feats(s, idx):
        feat = a.FEAT_DEFINITIONS.get(feat_name, {})
        if (power_name, power_guid) in feat.get("powers", ()):
            return True
    return False


def available_racial(saves):
    out = dict(CATALOG)
    for name, definition in _RACIAL_FEATURES.items():
        guid = definition["guid"]
        need(
            name not in out or out[name] == guid,
            f"Conflicting racial GUID in permanent catalog: {name}",
        )
        out[name] = guid
    if hasattr(saves, "heroes"):
        saves = (saves,)
    for save in saves:
        for idx in range(len(save.heroes)):
            for name, guid in racial(save, idx).items():
                need(
                    name not in out or out[name] == guid,
                    f"Conflicting racial GUID: {name}",
                )
                out[name] = guid
    return dict(sorted(out.items()))


def racial_metadata(name):
    return _RACIAL_FEATURES.get(name, {})


def racial_grant_status(name):
    metadata = racial_metadata(name)
    if "player_selectable" in metadata:
        return metadata["player_selectable"], metadata["selection_note"]
    return False, "Observed save reference; not classified in the permanent catalog."


def racial_bulk_selectable(name):
    return bool(racial_metadata(name).get("bulk_selectable", False))


def bulk_plan(current, candidates, remove=False):
    """Apply the selected permanent definitions without creation-rule filtering."""
    new = dict(current)
    if remove:
        return {}, []
    skipped = []
    for n, g in candidates.items():
        if not racial_bulk_selectable(n):
            skipped.append(n)
            continue
        need(n not in new or new[n] == g, f"Conflicting racial GUID: {n}")
        new[n] = g
    return new, skipped


def language_features(definitions):
    """Known language grant definitions, not individual language choices."""
    return {
        n: g
        for n, g in definitions.items()
        if n.endswith("Languages")
        and n.startswith(("FeatureSet", "Proficiency"))
        and racial_bulk_selectable(n)
    }


def remove_spell(s, idx, rep, name, guid, remove_inscription=True):
    """Remove a spell from a repertoire and clean up an empty editor racial repertoire."""
    import advanced05 as a

    info = a.repertoire_info(s, idx)[rep]
    cantrip = _SPELLS.get(name, {}).get("level") == 0
    lists = (
        ("KnownCantripsCount",)
        if cantrip
        else ("KnownSpellsCount", "PreparedSpellsCount")
    )
    result = s
    for list_name in lists:
        known = a.pairs(
            result, a.repertoires(result, idx)[rep], list_name, "SpellDefinition."
        )[0]
        if name in known:
            result = a.remove_spell(result, idx, rep, list_name, name, guid)
    if info[3] == "CastSpellWizard" and not cantrip and remove_inscription:
        from wizard_spellbook import remove_book_spell

        result = remove_book_spell(result, idx, name)
    if info[3] == "CastSpellWarlock" and not cantrip:
        from mystic_arcanum import remove_arcanum

        result = remove_arcanum(result, idx, rep, name, guid)
    if info[3] in _RACIAL_REPERTOIRE:
        result = remove_empty_racial_repertoire(result, idx, rep)
    return result
