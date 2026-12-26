"""Advisory check of the next spell selection stage in an exported hero.

Mirror CharacterBuildingManager.ApplyFeatureCastSpell and UpgradeSpellPointPools
for standard class/subclass features, tagged spells and their special choices.
Equipment, DLC, invocations and other feature unlocks can change the result.
"""

from dataclasses import dataclass
from heapq import nlargest, nsmallest
from itertools import combinations, product
import struct

import advanced05 as a
import mystic_arcanum
import spell_profiles
from editor_core import i
from inventory import child, children, scalar_str
from permanent_catalogs import catalog
import wizard_spellbook as wb


@dataclass(frozen=True)
class _Repertoire:
    feature: str
    profile: dict
    cantrips: set
    known: set


def _rank(profile, key, level):
    values = profile.get(key, ())
    return values[level - 1] if 0 < level <= len(values) else 0


def _eligible(profile, level, spells):
    highest = spell_profiles.highest(profile, level)
    native = {
        n for n in profile.get("spells", ()) if spells.get(n, {}).get("selectable")
    }
    return (
        {n for n in native if spells[n]["level"] == 0},
        {n for n in native if 0 < spells[n]["level"] <= highest},
    )


def _pool_sizes(
    group, level, scribed, spells, loremaster=False, *, character_level=None
):
    # Cantrip points accumulate by tag. Spell and replacement points use
    # the last repertoire in that pool. SetPointPool drops nonpositive totals.
    # LevelGainsPanel grants an existing subclass's unlocks on the class tag.
    # ArcaneLore has no extra tag, so its points precede the known subtraction.
    cantrips = 2 if loremaster and level + 1 == 10 else 0
    for row in group:
        p = row.profile
        if any(p.get("known_cantrips", ())) and p.get("spell_knowledge") != "FixedList":
            cantrips = max(
                0, cantrips + _rank(p, "known_cantrips", level + 1) - len(row.cantrips)
            )
    last = group[-1]
    p = last.profile
    count = replacement = 0
    if p.get("spell_knowledge") == "Selection":
        count = max(0, _rank(p, "known_spells", level + 1) - len(last.known))
        # FunctorLevelUp checks the character level before promotion. Only
        # then can CharacterBuildingManager create a SpellUnlearn pool.
        if (level if character_level is None else character_level) > 1:
            replacement = _rank(p, "replaced_spells", level + 1)
    elif p.get("spell_knowledge") == "Spellbook":
        # The wizard's level-up quota is capped by the remaining inscriptions
        # at the existing casting level, not by KnownSpellsCount.
        _, previous = _eligible(p, level, spells)
        quota = _rank(p, "scribed_spells", level + 1)
        if loremaster and level + 1 >= 6:
            quota += 1  # MagicAffinityLoreMasterSpellAcademic
        count = min(quota, len(previous - scribed))
    return cantrips, count, replacement


def _pool_sources(s, idx, profiles):
    """GetSpellFeature picks the first cast feature under a matching tag.

    Editor grants, including subclass grants, share a 03Class tag. The game
    falls back to that tag if 06Subclass has no spellcasting source.
    """
    path = a.hero_path(s, idx)
    bounds = path[-1][2:4]
    sources = {}
    granted = set()
    for j in range(i(s.data, child(s.data, *bounds, "TagsCount")[1])):
        tag = scalar_str(s.data, *child(s.data, *bounds, f"Tag{j}"))
        if not tag.startswith(("03Class", "06Subclass")):
            continue
        names = a.pairs(s, path, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.")[0]
        if tag == "03ClassEditorSpellcasting":
            granted.update(names)
        for name in names:
            if name in profiles:
                sources.setdefault(
                    "Class" if tag.startswith("03Class") else "Subclass", name
                )
                break
    return sources, granted


def _insufficient_pages(pages, costs, need):
    # Even the cheapest choices must fit into individual books. The game
    # cannot split a single inscription across multiple partial books.
    cheapest = nsmallest(need, costs)
    if sum(cheapest) > sum(pages) or any(
        sum(value // cost for value in pages) < sum(n >= cost for n in cheapest)
        for cost in set(cheapest)
    ):
        return True
    # A wizard normally inscribes two spells, or three with Spell Academic.
    # N inscriptions use at most N books, so only the N largest can matter.
    # Limit the exact check to 3**3 assignments even on a large export.
    # Unusual larger quotas keep the conservative bounds above.
    if 2 <= need <= 3 and len(cheapest) == need:
        largest = nlargest(need, pages)
        for assignment in product(range(len(largest)), repeat=need):
            free = largest.copy()
            for book, cost in zip(assignment, cheapest):
                if free[book] < cost:
                    break
                free[book] -= cost
            else:
                return False
        return True
    return False


def _read_choices(s, idx, profiles):
    paths = a.repertoires(s, idx)
    covered = set()
    groups = {}
    for rep, _, race, feature in a.repertoire_info(s, idx):
        cantrips, known = (
            set(a.pairs(s, paths[rep], field, "SpellDefinition.")[0])
            for field in (spell_profiles.CANTRIPS, spell_profiles.KNOWN)
        )
        # CharacterBuildingManager.EnumerateKnownAndAcquiredSpells includes
        # all repertoires, even racial ones, but not PreparedSpells.
        covered.update(cantrips, known)
        # Tagged spells consume choices, not the regular KnownSpells quota.
        for names in mystic_arcanum.extra_spells(s, idx, rep).values():
            covered.update(names)
        if not race and feature in profiles:
            profile = profiles[feature]
            origin = profile.get("origin", "Class")
            groups.setdefault(origin, []).append(
                _Repertoire(feature, profile, cantrips, known)
            )
    return groups, covered


def _shortage(pools, pt):
    # Known and newly acquired spells in one tag also consume options in the
    # other tag. For two tags, check each quota and the size of their union.
    kinds = ("truques", "magias") if pt else ("cantrips", "spells")
    result = []
    for kind, choices in zip(kinds, zip(*pools)):
        needed = sum(count for count, _ in choices)
        available = len(set().union(*(options for _, options in choices)))
        if needed > available:
            result.append(f"{kind} {available}/{needed}")
    return ", ".join(result)


def _composite_spells(profiles):
    # Serialized SpellListAllSpells (91396) contains 186 definitions. The
    # 24 level-zero entries are exactly SpellListAllCantrips (91395).
    return {
        n for p in profiles.values() if p["origin"] == "Class" for n in p["spells"]
    } - {"BurningHands_B", "SacredFlame_B", "DreadfulOmen", "Hilarity"}


def _remaining_options(options, pools):
    # Ordinary choices consume distinct spells before Magical Secrets etc.
    # With at most four regular pools, check every subset for shared choices.
    active = [(count, names) for pool in pools for count, names in pool if count]
    remaining = len(options)
    for size in range(1, len(active) + 1):
        for subset in combinations(active, size):
            needed = sum(count for count, _ in subset)
            union = options.union(*(names for _, names in subset))
            remaining = min(remaining, len(union) - needed)
    return max(0, remaining)


def _special_choice(cls, subclass, level, profiles, spells, pt):
    """Independent native PointPool unlocks. A borrowed repertoire cannot grant these."""
    if cls == "Warlock" and level in (11, 13, 15):
        # PointPoolWarlockMysticArcanum6..8 have MinSpellLevel == MaxSpellLevel.
        circle = (level + 1) // 2
        names = {
            n
            for n in profiles["CastSpellWarlock"]["spells"]
            if spells[n]["level"] == circle
        }
        label = (
            f"Arcano Místico de círculo {circle}"
            if pt
            else f"Mystic Arcanum (spell level {circle})"
        )
        return label, 1, names
    if cls == "Bard" and (
        level in (10, 14) or (level == 6 and subclass == "CollegeOfLore")
    ):
        # CantripOrSpell, AllSpells override, capped by the current slot level.
        highest = spell_profiles.highest(profiles["CastSpellBard"], level)
        names = {
            n for n in _composite_spells(profiles) if spells[n]["level"] <= highest
        }
        return ("Segredos Mágicos" if pt else "Magical Secrets"), 2, names
    if cls == "Wizard" and subclass == "TraditionLoremaster" and level == 14:
        label, count, names = "TraditionLoremaster", 4, _composite_spells(profiles)
    elif cls == "Druid" and level == 2 and subclass in (None, "CircleLand"):
        label = "Se escolher CircleLand" if pt else "If you choose CircleLand"
        count, names = 1, profiles["CastSpellDruid"]["spells"]
    elif cls == "Warlock" and level == 3:
        label = "Se escolher Pacto do Tomo" if pt else "If you choose Pact of the Tome"
        count, names = 3, _composite_spells(profiles)
    else:
        return None
    return (
        label + (" (truques)" if pt else " (cantrips)"),
        count,
        {n for n in names if spells[n]["level"] == 0},
    )


def _unlock_warnings(cls, subclass, level, groups, profiles, covered, spells, pt):
    """Account for a spellcasting feature not yet present in this save."""
    existing = {row.feature for group in groups.values() for row in group}
    warnings = []
    for feature, p in profiles.items():
        if feature in existing or p["class"] != cls or p["unlock"] != level:
            continue
        if p.get("subclass") and subclass and p["subclass"] != subclass:
            continue
        empty = _Repertoire(feature, p, set(), set())
        counts = _pool_sizes([empty], level - 1, set(), spells)[:2]
        if not any(counts):
            continue
        pool = tuple(
            (count, names - covered)
            for count, names in zip(counts, _eligible(p, level, spells))
        )
        shortage = _shortage([pool], pt)
        if p["origin"] == "Subclass" and not subclass:
            label = (
                f"Se escolher {p['subclass']}"
                if pt
                else f"If you choose {p['subclass']}"
            )
        else:
            label = feature
        if shortage:
            warnings.append(
                label
                + " — "
                + (
                    f"Podem faltar opções no nível {level}. Disponíveis/necessárias · {shortage}."
                    if pt
                    else f"Level {level} may lack choices — {shortage} available/required."
                )
            )
        elif groups.get(p["origin"]):
            # GrantFeatures sets up the new pool before UpgradeSpellPointPools
            # processes existing repertoires under the same class tag.
            warnings.append(
                label
                + " — "
                + (
                    f"Outro repertório pode substituir as escolhas nativas do nível {level}."
                    if pt
                    else f"Another repertoire may override the native choices at level {level}."
                )
            )
    return warnings


def _history(s, idx):
    _, start, end = child(s.data, *a.hero_path(s, idx)[-1][2:4], "ClassesHistory")
    return [
        scalar_str(s.data, pos, x, y)
        for name, pos, x, y in children(s.data, start, end)
        if name == "ClassesHistoryItem"
    ]


def _books_and_capacity(s, idx):
    scribed = set()
    pages = []
    for book in wb.books(s, idx):
        _, names, _, _, _, _, current, _ = wb.book_data(s, idx, book["guid"])
        pages.append(max(0, i(s.data, current)))
        scribed.update(names)
    return scribed, pages


def _next_options(profile, next_level, spells, covered):
    cantrips, known = _eligible(profile, next_level, spells)
    if not _rank(profile, "known_cantrips", next_level):
        cantrips.clear()
    if profile.get("spell_knowledge") not in ("Selection", "Spellbook"):
        known.clear()
    return cantrips - covered, known - covered


@dataclass(frozen=True)
class NextChoices:
    level: int
    cantrips: int
    spells: int
    cantrip_options: tuple
    spell_options: tuple


def next_choices(s, idx, feature, cls):
    """Estimate an isolated grant's outstanding choices on the export preview.

    Shared pools cannot be attributed to one grant. Ordinary free editing
    remains available regardless of whether this estimate is possible.
    """
    from repertoire_removal import has_editor_origin

    profiles = a.spellcasting_profiles()
    p = profiles.get(feature)
    history = _history(s, idx)
    if history and len(history) >= a.xp_level_cap(s, idx):
        return None
    if (
        not p
        or not history
        or history[-1] != cls
        or p["spell_knowledge"] not in ("Selection", "WholeList")
    ):
        return None
    groups, covered = _read_choices(s, idx, profiles)
    origin = p.get("origin", "Class")
    group = groups.get(origin, ())
    sources, granted = _pool_sources(s, idx, profiles)
    if (
        len(groups) != 1
        or len(group) != 1
        or group[0].feature != feature
        or feature not in granted
        or not has_editor_origin(s, idx, feature, cls)
        or sources.get(origin, sources.get("Class")) != feature
    ):
        return None
    subclass = a.hero_subclasses(s, idx).get(cls)
    if (origin == "Subclass" and not subclass) or (
        p["class"] == cls and (origin == "Class" or p.get("subclass") == subclass)
    ):
        return None
    level = history.count(cls)
    if not _rank(p, "slots_per_levels", level + 1):
        return None
    spells = catalog("spells")
    books, _ = _books_and_capacity(s, idx)
    options = _next_options(p, len(history) + 1, spells, covered | books)
    can, known, _ = _pool_sizes(
        group, level, books, spells, character_level=len(history)
    )
    return NextChoices(
        len(history) + 1,
        can,
        known,
        tuple(sorted(options[0])),
        tuple(sorted(options[1], key=lambda n: (spells[n]["level"], n))),
    )


def _inspect(s, idx, pt):
    profiles = a.spellcasting_profiles()
    groups, covered = _read_choices(s, idx, profiles)
    if not groups:
        return []
    history = _history(s, idx)
    if not history or len(history) >= a.xp_level_cap(s, idx):
        return []
    cls = history[-1]
    level = history.count(cls)
    subclass = a.hero_subclasses(s, idx).get(cls)
    scribed, pages = _books_and_capacity(s, idx)
    covered.update(scribed)

    spells = catalog("spells")
    sources, granted = _pool_sources(s, idx, profiles)
    messages = []
    feasible = []
    for origin, group in groups.items():
        if origin == "Subclass" and not subclass:
            # The engine directly indexes ClassesAndSubclasses[lastClass].
            group_label = ", ".join(row.feature for row in group) + " — "
            messages.append(
                group_label
                + (
                    "O personagem ainda não tem subclasse. Para evitar travamentos, remova o repertório do editor antes de subir de nível."
                    if pt
                    else "The character has no subclass yet. Remove the editor-granted repertoire before leveling up to avoid a possible freeze."
                )
            )
            continue
        for row in group:
            # GrantSpellRepertoire appends a new record at the native unlock.
            if (
                row.feature in granted
                and row.profile["class"] == cls
                and row.profile.get("unlock") == level + 1
                and (origin == "Class" or row.profile.get("subclass") == subclass)
            ):
                messages.append(
                    row.feature
                    + " — "
                    + (
                        "O jogo pode duplicar este repertório no próximo nível. Remova o repertório do editor antes de evoluir."
                        if pt
                        else "The class may duplicate this repertoire at the next level. Remove the grant before leveling up."
                    )
                )
        first = sources.get(origin) or sources.get("Class") or group[0].feature
        p = profiles[first]
        if (
            not p.get("spells")
            or p["spell_knowledge"] == "FixedList"
            or not _rank(p, "slots_per_levels", level + 1)
        ):
            continue
        cantrips, known = _next_options(p, len(history) + 1, spells, covered)
        loremaster = (
            origin == "Class" and cls == "Wizard" and subclass == "TraditionLoremaster"
        )
        need_cantrips, need_spells, replacements = _pool_sizes(
            group, level, scribed, spells, loremaster, character_level=len(history)
        )
        label = " + ".join(dict.fromkeys((first, group[-1].feature))) + " — "
        native = [
            row
            for row in group
            if row.feature not in granted and row.profile["class"] == cls
        ]
        if native and len(native) < len(group):
            expected = _pool_sizes(native, level, scribed, spells, loremaster)[:2]
            if any(
                want > got for want, got in zip(expected, (need_cantrips, need_spells))
            ):
                messages.append(
                    native[0].feature
                    + " — "
                    + (
                        "Um repertório do editor pode reduzir as escolhas nativas no próximo nível. Remova-o antes de evoluir."
                        if pt
                        else "An editor-granted repertoire may reduce native choices at the next level. Remove it before leveling up."
                    )
                )
        pool = ((need_cantrips, cantrips), (need_spells, known))
        shortage = _shortage([pool], pt)
        if shortage:
            messages.append(
                label
                + (
                    f"A evolução pode travar. Opções estimadas (disponíveis/necessárias) · {shortage}. Revise os repertórios."
                    if pt
                    else f"Level-up may stall. Estimated options available/required — {shortage}. Review the repertoires."
                )
            )
            continue
        feasible.append(pool)
        if (
            need_spells
            and p.get("spell_knowledge") == "Spellbook"
            and _insufficient_pages(
                pages, (spells[n]["level"] for n in known), need_spells
            )
        ):
            messages.append(
                label
                + (
                    "Se o limite de páginas estiver ativo, pode faltar espaço no grimório ao evoluir. Adicione um grimório vazio."
                    if pt
                    else "If page limits are on, you may run out of pages at level-up. Add an empty spellbook."
                )
            )
        if replacements and len(known) <= need_spells:
            messages.append(
                label
                + (
                    "Talvez não haja outra magia disponível. Pule a troca opcional ao evoluir."
                    if pt
                    else "There may be no replacement available. Skip the optional spell swap at level-up."
                )
            )
        # Page capacity and optional replacements are independent of whether
        # the game will keep mandatory choices when finalizing this level.
        if (need_cantrips or need_spells) and (
            p.get("class") != cls
            or (origin == "Subclass" and p.get("subclass") != subclass)
        ):
            # The game can accept selections and then drop them at finalization
            # if the actual class has no matching spellcasting feature.
            if len(group) == 1 and p.get("spell_knowledge") == "Selection":
                messages.append(
                    label
                    + (
                        f"O jogo pode descartar suas escolhas ao subir para o nível {level + 1}. "
                        f"Antecipe as escolhas no editor (truques {need_cantrips}, magias {need_spells}) e confira após evoluir."
                        if pt
                        else f"The game may discard your choices when you reach level {level + 1}. "
                        f"Add your choices in the editor first (cantrips {need_cantrips}, spells {need_spells}) and check after leveling up."
                    )
                )
            else:
                messages.append(
                    label
                    + (
                        "O jogo pode não salvar as escolhas deste repertório ao subir de nível. Confira depois de recarregar o save."
                        if pt
                        else "Level-up choices for this added profile may not persist. Check after reloading."
                    )
                )
    if len(feasible) == 2 and (shortage := _shortage(feasible, pt)):
        messages.append(
            f"A classe e a subclasse usam as mesmas opções. A evolução pode travar. Disponíveis/necessárias · {shortage}."
            if pt
            else f"Class and subclass share the same choices. Level-up may stall — {shortage} available/required."
        )
    messages.extend(
        _unlock_warnings(
            cls, subclass, level + 1, groups, profiles, covered, spells, pt
        )
    )
    special = _special_choice(cls, subclass, level + 1, profiles, spells, pt)
    if special:
        label, count, options = special
        available = _remaining_options(options - covered, feasible)
        if available < count:
            messages.append(
                label
                + " — "
                + (
                    f"A evolução para o nível {level + 1} pode travar. Opções estimadas (disponíveis/necessárias) · {available}/{count}. Deixe opções livres para esse nível."
                    if pt
                    else f"Level-up to {level + 1} may stall. Estimated choices {available}/{count}. Leave options available before leveling up."
                )
            )
    return messages


def warnings_for_hero(s, idx, lang):
    """Read the final save preview only. Unknown layouts must never block export."""
    try:
        return _inspect(s, idx, lang == "pt")
    except (
        KeyError,
        ValueError,
        IndexError,
        TypeError,
        struct.error,
        OverflowError,
        StopIteration,
    ):
        return [
            (
                "Não foi possível prever as escolhas de magia do próximo nível. Teste em uma cópia."
                if lang == "pt"
                else "Could not estimate spell choices for the next level. Test on a copy."
            )
        ]
