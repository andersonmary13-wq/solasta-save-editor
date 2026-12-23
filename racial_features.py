"""Experimental editing of the observed 02Race feature list only."""

from advanced05 import hero_path, pairs, scalar_i, splice
from editor_core import need, i
from expansion import scalar
from inventory import child, scalar_str
import re


def race_group(s, idx):
    hp = hero_path(s, idx)
    b = s.data
    bounds = hp[-1][2:4]
    n = i(b, child(b, *bounds, "TagsCount")[1])
    groups = [
        j
        for j in range(n)
        if scalar_str(b, *child(b, *bounds, f"Tag{j}")) == "02Race"
    ]
    need(len(groups) == 1, "Expected exactly one 02Race group")
    j = groups[0]
    values, at, end, count = pairs(
        s, hp, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}."
    )
    need(len(values) == count, "Duplicate racial definitions")
    return hp, j, values, at, end


def racial(s, idx):
    return race_group(s, idx)[2]


def replace_racial(s, idx, definitions):
    hp, j, old, _, end = race_group(s, idx)
    new = dict(definitions)
    need(len(new) == len(definitions) and len(new) <= 1000, "Invalid racial definitions")
    if new == old:
        return s
    p = child(s.data, *hp[-1][2:4], f"FeaturesCount{j}")[0]
    payload = scalar_i(f"FeaturesCount{j}", len(new))
    for k, (name, guid) in enumerate(new.items()):
        need(re.fullmatch(r"[0-9a-fA-F]{32}", guid) is not None, "Invalid GUID")
        prefix = f"FeatureDefinition.Tag{j}.{k}"
        payload += scalar(prefix, name) + scalar(prefix + "StringGuid", guid)
    out = splice(s, hp, p, end, payload)
    need(racial(out, idx) == new, "Racial list verification failed")
    return out


def change_racial(s, idx, name, guid, add):
    new = racial(s, idx)
    if add:
        need(name not in new or new[name] == guid, "Conflicting GUID")
        new[name] = guid
    else:
        need(new.get(name) == guid, "Racial definition not present")
        del new[name]
    return replace_racial(s, idx, tuple(new.items()))


def validate_movement(s, indices):
    """Check final racial edits, not intermediate queue states."""
    import i18n

    for idx in sorted(set(indices)):
        definitions = racial(s, idx)
        pattern = r"MoveModeMove[1-9][0-9]*"
        if not any(re.fullmatch(pattern, name) for name in definitions):
            name = s.heroes[idx]["name"]
            message = (
                "Sem movimento racial válido. Adicione um recurso de movimento "
                "(por exemplo, MoveModeMove5 ou MoveModeMove6). Nenhum save exportado; fila preservada."
                if i18n.LANG == "pt"
                else "No valid racial movement. Add a movement feature "
                "(for example, MoveModeMove5 or MoveModeMove6). No save exported; queue preserved."
            )
            raise ValueError(f"{name}: {message}")
