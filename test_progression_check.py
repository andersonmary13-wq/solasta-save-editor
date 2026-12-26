"""Reproduce next-level choice pool calculations without running the game."""

import unittest
from unittest.mock import patch

import advanced05 as a
import mystic_arcanum
import progression_check as pc
import racial_features as rf
import spell_profiles
from editor_core import Save
from permanent_catalogs import catalog
from test_support import path_argument


BASE = path_argument()
SPELLS = catalog("spells")
PROFILES = a.spellcasting_profiles()


def row(name, cantrips=(), known=()):
    feature = "CastSpell" + name
    return pc._Repertoire(feature, PROFILES[feature], set(cantrips), set(known))


class ChoicePoolTests(unittest.TestCase):
    def test_last_profile_sets_spell_quota_but_cantrips_accumulate(self):
        group = [
            row(name) for name in ("Bard", "Cleric", "Druid", "Sorcerer", "Wizard")
        ]
        self.assertEqual(pc._pool_sizes(group, 1, set(), SPELLS), (14, 2, 0))
        self.assertEqual(pc._pool_sizes(group[::-1], 1, set(), SPELLS), (14, 5, 0))

    def test_optional_swap_starts_at_promotion_from_two_to_three(self):
        for name in ("Bard", "Warlock", "Sorcerer"):
            with self.subTest(name=name):
                profile = PROFILES["CastSpell" + name]
                self.assertEqual(pc._rank(profile, "replaced_spells", 2), 1)
                cantrips, spells = pc._eligible(profile, 3, SPELLS)
                group = [row(name, cantrips, spells)]
                self.assertEqual(pc._pool_sizes(group, 1, set(), SPELLS), (0, 0, 0))
                self.assertEqual(pc._pool_sizes(group, 2, set(), SPELLS), (0, 0, 1))
                self.assertEqual(
                    pc._pool_sizes(group, 1, set(), SPELLS, character_level=2),
                    (0, 0, 1),
                )

    def test_wizard_quota_uses_inscriptions_not_known_count(self):
        cantrips, spells = pc._eligible(PROFILES["CastSpellWizard"], 1, SPELLS)
        group = [row("Wizard", cantrips, spells)]
        self.assertEqual(pc._pool_sizes(group, 1, set(), SPELLS), (0, 2, 0))
        self.assertEqual(pc._pool_sizes(group, 1, spells, SPELLS), (0, 0, 0))
        self.assertEqual(
            pc._pool_sizes(group, 1, spells - {"Shield"}, SPELLS), (0, 1, 0)
        )

    def test_fixed_and_whole_list_do_not_request_leveled_spells(self):
        self.assertEqual(
            pc._pool_sizes([row("TraditionLight")], 2, set(), SPELLS), (0, 0, 0)
        )
        self.assertEqual(pc._pool_sizes([row("Druid")], 1, set(), SPELLS), (2, 0, 0))

    def test_warlock_can_learn_lower_levels_and_no_arcanum(self):
        p = PROFILES["CastSpellWarlock"]
        self.assertEqual(spell_profiles.slots(p, 3)[:2], (0, 2))
        for level, expected in ((3, {1, 2}), (12, {1, 2, 3, 4, 5})):
            with self.subTest(level=level):
                cantrips, spells = pc._eligible(p, level, SPELLS)
                self.assertEqual({SPELLS[n]["level"] for n in cantrips}, {0})
                self.assertEqual({SPELLS[n]["level"] for n in spells}, expected)

    def test_unsupported_layout_does_not_block_export(self):
        with patch.object(a, "repertoires", side_effect=ValueError("unknown")):
            self.assertIn("Test on a copy", pc.warnings_for_hero(None, 0, "en")[0])

    def test_no_inscription_can_be_split_across_books(self):
        self.assertTrue(pc._insufficient_pages([1, 3], [2, 3, 2], 2))
        self.assertFalse(pc._insufficient_pages([2, 2], [2, 3, 2], 2))

    def test_mixed_inscription_costs_and_fragmented_books(self):
        # The aggregate free pages and per-circle counts look sufficient.
        # Neither book arrangement admits all of the required inscriptions.
        self.assertTrue(pc._insufficient_pages([1, 4], [3, 2], 2))
        self.assertTrue(pc._insufficient_pages([3, 5], [4, 2, 2], 3))
        self.assertFalse(pc._insufficient_pages([3, 2], [2, 3], 2))
        self.assertFalse(pc._insufficient_pages([1, 1, 4, 4], [6, 4, 2, 2], 3))

    def test_overlapping_class_and_subclass_cannot_spend_same_option_twice(self):
        first = ((0, set()), (1, {"Shield"}))
        second = ((0, set()), (2, {"Shield", "Sleep"}))
        self.assertFalse(pc._shortage([first], True))
        self.assertFalse(pc._shortage([second], True))
        self.assertEqual(pc._shortage([first, second], True), "magias 2/3")

    def test_all_spells_and_all_cantrips_use_serialized_composite(self):
        all_names = pc._composite_spells(PROFILES)
        self.assertEqual(len(all_names), 186)
        self.assertEqual(sum(SPELLS[n]["level"] == 0 for n in all_names), 24)
        self.assertFalse(
            all_names.intersection(
                {"DreadfulOmen", "Hilarity", "BurningHands_B", "SacredFlame_B"}
            )
        )

    def test_magical_secrets_accept_cantrips_and_stop_at_bard_circle(self):
        for level, school, highest in (
            (6, "CollegeOfLore", 3),
            (10, None, 5),
            (14, None, 7),
        ):
            with self.subTest(level=level):
                _, count, names = pc._special_choice(
                    "Bard", school, level, PROFILES, SPELLS, False
                )
                self.assertEqual(count, 2)
                self.assertEqual(
                    {SPELLS[n]["level"] for n in names}, set(range(highest + 1))
                )
        self.assertIsNone(
            pc._special_choice("Bard", "CollegeOfHope", 6, PROFILES, SPELLS, False)
        )

    def test_magical_secrets_reserve_distinct_regular_choices(self):
        regular = ((1, {"FireBolt"}), (1, {"Shield", "Sleep"}))
        shared = {"FireBolt", "Shield", "Sleep"}
        self.assertEqual(pc._remaining_options(shared, [regular]), 1)
        self.assertEqual(pc._remaining_options(shared | {"Aid"}, [regular]), 2)
        self.assertEqual(pc._remaining_options({"Aid"}, [regular]), 1)

    def test_mystic_arcanum_uses_only_the_unlocked_circle(self):
        for level, circle, size in ((11, 6, 4), (13, 7, 2), (15, 8, 3)):
            with self.subTest(level=level):
                _, count, names = pc._special_choice(
                    "Warlock", None, level, PROFILES, SPELLS, False
                )
                self.assertEqual(count, 1)
                self.assertEqual(len(names), size)
                self.assertEqual({SPELLS[n]["level"] for n in names}, {circle})
        self.assertIsNone(
            pc._special_choice("Warlock", None, 12, PROFILES, SPELLS, False)
        )

    def test_loremaster_ten_merges_points_before_known_subtraction(self):
        choices, _ = pc._eligible(PROFILES["CastSpellWizard"], 10, SPELLS)
        for known, expected in ((4, 3), (6, 1), (7, 0), (len(choices), 0)):
            group = [row("Wizard", sorted(choices)[:known])]
            self.assertEqual(
                pc._pool_sizes(group, 9, set(), SPELLS, True), (expected, 3, 0)
            )
        self.assertEqual(pc._pool_sizes(group, 4, set(), SPELLS, True)[1], 2)
        self.assertEqual(pc._pool_sizes(group, 5, set(), SPELLS, True)[1], 3)


@unittest.skipUnless(BASE, "Clean level-one laboratory save required")
class SaveProgressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Save(BASE.read_bytes())
        cls.full = rf.add_catalog_spell_batch(
            cls.base, 0, "CastSpellWizard", "Rogue", "all", 0
        )

    def test_native_repertoires_and_scribed_full_wizard(self):
        for idx in range(len(self.base.heroes)):
            with self.subTest(idx=idx):
                self.assertEqual(pc.warnings_for_hero(self.base, idx, "pt"), [])
        self.assertEqual(pc.warnings_for_hero(self.full, 0, "pt"), [])

    def test_legacy_known_full_wizard_without_books(self):
        with patch.object(pc.wb, "books", return_value=[]):
            warnings = pc.warnings_for_hero(self.full, 0, "pt")
        self.assertIn("magias 0/2", warnings[0])
        self.assertNotIn("truques", warnings[0])

    def test_mixed_exhaustion_uses_first_active_spell_list_without_mutation(self):
        mixed = rf.ensure_class_spell_repertoire(self.full, 0, "CastSpellBard", "Rogue")
        before = bytes(mixed.data)
        pt = pc.warnings_for_hero(mixed, 0, "pt")
        en = pc.warnings_for_hero(mixed, 0, "en")
        self.assertEqual(len(pt), 1)
        self.assertIn("CastSpellWizard", pt[0])
        self.assertIn("truques 0/2, magias 0/5", pt[0])
        self.assertIn("cantrips 0/2, spells 0/5", en[0])
        self.assertEqual(mixed.data, before)

    def test_partial_shortfall_and_known_versus_prepared(self):
        # One remaining wizard option cannot satisfy an empty bard's quota.
        mixed = rf.ensure_class_spell_repertoire(
            self.base, 0, "CastSpellWizard", "Rogue"
        )
        _, options = pc._eligible(PROFILES["CastSpellWizard"], 2, SPELLS)
        mixed = spell_profiles.merge_list(
            mixed, 0, 0, spell_profiles.KNOWN, sorted(options - {"Shield"})
        )
        mixed = spell_profiles.merge_list(
            mixed, 0, 0, spell_profiles.PREPARED, ["Shield"]
        )
        mixed = rf.ensure_class_spell_repertoire(mixed, 0, "CastSpellBard", "Rogue")
        self.assertIn("magias 1/5", pc.warnings_for_hero(mixed, 0, "pt")[0])

    def test_missing_subclass_mapping_warns_even_for_fixed_spells(self):
        s = rf.ensure_class_spell_repertoire(
            self.base, 0, "CastSpellTraditionLight", "Rogue"
        )
        self.assertIn("não tem subclasse", pc.warnings_for_hero(s, 0, "pt")[0])
        self.assertIn("no subclass", pc.warnings_for_hero(s, 0, "en")[0])
        self.assertEqual(a.hero_subclasses(s, 0), {})

    def test_subclass_fallback_uses_active_class_prefix(self):
        s = rf.ensure_class_spell_repertoire(
            self.base, 3, "CastSpellShadowcaster", "Sorcerer"
        )
        sources, granted = pc._pool_sources(s, 3, PROFILES)
        self.assertEqual(sources, {"Class": "CastSpellSorcerer"})
        self.assertIn("CastSpellShadowcaster", granted)
        self.assertEqual(pc.warnings_for_hero(s, 3, "pt"), [])

    def test_early_grant_warns_at_native_unlock(self):
        s = rf.ensure_class_spell_repertoire(
            self.base, 1, "CastSpellPaladin", "Paladin"
        )
        self.assertIn("duplicar", pc.warnings_for_hero(s, 1, "pt")[0])

    def test_full_grant_can_cancel_a_native_choice_without_stalling(self):
        s = rf.add_catalog_spell_batch(
            self.base, 3, "CastSpellWizard", "Sorcerer", "native", 0
        )
        warnings = pc.warnings_for_hero(s, 3, "pt")
        self.assertEqual(len(warnings), 1)
        self.assertIn("CastSpellSorcerer", warnings[0])
        self.assertIn("reduzir as escolhas nativas", warnings[0])
        self.assertNotIn("travar", warnings[0])

    def test_rogue_pact_warns_before_finalization_until_choices_are_filled(self):
        s = rf.ensure_class_spell_repertoire(self.base, 0, "CastSpellWarlock", "Rogue")

        def add(save, name):
            return rf.add_class_spell(
                save,
                0,
                "CastSpellWarlock",
                "Rogue",
                name,
                a.spell_definition(name)["guid"],
            )

        s = add(add(s, "EldritchBlast"), "ExpeditiousRetreat")
        before = bytes(s.data)
        self.assertIn("truques 1, magias 2", pc.warnings_for_hero(s, 0, "pt")[0])
        self.assertIn("cantrips 1, spells 2", pc.warnings_for_hero(s, 0, "en")[0])
        self.assertEqual(s.data, before)
        for spell in ("ChillTouch", "CharmPerson", "HellishRebuke"):
            s = add(s, spell)
        self.assertEqual(pc.warnings_for_hero(s, 0, "pt"), [])

    def test_full_grant_only_warns_about_optional_swap_when_enabled(self):
        for name in ("Bard", "Warlock"):
            with self.subTest(name=name):
                s = rf.add_catalog_spell_batch(
                    self.base, 0, "CastSpell" + name, "Rogue", "native", 0
                )
                self.assertEqual(pc.warnings_for_hero(s, 0, "pt"), [])
                self.assertEqual(pc.warnings_for_hero(s, 0, "en"), [])
                warning = self.project_level(s, "Rogue", 2, "RoguishThief")
                self.assertIn("troca opcional", warning)
                self.assertNotIn("travar", warning)
                self.assertIn(
                    "optional spell swap",
                    self.project_level(s, "Rogue", 2, "RoguishThief", "en"),
                )

    def test_optional_swap_cannot_hide_lost_cantrip_choices(self):
        key = (0, "CastSpellWarlock", "Rogue")
        s = rf.add_catalog_spell_batch(self.base, *key, "native", 0)
        rep = rf._class_spell_repertoire_index(s, *key)
        path = a.repertoires(s, 0)[rep]
        cantrips = a.pairs(s, path, spell_profiles.CANTRIPS, "SpellDefinition.")[0]
        for name, guid in cantrips.items():
            s = rf.remove_spell(s, 0, rep, name, guid)
        before = bytes(s.data)
        with patch.object(pc, "_history", return_value=["Rogue"] * 2):
            choices = pc.next_choices(s, *key)
            self.assertEqual((choices.cantrips, choices.spells), (2, 0))
            for lang, missing, swap in (
                ("pt", "truques 2, magias 0", "troca opcional"),
                ("en", "cantrips 2, spells 0", "optional spell swap"),
            ):
                warnings = " ".join(pc.warnings_for_hero(s, 0, lang))
                self.assertIn(missing, warnings)
                self.assertIn(swap, warnings)
        self.assertEqual(s.data, before)

    def test_insufficient_pages_cannot_hide_borrowed_spell_selection_loss(self):
        grant = rf.ensure_class_spell_repertoire(
            self.base, 0, "CastSpellWizard", "Rogue"
        )
        with patch.object(pc, "_books_and_capacity", return_value=(set(), [0])):
            warnings = " ".join(pc.warnings_for_hero(grant, 0, "en"))
        self.assertIn("run out of pages", warnings)
        self.assertIn("may not persist", warnings)

    def project_level(self, save, cls, current, subclass=None, lang="pt"):
        # No high-level native bard or warlock in the clean fixture. Vary
        # the projected class history, leaving real repertoire bytes intact.
        subclasses = {cls: subclass} if subclass else {}
        with (
            patch.object(a, "xp_level_cap", return_value=16),
            patch.object(pc, "_history", return_value=[cls] * current),
            patch.object(a, "hero_subclasses", return_value=subclasses),
        ):
            return " ".join(pc.warnings_for_hero(save, 0, lang))

    def test_no_future_spell_choices_above_campaign_cap(self):
        s = rf.ensure_class_spell_repertoire(self.base, 0, "CastSpellWarlock", "Rogue")
        for cap in (12, 16):
            with (
                patch.object(a, "xp_level_cap", return_value=cap),
                patch.object(pc, "_history", return_value=["Rogue"] * cap),
            ):
                self.assertIsNone(pc.next_choices(s, 0, "CastSpellWarlock", "Rogue"))
                self.assertEqual(pc.warnings_for_hero(s, 0, "pt"), [])

    def test_every_extra_tag_consumes_options_without_filling_the_quota(self):
        s = rf.ensure_class_spell_repertoire(self.base, 0, "CastSpellBard", "Rogue")
        extras = {
            "PactTome": {"FireBolt": "a"},
            "MagicalSecrets": {"Shield": "b"},
            "Other": {"Sleep": "c", "FireBolt": "a"},
        }
        with patch.object(mystic_arcanum, "extra_spells", return_value=extras):
            groups, covered = pc._read_choices(s, 0, PROFILES)
        self.assertEqual(covered, {"FireBolt", "Shield", "Sleep"})
        self.assertEqual(pc._pool_sizes(groups["Class"], 1, set(), SPELLS), (2, 5, 0))

    def test_real_arcanum_bytes_exhaust_native_warlock_but_not_borrower(self):
        s = rf.add_catalog_spell_batch(
            self.base, 0, "CastSpellWarlock", "Rogue", "native", 0
        )
        before = bytes(s.data)
        self.assertEqual(len(mystic_arcanum.extra_spells(s, 0, 0)["MysticArcanum"]), 9)
        for level, circle in ((11, 6), (13, 7), (15, 8)):
            with self.subTest(level=level):
                warning = self.project_level(s, "Warlock", level - 1)
                self.assertIn(f"Arcano Místico de círculo {circle}", warning)
                self.assertIn("0/1", warning)
                self.assertNotIn(
                    "Arcano Místico", self.project_level(s, "Rogue", level - 1)
                )
        self.assertEqual(s.data, before)

    def test_partial_arcanum_does_not_block_the_last_choice(self):
        s = mystic_arcanum.grant_arcanum(
            self.base, 0, "CastSpellWarlock", "Rogue", ["FingerOfDeath"]
        )
        self.assertNotIn(
            "Mystic Arcanum", self.project_level(s, "Warlock", 12, lang="en")
        )
        s = mystic_arcanum.grant_arcanum(
            s, 0, "CastSpellWarlock", "Rogue", ["GravitySlam"]
        )
        self.assertIn("Mystic Arcanum", self.project_level(s, "Warlock", 12, lang="en"))

    def test_full_bard_exhausts_secrets_at_each_native_unlock(self):
        s = rf.add_catalog_spell_batch(self.base, 0, "CastSpellBard", "Rogue", "all", 0)
        for level in (6, 10, 14):
            with self.subTest(level=level):
                msg = self.project_level(s, "Bard", level - 1, "CollegeOfLore")
                self.assertIn("Segredos Mágicos", msg)
                self.assertIn("0/2", msg)
        self.assertNotIn(
            "Segredos Mágicos", self.project_level(s, "Bard", 5, "CollegeOfHope")
        )

    def test_loremaster_and_optional_cantrip_unlocks(self):
        self.assertEqual(
            self.project_level(self.full, "Wizard", 9, "TraditionLoremaster"), ""
        )
        msg = self.project_level(self.full, "Wizard", 13, "TraditionLoremaster")
        self.assertIn("TraditionLoremaster", msg)
        self.assertIn("0/4", msg)
        self.assertNotIn(
            "TraditionLoremaster",
            self.project_level(self.full, "Wizard", 9, "TraditionGreenmage"),
        )
        self.assertIn(
            "Se escolher CircleLand", self.project_level(self.full, "Druid", 1)
        )
        self.assertIn(
            "If you choose Pact of the Tome",
            self.project_level(self.full, "Warlock", 2, lang="en"),
        )

    def test_borrowed_spells_can_consume_or_override_new_native_unlocks(self):
        for cls, name in (
            ("Rogue", "RoguishShadowCaster"),
            ("Fighter", "MartialSpellblade"),
        ):
            warning = self.project_level(self.full, cls, 2)
            self.assertIn("Se escolher " + name, warning)
            self.assertIn("magias 0/3", warning)
        self.assertNotIn(
            "RoguishShadowCaster",
            self.project_level(self.full, "Rogue", 2, "RoguishThief"),
        )
        self.assertIn("magias 0/2", self.project_level(self.full, "Ranger", 1))
        empty = rf.ensure_class_spell_repertoire(
            self.base, 0, "CastSpellWizard", "Rogue"
        )
        self.assertIn(
            "substituir as escolhas nativas", self.project_level(empty, "Ranger", 1)
        )


if __name__ == "__main__":
    unittest.main()
