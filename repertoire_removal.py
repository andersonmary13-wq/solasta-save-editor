"""Remove a class repertoire only when its editor grant is unambiguous."""

import re
import struct

import advanced05 as a
import i18n
from editor_core import FormatError, field, i, need, tag
from inventory import child, children, scalar_str


EDITOR_TAG = "03ClassEditorSpellcasting"


def _message(pt, en):
    return pt if i18n.LANG == "pt" else en


def _protected():
    return _message(
        "Origem nativa ou ambígua. Só é possível remover um repertório concedido exclusivamente pelo editor.",
        "Native or ambiguous origin. Only repertoires granted exclusively by the editor can be removed.",
    )


def _identity(data, entry):
    """Read both halves of each database reference, including empty ones."""
    kind, _, start, end = entry
    need(kind == "SpellRepertoiresItem", _protected())
    fields = {}
    for name, p, x, z in children(data, start, end):
        if name.startswith("SpellCasting"):
            need(name not in fields, _protected())
            fields[name] = scalar_str(data, p, x, z)
    refs = []
    for key in (
        "SpellCastingFeature",
        "SpellCastingClass",
        "SpellCastingSubclass",
        "SpellCastingRace",
    ):
        need(key in fields and key + "StringGuid" in fields, _protected())
        refs.append((fields[key], fields[key + "StringGuid"].casefold()))
    return tuple(refs)


def repertoire_key(s, idx, rep):
    """Return the serialized feature, class and subclass, independent of list order."""
    records = a.repertoires(s, idx)
    need(type(rep) is int and 0 <= rep < len(records), _protected())
    refs = _identity(s.data, records[rep][-1])
    return tuple(name for name, _ in refs[:3])


def _repertoire_list(s, idx):
    path = a.path(s.data, ["SpellRepertoires"], a.hero_path(s, idx))
    name, p, x, z = path[-1]
    at = field(s.data, p + len(tag(name)) + 8, x, "Count", 4)
    entries = list(children(s.data, x, z))
    need(i(s.data, at) == len(entries), _protected())
    return path, at, entries


def _feature_groups(s, idx):
    """Check the sequential TagsCount/TagN/FeaturesCountN layout before reindexing."""
    path = a.hero_path(s, idx)
    data = s.data
    bounds = path[-1][2:4]
    _, at, start = child(data, *bounds, "TagsCount")
    end = child(data, *bounds, "TrainedFightingStylesCount")[0]
    need(start == at + 4 and start <= end and i(data, at) >= 0, _protected())
    entries = children(data, start, end)

    def read(key):
        entry = next(entries, None)
        need(entry and entry[0] == key, _protected())
        return entry[1:]

    groups = {}
    editor_span = None
    for j in range(i(data, at)):
        entry = read(f"Tag{j}")
        label = scalar_str(data, *entry)
        need(label not in groups, _protected())
        _, x, z = read(f"FeaturesCount{j}")
        need(z == x + 4 and i(data, x) >= 0, _protected())
        refs = {}
        for k in range(i(data, x)):
            key = f"FeatureDefinition.Tag{j}.{k}"
            name = scalar_str(data, *read(key))
            guid = read(key + "StringGuid")
            need(name not in refs, _protected())
            refs[name] = scalar_str(data, *guid)
            z = guid[2]
        if label == EDITOR_TAG:
            editor_span = (entry[0], z)
        groups[label] = refs
    need(next(entries, None) is None, _protected())
    return path, at, end, groups, editor_span


def _drop_feature(s, idx, feature, guid):
    path, count_at, end, groups, span = _feature_groups(s, idx)
    owned = groups[EDITOR_TAG]
    if len(owned) > 1:
        j = list(groups).index(EDITOR_TAG)
        return a._remove_pair(
            s, path, f"FeaturesCount{j}", f"FeatureDefinition.Tag{j}.", feature, guid
        )

    # A character can have gained levels after the grant. Keep all later group
    # data, including unknown features, changing only the sequential key names.
    start, following = span
    payload = bytearray()
    for key, p, _, z in children(s.data, following, end):
        match = re.fullmatch(
            r"(Tag|FeaturesCount|FeatureDefinition\.Tag)(\d+)(.*)", key
        )
        need(match is not None, _protected())
        prefix, number, tail = match.groups()
        payload += tag(prefix + str(int(number) - 1) + tail)
        payload += s.data[p + len(tag(key)) : z]
    return a.splice(s, path, start, end, payload, [(count_at, len(groups) - 1)])


def _check_effects(data, hero_guid, rep):
    # RulesetEffectSpell.SerializeAttributes stores the caster and the numeric
    # index together. Removing an earlier entry would silently retarget a spell.
    caster = tag("CasterId")
    index = tag("SpellRepertoireIndex")
    head = struct.pack("<I", 4 + len(caster) + 8) + caster
    tail = struct.pack("<I", 4 + len(index) + 4) + index
    pos = data.find(index)
    while pos >= 0:
        value_at = pos + len(index)
        guid_at = value_at - len(tail) - 8
        need(
            guid_at >= len(head)
            and value_at + 4 <= len(data)
            and data[guid_at - len(head) : guid_at] == head
            and data[guid_at + 8 : value_at] == tail,
            _protected(),
        )
        if struct.unpack_from("<Q", data, guid_at)[0] == hero_guid:
            need(
                i(data, value_at) < rep,
                _message(
                    "Um efeito ativo usa este repertório ou um índice posterior. Encerre o efeito no jogo e reabra o novo save.",
                    "An active effect uses this repertoire or a later index. End the effect in game and reopen the new save.",
                ),
            )
        pos = data.find(index, value_at)


def _resolve_identity(s, idx, feature, cls, subclass):
    need(type(idx) is int and 0 <= idx < len(s.heroes), _protected())
    profile = a.spellcasting_profiles().get(feature)
    class_guid = a.spellcasting_class_guids().get(cls)
    # The editor anchors grants to a real class only. Native subclasses and
    # racial repertoires never qualify, including those with an empty class.
    need(
        profile
        and class_guid
        and not subclass
        and a.spellcasting_class_level(s, idx, cls),
        _protected(),
    )
    guid = profile["guid"].casefold()
    groups = _feature_groups(s, idx)[3]
    origins = [
        (label, name, value.casefold())
        for label, refs in groups.items()
        for name, value in refs.items()
        if name == feature or value.casefold() == guid
    ]
    need(origins == [(EDITOR_TAG, feature, guid)], _protected())
    path, count_at, entries = _repertoire_list(s, idx)
    matches = []
    for rep, entry in enumerate(entries):
        refs = _identity(s.data, entry)
        if refs[0][0] == feature or refs[0][1] == guid:
            need(
                refs
                == ((feature, guid), (cls, class_guid.casefold()), ("", ""), ("", "")),
                _protected(),
            )
            matches.append(rep)
    need(len(matches) == 1, _protected())
    return matches[0], guid, groups, path, count_at, entries


def has_editor_origin(s, idx, feature, cls):
    """Appending spells does not change the indices of active effects."""
    try:
        _resolve_identity(s, idx, feature, cls, "")
    except FormatError:
        return False
    return True


def _resolve(s, idx, feature, cls, subclass):
    resolved = _resolve_identity(s, idx, feature, cls, subclass)
    _check_effects(s.data, s.heroes[idx]["guid"], resolved[0])
    return resolved


def removal_error(s, idx, feature_name, class_name, subclass_name=""):
    """Return a localized reason for preserving the entry, or an empty string."""
    try:
        _resolve(s, idx, feature_name, class_name, subclass_name)
    except FormatError as exc:
        return i18n.tr(str(exc))
    return ""


def can_remove_repertoire(s, idx, feature_name, class_name, subclass_name=""):
    return not removal_error(s, idx, feature_name, class_name, subclass_name)


def remove_editor_repertoire(s, idx, feature_name, class_name, subclass_name=""):
    """Resolve at export time. Never delete spells from books, items or other records."""
    rep, guid, groups, path, count_at, entries = _resolve(
        s, idx, feature_name, class_name, subclass_name
    )
    _, p, _, z = entries.pop(rep)
    out = a.splice(s, path, p, z, b"", [(count_at, len(entries))])
    out = _drop_feature(out, idx, feature_name, guid)

    # Verify the serialized result rather than assuming that indices survived.
    del groups[EDITOR_TAG][feature_name]
    if not groups[EDITOR_TAG]:
        del groups[EDITOR_TAG]
    after = _feature_groups(out, idx)[3]
    need(list(after.items()) == list(groups.items()), _protected())
    retained = _repertoire_list(out, idx)[2]
    need(
        [out.data[p:z] for _, p, _, z in retained]
        == [s.data[p:z] for _, p, _, z in entries],
        _protected(),
    )
    return out
