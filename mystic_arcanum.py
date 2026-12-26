"""Spell repertoire extras in Solasta v12. Mystic Arcanum uses its own per-level charges."""

import re
import struct

import advanced05 as a
from editor_core import field, i, need, tag
from expansion import block, scalar
from inventory import child, children, scalar_str
from permanent_catalogs import catalog
import racial_features as rf

ARCANUM = "MysticArcanum"
ARCANUM_LEVELS = (6, 7, 8)


def _read_extras(data, repertoire):
    """Read the parallel K/Count/ELCount lists in their serialized order.

    BaseDefinition.SerializeDatabaseReferenceDictionaryAndList does not write
    a wrapper named ExtraSpellsByTag. ELCount and E.0 restart for every key.
    """
    kind, head, start, end = repertoire
    version = i(
        data,
        field(
            data, head + len(tag(kind)) + 8, start, "RulesetSpellRepertoire.Version", 4
        ),
    )
    need(
        kind == "SpellRepertoiresItem" and version == 3,
        "Unsupported repertoire version",
    )
    key_head, key_start, key_end = child(data, start, end, "K")
    header_start = key_head + len(tag("K")) + 8
    key_count_at = field(data, header_start, key_start, "Count", 4)
    key_count = i(data, key_count_at)
    keys = []
    for name, p, x, z in children(data, key_start, key_end):
        need(name == "KItem", "Invalid extra spell key")
        key = scalar_str(data, p, x, z)
        need(key and key not in keys, "Duplicate or empty extra spell key")
        keys.append(key)
    need(len(keys) == key_count, "Invalid extra spell key count")
    entries = iter(children(data, key_end, end))

    def read(name):
        row = next(entries, None)
        need(row is not None and row[0] == name, f"Invalid extra spell field {name}")
        return row[1:]

    def count(name):
        _, x, z = read(name)
        need(z - x == 4 and i(data, x) >= 0, f"Invalid extra spell count {name}")
        return i(data, x), x, z

    number, _, list_start = count("Count")
    need(number == key_count, "Extra spell keys and lists differ")
    groups, positions = {}, {}
    for key in keys:
        size, count_at, last = count("ELCount")
        group = groups[key] = {}
        for n in range(size):
            name = scalar_str(data, *read(f"E.{n}"))
            guid_field = read(f"E.{n}StringGuid")
            guid = scalar_str(data, *guid_field)
            need(
                name and name not in group and re.fullmatch(r"[a-fA-F0-9]{32}", guid),
                "Invalid or duplicate extra spell",
            )
            group[name] = guid
            last = guid_field[2]
        positions[key] = (count_at, last)
    list_end = read("UsedSpellsSlots")[0]
    read("UsedMysticArcanum")
    need(next(entries, None) is None, "Unexpected data after repertoire counters")
    return (
        groups,
        positions,
        (
            key_head,
            header_start,
            key_count_at,
            key_start,
            key_end,
            list_start,
            list_end,
        ),
    )


def extra_spells(s, idx, rep):
    """Return {tag: {spell name: definition GUID}} for one serialized repertoire."""
    paths = a.repertoires(s, idx)
    need(type(rep) is int and 0 <= rep < len(paths), "Invalid repertoire")
    return _read_extras(s.data, paths[rep][-1])[0]


def grant_arcanum(s, idx, feature_name, class_name, names):
    """Append selected level 6–8 spells without altering pact slots, spent uses or other tags."""
    need(
        feature_name == "CastSpellWarlock",
        "Mystic Arcanum requires a warlock repertoire",
    )
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    need(isinstance(names, (tuple, list)) and names, "Select at least one arcanum")
    spells = catalog("spells")
    wanted = {}
    for name in names:
        definition = spells.get(name)
        need(
            definition
            and definition["selectable"]
            and definition["level"] in ARCANUM_LEVELS,
            f"Invalid Mystic Arcanum spell: {name}",
        )
        wanted[name] = definition["guid"]

    rep = rf._class_spell_repertoire_index(s, idx, feature_name, class_name)
    if rep is None:
        s = rf.ensure_class_spell_repertoire(s, idx, feature_name, class_name)
        rep = rf._class_spell_repertoire_index(s, idx, feature_name, class_name)
    need(rep is not None, "Warlock repertoire missing")
    path = a.repertoires(s, idx)[rep]
    data = s.data
    groups, positions, offsets = _read_extras(data, path[-1])
    old = groups.get(ARCANUM, {})
    additions = {
        name: guid
        for name, guid in wanted.items()
        if not a.existing_definition(old, name, guid)
    }
    if not additions:
        return s
    payload = b"".join(
        scalar(f"E.{n}", name) + scalar(f"E.{n}StringGuid", guid)
        for n, (name, guid) in enumerate(additions.items(), len(old))
    )
    if ARCANUM in positions:
        count_at, at = positions[ARCANUM]
        out = a.splice(
            s, path, at, at, payload, [(count_at, len(old) + len(additions))]
        )
    else:
        (
            key_head,
            header_start,
            key_count_at,
            key_start,
            key_end,
            list_start,
            list_end,
        ) = offsets
        total = len(groups) + 1
        header = bytearray(data[header_start:key_start])
        struct.pack_into("<i", header, key_count_at - header_start, total)
        keys = block("K", header, data[key_start:key_end] + scalar("KItem", ARCANUM))
        lists = (
            data[list_start:list_end] + a.scalar_i("ELCount", len(additions)) + payload
        )
        out = a.splice(
            s, path, key_head, list_end, keys + a.scalar_i("Count", total) + lists
        )
    expected = {**groups, ARCANUM: {**old, **additions}}
    need(extra_spells(out, idx, rep) == expected, "Mystic Arcanum export mismatch")
    return out


def remove_arcanum(s, idx, rep, name, guid):
    """Explicit spell removal only. Leave every other tag and all spent uses intact."""
    need(
        a.repertoire_info(s, idx)[rep][3] == "CastSpellWarlock",
        "Expected a pact repertoire",
    )
    path = a.repertoires(s, idx)[rep]
    data = s.data
    groups, positions, bounds = _read_extras(data, path[-1])
    old = groups.get(ARCANUM, {})
    if not a.existing_definition(old, name, guid):
        return s
    count_at, last = positions[ARCANUM]
    del old[name]
    if old:
        records = b"".join(
            scalar(f"E.{n}", spell) + scalar(f"E.{n}StringGuid", value)
            for n, (spell, value) in enumerate(old.items())
        )
        out = a.splice(s, path, count_at + 4, last, records, [(count_at, len(old))])
    else:
        head, header_start, key_count_at, start, end, list_start, list_end = bounds
        del groups[ARCANUM]
        header = bytearray(data[header_start:start])
        struct.pack_into("<i", header, key_count_at - header_start, len(groups))
        keys = b"".join(
            data[p:z]
            for _, p, x, z in children(data, start, end)
            if scalar_str(data, p, x, z) != ARCANUM
        )
        first = count_at + 4 - len(a.scalar_i("ELCount", 1))
        need(
            data[first : count_at + 4] == a.scalar_i("ELCount", 1),
            "Invalid arcana count",
        )
        payload = (
            block("K", header, keys)
            + a.scalar_i("Count", len(groups))
            + data[list_start:first]
            + data[last:list_end]
        )
        out = a.splice(s, path, head, list_end, payload)
    need(extra_spells(out, idx, rep) == groups, "Mystic Arcanum removal mismatch")
    return out
