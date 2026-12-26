"""Construct and edit native spellbooks without shipping a donor save or item."""

import struct
from editor_core import tag, chunk, field, need
from inventory import child
from add_item import path_to_slot, allocate_guid
from expansion import (
    scalar,
    block,
    header_attribute as _attribute,
    header_integer as _integer,
)
import advanced05 as a
from permanent_catalogs import catalog


BOOK_CAPACITY = 100
PAGES_DEFINITION = "db722956e6ffbed4387b207ce55521d6"
BOOK_TYPE = (
    "RulesetItemSpellbook, Assembly-CSharp, Version=0.0.0.0, "
    "Culture=neutral, PublicKeyToken=null"
)


def _spellbook_record(guid, bearer, names):
    """Build a fresh EquipedItem from definition IDs and the requested spells."""
    definitions = catalog("spells")
    names = sorted(names)
    need(len(names) == len(set(names)), "Duplicate spell inscription")
    pages = BOOK_CAPACITY - sum(definitions[n]["level"] for n in names)
    need(pages >= 0, "Spellbook capacity exceeded")
    header = (
        _attribute("Type", tag(BOOK_TYPE))
        + _integer("RulesetItem.Version", 2)
        + _integer("RulesetEntity.Version", 2)
        + _attribute("Guid", struct.pack("<Q", guid))
        + _attribute("BearerGuid", struct.pack("<Q", bearer))
        + _attribute("Identified", b"\x01")
        + _attribute("MagicDetected", b"\x00")
        + _attribute("AttunedToCharacter", b"\x00")
        + _attribute("OwnerName", tag(""))
        + _attribute("DeityMark", tag(""))
        + _attribute("SourceSummoningEffectGuid", struct.pack("<Q", 0))
        + _integer("ScribingId", -1)
    )
    page_header = (
        _integer("BaseValue", pages)
        + _integer("MinValue", 0)
        + _integer("MaxEditableValue", 0)
        + _integer("MaxValue", BOOK_CAPACITY)
        + _integer("CurrentValue", pages)
        + _attribute("UpToDate", b"\x01")
        + _attribute("AttributeDefinition", tag("ItemSpellbookPages"))
        + _attribute("AttributeDefinitionStringGuid", tag(PAGES_DEFINITION))
    )
    page_value = block(
        "Value", page_header, block("ActiveModifiers", _integer("Count", 0))
    )
    payload = (
        block(
            "Attributes", _integer("Count", 1), tag("ItemSpellbookPages") + page_value
        )
        + scalar("ItemDefinition", "Spellbook")
        + scalar("ItemDefinitionStringGuid", catalog("items")["Spellbook"]["guid"])
        + block("Gains", _integer("Count", 5), a.scalar_i("GainsItem", 0) * 5)
        + block("ActiveLightSource", _attribute("Null", b"\x01"))
        + block("dynamicItemProperties", _integer("Count", 0))
        + a.scalar_i("ScribedSpellsCount", len(names))
        + b"".join(
            scalar(f"Spell.{index}", name)
            + scalar(f"Spell.{index}StringGuid", definitions[name]["guid"])
            for index, name in enumerate(names)
        )
    )
    return block("EquipedItem", header, payload)


def _new_book(s, idx, names):
    b = s.data
    path, (ep, _, ee), _ = path_to_slot(s, idx)
    mp, ma, _ = child(b, path[0][2], path[0][3], "RulesetEntityManager")
    cp = field(b, mp + len(tag("RulesetEntityManager")) + 8, ma, "CurrentGuid", 8)
    new, _ = allocate_guid(b, struct.unpack_from("<Q", b, cp)[0])
    rec = _spellbook_record(new, s.heroes[idx]["guid"], names)
    out = bytearray(b)
    struct.pack_into("<Q", out, cp, new + 1)
    delta = len(rec) - (ee - ep)
    for k, p, _, _ in path:
        q = p + len(tag(k))
        struct.pack_into("<I", out, q, struct.unpack_from("<I", b, q)[0] + delta)
    out[ep:ee] = rec
    result = a.pack(s, out)
    need(
        any(
            t["guid"] == new and t["type"] == "RulesetItemSpellbook"
            for t in result.heroes[idx]["items"]
        ),
        "Spellbook missing",
    )
    return result


def books(s, idx):
    return [t for t in s.heroes[idx]["items"] if t["type"] == "RulesetItemSpellbook"]


def book_data(s, idx, guid):
    pp, (p, ra, rz), _ = a.item_path(s, idx, guid)
    path = pp + [("EquipedItem", p, ra, rz)]
    names, at, end, count = a.pairs(s, path, "ScribedSpellsCount", "Spell.")
    ap, aa, ae = child(s.data, ra, rz, "Attributes")
    vp = aa + len(tag("ItemSpellbookPages"))
    va, ve = chunk(s.data, vp, "Value", ae)
    vh = vp + len(tag("Value")) + 8
    base = field(s.data, vh, va, "BaseValue", 4)
    current = field(s.data, vh, va, "CurrentValue", 4)
    maximum = field(s.data, vh, va, "MaxValue", 4)
    return path, names, at, end, count, base, current, maximum


def _edit_book(s, idx, guid, names, delta):
    path, old, at, end, count, base, current, maximum = book_data(s, idx, guid)
    b = s.data
    pages = struct.unpack_from("<i", b, base)[0] - delta
    need(
        0 <= pages <= struct.unpack_from("<i", b, maximum)[0],
        "Spellbook capacity exceeded",
    )
    need(
        struct.unpack_from("<i", b, current)[0] == struct.unpack_from("<i", b, base)[0],
        "Modified spellbook pages unsupported",
    )
    payload = b"".join(
        scalar(f"Spell.{j}", n) + scalar(f"Spell.{j}StringGuid", g)
        for j, (n, g) in enumerate(names.items())
    )
    return a.splice(
        s,
        path,
        at + 4,
        end,
        payload,
        [(at, len(names)), (base, pages), (current, pages)],
    )


def add_starter_book(s, idx, names):
    defs = catalog("spells")
    pending = dict.fromkeys(n for n in names if defs[n]["level"] > 0)
    if not books(s, idx) and not pending:
        return _new_book(s, idx, [])
    for item in books(s, idx):
        _, old, _, _, _, base, _, _ = book_data(s, idx, item["guid"])
        for n in old:
            pending.pop(n, None)
    for item in books(s, idx):
        _, old, _, _, _, base, _, _ = book_data(s, idx, item["guid"])
        free = struct.unpack_from("<i", s.data, base)[0]
        additions = {}
        for n in list(pending):
            cost = defs[n]["level"]
            if cost <= free:
                free -= cost
                additions[n] = defs[n]["guid"]
                pending.pop(n)
        if additions:
            s = _edit_book(
                s,
                idx,
                item["guid"],
                {**old, **additions},
                sum(defs[n]["level"] for n in additions),
            )
    while pending:
        batch = []
        free = BOOK_CAPACITY
        for n in list(pending):
            cost = defs[n]["level"]
            if cost <= free:
                batch.append(n)
                free -= cost
                pending.pop(n)
        need(batch, "No spell fits in a new book")
        s = _new_book(s, idx, batch)
    return s


def remove_book_spell(s, idx, name):
    for item in books(s, idx):
        _, old, *_ = book_data(s, idx, item["guid"])
        if name in old:
            del old[name]
            s = _edit_book(s, idx, item["guid"], old, -catalog("spells")[name]["level"])
    return s


def contains(s, idx, name):
    return any(name in book_data(s, idx, t["guid"])[1] for t in books(s, idx))
