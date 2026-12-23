"""Experimental structural edits; never writes originals. v0.5."""

import gzip
import struct
import re
from editor_core import Save, tag, chunk, field, need, i, u, string_field
from inventory import children, child, scalar_str, read_item
from expansion import block, scalar
from advanced_rules052 import compatible, PREPARED_CLASSES, CLASS_ONLY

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


def level(s, idx, n):
    need(1 <= n <= 12, "Campanha base: nível 1–12")
    need(n >= s.heroes[idx]["level"], "Não reduz níveis já adquiridos")
    return Save(s.edit({idx: {"Experience": XP[n]}}))


def skills(s, idx):
    return pairs(s, hero_path(s, idx), "TrainedSkillsCount", "Skills.")[0]


def skill_defs(s):
    return {n: g for j in range(len(s.heroes)) for n, g in skills(s, j).items()}


def add_skill(s, idx, name, guid):
    return add_pair(s, hero_path(s, idx), "TrainedSkillsCount", "Skills.", name, guid)


def feats(s, idx):
    return pairs(s, hero_path(s, idx), "TrainedFeatsCount", "Feats.")[0]


def add_feat(s, idx, name, guid):
    return add_pair(s, hero_path(s, idx), "TrainedFeatsCount", "Feats.", name, guid)


def features(s, idx):
    b = s.data
    hp = hero_path(s, idx)
    rows = list(children(b, *hp[-1][2:4]))
    out = {}
    n = i(b, child(b, *hp[-1][2:4], "TagsCount")[1])
    for j in range(n):
        vals, at, end, c = pairs(
            s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}."
        )
        out.update(vals)
    return out


def prof_defs(s):
    return {
        n: g
        for j in range(len(s.heroes))
        for n, g in features(s, j).items()
        if n.startswith("Proficiency") and ("Armor" in n or "Weapon" in n)
    }


def add_prof(s, idx, name, guid):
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


def hero_classes(s, idx):
    # Repertoire classes are sufficient for these class-specific magical accessories;
    # noncasters may also have the class in the hero's class list.
    classes = {c for _, c, _, _ in repertoire_info(s, idx) if c}
    hp = hero_path(s, idx)
    b = s.data
    _, x, z = child(b, *hp[-1][2:4], "ClassesHistory")
    for k, p, a, e in children(b, x, z):
        if k == "ClassesHistoryItem":
            classes.add(scalar_str(b, p, a, e))
    return classes


def spell_targets(s, idx, name, can):
    """Prefer a class repertoire already containing the spell, then class over ancestry.
    Multiple candidate class repertoires are left for the UI to disambiguate.
    Returns (index, class, race, feature) candidates."""
    info = repertoire_info(s, idx)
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
    return existing or classes or (info if can else [])


def spell_registration(cls, can):
    if can:
        return ("KnownCantripsCount",)
    if cls in PREPARED_CLASSES:
        return ("KnownSpellsCount", "PreparedSpellsCount")
    return ("KnownSpellsCount",)


def spell_defs(s):
    out = {}
    for j in range(len(s.heroes)):
        for rp in repertoires(s, j):
            for k in ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount"):
                for n, g in pairs(s, rp, k, "SpellDefinition.")[0].items():
                    out[n] = (g, k == "KnownCantripsCount")
    return out


def add_spell(s, idx, rep, kind, name, guid):
    need(
        kind in ("KnownCantripsCount", "KnownSpellsCount", "PreparedSpellsCount"),
        "Tipo de magia inválido",
    )
    rp = repertoires(s, idx)[rep]
    return add_pair(s, rp, kind, "SpellDefinition.", name, guid)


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
