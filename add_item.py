"""Experimental addition of the proven Boots_SixLeagues template only."""

from editor_core import Save, tag, chunk, field, need, u, i
from inventory import children, child, read_item
from pathlib import Path
import struct
import re
import gzip

BOOT = "Boots_SixLeagues"
DEFINITION = "fa8622b18bf206e49893ba5445b36abc"


def allocate_guid(b, counter):
    """Conserve raw-byte collision guard; skip ambiguous candidates, never reuse IDs."""
    pattern = struct.pack("<I", 17) + tag("Guid")
    ids = [
        struct.unpack_from("<Q", b, m.end())[0]
        for m in re.finditer(re.escape(pattern), b)
        if m.end() + 8 <= len(b)
    ]
    need(
        ids and max(ids) <= counter and 0 <= counter < 2**63 - 3,
        "Contador de entidades incompatível",
    )
    for new in range(counter + 1, min(counter + 4097, 2**63 - 1)):
        if struct.pack("<Q", new) not in b and struct.pack("<Q", new + 1) not in b:
            return new, pattern
    raise ValueError(
        "Não foi encontrado um par de IDs livres após 4096 tentativas. Nenhum save exportado."
    )


def path_to_slot(s, idx):
    b = s.data
    end = len(b)

    def find(a, z, k):
        return child(b, a, z, k)

    path = []
    a = 0
    z = end
    for k in ("Game", "Campaign", "Party", "CharactersList"):
        p, a, z = find(a, z, k)
        path.append((k, p, a, z))
    hs = list(children(b, a, z))
    need(0 <= idx < len(hs), "Personagem inválido")
    k, p, a, z = hs[idx]
    need(k == "CharactersListItem", "Lista inválida")
    path.append((k, p, a, z))
    for k in (
        "RulesetCharacter",
        "CharacterInventory",
        "PersonalContainer",
        "InventorySlots",
    ):
        p, a, z = find(a, z, k)
        path.append((k, p, a, z))
    for j, (k, p, a, z) in enumerate(children(b, a, z), 1):
        need(k == "InventorySlotsItem", "Slot inválido")
        ep, ea, ee = child(b, a, z, "EquipedItem")
        if read_item(b, ep, ea, ee, str(j), "Mochila", s.heroes[idx]["guid"]) is None:
            return path + [(k, p, a, z)], (ep, ea, ee), j
    raise ValueError("Mochila cheia. Libere um espaço no jogo.")


def template(s):
    b = s.data
    found = []
    for m in re.finditer(re.escape(BOOT.encode()), b):
        p = b.rfind(tag("EquipedItem"), 0, m.start())
        try:
            a, z = chunk(b, p, "EquipedItem", len(b))
            t = read_item(b, p, a, z, "", "", 0)
            if (
                not t
                or t["name"] != BOOT
                or t["definition"] != DEFINITION
                or t["type"] != "RulesetItem"
                or t["stack"] is not None
            ):
                continue
            h = p + len(tag("EquipedItem")) + 8
            for k, size in [
                ("SourceSummoningEffectGuid", 8),
                ("AttunedToCharacter", 1),
            ]:
                x = field(b, h, a, k, size)
                need(not any(b[x : x + size]), "Item vinculado")
            for k in ("OwnerName", "DeityMark"):
                need(b[field(b, h, a, k, 1)] == 0, "Item vinculado")
            for k in ("Attributes", "dynamicItemProperties"):
                cp, ca, ce = child(b, a, z, k)
                need(
                    ca == ce
                    and i(b, field(b, cp + len(tag(k)) + 8, ca, "Count", 4)) == 0,
                    "Item com propriedades adicionais",
                )
            cp, ca, ce = child(b, a, z, "ActiveLightSource")
            need(
                ca == ce
                and b[cp + len(tag("ActiveLightSource")) + 8 : ca]
                == struct.pack("<I", 10) + tag("Null") + b"\x01",
                "Fonte de luz ativa",
            )
            g, ga, ge = child(b, a, z, "Gains")
            need(
                len(list(children(b, ga, ge))) == 5
                and all(
                    k == "GainsItem" and b[x:y] == b"\0" * 4
                    for k, _, x, y in children(b, ga, ge)
                ),
                "Ganhos fora do modelo",
            )
            found.append((p, a, z, t))
        except (ValueError, IndexError, struct.error):
            continue
    need(
        len(found) == 1,
        "Modelo de bota ausente, ambíguo ou incompatível. Nenhum arquivo alterado.",
    )
    return found[0]


def add_boot(s, idx, new_name):
    need(type(idx) is int and 0 <= idx < len(s.heroes), "Herói inválido")
    need(not any(h["inventory_error"] for h in s.heroes), "Inventário não suportado")
    # Rename using the existing validated same-length mechanism.
    s = Save(s.edit(new_name=new_name))
    b = s.data
    path, (ep, ea, ee), slot = path_to_slot(s, idx)
    tp, ta, te, item = template(s)
    game = path[0]
    mp, ma, me = child(b, game[2], game[3], "RulesetEntityManager")
    counterpos = field(
        b, mp + len(tag("RulesetEntityManager")) + 8, ma, "CurrentGuid", 8
    )
    counter = struct.unpack_from("<Q", b, counterpos)[0]
    new_id, pattern = allocate_guid(b, counter)
    rec = bytearray(b[tp:te])
    h = tp + len(tag("EquipedItem")) + 8
    for k, v in [("Guid", new_id), ("BearerGuid", s.heroes[idx]["guid"])]:
        p = field(b, h, ta, k, 8) - tp
        struct.pack_into("<Q", rec, p, v)
    d = len(rec) - (ee - ep)
    need(d > 0, "Tamanho de inserção inválido")
    out = bytearray(b)
    struct.pack_into("<Q", out, counterpos, new_id + 1)
    for k, p, a, z in path:
        q = p + len(tag(k))
        need(z >= ee and a <= ep, "Ancestral não contém inserção")
        struct.pack_into("<I", out, q, u(b, q) + d)
    out[ep:ee] = rec
    result = gzip.compress(out, mtime=0)
    check = Save(result)
    need(
        check.coin_values == s.coin_values and check.name == new_name,
        "Tesouro/nome alterado",
    )
    for j, (old, new) in enumerate(zip(s.heroes, check.heroes)):
        need(
            not new["inventory_error"]
            and new["guid"] == old["guid"]
            and new["hp"] == old["hp"],
            "Herói incompatível",
        )
        need(
            {k: (x["base_value"], x["value"]) for k, x in old["attrs"].items()}
            == {k: (x["base_value"], x["value"]) for k, x in new["attrs"].items()},
            "Atributos alterados",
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

        expected = {sig(t) for t in old["items"]}
        if j == idx:
            expected.add(
                (new_id, BOOT, DEFINITION, old["guid"], "Mochila", str(slot), 1)
            )
        need({sig(t) for t in new["items"]} == expected, "Inventário divergente")
    need(
        check.data.count(pattern + struct.pack("<Q", new_id)) == 1,
        "ID novo não é único",
    )
    # Verify the source record itself survived byte for byte.
    need(bytes(b[tp:te]) in check.data, "Modelo original não preservado")
    return result, new_id, slot


def export_boot(s, src, dst, idx):
    src = Path(src)
    dst = Path(dst)
    need(
        src.resolve() != dst.resolve()
        and dst.suffix.lower() == ".sav"
        and not dst.exists(),
        "Escolha novo arquivo .sav",
    )
    need(src.read_bytes() == s.raw, "Original mudou. Reabra o save.")
    result, guid, slot = add_boot(s, idx, dst.stem)
    backup = dst.with_suffix(".original.bak")
    with backup.open("xb") as f:
        f.write(s.raw)
    with dst.open("xb") as f:
        f.write(result)
    need(
        dst.read_bytes() == result and backup.read_bytes() == s.raw,
        "Falha na verificação em disco",
    )
    return guid, slot, backup
