"""Conservative structural inventory reader, independent of Unity."""

from editor_core import tag, i, chunk, field, string_field, need
from permanent_catalogs import catalog as permanent_catalog
import struct
import re


def children(b, a, z):
    while a < z:
        n = b[a]
        need(0 < n < 128 and a + 1 + n + 8 <= z, "Cabeçalho de filho inválido")
        name = b[a + 1 : a + 1 + n].decode("ascii")
        x, y = chunk(b, a, name, z)
        yield name, a, x, y
        a = y
    need(a == z, "Fim de bloco inconsistente")


def child(b, a, z, name):
    hits = [(p, x, y) for k, p, x, y in children(b, a, z) if k == name]
    need(len(hits) == 1, f"Bloco {name} ausente ou duplicado")
    return hits[0]


def scalar_str(b, p, a, z):
    need(a + 1 <= z and b[a] < 128 and a + 1 + b[a] == z, "Texto de definição inválido")
    return b[a + 1 : z].decode("utf-8")


def read_item(b, ep, ea, ee, slot, area, hero_guid):
    hdr = ep + len(tag("EquipedItem")) + 8
    if b[hdr:ea] == struct.pack("<I", 10) + tag("Null") + b"\x01":
        return None
    typ = string_field(b, hdr, ea, "Type")[2]
    guid = struct.unpack_from("<Q", b, field(b, hdr, ea, "Guid", 8))[0]
    bearer = struct.unpack_from("<Q", b, field(b, hdr, ea, "BearerGuid", 8))[0]
    ip, ia, ie = child(b, ea, ee, "ItemDefinition")
    name = scalar_str(b, ip, ia, ie)
    dp, da, de = child(b, ea, ee, "ItemDefinitionStringGuid")
    definition = scalar_str(b, dp, da, de)
    need(
        re.fullmatch("[0-9a-fA-F]{32}", definition) is not None,
        "GUID de definição inválido",
    )
    ap, aa, ae = child(b, ea, ee, "Attributes")
    pos = aa
    stack = None
    count = i(b, field(b, ap + len(tag("Attributes")) + 8, aa, "Count", 4))
    need(0 <= count <= 128, "Contagem de atributos de item inválida")
    for _ in range(count):
        n = b[pos]
        need(0 < n < 128 and pos + 1 + n < ae, "Nome de atributo de item inválido")
        key = b[pos + 1 : pos + 1 + n].decode("ascii")
        v = pos + 1 + n
        va, ve = chunk(b, v, "Value", ae)
        vh = v + len(tag("Value")) + 8
        if key == "ItemStackCount":
            base = field(b, vh, va, "BaseValue", 4)
            current = field(b, vh, va, "CurrentValue", 4)
            maximum = i(b, field(b, vh, va, "MaxValue", 4))
            val = i(b, current)
            mp, ma, me = child(b, va, ve, "ActiveModifiers")
            mods = i(b, field(b, mp + len(tag("ActiveModifiers")) + 8, ma, "Count", 4))
            stack = {
                "base": base,
                "current": current,
                "max": maximum,
                "value": val,
                "editable": mods == 0
                and i(b, base) == val
                and 1 <= val <= maximum
                and maximum > 1
                and bearer == hero_guid,
            }
        pos = ve
    need(pos == ae, "Lista de atributos do item inconsistente")
    return {
        "name": name,
        "definition": definition,
        "guid": guid,
        "bearer": bearer,
        "slot": slot,
        "area": area,
        "type": typ.split(",")[0],
        "stack": stack,
    }


def read_inventory(b, ra, re_, hero_guid):
    ip, ia, ie = child(b, ra, re_, "CharacterInventory")
    result = []
    sp, sa, se = child(b, ia, ie, "InventorySlotsByName")
    count = i(b, field(b, sp + len(tag("InventorySlotsByName")) + 8, sa, "Count", 4))
    need(0 <= count <= 128, "Slots inválidos")
    pos = sa
    for _ in range(count):
        n = b[pos]
        need(0 < n < 128 and pos + 1 + n < se, "Slot inválido")
        key = b[pos + 1 : pos + 1 + n].decode("ascii")
        v = pos + 1 + n
        va, ve = chunk(b, v, "Value", se)
        entries = [
            (p, a, z) for k, p, a, z in children(b, va, ve) if k == "EquipedItem"
        ]
        need(len(entries) <= 1, "Equipamento duplicado")
        item = (
            read_item(b, *entries[0], key, "Equipado", hero_guid) if entries else None
        )
        if item:
            result.append(item)
        pos = ve
    need(pos == se, "Slots de equipamento inconsistentes")
    cp, ca, ce = child(b, ia, ie, "PersonalContainer")
    lp, la, le = child(b, ca, ce, "InventorySlots")
    count = i(b, field(b, lp + len(tag("InventorySlots")) + 8, la, "Count", 4))
    need(0 <= count <= 1000, "Contagem de mochila inválida")
    slots = list(children(b, la, le))
    need(len(slots) == count, "Mochila inconsistente")
    for j, (key, p, a, z) in enumerate(slots, 1):
        need(key == "InventorySlotsItem", "Slot de mochila inválido")
        ep, ea, ee = child(b, a, z, "EquipedItem")
        item = read_item(b, ep, ea, ee, str(j), "Mochila", hero_guid)
        if item:
            result.append(item)
    need(
        len({x["guid"] for x in result}) == len(result),
        "Itens duplicados ou referenciados em múltiplos slots",
    )
    return result


def saved_catalog(b):
    """Find adjacent definition-name / definition-GUID chunks across the save.
    References only, not proof that an item can be instantiated or acquired."""
    out = {}
    for m in re.finditer(re.escape(tag("ItemDefinition")), b):
        p = m.start()
        try:
            a, z = chunk(b, p, "ItemDefinition", len(b))
            name = scalar_str(b, p, a, z)
            if not re.fullmatch(r"[A-Za-z0-9_ .+()\-]{1,127}", name):
                continue
            da, de = chunk(b, z, "ItemDefinitionStringGuid", len(b))
            guid = scalar_str(b, z, da, de)
            if not re.fullmatch("[0-9a-fA-F]{32}", guid):
                continue
            need(
                guid not in out or out[guid] == name,
                f"Conflicting item definition GUID: {guid}",
            )
            out[guid] = name
        except (ValueError, struct.error, IndexError):
            continue
    return out


def catalog(b):
    """Permanent reference catalog plus any additional definitions in this save."""
    out = {
        definition["guid"]: definition["name"]
        for definition in permanent_catalog("items").values()
    }
    for guid, name in saved_catalog(b).items():
        need(
            guid not in out or out[guid] == name,
            f"Conflicting item definition GUID: {guid}",
        )
        out[guid] = name
    return out
