"""Minimal synthetic v12 input for parser and web bridge tests.

The bytes are authored from field names and artificial values only. No player
data, save files or game installation are needed. This is not a playable save.
"""

import gzip
import struct


def _text(value):
    raw = value.encode("ascii")
    return bytes([len(raw)]) + raw


def _field(name, value):
    if isinstance(value, str):
        value = _text(value)
    elif isinstance(value, int):
        value = struct.pack("<i", value)
    record = _text(name) + value
    return struct.pack("<I", len(record) + 4) + record


def _block(name, payload=b"", *, header=b""):
    return (
        _text(name)
        + struct.pack("<II", len(header) + len(payload) + 8, len(header) + 4)
        + header
        + payload
    )


def _list(name, count=0, payload=b""):
    return _block(name, payload, header=_field("Count", count))


def _attributes():
    values = {
        "Strength": (10, 20),
        "Dexterity": (12, 20),
        "Constitution": (11, 20),
        "Intelligence": (14, 20),
        "Wisdom": (13, 20),
        "Charisma": (9, 20),
        "CharacterLevel": (1, 16),
        "Experience": (0, 195000),
        "HitPoints": (10, 200),
    }
    records = []
    for name, (value, limit) in values.items():
        header = (
            _field("BaseValue", value)
            + _field("CurrentValue", value)
            + _field("UpToDate", b"\x01")
            + _field("MinValue", 0 if name == "Experience" else 1)
            + _field("MaxValue", limit)
            + _field("MaxEditableValue", limit)
        )
        records.append(
            _text(name) + _block("Value", _list("ActiveModifiers"), header=header)
        )
    return _list("Attributes", len(records), b"".join(records))


def _item(name, guid):
    from permanent_catalogs import catalog

    header = (
        _field("Type", "RulesetItem")
        + _field("Guid", struct.pack("<Q", guid))
        + _field("BearerGuid", struct.pack("<Q", 101))
        + _field("AttunedToCharacter", "")
        + _field("OwnerName", "")
        + _field("DeityMark", "")
        + _field("SourceSummoningEffectGuid", bytes(8))
    )
    attributes = _list("Attributes")
    if name == "Arrow":
        count = (
            _field("BaseValue", 5) + _field("CurrentValue", 5) + _field("MaxValue", 20)
        )
        stack = _text("ItemStackCount") + _block(
            "Value", _list("ActiveModifiers"), header=count
        )
        attributes = _list("Attributes", 1, stack)
    payload = (
        attributes
        + _block("ItemDefinition", _text(name))
        + _block("ItemDefinitionStringGuid", _text(catalog("items")[name]["guid"]))
        + _list("Gains", 5, _block("GainsItem", bytes(4)) * 5)
        + _block("ActiveLightSource", header=_field("Null", b"\x01"))
        + _list("dynamicItemProperties")
    )
    return _block("InventorySlotsItem", _block("EquipedItem", payload, header=header))


def _hero(items):
    header = (
        _field("Type", "RulesetCharacterHero, Assembly-CSharp")
        + _field("Guid", struct.pack("<Q", 101))
        + _field("Name", "Sample")
        + _field("SurName", "Hero")
        + _field("CurrentHitPoints", 7)
    )
    slot = _block(
        "InventorySlotsItem", _block("EquipedItem", header=_field("Null", b"\x01"))
    )
    slots = slot * 8
    if items:
        slots = _item("Arrow", 201) + _item("CloakOfProtection", 202) + slot * 6
    inventory = _list("InventorySlotsByName") + _block(
        "PersonalContainer", _list("InventorySlots", 8, slots)
    )
    payload = (
        _attributes()
        + _block("CharacterInventory", inventory)
        + _block("RaceDefinition", _text("Human"))
        + _block("SubRaceDefinition", _text(""))
        + _list("ClassesHistory", 1, _block("ClassesHistoryItem", _text("Rogue")))
        + _list("ClassesAndSubclasses")
        + _list("UsablePowers")
        + _list("SpellRepertoires")
        + _block("TagsCount", struct.pack("<i", 2))
        + _block("Tag0", _text("02Race"))
        + _block("FeaturesCount0", struct.pack("<i", 0))
        + _block("Tag1", _text("16Feat"))
        + _block("FeaturesCount1", struct.pack("<i", 0))
        + b"".join(
            _block("Trained" + key + "Count", struct.pack("<i", 0))
            for key in ("FightingStyles", "Feats", "Skills", "Languages")
        )
    )
    return _block(
        "CharactersListItem", _block("RulesetCharacter", payload, header=header)
    )


def make_save(*, world=False, items=False) -> bytes:
    """Return a compressed fixture in memory. Optional items use catalog IDs."""
    descriptor = (
        _field("FileName", "Sample")
        + _field("CampaignDefinitionName", "Example campaign")
        + _field("LocationDefinitionName", "Example room")
    )
    amounts = b"".join(
        _block("CurrencyAmountsItem", struct.pack("<i", amount))
        for amount in (1, 2, 0, 3, 4)
    )
    party = _block(
        "Party",
        _list("CharactersList", 1, _hero(items))
        + _block("Treasury", _list("CurrencyAmounts", 5, amounts)),
        header=_field("GameCampaignParty.Version", 1),
    )
    factions = {"Antiquarians": 12, "Internal": 7} if world else {}
    quests = ("Example_Quest", "Tutorial_Quest") if world else ()
    relations = b"".join(
        _text(key) + struct.pack("<i", value) for key, value in factions.items()
    )
    journal = b"".join(
        _text(key) + _block("Value", header=_field("Status", "Active"))
        for key in quests
    )
    game = (
        _block("Campaign", party)
        + _block(
            "GameFactionManager", _list("FactionRelations", len(factions), relations)
        )
        + _block("GameQuestManager", _list("AllQuests", len(quests), journal))
        + _block(
            "RulesetEntityManager",
            header=_field("CurrentGuid", struct.pack("<Q", 5000)),
        )
    )
    data = (
        _block("VersionNumber", struct.pack("<II", 12, 0))
        + _block("GameSaveDescriptor", header=descriptor)
        + _block("Game", game)
    )
    return gzip.compress(data, mtime=0)
