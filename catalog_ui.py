"""Presentation-only item naming; never modifies definitions or save structure."""

import re
import unicodedata
import i18n

NAMES = {
    "Javelin": "Azagaia",
    "Arrow": "Flecha",
    "Bolt": "Virote",
    "PotionOfHealing": "Poção de cura",
    "PotionRemedy": "Remédio de cura",
    "Candle": "Vela",
    "Torch": "Tocha",
    "Food_Ration": "Ração",
    "ScrollRevivify": "Pergaminho de revivificar",
    "Spellbook": "Grimório",
    "Longsword": "Espada longa",
    "Shortsword": "Espada curta",
    "Greatsword": "Espadão",
    "Battleaxe": "Machado de batalha",
    "Greataxe": "Machado grande",
    "Handaxe": "Machadinha",
    "Dagger": "Adaga",
    "Rapier": "Rapieira",
    "Longbow": "Arco longo",
    "Shortbow": "Arco curto",
    "LightCrossbow": "Besta leve",
    "HeavyCrossbow": "Besta pesada",
    "Quarterstaff": "Bordão",
    "Mace": "Maça",
    "Maul": "Malho",
    "Warhammer": "Martelo de guerra",
    "Morningstar": "Maça de espinhos",
    "Spear": "Lança",
    "Scimitar": "Cimitarra",
    "Club": "Clava",
    "Dart": "Dardo",
    "Shield": "Escudo",
    "Plate": "Armadura de placas",
    "ChainMail": "Cota de malha",
    "Chainmail": "Cota de malha",
    "ChainShirt": "Camisa de malha",
    "ScaleMail": "Armadura de escamas",
    "HalfPlate": "Meia armadura",
    "Breastplate": "Peitoral",
    "Leather": "Armadura de couro",
    "LeatherArmor": "Armadura de couro",
    "StuddedLeather": "Couro batido",
    "HideArmor": "Armadura de peles",
    "AdamantinePlateArmor": "Armadura de placas de adamantina",
    "Dwarven_Plate": "Armadura de placas anã",
    "ElvenChain": "Cota de malha élfica",
    "BeltOfGiantFire": "Cinturão de gigante do fogo",
    "BeltOfGiantHillStrength": "Cinturão de força de gigante da colina",
    "BeltOfGiantStone": "Cinturão de gigante de pedra",
    "AmuletOfHealth": "Amuleto da saúde",
    "HeadbandOfIntellect": "Tiara do intelecto",
    "GauntletsOfOgrePower": "Manoplas de poder de ogro",
    "Backpack": "Mochila",
    "Backpack_Bag_Of_Holding": "Bolsa de armazenamento mágico",
    "Backpack_Handy_Haversack": "Mochila mágica",
    "PotionOfGreaterHealing": "Poção de cura maior",
    "PotionOfSuperiorHealing": "Poção de cura superior",
    "PotionOfSpeed": "Poção de velocidade",
    "PotionOfFlying": "Poção de voo",
    "PotionOfInvisibility": "Poção de invisibilidade",
    "RingProtection": "Anel de proteção",
    "CloakOfProtection": "Manto de proteção",
    "Bracers_Of_Defense": "Braçadeiras de defesa",
    "Manual_Of_Bodily_Health": "Manual de saúde corporal",
    "Manual_Of_Gainful_Exercise": "Manual de exercícios físicos",
    "Manual_Of_Quickness_of_Action": "Manual de rapidez de ação",
    "TomeOfClearThought": "Tomo de pensamento claro",
}
NAMES.update({"Boots_SixLeagues": "Bota de Seis Léguas"})
WEAPONS = {
    "longsword",
    "shortsword",
    "greatsword",
    "battleaxe",
    "greataxe",
    "handaxe",
    "dagger",
    "rapier",
    "longbow",
    "shortbow",
    "lightcrossbow",
    "heavycrossbow",
    "quarterstaff",
    "mace",
    "maul",
    "warhammer",
    "morningstar",
    "spear",
    "scimitar",
    "club",
    "dart",
    "javelin",
    "monkgauntlet",
}
ARMOR = {
    "shield",
    "plate",
    "chainmail",
    "chainshirt",
    "scalemail",
    "halfplate",
    "breastplate",
    "leather",
    "leatherarmor",
    "studdedleather",
    "hidearmor",
    "adamantineplatearmor",
    "dwarven_plate",
    "elvenchain",
}
CATEGORIES = (
    "Todas",
    "Armas",
    "Armaduras e escudos",
    "Munições",
    "Poções e consumíveis",
    "Acessórios mágicos",
    "Pergaminhos",
    "Receitas e manuais de criação",
    "Ingredientes",
    "Manuais e tomos",
    "Outros",
)


def base_name(name):
    return re.sub(r"(\+\d+|_plus_one|_plus_two)$", "", name)


def label(name):
    if i18n.LANG == "en":
        return i18n.display_internal(name)
    base = base_name(name)
    suffix = name[len(base) :].replace("_plus_one", "+1").replace("_plus_two", "+2")
    if base in NAMES:
        return NAMES[base] + (" " + suffix if suffix else "")
    # Preserve the exact internal name when no translation has been reviewed.
    return name


def category(name):
    x = base_name(name).lower()
    if x.startswith("craftingmanual"):
        return CATEGORIES[7]
    if x.startswith("ingredient"):
        return CATEGORIES[8]
    if x.startswith(("manual", "tome")):
        return CATEGORIES[9]
    if x.startswith("scroll"):
        return CATEGORIES[6]
    if x.startswith(("potion", "oil", "poison", "restorative")) or x in (
        "food_ration",
        "dwarfbread",
    ):
        return CATEGORIES[4]
    if x.startswith(("arrow", "bolt")):
        return CATEGORIES[3]
    if x in WEAPONS:
        return CATEGORIES[1]
    if x in ARMOR:
        return CATEGORIES[2]
    if x.startswith(
        (
            "ring",
            "amulet",
            "belt",
            "boots",
            "bracers",
            "cloak",
            "necklace",
            "headband",
            "gauntlets",
            "wand",
            "periapt",
            "circlet",
        )
    ):
        return CATEGORIES[5]
    return CATEGORIES[10]


def norm(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(c)
    )


def matches(name, query, cat):
    return (cat == "Todas" or category(name) == cat) and all(
        w in norm(label(name) + " " + name + " " + NAMES.get(base_name(name), ""))
        for w in norm(query).split()
    )


# Traduções de conveniência, não necessariamente a localização oficial do jogo.
NAMES.update(
    {
        "BeltOfDwarvenKind": "Cinturão dos anões",
        "RingDarkvision": "Anel de visão no escuro",
        "RingFeatherFalling": "Anel de queda suave",
        "RingOfColdResistance": "Anel de resistência ao frio",
        "RingOfFireResistance": "Anel de resistência ao fogo",
        "RingOfNecroticResistance": "Anel de resistência necrótica",
        "RingOfPoisonResistance": "Anel de resistência a veneno",
        "RingOfLanguages": "Anel de idiomas",
        "RingRegeneration": "Anel de regeneração",
        "PeriaptOfHealth": "Pingente da saúde",
        "PeriaptOfProofAgainstPoison": "Pingente de proteção contra veneno",
        "MantleOfSpellResistance": "Manto de resistência a magias",
        "BroochOfShielding": "Broche de proteção",
        "BootsOfElvenKind": "Botas élficas",
        "BootsOfStridingAndSpringing": "Botas de passada e salto",
        "BootsOfTheWinterland": "Botas das terras de inverno",
        "Bracers_Of_Archery": "Braçadeiras de arquearia",
        "CloakOfElvenkind": "Manto élfico",
        "CloakOfDisplacement": "Manto de deslocamento",
        "Potion_Antitoxin": "Antitoxina",
        "Tome_Of_LeadershipAndInfluence": "Tomo de liderança e influência",
        "Tome_Of_QuickThought": "Tomo de pensamento rápido",
        "Tome_Of_Understanding": "Tomo de compreensão",
    }
)
