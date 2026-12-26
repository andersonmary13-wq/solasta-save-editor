"""Rules shared by repertoire grants, list edits, batch selection and display."""

import struct

import advanced05 as a
from editor_core import FormatError, field, i, need, tag
from expansion import scalar
from inventory import child
from permanent_catalogs import catalog

CANTRIPS = "KnownCantripsCount"
KNOWN = "KnownSpellsCount"
PREPARED = "PreparedSpellsCount"
LISTS = (CANTRIPS, KNOWN, PREPARED)


def spent_by_level(s, path, *, arcanum=False):
    """Read native usage separately from the class's base capacities.

    An absent or unrecognized record is unknown, never an implied full rest.
    The game calculates actual remaining slots with equipment and affinities.
    """
    name = "UsedMysticArcanum" if arcanum else "UsedSpellsSlots"
    try:
        p, x, z = child(s.data, *path[-1][2:4], name)
        count_at = field(s.data, p + len(tag(name)) + 8, x, "Count", 4)
        count = i(s.data, count_at)
        if not (0 <= count <= 9 and count_at + 4 == x and z - x == count * 8):
            return None
        result = {}
        for level, used in struct.iter_unpack("<ii", s.data[x:z]):
            if level in result or not 1 <= level <= 9 or used < 0:
                return None
            result[level] = used
        return result
    except FormatError:
        return None


def slots(profile, level):
    rows = profile["slots_per_levels"]
    return tuple(rows[level - 1]["slots"]) if 0 < level <= len(rows) else ()


def highest(profile, level):
    # Pact slots move to a higher circle, leaving zeroes below it.
    return max(
        (n for n, count in enumerate(slots(profile, level), 1) if count), default=0
    )


def preparation_estimate(s, idx, profile, level):
    if profile["spell_readyness"] != "Prepared":
        return 0
    modifier = (s.heroes[idx]["attrs"][profile["ability"]]["value"] - 10) // 2
    if profile["spell_preparation_count"] == "AbilityBonusPlusHalfLevel":
        level //= 2
    return max(1, modifier + level)


def batch_names(profile, level, scope):
    spells = catalog("spells")
    if scope in ("all", "level"):
        candidates = (n for n, d in spells.items() if d["selectable"])
    elif scope in ("native", "native_level"):
        candidates = profile["spells"]
    elif scope.startswith("supplement/"):
        # Each option is a list of spells. It never changes the hero's subclass,
        # feature unlocks, affinities, powers, or permanent auto-preparation.
        _, subclass, feature = scope.split("/")
        options = [
            x
            for x in profile["supplements"]
            if x["subclass"] == subclass and x["feature"] == feature
        ]
        need(len(options) == 1, "Invalid subclass spell list")
        candidates = options[0]["spells"]
    else:
        raise ValueError("Invalid spell scope")
    ceiling = highest(profile, level) if scope in ("level", "native_level") else None
    return sorted(
        {n for n in candidates if ceiling is None or spells[n]["level"] <= ceiling},
        key=lambda n: (spells[n]["level"], n),
    )


def merge_list(s, idx, rep, kind, names, limit=-1):
    """Append missing pairs without rebuilding incumbent or unknown game records."""
    path = a.repertoires(s, idx)[rep]
    old, at, end, count = a.pairs(s, path, kind, "SpellDefinition.")
    need(len(old) == count, "Duplicate existing spell definitions")
    additions = {}
    for name in names:
        definition = a.spell_definition(name)
        need(definition and definition["selectable"], f"Invalid spell: {name}")
        need((kind == CANTRIPS) == (definition["level"] == 0), "Invalid spell list")
        guid = definition["guid"]
        if a.existing_definition(old, name, guid):
            continue
        if limit >= 0 and count + len(additions) >= limit:
            break
        additions[name] = guid
    if not additions:
        return s
    payload = b"".join(
        scalar(f"SpellDefinition.{k}", name)
        + scalar(f"SpellDefinition.{k}StringGuid", guid)
        for k, (name, guid) in enumerate(additions.items(), count)
    )
    return a.splice(s, path, end, end, payload, [(at, count + len(additions))])


def merge(s, idx, rep, profile, names, prepare_limit, level):
    """Apply the casting feature's knowledge model, never the host class's model."""
    need(
        prepare_limit == "auto"
        or (type(prepare_limit) is int and -1 <= prepare_limit <= 1000),
        "Invalid preparation limit",
    )
    spells = catalog("spells")
    cantrips = [n for n in names if spells[n]["level"] == 0]
    leveled = [n for n in names if spells[n]["level"] > 0]
    if cantrips:
        s = merge_list(s, idx, rep, CANTRIPS, cantrips)
    if not leveled:
        return s
    if profile["unique_level_slots"]:
        # In the pact HUD, ordinary KnownSpells above fifth level would be
        # castable with a lower pact slot as soon as any high arcana exist.
        from mystic_arcanum import ARCANUM_LEVELS, grant_arcanum

        arcana = [n for n in leveled if spells[n]["level"] in ARCANUM_LEVELS]
        if arcana:
            _, cls, _, feature = a.repertoire_info(s, idx)[rep]
            s = grant_arcanum(s, idx, feature, cls, arcana)
            leveled = [n for n in leveled if n not in arcana]
    # WholeList knowledge comes from SpellListDefinition. A fictitious KnownSpells
    # list would also consume choices in other profiles during character building.
    if profile["spell_knowledge"] != "WholeList":
        s = merge_list(s, idx, rep, KNOWN, leveled)
    if profile["spell_readyness"] == "Prepared" and prepare_limit:
        if prepare_limit == "auto":
            prepare_limit = preparation_estimate(s, idx, profile, level)
        ceiling = highest(profile, level)
        eligible = [
            n for n in leveled if prepare_limit == -1 or spells[n]["level"] <= ceiling
        ]
        s = merge_list(s, idx, rep, PREPARED, eligible, prepare_limit)
    if profile["spell_knowledge"] == "Spellbook":
        from wizard_spellbook import add_starter_book

        s = add_starter_book(s, idx, leveled)
    return s
