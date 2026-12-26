"""UI policy for advanced edits. Names in PT-BR are convenience translations.
Attunement allowlist is intentionally conservative; unknown definitions are not eligible.
Sources: Solasta wiki Wondrous Items (Accessories), official Palace of Ice release notes.
"""

import re
import i18n

SPELL_NAMES = {
    "FireBolt": "Raio de fogo",
    "Heroism": "Heroísmo",
    "MagicMissile": "Mísseis mágicos",
    "CureWounds": "Curar ferimentos",
    "ShieldOfFaith": "Escudo da fé",
    "Bless": "Bênção",
    "DivineFavor": "Graça divina",
    "ProtectionFromEvilGood": "Proteção contra o bem e o mal",
    "SacredFlame_B": "Chama sagrada",
    "SpareTheDying": "Poupar os moribundos",
    "Sparkle": "Centelha",
    "Shield": "Escudo",
    "HealingWord": "Palavra curativa",
    "InflictWounds": "Infligir ferimentos",
    "DetectMagic": "Detectar magia",
    "GuidingBolt": "Raio guiador",
    "Bane": "Perdição",
    "ShadowDagger": "Adaga sombria",
    "ChillTouch": "Toque gélido",
    "ShockingGrasp": "Toque chocante",
    "Sleep": "Sono",
    "Jump": "Salto",
    "HideousLaughter": "Risada horrível",
    "Identify": "Identificar",
    "Grease": "Graxa",
    "FogCloud": "Nuvem de névoa",
    "AnimalFriendship": "Amizade animal",
    "Light": "Luz",
    "MageArmor": "Armadura arcana",
    "Fireball": "Bola de fogo",
    "DetectEvilAndGood": "Detectar o bem e o mal",
    "DetectPoisonAndDisease": "Detectar veneno e doença",
    "MistyStep": "Passo nebuloso",
    "Haste": "Velocidade",
    "Counterspell": "Contramágica",
    "CounterSpell": "Contramágica",
    "Revivify": "Revivificar",
    "RaiseDead": "Reviver os mortos",
    "Invisibility": "Invisibilidade",
    "Fly": "Voo",
    "BurningHands": "Mãos flamejantes",
    "LightningBolt": "Relâmpago",
    "ScorchingRay": "Raio ardente",
    "DispelMagic": "Dissipar magia",
    "Aid": "Auxílio",
    "LesserRestoration": "Restauração menor",
    "GreaterRestoration": "Restauração maior",
    "Darkness": "Escuridão",
    "Darkvision": "Visão no escuro",
    "HoldPerson": "Imobilizar pessoa",
    "HoldMonster": "Imobilizar monstro",
    "Web": "Teia",
    "Slow": "Lentidão",
    "Silence": "Silêncio",
    "Daylight": "Luz do dia",
    "Knock": "Arrombar",
    "Levitate": "Levitação",
    "Shatter": "Despedaçar",
    "Blur": "Nublar",
    "MirrorImage": "Imagem espelhada",
    "Entangle": "Emaranhar",
    "Goodberry": "Frutas mágicas",
    "HunterMark": "Marca do caçador",
    "HuntersMark": "Marca do caçador",
}
ARMOR_LABELS = {
    "LightArmorCategory": "Leve",
    "MediumArmorCategory": "Média",
    "HeavyArmorCategory": "Pesada",
    "ShieldCategory": "Escudos",
    "ShieldType": "Escudo (tipo)",
}
PROF_NAMES = {
    "ProficiencyPaladinArmor": "Paladino — armaduras e escudos",
    "ProficiencyDruidArmor": "Druida — armaduras e escudos",
    "ProficiencyPaladinWeapon": "Paladino — armas",
    "ProficiencyClericArmor": "Clérigo — armaduras e escudos",
    "ProficiencyClericWeapon": "Clérigo — armas",
    "ProficiencyElfWeaponTraining": "Elfo — treinamento em armas",
    "ProficiencyWizardWeapon": "Mago — armas",
    "ProficiencyRangerArmor": "Patrulheiro — armaduras e escudos",
    "ProficiencyRangerWeapon": "Patrulheiro — armas",
}
# Exact internal definition names, not fuzzy matching. No mundane objects, books, rations, potions, or recipes.
ATTUNE = frozenset(
    """AmuletOfHealth BeltOfDwarvenKind BeltOfGiantFire BeltOfGiantHillStrength BeltOfGiantStone BootsLevitation BootsOfStridingAndSpringing BootsOfTheWinterland BootsWinged Boots_SixLeagues Bracers_Of_Archery Bracers_Of_Defense Bracers_Of_StunningStrike BroochOfShielding CloakOfArachnida CloakOfDisplacement CloakOfElvenkind CloakOfProtection CloakOfUbiquity GauntletsOfOgrePower GemOfSeeing GlovesOfMissileSnaring HeadbandOfIntellect MantleOfSpellResistance NecklaceOfFireballs OneRing PeriaptOfHealth PeriaptOfProofAgainstPoison PeriaptOfTheMasterEnchanter RingOfColdResistance RingOfFireResistance RingOfNecroticResistance RingOfPoisonResistance RingProtection+1 RingRegeneration RingOfTheLightbringers StoneOfGoodLuck WandOfWarMage+1 WandOfWarMage+2 WandOfWarMage+3 WandOfLightningBolts StaffOfFire StaffOfHealing StaffOfSwarmingInsects""".split()
)
# Items removed from attunement by official patch are not included. Class-specific item restricted.
CASTERS = {
    "Wizard",
    "Cleric",
    "Paladin",
    "Ranger",
    "Sorcerer",
    "Druid",
    "Bard",
    "Warlock",
}
CLASS_ONLY = {
    "CloakOfUbiquity": {"Warlock"},
    "Bracers_Of_StunningStrike": {"Monk"},
    "WandOfWarMage+1": CASTERS,
    "WandOfWarMage+2": CASTERS,
    "WandOfWarMage+3": CASTERS,
    "WandOfLightningBolts": CASTERS,
    "StaffOfFire": {"Wizard", "Sorcerer", "Druid", "Warlock"},
    "StaffOfHealing": {"Bard", "Cleric", "Druid"},
    "StaffOfSwarmingInsects": {
        "Bard",
        "Cleric",
        "Druid",
        "Sorcerer",
        "Warlock",
        "Wizard",
    },
}


# Cleanup only known incompatible definitions; an unreviewed item is not necessarily incompatible.
def known_nonattune(n):
    return n in {
        "Backpack",
        "Food_Ration",
        "Backpack_Bag_Of_Holding",
        "Backpack_Handy_Haversack",
        "BootsOfElvenKind",
        "BracersOfSparkles",
        "ChimeOfOpening",
        "RingDarkvision",
        "RingFeatherFalling",
        "RingOfLanguages",
        "RingDetectInvisible",
        "DwarfBread",
        "EarlyBird",
        "LoadedDice",
        "SpoonOfDiscord",
        "Background_Aristocrat_Ring",
    } or n.startswith(
        ("Potion", "CraftingManual", "Ingredient_", "Scroll", "Manual_", "Tome_")
    )


PREPARED_CLASSES = {"Paladin", "Cleric", "Wizard", "Druid"}
QUEST_NAMES = {
    "Caer_Lem_Quest": "Caer Lem — missão principal",
    "Caer_Lem_Goblin_Cave_Quest": "Caer Lem — caverna dos goblins",
    "Caer_Lem_Scavengers_Talk_to_Henrik": "Caer Lem — falar com Henrik (Saqueadores)",
    "Caer_Cyflen_Quest_AfterTutorial": "Caer Cyflen — após o tutorial",
    "Caer_Cyflen_Secondary_Quest_Visit_Hugo": "Caer Cyflen — visitar Hugo",
    "Caer_Cyflen_Secondary_Quest_AfterTutorial": "Caer Cyflen — missão secundária após o tutorial",
}


def spell_label(n):
    return i18n.display_internal(n) if i18n.LANG == "en" else SPELL_NAMES.get(n, n)


def quest_kind(n):
    normalized_name = n.lower()
    if (
        "compatibility" in normalized_name
        or normalized_name.endswith("cs")
        or "fixbringsword" in normalized_name
    ):
        return "Compatibilidade interna"
    if normalized_name.startswith("tutorial"):
        return "Tutorial"
    if "scenario" in normalized_name:
        return "Cenário / evento interno"
    if "quest" in normalized_name or n in QUEST_NAMES:
        return "Possível missão do diário"
    return "Registro não classificado"


def quest_label(n):
    return (
        i18n.display_internal(n)
        if i18n.LANG == "en"
        else QUEST_NAMES.get(
            n, re.sub(r"(?<=[a-z])(?=[A-Z])", " ", n.replace("_", " "))
        )
    )


def compatible(name, classes=()):
    return name in ATTUNE and (
        name not in CLASS_ONLY or bool(set(classes) & CLASS_ONLY[name])
    )
