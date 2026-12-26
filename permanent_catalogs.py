"""Pinned metadata catalogs for Solasta 1.5.46.4; no network access at runtime."""

import json
import re
from functools import lru_cache
from pathlib import Path


SOURCE_COMMIT = "dad98f5b107c66760e8cb6d58ac3d0916a80c6b0"
_GUID = re.compile(r"[0-9a-f]{32}\Z")
_FILES = {
    "spells": ("spell_catalog.json", "SpellDefinition"),
    "proficiencies": ("proficiency_catalog.json", "FeatureDefinitionProficiency"),
    "languages": ("language_catalog.json", "LanguageDefinition"),
    "skills": ("skill_catalog.json", "SkillDefinition"),
    "racial": ("racial_feature_catalog.json", "RacialFeatureDefinition"),
    "items": ("item_catalog.json", "ItemDefinition"),
}


@lru_cache(maxsize=None)
def catalog(name):
    try:
        filename, kind = _FILES[name]
    except KeyError as error:
        raise ValueError(f"Unknown permanent catalog: {name}") from error
    data = json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))
    if (
        data.get("schema_version") != 1
        or data.get("kind") != kind
        or data.get("source", {}).get("commit") != SOURCE_COMMIT
    ):
        raise ValueError(f"Unsupported permanent catalog: {filename}")
    if name == "racial":
        definitions = data.get("features", {})
        if data.get("count") != len(definitions):
            raise ValueError(f"Incomplete permanent catalog: {filename}")
        return data
    definitions = data.get("definitions", [])
    if data.get("count") != len(definitions):
        raise ValueError(f"Incomplete permanent catalog: {filename}")
    by_name = {}
    for definition in definitions:
        entry_name = definition.get("name")
        guid = definition.get("guid", "").lower()
        if (
            not isinstance(entry_name, str)
            or not entry_name
            or not _GUID.fullmatch(guid)
            or entry_name in by_name
        ):
            raise ValueError(f"Invalid or duplicate definition in {filename}")
        by_name[entry_name] = {**definition, "guid": guid}
    return by_name


@lru_cache(maxsize=1)
def spellcasting_catalog():
    filename = "spellcasting_catalog.json"
    data = json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))
    if (
        data.get("schema_version") != 1
        or data.get("kind") != "FeatureDefinitionCastSpell"
        or data.get("source", {}).get("commit") != SOURCE_COMMIT
    ):
        raise ValueError(f"Unsupported permanent catalog: {filename}")
    profiles = data.get("profiles", {})
    if data.get("profile_count") != len(profiles):
        raise ValueError(f"Incomplete permanent catalog: {filename}")
    seen = set()
    for name, profile in profiles.items():
        slots = profile.get("slots_per_levels", [])
        for item in profile.get("supplements", []):
            key = (item.get("subclass"), item.get("feature"))
            choices = item.get("spells", [])
            if (
                not all(key)
                or key in seen
                or item.get("class") != profile.get("class")
                or item.get("kind") not in ("AutoPrepared", "Expanded")
                or not choices
                or len(set(choices)) != len(choices)
                or any(
                    not catalog("spells").get(n, {}).get("selectable") for n in choices
                )
            ):
                raise ValueError(f"Invalid subclass spell list in {filename}: {key}")
            seen.add(key)
        if (
            not name.startswith("CastSpell")
            or not isinstance(profile.get("supplements"), list)
            or not isinstance(profile.get("unique_level_slots"), bool)
            or profile["unique_level_slots"] != (name == "CastSpellWarlock")
            or profile.get("spell_preparation_count")
            not in ("AbilityBonusPlusLevel", "AbilityBonusPlusHalfLevel")
            or not isinstance(profile.get("unlock"), int)
            or profile.get("origin") not in ("Class", "Subclass")
            or (
                profile["origin"] == "Class"
                and name != "CastSpell" + profile.get("class", "")
            )
            or (
                profile["origin"] == "Subclass"
                and (
                    not profile.get("subclass")
                    or not _GUID.fullmatch(profile.get("subclass_guid", ""))
                )
            )
            or profile.get("class") not in data.get("class_definition_guids", {})
            or profile.get("spell_knowledge")
            not in ("Spellbook", "Selection", "WholeList", "FixedList")
            or profile.get("spell_readyness") not in ("AllKnown", "Prepared")
            or profile.get("slots_recharge") not in ("AtWill", "ShortRest", "LongRest")
            or not profile.get("spells")
            or len(profile["spells"]) != len(set(profile["spells"]))
            or any(
                not catalog("spells").get(n, {}).get("selectable")
                for n in profile["spells"]
            )
            or not _GUID.fullmatch(profile.get("guid", "").lower())
            or profile.get("ability")
            not in (
                "Strength",
                "Dexterity",
                "Constitution",
                "Intelligence",
                "Wisdom",
                "Charisma",
            )
            or not 16 <= len(slots) <= 20
            or [entry.get("level") for entry in slots] != list(range(1, len(slots) + 1))
            or any(
                not isinstance(slot, int) or slot < 0
                for entry in slots
                for slot in entry.get("slots", [])
            )
        ):
            raise ValueError(f"Invalid spellcasting profile in {filename}: {name}")
    classes = data.get("class_definition_guids", {})
    if not classes or any(
        not isinstance(name, str) or not _GUID.fullmatch(guid.lower())
        for name, guid in classes.items()
    ):
        raise ValueError(f"Invalid class identifiers in {filename}")
    return data


def spellcasting_profiles():
    return spellcasting_catalog()["profiles"]


def class_definition_guids():
    return spellcasting_catalog()["class_definition_guids"]


def definitions(name):
    return catalog(name)


def entries(name):
    return tuple(catalog(name).values())
