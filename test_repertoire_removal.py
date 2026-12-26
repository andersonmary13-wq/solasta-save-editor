"""Selective removal checks using the clean level-one laboratory save."""

import struct
import unittest
from types import SimpleNamespace

import advanced05 as a
import i18n
import racial_features as rf
import repertoire_removal as rr
import wizard_spellbook as wb
from editor import App
from editor_core import FormatError, Save, i, tag
from inventory import child
from test_support import path_argument


BASE = path_argument()
BARD = "CastSpellBard"
WIZARD = "CastSpellWizard"


def records(save, idx):
    return [save.data[r[-1][1] : r[-1][3]] for r in a.repertoires(save, idx)]


def tag_count(save, idx):
    return i(
        save.data, child(save.data, *a.hero_path(save, idx)[-1][2:4], "TagsCount")[1]
    )


def effect_field(name, raw):
    key = tag(name)
    return struct.pack("<I", 4 + len(key) + len(raw)) + key + raw


class EffectIndexTests(unittest.TestCase):
    def test_only_same_caster_at_or_after_removal_is_unsafe(self):
        self.addCleanup(i18n.set_language, i18n.LANG)

        def active(caster, index):
            return effect_field("CasterId", struct.pack("<Q", caster)) + effect_field(
                "SpellRepertoireIndex", struct.pack("<i", index)
            )

        safe = active(999, 1) + active(100, 0) + active(100, -1)
        rr._check_effects(safe, 100, 1)
        for lang, word in [("pt", "efeito ativo"), ("en", "active effect")]:
            i18n.set_language(lang)
            for index in (1, 2):
                with self.assertRaisesRegex(FormatError, word):
                    rr._check_effects(safe + active(100, index), 100, 1)
        with self.assertRaises(FormatError):
            rr._check_effects(tag("SpellRepertoireIndex"), 100, 0)


@unittest.skipUnless(BASE, "Set SOLASTA_TEST_PATH to the clean level-one laboratory")
class RemovalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Save(BASE.read_bytes())

    def assert_protected(self, save, idx, *key):
        self.assertFalse(rr.can_remove_repertoire(save, idx, *key))
        self.assertTrue(rr.removal_error(save, idx, *key))
        with self.assertRaises(FormatError):
            rr.remove_editor_repertoire(save, idx, *key)

    def test_native_class_race_and_all_other_hero_data_preserved(self):
        j = 2
        base = self.base
        self.assertIn("CastSpellDruid", a.features_for_tag(base, j, "03ClassDruid1"))
        self.assert_protected(base, j, "CastSpellDruid", "Druid")
        spell = "RayOfFrost"
        racial = rf.add_racial_spell(base, j, spell, a.spell_definition(spell)["guid"])
        self.assert_protected(racial, j, "CastSpellElfHigh", "")
        seed = rf.ensure_class_spell_repertoire(racial, j, BARD, "Druid")
        key = rr.repertoire_key(seed, j, len(records(seed, j)) - 1)
        self.assertEqual(key, (BARD, "Druid", ""))
        self.assertTrue(rr.can_remove_repertoire(seed, j, *key))
        self.assert_protected(seed, j, BARD, "Rogue")
        out = Save(rr.remove_editor_repertoire(seed, j, *key).raw)
        self.assertEqual(out.data, racial.data)
        self.assert_protected(out, j, *key)
        self.assertEqual(
            rf.ensure_class_spell_repertoire(out, j, *key[:2]).data, seed.data
        )

    def test_native_high_elf_retains_race_and_repertoire_after_last_cantrip(self):
        path = BASE.parent.parent / "03_magia" / "As 4 classes spellcaster.sav"
        if not path.is_file():
            self.skipTest("Optional native high elf and wizard fixture not available")
        source = Save(path.read_bytes())
        j = 3
        self.assertEqual(
            a.repertoire_info(source, j),
            [
                (0, "", "ElfHigh", "CastSpellElfHigh"),
                (1, "Wizard", "", WIZARD),
            ],
        )
        before = rf.racial(source, j)
        self.assertIn("CastSpellElfHigh", before)
        guid = a.spell_definition("FireBolt")["guid"]
        key = "KnownCantripsCount"
        racial_record = a.repertoires(source, j)[0]
        self.assertEqual(
            a.pairs(source, racial_record, key, "SpellDefinition.")[0],
            {"FireBolt": guid},
        )
        out = Save(rf.remove_spell(source, j, 0, "FireBolt", guid).raw)
        self.assertEqual(a.repertoire_info(out, j), a.repertoire_info(source, j))
        self.assertEqual(rf.racial(out, j), before)
        self.assertEqual(records(out, j)[1], records(source, j)[1])
        self.assertFalse(
            a.pairs(out, a.repertoires(out, j)[0], key, "SpellDefinition.")[0]
        )
        restored = a.add_spell(out, j, 0, key, "FireBolt", guid)
        self.assertEqual(restored.data, source.data)

    def test_export_remaps_class_spell_after_removing_empty_added_racial_record(self):
        fire = ("FireBolt", a.spell_definition("FireBolt")["guid"])
        missile = ("MagicMissile", a.spell_definition("MagicMissile")["guid"])
        target = (0, BARD, "Rogue")
        sibling = (0, "CastSpellSorcerer", "Rogue")
        seed = rf.add_racial_spell(self.base, 0, *fire)
        seed = rf.add_class_spell(seed, *target, *missile)
        seed = rf.add_class_spell(seed, *sibling, *missile)
        self.assertEqual(
            a.repertoire_info(seed, 0),
            [
                (0, "", "ElfHigh", "CastSpellElfHigh"),
                (1, "Rogue", "", BARD),
                (2, "Rogue", "", "CastSpellSorcerer"),
            ],
        )
        # Both class repertoires know the same spell. Using stale index 1 now
        # silently targets the sorcerer rather than raising an index exception.
        queue = [
            (rf.remove_spell, (0, 0, *fire), "Remove racial cantrip"),
            (rf.remove_spell, (0, 1, *missile), "Remove bard spell"),
        ]
        app = App.__new__(App)
        app.s, app.extra = seed, SimpleNamespace(queue=queue)
        app.removals, app.pending_items = [], []
        out = Save(app.build_export({}, {}))
        expected = rf.ensure_class_spell_repertoire(self.base, *target)
        expected = rf.add_class_spell(expected, *sibling, *missile)
        self.assertEqual(out.data, expected.data)
        self.assertEqual(records(out, 0)[1], records(seed, 0)[2])
        self.assertEqual(Save(app.build_export({}, {})).data, out.data)
        self.assertEqual(queue[1][1][:2], (0, 1))

    def test_missing_native_repertoire_cannot_be_claimed_by_editor(self):
        j = 2
        feature = "CastSpellDruid"
        path, count_at, entries = rr._repertoire_list(self.base, j)
        ((_, start, _, end),) = entries
        orphan = a.splice(self.base, path, start, end, b"", [(count_at, 0)])
        self.assertIn(feature, a.features_for_tag(orphan, j, "03ClassDruid1"))
        self.assertFalse(a.repertoires(orphan, j))
        with self.assertRaises(ValueError):
            rf.ensure_class_spell_repertoire(orphan, j, feature, "Druid")
        with self.assertRaises(ValueError):
            rf.add_class_spell(
                orphan, j, feature, "Druid", "Bane", a.spell_definition("Bane")["guid"]
            )
        self.assertFalse(a.features_for_tag(orphan, j, rr.EDITOR_TAG))
        self.assertEqual(a.features(orphan, j), a.features(self.base, j))

    def test_wizard_books_retained_verbatim_with_scribed_spells(self):
        s = rf.add_wizard_starter(self.base, 0, WIZARD, "Rogue")
        (original,) = wb.books(s, 0)
        guid = original["guid"]
        _, (p, _, z), _ = a.item_path(s, 0, guid)
        spells = wb.book_data(s, 0, guid)[1]
        self.assertEqual(len(spells), 6)
        out = Save(rr.remove_editor_repertoire(s, 0, WIZARD, "Rogue").raw)
        self.assertFalse(a.repertoires(out, 0))
        self.assertEqual(tag_count(out, 0), tag_count(self.base, 0))
        self.assertEqual(a.features(out, 0), a.features(self.base, 0))
        self.assertEqual(wb.book_data(out, 0, guid)[1], spells)
        _, (u, _, v), _ = a.item_path(out, 0, guid)
        self.assertEqual(out.data[u:v], s.data[p:z])

    def test_stable_keys_after_reindex_and_later_unrelated_tags(self):
        clean = self.base
        first = rf.ensure_class_spell_repertoire(clean, 0, BARD, "Rogue")
        stacked = rf.ensure_class_spell_repertoire(
            first, 0, "CastSpellSorcerer", "Rogue"
        )
        key1, key2 = [rr.repertoire_key(stacked, 0, j) for j in (0, 1)]
        # Simulate new feature groups added after a level-up, including Tag10.
        expected = clean
        for j in range(9):
            args = (0, f"03ClassTest{j}", f"AddedFeature{j}", f"{j+1:032x}")
            stacked = a.add_tagged_feature(stacked, *args)
            expected = a.add_tagged_feature(expected, *args)
        out = Save(rr.remove_editor_repertoire(stacked, 0, *key1).raw)
        self.assertEqual(records(out, 0), records(stacked, 0)[1:])
        self.assertEqual(rr.repertoire_key(out, 0, 0), key2)
        self.assertEqual(set(a.features_for_tag(out, 0, rr.EDITOR_TAG)), {key2[0]})
        restored = Save(rr.remove_editor_repertoire(out, 0, *key2).raw)
        self.assertEqual(restored.data, expected.data)

    def test_duplicate_aliased_and_subclass_records_rejected(self):
        seed = rf.ensure_class_spell_repertoire(self.base, 0, BARD, "Rogue")
        key = rr.repertoire_key(seed, 0, 0)
        (record,) = records(seed, 0)
        duplicate = rf._append_repertoire(seed, 0, record)
        self.assert_protected(duplicate, 0, *key)
        guid = a.spellcasting_profiles()[BARD]["guid"]
        for source in (BARD, "OtherName"):
            other = a.add_pair(
                seed,
                a.hero_path(seed, 0),
                "FeaturesCount0",
                "FeatureDefinition.Tag0.",
                source,
                guid,
            )
            self.assert_protected(other, 0, *key)
        path = a.repertoires(seed, 0)[0]
        _, p, _, z = path[-1]
        for field_name, value in (
            ("SpellCastingSubclass", "NativeSubclass"),
            ("SpellCastingFeatureStringGuid", "0" * 32),
            ("SpellCastingClassStringGuid", "b" * 32),
            ("SpellCastingRace", "ElfHigh"),
        ):
            wrong = rf._replace_record_scalar(record, field_name, value)
            damaged = a.splice(seed, path[:-1], p, z, wrong)
            self.assert_protected(damaged, 0, *key)
            self.assert_protected(damaged, 0, *rr.repertoire_key(damaged, 0, 0))

    def test_repertoire_and_tag_count_mismatch_rejected(self):
        seed = rf.ensure_class_spell_repertoire(self.base, 0, BARD, "Rogue")
        key = rr.repertoire_key(seed, 0, 0)
        _, at, _ = rr._repertoire_list(seed, 0)
        _, tag_at, _, _, _ = rr._feature_groups(seed, 0)
        for pos in (at, tag_at):
            changed = bytearray(seed.data)
            struct.pack_into("<i", changed, pos, i(changed, pos) - 1)
            self.assert_protected(a.pack(seed, changed), 0, *key)


if __name__ == "__main__":
    unittest.main(verbosity=2)
