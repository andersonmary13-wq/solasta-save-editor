"""Regression tests for warlock extras, independent of pact slots and character level."""

import struct
import unittest
from types import SimpleNamespace

import advanced05 as a
import mystic_arcanum as ma
import racial_features as rf
import repertoire_removal as rr
from editor import App
from editor_core import FormatError, Save, tag
from expansion import block, scalar
from inventory import child
from permanent_catalogs import catalog
from spell_profiles import spent_by_level
from test_support import path_argument

BASE = path_argument()
WARLOCK = "CastSpellWarlock"
SPELLS = catalog("spells")


def count_header(count):
    return struct.pack("<I", 14) + tag("Count") + struct.pack("<i", count)


def extras(*entries):
    """Build the native K / parallel lists layout with numbering reset for each tag."""
    keys = b"".join(scalar("KItem", key) for key, _ in entries)
    data = block("K", count_header(len(entries)), keys) + a.scalar_i(
        "Count", len(entries)
    )
    for _, spells in entries:
        data += a.scalar_i("ELCount", len(spells))
        for n, name in enumerate(spells):
            data += scalar(f"E.{n}", name)
            data += scalar(f"E.{n}StringGuid", SPELLS[name]["guid"])
    return data


def with_extras(save, payload, counters=None):
    path = a.repertoires(save, 0)[0]
    start, end = path[-1][2:]
    pos = child(save.data, start, end, "K")[0]
    if counters is None:
        end = child(save.data, start, end, "UsedSpellsSlots")[0]
    else:
        payload += counters
    return a.splice(save, path, pos, end, payload)


@unittest.skipUnless(BASE, "Set SOLASTA_TEST_PATH to the clean level-one laboratory")
class ArcanumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Save(BASE.read_bytes())
        cls.seed = rf.ensure_class_spell_repertoire(cls.base, 0, WARLOCK, "Rogue")

    def test_spent_slots_and_arcana_are_read_independently(self):
        from repertoire_ui import spent_text

        counters = block(
            "UsedSpellsSlots", count_header(2), struct.pack("<iiii", 1, 0, 5, 2)
        )
        counters += block(
            "UsedMysticArcanum", count_header(1), struct.pack("<ii", 6, 1)
        )
        save = with_extras(self.seed, extras(), counters)
        path = a.repertoires(save, 0)[0]
        self.assertEqual(spent_by_level(save, path), {1: 0, 5: 2})
        self.assertEqual(spent_by_level(save, path, arcanum=True), {6: 1})
        self.assertIn("×2", spent_text(save, path))
        self.assertNotIn("×0", spent_text(save, path))
        self.assertIn("×1", spent_text(save, path, arcanum=True))
        self.assertEqual(spent_by_level(self.seed, a.repertoires(self.seed, 0)[0]), {})

    def test_malformed_counter_is_not_reported_as_recovered(self):
        for size, pairs in ((1, ()), (2, (1, 1, 1, 1)), (1, (0, 1)), (1, (2, -1))):
            counters = block(
                "UsedSpellsSlots",
                count_header(size),
                struct.pack("<" + "i" * len(pairs), *pairs),
            )
            save = with_extras(self.seed, extras(), counters)
            path = a.repertoires(save, 0)[0]
            self.assertIsNone(spent_by_level(save, path))
            self.assertIsNone(spent_by_level(save, path, arcanum=True))

    def test_queue_grants_once_then_removes_only_the_added_repertoire(self):
        names = ("Heal", "CircleOfDeath", "FingerOfDeath", "PowerWordStun")
        for idx in (0, 2):
            owner = next(iter(a.hero_classes(self.base, idx)))
            with self.subTest(owner=owner):
                args = (idx, WARLOCK, owner)
                queue = [
                    (ma.grant_arcanum, args + (batch,), "Arcanum")
                    for batch in (names[:1], names + names)
                ]
                app = SimpleNamespace(
                    s=self.base,
                    removals=[],
                    pending_items=[],
                    extra=SimpleNamespace(queue=queue),
                )
                out = Save(App.build_export(app, {}, {}))
                rep = rf._class_spell_repertoire_index(out, *args)
                self.assertEqual(
                    ma.extra_spells(out, idx, rep),
                    {"MysticArcanum": {n: SPELLS[n]["guid"] for n in names}},
                )
                self.assertEqual(ma.grant_arcanum(out, *args, names).data, out.data)
                self.assertEqual(
                    rr.remove_editor_repertoire(out, *args).data, self.base.data
                )

    def test_existing_keys_spells_and_spent_counters_are_preserved_exactly(self):
        first = ("MagicalSecrets", ("Fireball", "Stoneskin"))
        last = ("BonusCantrips", ("Light",))
        counters = b"".join(
            block(k, count_header(1), struct.pack("<ii", level, 1))
            for k, level in (("UsedSpellsSlots", 1), ("UsedMysticArcanum", 6))
        )
        seed = rf.add_class_spell(
            self.seed, 0, WARLOCK, "Rogue", "Fly", SPELLS["Fly"]["guid"]
        )
        before = with_extras(seed, extras(first, last), counters)
        new = ma.grant_arcanum(before, 0, WARLOCK, "Rogue", ("Heal",))
        arc = ("MysticArcanum", ("Heal",))
        self.assertEqual(new.data, with_extras(before, extras(first, last, arc)).data)
        before = with_extras(seed, extras(first, arc, last), counters)
        updated = Save(
            ma.grant_arcanum(before, 0, WARLOCK, "Rogue", ("Harm", "Heal")).raw
        )
        expected = extras(first, ("MysticArcanum", ("Heal", "Harm")), last)
        self.assertEqual(updated.data, with_extras(before, expected).data)

    def test_individual_and_global_pact_spells_never_mix_arcana_and_slots(self):
        args = (0, WARLOCK, "Rogue")
        ordinary = ("MagicalSecrets", ("Light",))
        end = ("BonusCantrips", ("Shine",))
        seed = with_extras(self.seed, extras(ordinary, end))
        out = rf.add_class_spell(seed, *args, "Heal", SPELLS["Heal"]["guid"])
        self.assertEqual(
            out.data,
            with_extras(seed, extras(ordinary, end, ("MysticArcanum", ("Heal",)))).data,
        )
        both = with_extras(
            seed, extras(ordinary, ("MysticArcanum", ("Heal", "Harm")), end)
        )
        one = rf.remove_spell(both, 0, 0, "Heal", SPELLS["Heal"]["guid"])
        self.assertEqual(
            one.data,
            with_extras(seed, extras(ordinary, ("MysticArcanum", ("Harm",)), end)).data,
        )
        self.assertEqual(
            rf.remove_spell(one, 0, 0, "Harm", SPELLS["Harm"]["guid"]).data, seed.data
        )
        out = Save(rf.add_catalog_spell_batch(seed, *args, "all", -1).raw)
        arcana = ma.extra_spells(out, 0, 0)["MysticArcanum"]
        spells = a.pairs(
            out, a.repertoires(out, 0)[0], "KnownSpellsCount", "SpellDefinition."
        )[0]
        self.assertEqual(len(arcana), 38)
        self.assertEqual(len(spells), 137)
        self.assertFalse(spells.keys() & arcana.keys())
        self.assertTrue(all(0 < SPELLS[n]["level"] <= 5 for n in spells))

    def test_existing_untagged_repertoire_does_not_become_removable(self):
        # Construct the existing repertoire separately from the editor's ownership tag.
        _, head, _, end = a.repertoires(self.seed, 0)[0][-1]
        before = rf._append_repertoire(self.base, 0, self.seed.data[head:end])
        names = ("CircleOfDeath", "FingerOfDeath", "PowerWordStun")
        updated = ma.grant_arcanum(before, 0, WARLOCK, "Rogue", names)
        self.assertEqual(
            updated.data, with_extras(before, extras(("MysticArcanum", names))).data
        )
        self.assertFalse(rr.can_remove_repertoire(updated, 0, WARLOCK, "Rogue"))

    def test_invalid_or_ambiguous_inputs_fail_before_export(self):
        for feature, names in (
            (WARLOCK, ()),
            (WARLOCK, ("Heal", "Fly")),
            (WARLOCK, ("UnknownSpell",)),
            ("CastSpellBard", ("Heal",)),
        ):
            with (
                self.subTest(feature=feature, names=names),
                self.assertRaises(FormatError),
            ):
                ma.grant_arcanum(self.base, 0, feature, "Rogue", names)
        arc = ("MysticArcanum", ("Heal",))
        valid = extras(arc)
        malformed = (
            extras(arc, arc),
            valid.replace(a.scalar_i("Count", 1), a.scalar_i("Count", 0)),
            valid.replace(a.scalar_i("ELCount", 1), a.scalar_i("ELCount", 2)),
            valid.replace(SPELLS["Heal"]["guid"].encode(), b"f" * 32),
        )
        for payload in malformed:
            broken = with_extras(self.seed, payload)
            with self.assertRaises(FormatError):
                ma.grant_arcanum(broken, 0, WARLOCK, "Rogue", ("Heal",))


if __name__ == "__main__":
    unittest.main()
