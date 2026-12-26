from i18n import tr
import i18n


def attribute_label(name):
    if i18n.LANG == "en":
        return i18n.display_internal(name)
    return {
        "Strength": "Força",
        "Dexterity": "Destreza",
        "Constitution": "Constituição",
        "Intelligence": "Inteligência",
        "Wisdom": "Sabedoria",
        "Charisma": "Carisma",
        "Experience": "Experiência",
        "HitPoints": "Pontos de vida",
        "CharacterLevel": "Nível",
        "ArmorClass": "Classe de armadura",
        "ProficiencyBonus": "Bônus de proficiência",
    }.get(name, name)


def compare(a, b):
    lines = [f"{a.name} -> {b.name}", tr("Local: ") + f"{a.location} -> {b.location}"]
    for j, (x, y) in enumerate(zip(a.coin_values, b.coin_values)):
        if x != y:
            lines.append(tr(f"Moeda {j+1}: {x} -> {y}"))
    old = {h["guid"]: h for h in a.heroes}
    new = {h["guid"]: h for h in b.heroes}
    for guid in sorted(old.keys() | new.keys()):
        if guid not in old or guid not in new:
            lines.append(
                tr(f'Herói adicionado/removido: {(new.get(guid) or old[guid])["name"]}')
            )
            continue
        x, y = old[guid], new[guid]
        diff = []
        for k in sorted(x["attrs"].keys() & y["attrs"].keys()):
            v, w = x["attrs"][k]["value"], y["attrs"][k]["value"]
            if v != w:
                diff.append(tr(f"{attribute_label(k)}: {v} -> {w}"))
        if x["hp"] != y["hp"]:
            diff.append(tr(f'PV atuais: {x["hp"]} -> {y["hp"]}'))
        if x["inventory_error"] or y["inventory_error"]:
            diff.append(
                tr(
                    "Inventário não comparável: "
                    + str(x["inventory_error"] or y["inventory_error"])
                )
            )
        else:
            ix = {t["guid"]: t for t in x["items"]}
            iy = {t["guid"]: t for t in y["items"]}
            for g in sorted(ix.keys() | iy.keys()):
                p, q = ix.get(g), iy.get(g)
                if not p or not q:
                    diff.append(
                        tr(
                            f'Item {"adicionado" if q else "removido"}: {(q or p)["name"]} #{g}'
                        )
                    )
                else:

                    def n(t):
                        return t["stack"]["value"] if t["stack"] else 1

                    if (n(p), p["name"], p["area"], p["slot"]) != (
                        n(q),
                        q["name"],
                        q["area"],
                        q["slot"],
                    ):
                        diff.append(
                            tr(
                                f'{p["name"]} #{g}: {n(p)} -> {n(q)}; {tr(p["area"])}/{p["slot"]} -> {tr(q["area"])}/{q["slot"]}'
                            )
                        )
        if diff:
            lines.extend(["", y["name"]] + ["  " + v for v in diff])
    if len(a.data) == len(b.data):
        lines.append(
            tr(
                f"\nBytes diferentes (descompactados): {sum(x!=y for x,y in zip(a.data,b.data)):,}"
            )
        )
    else:
        lines.append(
            tr(
                f"\nTamanho descompactado: {len(a.data):,} -> {len(b.data):,} bytes; offsets não comparáveis diretamente."
            )
        )
    lines.append(
        tr(
            "Comparação semântica parcial; não abrange todos os estados, missões ou objetos do mundo."
        )
    )
    return "\n".join(lines)
