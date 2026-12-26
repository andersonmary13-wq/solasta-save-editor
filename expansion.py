"""Explicit opt-in profiles for v0.4. Definitions are local, not an external GUID database.
Experimental synthesized records are NOT guaranteed to be usable in Unity.
"""

import re
import struct
from editor_core import tag, chunk, field, need, i
from inventory import children, child, read_item, scalar_str
from catalog_ui import WEAPONS, ARMOR, base_name

BELTS = {
    "BeltOfGiantFire",
    "BeltOfGiantHillStrength",
    "BeltOfGiantStone",
    "BeltOfDwarvenKind",
}
PASSIVE = BELTS | {
    "AmuletOfHealth",
    "HeadbandOfIntellect",
    "GauntletsOfOgrePower",
    "Bracers_Of_Defense",
    "Bracers_Of_Archery",
    "CloakOfProtection",
    "CloakOfElvenkind",
    "CloakOfDisplacement",
    "RingProtection+1",
    "RingDarkvision",
    "RingFeatherFalling",
    "RingOfColdResistance",
    "RingOfFireResistance",
    "RingOfNecroticResistance",
    "RingOfPoisonResistance",
    "RingOfLanguages",
    "RingRegeneration",
    "PeriaptOfHealth",
    "PeriaptOfProofAgainstPoison",
    "MantleOfSpellResistance",
    "BroochOfShielding",
    "Boots_SixLeagues",
    "BootsOfElvenKind",
    "BootsOfStridingAndSpringing",
    "BootsOfTheWinterland",
}
BOOKS = {
    "Manual_Of_Bodily_Health",
    "Manual_Of_Gainful_Exercise",
    "Manual_Of_Quickness_of_Action",
    "Tome_Of_LeadershipAndInfluence",
    "Tome_Of_QuickThought",
    "Tome_Of_Understanding",
}
HEAL = {
    "PotionOfHealing",
    "PotionOfGreaterHealing",
    "PotionOfSuperiorHealing",
    "PotionRemedy",
}
EXACT = (
    HEAL
    | BOOKS
    | PASSIVE
    | {"Potion_Antitoxin", "ScrollRevivify", "Food_Ration", "Arrow", "Bolt", "Javelin"}
)
BASE_CHILDREN = [
    "Attributes",
    "ItemDefinition",
    "ItemDefinitionStringGuid",
    "Gains",
    "ActiveLightSource",
    "dynamicItemProperties",
]


def header_attribute(name, value):
    """A serialized header field includes its own four-byte length."""
    payload = tag(name) + value
    return struct.pack("<I", 4 + len(payload)) + payload


def header_integer(name, value):
    return header_attribute(name, struct.pack("<i", value))


def block(k, header=b"", payload=b""):
    return (
        tag(k)
        + struct.pack("<II", 8 + len(header) + len(payload), 4 + len(header))
        + header
        + payload
    )


def scalar(k, value):
    v = value.encode("ascii")
    need(len(v) < 128, "Definição muito longa")
    return block(k, payload=bytes([len(v)]) + v)


def empty_count(b, p, a, z, k):
    return a == z and i(b, field(b, p + len(tag(k)) + 8, a, "Count", 4)) == 0


def stack_only(b, p, a, z, t):
    st = t["stack"]
    need(st is not None, "Sem pilha")
    need(
        i(b, field(b, p + len(tag("Attributes")) + 8, a, "Count", 4)) == 1,
        "Atributos especiais",
    )
    need(
        b[a : a + len(tag("ItemStackCount"))] == tag("ItemStackCount"),
        "Pilha não reconhecida",
    )
    vp = a + len(tag("ItemStackCount"))
    va, ve = chunk(b, vp, "Value", z)
    need(ve == z, "Pilha inválida")
    mp, ma, me = child(b, va, ve, "ActiveModifiers")
    need(empty_count(b, mp, ma, me, "ActiveModifiers"), "Modificadores de pilha")
    need(
        i(b, st["base"]) == st["value"] and 1 <= st["value"] <= st["max"] <= 1000,
        "Pilha inválida",
    )


def safe_models(s, all_names=False):
    b = s.data
    out = {}
    for m in re.finditer(re.escape(tag("EquipedItem")), b):
        p = m.start()
        try:
            a, z = chunk(b, p, "EquipedItem", len(b))
            t = read_item(b, p, a, z, "", "", 0)
            if not t or (not all_names and t["name"] not in EXACT):
                continue
            h = p + len(tag("EquipedItem")) + 8
            need(t["type"] in {"RulesetItem", "RulesetItemDevice"}, "Tipo especial")
            for k in ("AttunedToCharacter", "OwnerName", "DeityMark"):
                need(b[field(b, h, a, k, 1)] == 0, "Vínculo")
            need(
                not any(
                    b[
                        field(b, h, a, "SourceSummoningEffectGuid", 8) : field(
                            b, h, a, "SourceSummoningEffectGuid", 8
                        )
                        + 8
                    ]
                ),
                "Invocação",
            )
            parts = list(children(b, a, z))
            need(
                [k for k, _, _, _ in parts]
                == BASE_CHILDREN
                + (["UsableFunctions"] if t["type"] == "RulesetItemDevice" else []),
                "Estrutura especial",
            )
            ap, aa, ae = child(b, a, z, "Attributes")
            if t["stack"]:
                stack_only(b, ap, aa, ae, t)
            else:
                need(empty_count(b, ap, aa, ae, "Attributes"), "Atributos especiais")
            cp, ca, ce = child(b, a, z, "dynamicItemProperties")
            need(
                empty_count(b, cp, ca, ce, "dynamicItemProperties"),
                "Propriedades dinâmicas",
            )
            cp, ca, ce = child(b, a, z, "ActiveLightSource")
            need(
                ca == ce
                and b[cp + len(tag("ActiveLightSource")) + 8 : ca]
                == struct.pack("<I", 10) + tag("Null") + b"\x01",
                "Luz",
            )
            gp, ga, ge = child(b, a, z, "Gains")
            gs = list(children(b, ga, ge))
            need(
                len(gs) == 5
                and all(k == "GainsItem" and b[x:y] == b"\0" * 4 for k, _, x, y in gs),
                "Ganhos",
            )
            if t["type"] == "RulesetItemDevice":
                fp, fa, fe = child(b, a, z, "UsableFunctions")
                fs = list(children(b, fa, fe))
                need(
                    1 <= len(fs) <= 2
                    and i(
                        b,
                        field(b, fp + len(tag("UsableFunctions")) + 8, fa, "Count", 4),
                    )
                    == len(fs),
                    "Funções complexas",
                )
                for j, (k, p2, a2, z2) in enumerate(fs):
                    need(
                        k == "UsableFunctionsItem"
                        and i(b, field(b, p2 + len(tag(k)) + 8, a2, "FunctionIndex", 4))
                        == j,
                        "Índice de função",
                    )
                    need(
                        [v for v, *_ in children(b, a2, z2)]
                        == [
                            "UsableItemDefinition",
                            "UsableItemDefinitionStringGuid",
                            "Attributes",
                        ],
                        "Função especial",
                    )
                    for k, v in [
                        ("UsableItemDefinition", t["name"]),
                        ("UsableItemDefinitionStringGuid", t["definition"]),
                    ]:
                        need(
                            scalar_str(b, *child(b, a2, z2, k)) == v,
                            "Referência de função",
                        )
                    cp, ca, ce = child(b, a2, z2, "Attributes")
                    need(
                        empty_count(b, cp, ca, ce, "Attributes"),
                        "Função com cargas ou duração",
                    )
            out.setdefault(t["name"], (p, a, z, t))
        except (ValueError, IndexError, struct.error):
            continue
    return out


def expand_options(s, defs, templates, out):
    models = safe_models(s)
    for g, n in defs.items():
        if n in models and models[n][3]["definition"] == g:
            out.setdefault(g, ("Exp: cópia de modelo real", models[n]))
            continue
        if g in out:
            continue
        family = base_name(n).lower()
        if family in WEAPONS | ARMOR and family not in {
            "javelin",
            "dart",
            "monkgauntlet",
        }:
            category = WEAPONS if family in WEAPONS else ARMOR
            compatible = next(
                (
                    t
                    for t in templates.values()
                    if base_name(t[3]["name"]).lower() in category
                ),
                None,
            )
            if compatible:
                out[g] = ("Exp: hipótese de equipamento inferido", compatible)
        elif n in PASSIVE:
            compatible = next(iter(templates.values()), None)
            if compatible:
                out[g] = ("Exp: equipamento passivo", compatible)
        elif n in HEAL and n != "PotionRemedy" and "PotionOfHealing" in models:
            out[g] = ("Exp: poção de cura", models["PotionOfHealing"])
        elif n in BOOKS and "Potion_Antitoxin" in models:
            out[g] = ("Exp: manual/tomo (hipótese)", models["Potion_Antitoxin"])


def build_record(b, p, a, z, t, name, guid, new, bearer, mode):
    h = p + len(tag("EquipedItem")) + 8
    header = bytearray(b[h:a])
    for k, v in [("Guid", new), ("BearerGuid", bearer)]:
        struct.pack_into("<Q", header, field(b, h, a, k, 8) - h, v)
    if mode != "Exp: cópia de modelo real":
        for k in ("Identified", "MagicDetected"):
            header[field(b, h, a, k, 1) - h] = 1
    parts = []
    for k, cp, ca, ce in children(b, a, z):
        if k == "ItemDefinition":
            parts.append(scalar(k, name))
        elif k == "ItemDefinitionStringGuid":
            parts.append(scalar(k, guid))
        elif k == "Attributes" and mode == "Exp: manual/tomo (hipótese)":
            parts.append(
                block(k, struct.pack("<I", 14) + tag("Count") + struct.pack("<I", 0))
            )
        elif k == "Attributes" and t["stack"]:
            data = bytearray(b[cp:ce])
            st = t["stack"]
            for key in ("base", "current"):
                struct.pack_into("<i", data, st[key] - cp, 1)
            parts.append(data)
        elif k == "UsableFunctions":
            fs = []
            for fk, fp, fa, fe in children(b, ca, ce):
                sub = []
                for sk, sp, sa, se in children(b, fa, fe):
                    sub.append(
                        scalar(sk, name)
                        if sk == "UsableItemDefinition"
                        else (
                            scalar(sk, guid)
                            if sk == "UsableItemDefinitionStringGuid"
                            else b[sp:se]
                        )
                    )
                fs.append(block(fk, b[fp + len(tag(fk)) + 8 : fa], b"".join(sub)))
            parts.append(block(k, b[cp + len(tag(k)) + 8 : ca], b"".join(fs)))
        else:
            parts.append(b[cp:ce])
    rec = block("EquipedItem", header, b"".join(parts))
    ra, re_ = chunk(rec, 0, "EquipedItem", len(rec))
    check = read_item(rec, 0, ra, re_, "", "", bearer)
    need(
        check["definition"] == guid
        and check["name"] == name
        and check["guid"] == new
        and check["bearer"] == bearer,
        "Registro novo inválido",
    )
    need(not check["stack"] or check["stack"]["value"] == 1, "Quantidade nova inválida")
    return rec
