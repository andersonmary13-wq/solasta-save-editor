"""Regression checks for web magic commands with a synthetic v12 save."""

import json
import struct
import unittest

import advanced05 as a
from editor_core import Save
from expansion import block, header_integer, scalar
from inventory import child
from tools.sample import make_save
from web import magic


class MagicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.defs = json.loads(json.dumps(magic.catalogs()))

    def setUp(self):
        self.base = Save(make_save())

    def change(self, save, op, feature, **options):
        action = {"type": "magic", "op": op, "feature": feature, **options}
        result = magic.apply(save, 0, action)
        self.assertEqual(Save(result.raw).data, result.data)
        return result

    def row(self, save):
        snapshot = json.loads(json.dumps(magic.state(save, 0)))
        self.assertEqual(snapshot["classes"], {"Rogue": 1})
        self.assertEqual(len(snapshot["repertoires"]), 1)
        return snapshot["repertoires"][0]

    def test_every_profile_and_native_list(self):
        profiles = self.defs["profiles"]
        self.assertEqual(len(profiles), 11)
        for key, profile in profiles.items():
            with self.subTest(feature=key):
                granted = self.change(self.base, "grant", key)
                row = self.row(granted)
                self.assertTrue(row["removable"])
                self.assertEqual(row["source"], "editor")
                self.assertEqual(row["host"], "Rogue")
                self.assertEqual(row["slots"], profile["slots_per_levels"][0]["slots"])
                full = self.change(granted, "batch", key, scope="native")
                row = self.row(full)
                listed = row["cantrips"] + row["known"] + row["prepared"]
                listed.extend(row["extras"].get("MysticArcanum", []))
                self.assertEqual(set(listed), set(profile["spells"]))
                self.assertEqual(
                    full.data, self.change(full, "batch", key, scope="native").data
                )
                removed = self.change(full, "remove", key)
                self.assertEqual(magic.state(removed, 0)["repertoires"], [])
                self.assertEqual(
                    magic.state(removed, 0)["books"], magic.state(full, 0)["books"]
                )

    def test_every_subclass_supplement(self):
        count = 0
        for key, profile in self.defs["profiles"].items():
            for supplement in profile["supplements"]:
                count += 1
                with self.subTest(feature=key, scope=supplement["scope"]):
                    updated = self.change(
                        self.base, "batch", key, scope=supplement["scope"]
                    )
                    row = self.row(updated)
                    saved = row["cantrips"] + row["known"] + row["prepared"]
                    saved.extend(row["extras"].get("MysticArcanum", []))
                    self.assertTrue(set(supplement["spells"]) <= set(saved))
                    self.assertEqual(a.hero_subclasses(updated, 0), {})
        self.assertEqual(count, 32)

    def test_global_catalog_and_wizard_books(self):
        spells = self.defs["spells"]
        cantrips = {n for n, d in spells.items() if d["level"] == 0}
        self.assertEqual(len(cantrips), 26)
        self.assertEqual(len(spells) - len(cantrips), 175)
        save = self.change(
            self.base, "batch", "CastSpellWizard", scope="all", prepare="auto"
        )
        row = self.row(save)
        self.assertEqual(set(row["cantrips"]), cantrips)
        self.assertEqual(set(row["known"]), spells.keys() - cantrips)
        self.assertCountEqual(row["scribed"], row["known"])
        self.assertEqual(len(row["prepared"]), row["prepareLimit"])
        self.assertTrue(all(spells[k]["level"] == 1 for k in row["prepared"]))
        books = magic.state(save, 0)["books"]
        self.assertGreater(len(books), 1)
        for book in books:
            self.assertIsInstance(book["guid"], str)
            self.assertEqual(
                100 - book["pages"], sum(spells[n]["level"] for n in book["spells"])
            )

    def test_level_filters_are_optional(self):
        feature = "CastSpellBard"
        spells = self.defs["spells"]
        for scope, pool in [
            ("native_level", self.defs["profiles"][feature]["spells"]),
            ("level", spells),
        ]:
            row = self.row(self.change(self.base, "batch", feature, scope=scope))
            self.assertEqual(
                set(row["known"] + row["cantrips"]),
                {n for n in pool if spells[n]["level"] <= 1},
            )
        row = self.row(
            self.change(
                self.base, "add", feature, names=["Sunburst", "FireBolt", "FireBolt"]
            )
        )
        self.assertEqual(row["cantrips"], ["FireBolt"])
        self.assertEqual(row["known"], ["Sunburst"])
        self.assertEqual(row["prepared"], [])

    def test_prepared_lists_and_book_erasure_are_independent(self):
        key = "CastSpellWizard"
        starter = self.change(self.base, "starter", key)
        self.assertEqual(len(self.row(starter)["known"]), 6)
        names = ["Shield", "MagicMissile"]
        learned = self.change(self.base, "add", key, names=names, prepare=0)
        self.assertEqual(self.row(learned)["prepared"], [])
        prepared = self.change(learned, "prepare", key, names=names)
        self.assertEqual(self.row(prepared)["prepared"], names)
        self.assertEqual(
            self.change(prepared, "unprepare", key, names=names).data, learned.data
        )
        forgotten = self.change(prepared, "forget", key, names=names)
        row = self.row(forgotten)
        self.assertCountEqual(row["scribed"], names)
        self.assertEqual(row["known"] + row["prepared"], [])
        cleared = self.change(forgotten, "forget", key, names=names, erase=True)
        self.assertEqual(self.row(cleared)["scribed"], [])
        self.assertEqual(magic.state(cleared, 0)["books"][0]["pages"], 100)

    def test_whole_list_does_not_invent_known_spells(self):
        key = "CastSpellCleric"
        save = self.change(
            self.base,
            "add",
            key,
            names=["Bless", "Guidance", "ShieldOfFaith"],
            prepare=1,
        )
        row = self.row(save)
        self.assertEqual(row["cantrips"], ["Guidance"])
        self.assertEqual(row["prepared"], ["Bless"])
        self.assertEqual(row["known"] + row["scribed"], [])
        save = self.change(save, "prepare", key, names=["ShieldOfFaith"])
        self.assertEqual(self.row(save)["prepared"], ["Bless", "ShieldOfFaith"])

    def test_pact_spell_and_arcanum_usage(self):
        key = "CastSpellWarlock"
        save = self.change(
            self.base,
            "add",
            key,
            names=["EldritchBlast", "ExpeditiousRetreat", "Eyebite"],
        )
        for field, circle in [("UsedSpellsSlots", 1), ("UsedMysticArcanum", 6)]:
            path = a.repertoires(save, 0)[0]
            start, _, end = child(save.data, *path[-1][2:4], field)
            entry = block(
                field, header_integer("Count", 1), struct.pack("<ii", circle, 1)
            )
            save = a.splice(save, path, start, end, entry)
        row = self.row(save)
        self.assertEqual(row["known"], ["ExpeditiousRetreat"])
        self.assertEqual(row["extras"]["MysticArcanum"], ["Eyebite"])
        save = self.change(save, "arcanum", key, scope="native")
        self.assertIn("GravitySlam", self.row(save)["extras"]["MysticArcanum"])
        save = self.change(save, "forget", key, names=["Eyebite", "EldritchBlast"])
        row = self.row(save)
        self.assertNotIn("Eyebite", row["extras"]["MysticArcanum"])
        self.assertEqual(row["spent"], {"1": 1})
        self.assertEqual(row["arcanumSpent"], {"6": 1})

    def test_forecast_requires_exact_choices_without_changing_level(self):
        key = "CastSpellWarlock"
        save = self.change(self.base, "grant", key)
        plan = self.row(save)["next"]
        self.assertEqual((plan["level"], plan["cantrips"], plan["spells"]), (2, 2, 3))
        names = plan["cantripOptions"][:2] + plan["options"][:3]
        with self.assertRaises(ValueError):
            self.change(save, "advance", key, names=names[:-1])
        updated = self.change(save, "advance", key, names=names)
        row = self.row(updated)
        self.assertEqual(row["level"], 1)
        self.assertEqual(updated.heroes[0]["attrs"]["Experience"]["value"], 0)
        self.assertEqual((row["next"]["cantrips"], row["next"]["spells"]), (0, 0))

    def test_non_editor_origin_and_stale_selections_are_protected(self):
        key = "CastSpellShadowcaster"
        save = self.change(self.base, "grant", key)
        # Reclassify the source in the artificial fixture as a non-editor feature.
        path = a.hero_path(save, 0)
        start, _, end = child(save.data, *path[-1][2:4], "Tag2")
        save = a.splice(save, path, start, end, scalar("Tag2", "03ClassRogue01"))
        updated = self.change(save, "add", key, names=["FireBolt"])
        row = self.row(updated)
        self.assertEqual(row["source"], "native")
        self.assertFalse(row["removable"])
        self.assertTrue(row["reason"])
        with self.assertRaises(ValueError):
            self.change(updated, "remove", key)
        mixed = self.change(updated, "grant", "CastSpellBard")
        self.assertTrue(
            any("Cast Spell" in line for line in magic.state(mixed, 0)["warnings"])
        )
        with self.assertRaises(ValueError):
            self.change(mixed, "remove", "CastSpellBard", rep=0)
        self.assertEqual(
            self.change(mixed, "remove", "CastSpellBard").data, updated.data
        )

    def test_racial_templates_and_spell_removal(self):
        save = self.change(
            self.base, "racial", "", names=["Light", "ExpeditiousRetreat"]
        )
        racial = magic.state(save, 0)["repertoires"]
        self.assertEqual([row["race"] for row in racial], ["ElfHigh", "Tiefling"])
        self.assertFalse(any(row["removable"] for row in racial))
        save = self.change(save, "add", "CastSpellElfHigh", rep=0, names=["FireBolt"])
        self.assertEqual(
            magic.state(save, 0)["repertoires"][0]["cantrips"], ["Light", "FireBolt"]
        )
        save = self.change(
            save, "forget", "CastSpellElfHigh", names=["Light", "FireBolt"]
        )
        self.assertEqual(self.row(save)["known"], ["ExpeditiousRetreat"])

    def test_bad_actions_keep_original_bytes(self):
        for op, params in [
            ("unrecognized", {}),
            ("add", {"names": ["FireBolt", "NoSuchSpell"]}),
            ("add", {"names": ["FireBolt"], "host": "Wizard"}),
            ("add", {"names": ["Shield"], "prepare": True}),
            ("grant", {"rep": -1}),
            ("batch", {"scope": "supplement/Unknown/Unknown"}),
            ("arcanum", {"names": ["FireBolt"]}),
            ("remove", {}),
        ]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.change(self.base, op, "CastSpellWarlock", **params)
        self.assertEqual(self.base.raw, make_save())
        self.assertEqual(self.base.data, Save(make_save()).data)
