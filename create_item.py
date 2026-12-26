"""Conservative catalog insertion: plain RulesetItem templates, no devices or quests."""

from editor_core import Save, tag, chunk, field, need, u, i
from inventory import children, child, read_item, catalog
from add_item import path_to_slot, BOOT, allocate_guid
from catalog_ui import base_name, WEAPONS, ARMOR
import struct
import re
import gzip

# Exact known passive accessories and ordinary non-stackable weapon/armor families.
ACCESSORIES = {
    BOOT,
    "CloakOfProtection",
    "RingProtection+1",
    "AmuletOfHealth",
    "BeltOfGiantFire",
    "BeltOfGiantHillStrength",
    "BeltOfGiantStone",
    "HeadbandOfIntellect",
    "GauntletsOfOgrePower",
    "Bracers_Of_Defense",
}


def eligible(n):
    return n in ACCESSORIES or (
        base_name(n).lower() in WEAPONS | ARMOR
        and base_name(n).lower() not in {"javelin", "dart", "monkgauntlet"}
    )


def plain_templates(s):
    b = s.data
    out = {}
    for m in re.finditer(re.escape(tag("EquipedItem")), b):
        p = m.start()
        try:
            a, z = chunk(b, p, "EquipedItem", len(b))
            t = read_item(b, p, a, z, "", "", 0)
            if (
                not t
                or not eligible(t["name"])
                or t["type"] != "RulesetItem"
                or t["stack"] is not None
            ):
                continue
            h = p + len(tag("EquipedItem")) + 8
            for k, size in [
                ("SourceSummoningEffectGuid", 8),
                ("AttunedToCharacter", 1),
            ]:
                need(
                    not any(
                        b[field(b, h, a, k, size) : field(b, h, a, k, size) + size]
                    ),
                    "Vínculo",
                )
            for k in ("OwnerName", "DeityMark"):
                need(b[field(b, h, a, k, 1)] == 0, "Vínculo")
            need(
                [k for k, _, _, _ in children(b, a, z)]
                == [
                    "Attributes",
                    "ItemDefinition",
                    "ItemDefinitionStringGuid",
                    "Gains",
                    "ActiveLightSource",
                    "dynamicItemProperties",
                ],
                "Estrutura especial",
            )
            for k in ("Attributes", "dynamicItemProperties"):
                cp, ca, ce = child(b, a, z, k)
                need(
                    ca == ce
                    and i(b, field(b, cp + len(tag(k)) + 8, ca, "Count", 4)) == 0,
                    "Propriedades",
                )
            cp, ca, ce = child(b, a, z, "ActiveLightSource")
            need(
                ca == ce
                and b[cp + len(tag("ActiveLightSource")) + 8 : ca]
                == struct.pack("<I", 10) + tag("Null") + b"\x01",
                "Luz",
            )
            _, ga, ge = child(b, a, z, "Gains")
            gs = list(children(b, ga, ge))
            need(
                len(gs) == 5
                and all(k == "GainsItem" and b[x:y] == b"\0" * 4 for k, _, x, y in gs),
                "Ganhos",
            )
            out.setdefault(t["definition"], (p, a, z, t))
        except (ValueError, IndexError, struct.error):
            continue
    return out


def options(s, expanded=False, full=False):
    # The permanent catalog supplies real game IDs; templates still come only
    # from structurally validated items in the loaded save.
    defs = catalog(s.data)
    templates = plain_templates(s)
    out = {}
    for g, n in defs.items():
        if not eligible(n):
            continue
        if g in templates:
            out[g] = ("Modelo existente", templates[g])
            continue
        # Only same-family variants of a plain weapon or armor, not arbitrary accessories.
        if base_name(n) == n or base_name(n).lower() not in WEAPONS | ARMOR:
            continue
        candidates = [
            v
            for v in templates.values()
            if base_name(v[3]["name"]).lower() == base_name(n).lower()
        ]
        if candidates:
            out[g] = ("Variante experimental", candidates[0])
    if expanded:
        from expansion import expand_options

        expand_options(s, defs, templates, out)
    if full:
        from expansion import safe_models

        models = safe_models(s, all_names=True)
        plain = next(iter(templates.values()), None)
        potion = models.get("Potion_Antitoxin") or models.get("PotionOfHealing")
        for g, n in defs.items():
            if g in out:
                continue
            if n == "Spellbook":
                # A fresh spellbook needs a page counter and an empty inscription list.
                out[g] = ("Exp: grimório vazio", None)
            elif n in models and models[n][3]["definition"] == g:
                out[g] = ("Exp: cópia de modelo real", models[n])
            elif n in WEAPONS | ARMOR or base_name(n).lower() in WEAPONS | ARMOR:
                compatible = [
                    t
                    for t in templates.values()
                    if (
                        base_name(t[3]["name"]).lower() in WEAPONS
                        if base_name(n).lower() in WEAPONS
                        else base_name(t[3]["name"]).lower() in ARMOR
                    )
                ]
                if compatible:
                    out[g] = ("Exp: hipótese de equipamento inferido", compatible[0])
            elif potion and (
                n.startswith("Potion")
                or n.startswith("Scroll")
                or n.startswith("Tome_")
                or n.startswith("Manual_")
            ):
                out[g] = ("Exp: hipótese consumível", potion)
            elif plain:
                out[g] = ("Exp: hipótese genérica", plain)
    return out


def add(s, idx, guid, new_name=None, expanded=False, full=False):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Personagem inválido")
    need(not any(h["inventory_error"] for h in s.heroes), "Inventário não suportado")
    if new_name is not None:
        s = Save(s.edit(new_name=new_name))
    b = s.data
    defs = catalog(b)
    if defs.get(guid) == "Spellbook":
        from wizard_spellbook import _new_book, books

        # The repertoire writer returns a Save. A new book may fill a gap before older ones.
        existing = {item["guid"] for item in s.heroes[idx]["items"]}
        result = _new_book(s, idx, [])
        added = [it for it in books(result, idx) if it["guid"] not in existing]
        need(len(added) == 1, "Inventário divergente")
        book = added[0]
        need(
            book["definition"] == guid
            and book["bearer"] == s.heroes[idx]["guid"]
            and book["area"] == "Mochila",
            "Inventário divergente",
        )
        return result.raw, book["guid"], int(book["slot"])
    opts = options(s, expanded=expanded, full=full)
    need(guid in opts, "Item não possui modelo simples compatível neste save.")
    mode, (tp, ta, te, item) = opts[guid]
    name = defs[guid]
    path, (ep, ea, ee), slot = path_to_slot(s, idx)
    game = path[0]
    mp, ma, me = child(b, game[2], game[3], "RulesetEntityManager")
    cp = field(b, mp + len(tag("RulesetEntityManager")) + 8, ma, "CurrentGuid", 8)
    counter = struct.unpack_from("<Q", b, cp)[0]
    new, pat = allocate_guid(b, counter)
    rec = bytearray(b[tp:te])
    h = tp + len(tag("EquipedItem")) + 8
    for k, v in [("Guid", new), ("BearerGuid", s.heroes[idx]["guid"])]:
        struct.pack_into("<Q", rec, field(b, h, ta, k, 8) - tp, v)
    if mode.startswith("Exp:"):
        from expansion import build_record

        rec = build_record(
            b, tp, ta, te, item, name, guid, new, s.heroes[idx]["guid"], mode
        )
    elif mode == "Variante experimental":
        for k in ("Identified", "MagicDetected"):
            rec[field(b, h, ta, k, 1) - tp] = 1
        for k, value in [("ItemDefinitionStringGuid", guid), ("ItemDefinition", name)]:
            p, a, z = child(b, ta, te, k)
            v = value.encode("ascii")
            need(len(v) < 128, "Nome longo")
            payload = bytes([len(v)]) + v
            rec[p - tp : z - tp] = (
                tag(k) + struct.pack("<II", 8 + len(payload), 4) + payload
            )
        struct.pack_into(
            "<I", rec, len(tag("EquipedItem")), len(rec) - len(tag("EquipedItem"))
        )
    delta = len(rec) - (ee - ep)
    need(delta > 0, "Inserção inválida")
    out = bytearray(b)
    struct.pack_into("<Q", out, cp, new + 1)
    for k, p, a, z in path:
        q = p + len(tag(k))
        need(z >= ee and a <= ep, "Ancestral inválido")
        struct.pack_into("<I", out, q, u(b, q) + delta)
    out[ep:ee] = rec
    result = gzip.compress(out, mtime=0)
    check = Save(result)
    need(
        check.coin_values == s.coin_values
        and check.name == s.name
        and len(check.heroes) == len(s.heroes),
        "Dados divergentes",
    )

    def sig(t):
        return (
            t["guid"],
            t["name"],
            t["definition"],
            t["bearer"],
            t["area"],
            t["slot"],
            t["stack"]["value"] if t["stack"] else 1,
        )

    for j, (old, cur) in enumerate(zip(s.heroes, check.heroes)):
        need(
            not cur["inventory_error"]
            and cur["guid"] == old["guid"]
            and cur["hp"] == old["hp"],
            "Herói divergente",
        )
        need(
            {k: (v["value"], v["base_value"]) for k, v in old["attrs"].items()}
            == {k: (v["value"], v["base_value"]) for k, v in cur["attrs"].items()},
            "Atributos divergentes",
        )
        expected = {sig(t) for t in old["items"]}
        if j == idx:
            expected.add((new, name, guid, old["guid"], "Mochila", str(slot), 1))
        need({sig(t) for t in cur["items"]} == expected, "Inventário divergente")
    need(
        check.data.count(pat + struct.pack("<Q", new)) == 1
        and bytes(b[tp:te]) in check.data,
        "ID ou modelo original inválido",
    )
    return result, new, slot
