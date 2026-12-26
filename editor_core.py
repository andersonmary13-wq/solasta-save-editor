"""Experimental, conservative editor for Solasta COTM save format v12."""

from pathlib import Path
import gzip
import io
import struct
import re

ABILITIES = (
    "Strength",
    "Dexterity",
    "Constitution",
    "Intelligence",
    "Wisdom",
    "Charisma",
)
FIELDS = ABILITIES + ("Experience",)
LIMIT = 128 * 1024 * 1024


class FormatError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise FormatError(message)


def tag(s):
    x = s.encode("ascii")
    return bytes([len(x)]) + x


def _permanent_ability_bonus(data, start, end):
    """Read the sources that stay on the hero after changing equipment."""
    while start < end:
        # Early local builds wrote Count as a child of Tags.
        if eq(data, start, tag("Count")):
            _, start = chunk(data, start, "Count", end)
            continue
        a, start = chunk(data, start, "TagsItem", end)
        value = data[a:start]
        if value in (tag("02Race"), tag("16Feat")):
            return True
        if (
            value
            and value[0] == len(value) - 1
            and re.fullmatch(rb"03Class[A-Za-z_]+[0-9]+", value[1:])
        ):
            return True
    return False


def u(b, p):
    return struct.unpack_from("<I", b, p)[0]


def i(b, p):
    return struct.unpack_from("<i", b, p)[0]


def eq(b, p, x):
    return b[p : p + len(x)] == x


def unique(b, x, a, z):
    p = b.find(x, a, z)
    need(p >= 0 and b.find(x, p + 1, z) < 0, f"Campo ausente ou ambíguo: {x!r}")
    return p


def chunk(b, p, name, end):
    t = tag(name)
    need(eq(b, p, t), f"Bloco esperado: {name}")
    q = p + len(t)
    need(q + 8 <= end, "Cabeçalho truncado")
    n = u(b, q)
    h = u(b, q + 4)
    need(4 <= h <= n - 4 and q + n <= end, f"Tamanho inválido: {name}")
    return q + 4 + h, q + n


def field(b, a, z, name, size):
    t = tag(name)
    pat = struct.pack("<I", 4 + len(t) + size) + t
    p = unique(b, pat, a, z) + len(pat)
    need(p + size <= z, "Campo truncado")
    return p


def string_field(b, a, z, name):
    t = tag(name)
    p = unique(b, t, a, z)
    need(p >= a + 4 and p + len(t) < z, "Texto inválido")
    q = p + len(t)
    n = b[q]
    need(
        n < 128 and q + 1 + n <= z and u(b, p - 4) == 4 + len(t) + 1 + n,
        "Texto de formato não suportado",
    )
    return q + 1, n, b[q + 1 : q + 1 + n].decode("utf-8")


def unpack(raw):
    need(raw[:2] == b"\x1f\x8b", "Não é um save GZIP.")
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        b = f.read(LIMIT + 1)
    need(len(b) <= LIMIT, "Save excede limite de segurança.")
    return b


def rename_descriptor(data, new_name):
    """Resize only the top-level descriptor header; preserve all child bytes."""
    need(
        isinstance(new_name, str)
        and new_name
        and new_name.strip() == new_name
        and not new_name.endswith(".")
        and not any(ord(c) < 32 or c in '\\/:*?"<>|' for c in new_name),
        "Escolha um nome válido, sem caracteres proibidos ou espaços nas extremidades.",
    )
    need(
        not re.fullmatch(
            r"(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",
            new_name.split(".")[0].rstrip(),
        ),
        "Nome reservado pelo Windows.",
    )
    enc = new_name.encode("utf-8")
    need(
        1 <= len(enc) <= 127,
        "Nome deve ter entre 1 e 127 bytes UTF-8 (formato de texto suportado).",
    )
    dp = len(tag("VersionNumber")) + 16
    q = dp + len(tag("GameSaveDescriptor"))
    da, de = chunk(data, dp, "GameSaveDescriptor", len(data))
    p, n, old = string_field(data, q + 8, da, "FileName")
    t = tag("FileName")
    fp = p - 1 - len(t) - 4
    delta = len(enc) - n
    out = bytearray(data)
    for offset in (q, q + 4, fp):
        struct.pack_into("<I", out, offset, u(data, offset) + delta)
    out[p - 1 : p + n] = bytes([len(enc)]) + enc
    aa, ee = chunk(out, dp, "GameSaveDescriptor", len(out))
    need(
        aa == da + delta and ee == de + delta and out[aa:] == data[da:],
        "Falha ao redimensionar cabeçalho.",
    )
    need(
        string_field(out, q + 8, aa, "FileName")[2] == new_name,
        "Falha ao validar nome.",
    )
    return out


class Save:
    def __init__(self, raw):
        self.raw = raw
        self.data = b = unpack(raw)
        z = len(b)
        need(
            eq(b, 0, tag("VersionNumber"))
            and u(b, len(tag("VersionNumber")) + 8) == 12,
            "Versão de save não homologada (esperada: 12).",
        )
        dp = len(tag("VersionNumber")) + 16
        da, de = chunk(b, dp, "GameSaveDescriptor", z)
        dh = dp + len(tag("GameSaveDescriptor")) + 8
        self.name_pos, self.name_len, self.name = string_field(b, dh, da, "FileName")
        _, _, self.campaign = string_field(b, dh, da, "CampaignDefinitionName")
        _, _, self.location = string_field(b, dh, da, "LocationDefinitionName")
        # Identify actual campaign party, not faction records or character snapshots.
        token = tag("GameCampaignParty.Version")
        hits = []
        for m in re.finditer(re.escape(tag("Party")), b[de:]):
            p = de + m.start()
            q = p + len(tag("Party"))
            if q + 13 + len(token) < z and eq(b, q + 12, token):
                hits.append(p)
        need(len(hits) == 1, "Grupo de campanha não identificado univocamente.")
        pa, pe = chunk(b, hits[0], "Party", z)
        lp = unique(b, tag("CharactersList"), pa, pe)
        la, le = chunk(b, lp, "CharactersList", pe)
        count = i(b, field(b, lp + len(tag("CharactersList")) + 8, la, "Count", 4))
        need(1 <= count <= 6, "Quantidade de personagens não suportada.")
        self.heroes = []
        p = la
        for _ in range(count):
            ha, he = chunk(b, p, "CharactersListItem", le)
            rp = ha
            ra, re_ = chunk(b, rp, "RulesetCharacter", he)
            hdr = rp + len(tag("RulesetCharacter")) + 8
            need(
                b"RulesetCharacterHero, Assembly-CSharp" in b[hdr:ra],
                "Personagem não é herói suportado.",
            )
            guid = struct.unpack_from("<Q", b, field(b, hdr, ra, "Guid", 8))[0]
            _, _, name = string_field(b, hdr, ra, "Name")
            _, _, surname = string_field(b, hdr, ra, "SurName")
            hp = i(b, field(b, hdr, ra, "CurrentHitPoints", 4))
            # Attributes is first child of hero after fixed fields.
            aa, ae = chunk(b, ra, "Attributes", re_)
            ac = i(b, field(b, ra + len(tag("Attributes")) + 8, aa, "Count", 4))
            need(1 <= ac <= 128, "Contagem de atributos inválida.")
            attrs = {}
            x = aa
            for _ in range(ac):
                need(x < ae, "Atributo truncado")
                n = b[x]
                need(0 < n < 128 and x + 1 + n <= ae, "Nome de atributo inválido")
                key = b[x + 1 : x + 1 + n].decode("ascii")
                v = x + 1 + n
                va, ve = chunk(b, v, "Value", ae)
                vh = v + len(tag("Value")) + 8
                base = field(b, vh, va, "BaseValue", 4)
                curr = field(b, vh, va, "CurrentValue", 4)
                flag = field(b, vh, va, "UpToDate", 1)
                minv = i(b, field(b, vh, va, "MinValue", 4))
                maxv = i(b, field(b, vh, va, "MaxValue", 4))
                editable_pos = field(b, vh, va, "MaxEditableValue", 4)
                max_pos = field(b, vh, va, "MaxValue", 4)
                editable = i(b, editable_pos)
                need(
                    key not in attrs and b[flag] in (0, 1),
                    "Atributo duplicado ou inválido",
                )
                attrs[key] = {
                    "base": base,
                    "current": curr,
                    "flag": flag,
                    "min": minv,
                    "max": maxv,
                    "editable": editable,
                    "editable_pos": editable_pos,
                    "max_pos": max_pos,
                    "children_start": va,
                    "children_end": ve,
                    "base_value": i(b, base),
                    "value": i(b, curr),
                }
                x = ve
            need(
                x == ae and all(k in attrs for k in FIELDS + ("CharacterLevel",)),
                "Estrutura de atributos incompatível.",
            )
            hero = {
                "guid": guid,
                "name": name + " " + surname,
                "hp": hp,
                "hp_pos": field(b, hdr, ra, "CurrentHitPoints", 4),
                "level": attrs["CharacterLevel"]["value"],
                "attrs": attrs,
            }
            try:
                from inventory import read_inventory

                hero["items"] = read_inventory(b, ra, re_, guid)
                hero["inventory_error"] = None
            except (FormatError, ValueError, struct.error, IndexError) as exc:
                hero["items"] = []
                hero["inventory_error"] = str(exc)
            self.heroes.append(hero)
            p = he
        need(
            p == le and len({h["guid"] for h in self.heroes}) == count,
            "Lista de heróis inconsistente.",
        )
        # Treasury after the character list, never the per-hero purses.
        tp = unique(b, tag("Treasury"), le, pe)
        ta, te = chunk(b, tp, "Treasury", pe)
        ca, ce = chunk(b, ta, "CurrencyAmounts", te)
        nc = i(b, field(b, ta + len(tag("CurrencyAmounts")) + 8, ca, "Count", 4))
        need(nc == 5, "Formato monetário incompatível.")
        self.coins = []
        p = ca
        for _ in range(nc):
            t = tag("CurrencyAmountsItem")
            need(eq(b, p, t), "Moeda inválida")
            q = p + len(t)
            need(
                q + 12 <= ce and u(b, q) == 12 and u(b, q + 4) == 4,
                "Registro de moeda inválido.",
            )
            self.coins.append(q + 8)
            p = q + 12
        need(p == ce, "Tesouro inconsistente.")
        self.coin_values = [i(b, k) for k in self.coins]

    def ability_plan(self, a, target, advanced=False, natural_cap=None):
        """Natural target including race, feats and increases from leveling.
        Never infer a negative bonus from a previously capped current value.
        Raise caps in the same direction as the in-game manuals; never lower existing caps.
        """
        need(
            type(target) is int and 1 <= target <= (30 if advanced else 20),
            "Valor fora do intervalo permitido.",
        )
        need(
            natural_cap is None
            or (advanced and type(natural_cap) is int and 30 <= natural_cap <= 40),
            "Invalid experimental natural cap.",
        )
        cap = (
            max(a["editable"], target, natural_cap or 0) if advanced else a["editable"]
        )
        maximum = a["max"] + cap - a["editable"]
        if (
            advanced
            or a["base_value"] > a["editable"]
            or a["value"] >= a["editable"]
            or a["editable"] > 20
        ):
            b = self.data
            start = a["children_start"]
            end = a["children_end"]
            bonus = 0
            x, z = chunk(b, start, "ActiveModifiers", end)
            need(z == end, "Estrutura de modificadores não suportada.")
            count = i(
                b, field(b, start + len(tag("ActiveModifiers")) + 8, x, "Count", 4)
            )
            for _ in range(count):
                ma, me = chunk(b, x, "ActiveModifiersItem", z)
                mh = x + len(tag("ActiveModifiersItem")) + 8
                ta, te = chunk(b, ma, "Tags", me)
                # The game reapplies these records to BaseValue on load, even
                # if CurrentValue was previously limited by the character cap.
                if _permanent_ability_bonus(b, ta, te):
                    _, _, operation = string_field(b, mh, ma, "Operation")
                    value = struct.unpack_from("<f", b, field(b, mh, ma, "Value", 4))[0]
                    need(
                        operation == "Additive" and value.is_integer(),
                        "Modificador permanente não suportado.",
                    )
                    bonus += int(value)
                x = me
            need(x == z, "Lista de modificadores inconsistente.")
        else:
            bonus = a["value"] - a["base_value"]
        base = target - bonus
        need(
            a["min"] <= base <= min(cap, maximum),
            "Valor-base fora dos limites após considerar os bônus permanentes.",
        )
        return base, cap, maximum

    def edit(
        self,
        changes=None,
        coin=None,
        new_name=None,
        *,
        coins=None,
        quantities=None,
        heal=(),
        advanced=False,
        natural_cap=None,
    ):
        need(
            natural_cap is None
            or (advanced and type(natural_cap) is int and 30 <= natural_cap <= 40),
            "Invalid experimental natural cap.",
        )
        changes = changes or {}
        b = bytearray(self.data)
        allowed = set()

        def set_i(p, v):
            need(
                type(v) is int and -2147483648 <= v <= 2147483647,
                "Valor inteiro inválido.",
            )
            struct.pack_into("<i", b, p, v)
            allowed.update(range(p, p + 4))

        for idx, vals in changes.items():
            need(type(idx) is int and 0 <= idx < len(self.heroes), "Herói inválido.")
            attrs = self.heroes[idx]["attrs"]
            dirty = False
            for key, target in vals.items():
                need(
                    key in FIELDS and type(target) is int,
                    "Campo não editável ou valor inválido.",
                )
                a = attrs[key]
                if target == a["value"] and not (
                    key in ABILITIES
                    and advanced
                    and max(target, natural_cap or 0) > a["editable"]
                ):
                    continue
                delta = a["value"] - a["base_value"]
                base = target - delta
                if key in ABILITIES:
                    base, cap, maximum = self.ability_plan(
                        a, target, advanced, natural_cap
                    )
                    dirty = True
                    if cap != a["editable"]:
                        set_i(a["editable_pos"], cap)
                        set_i(a["max_pos"], maximum)
                else:
                    need(
                        a["min"] <= target <= a["max"] and a["min"] <= base <= a["max"],
                        "XP fora dos limites do save.",
                    )
                set_i(a["base"], base)
                set_i(a["current"], target)
            if dirty:
                # Request game recomputation of derived attributes; not a gameplay-tested guarantee.
                for a in attrs.values():
                    b[a["flag"]] = 0
                    allowed.add(a["flag"])
        coins = dict(coins or {})
        quantities = dict(quantities or {})
        if coin is not None:
            need(1 not in coins or coins[1] == coin, "Ouro em conflito.")
            coins[1] = coin
        for j, v in coins.items():
            need(
                type(j) is int
                and j in (0, 1, 3, 4)
                and type(v) is int
                and 0 <= v <= 1000000,
                "Moeda inválida (0 a 1.000.000).",
            )
            set_i(self.coins[j], v)
        for (idx, guid), v in quantities.items():
            need(type(idx) is int and 0 <= idx < len(self.heroes), "Herói inválido")
            hero = self.heroes[idx]
            need(not hero["inventory_error"], "Inventário não suportado")
            matches = [it for it in hero["items"] if it["guid"] == guid]
            need(len(matches) == 1, "Item não identificado")
            it = matches[0]
            a = it["stack"]
            need(
                a and a["editable"] and type(v) is int and 1 <= v <= a["max"],
                "Pilha não editável ou quantidade acima do limite.",
            )
            set_i(a["base"], v)
            set_i(a["current"], v)
        for idx in set(heal):
            need(type(idx) is int and 0 <= idx < len(self.heroes), "Herói inválido")
            hero = self.heroes[idx]
            hp = hero["attrs"]["HitPoints"]["value"]
            need(
                0 < hero["hp"] <= hp and hp > 0,
                "Personagem inconsciente/morto ou PV inválidos.",
            )
            need(
                not any(k in ABILITIES for k in changes.get(idx, {})),
                "Restaure PV em uma edição separada de atributos.",
            )
            set_i(hero["hp_pos"], hp)
        need(
            len(b) == len(self.data)
            and all(
                a == v or p in allowed for p, (a, v) in enumerate(zip(self.data, b))
            ),
            "Alteração fora dos campos autorizados.",
        )
        if new_name is not None:
            b = rename_descriptor(b, new_name)
        result = gzip.compress(bytes(b), mtime=0)
        check = Save(result)
        need(check.data == bytes(b), "Falha de recompressão.")
        for idx, vals in changes.items():
            need(
                all(
                    check.heroes[idx]["attrs"][k]["value"] == v for k, v in vals.items()
                ),
                "Falha ao reler atributos.",
            )
            for k, v in vals.items():
                if (
                    k in ABILITIES
                    and advanced
                    and max(v, natural_cap or 0)
                    > self.heroes[idx]["attrs"][k]["editable"]
                ):
                    old = self.heroes[idx]["attrs"][k]
                    new = check.heroes[idx]["attrs"][k]
                    expected = max(v, natural_cap or 0)
                    need(
                        new["editable"] == expected
                        and new["max"] == old["max"] + expected - old["editable"],
                        "Falha ao reler limites de atributos.",
                    )
        if coin is not None:
            need(check.coin_values[1] == coin, "Falha ao reler tesouro.")
        for j, v in coins.items():
            need(check.coin_values[j] == v, "Falha ao reler moeda")
        for (idx, guid), v in quantities.items():
            need(
                any(
                    it["guid"] == guid and it["stack"] and it["stack"]["value"] == v
                    for it in check.heroes[idx]["items"]
                ),
                "Falha ao reler quantidade",
            )
        for idx in set(heal):
            need(
                check.heroes[idx]["hp"]
                == self.heroes[idx]["attrs"]["HitPoints"]["value"],
                "Falha ao reler PV",
            )
        if new_name is not None:
            need(check.name == new_name, "Falha ao reler nome.")
        return result

    def export(self, source, destination, changes=None, coin=None, **kwargs):
        src = Path(source)
        dst = Path(destination)
        need(
            dst.suffix.lower() == ".sav" and src.resolve() != dst.resolve(),
            "Escolha outro arquivo .sav.",
        )
        need(not dst.exists(), "O destino já existe. Escolha outro.")
        need(
            src.read_bytes() == self.raw,
            "O original mudou após a abertura. Reabra o arquivo.",
        )
        result = self.edit(changes, coin, dst.stem, **kwargs)
        backup = dst.with_suffix(".original.bak")
        need(not backup.exists(), "Backup já existe. Escolha outro nome.")
        with backup.open("xb") as f:
            f.write(self.raw)
        try:
            with dst.open("xb") as f:
                f.write(result)
        except Exception:
            # Do not remove a file that may have appeared concurrently.
            raise
        need(
            dst.read_bytes() == result and backup.read_bytes() == self.raw,
            "Falha na verificação em disco.",
        )
        return backup
