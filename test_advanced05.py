import os

os.environ["SOLASTA_LANG"] = "pt"
import unittest
from unittest import mock
from types import SimpleNamespace
import advanced05 as a
import advanced_ui05 as ui
from editor_core import Save, FormatError
from create_item import options, add, catalog
from test_support import path_argument

ROOT = path_argument(required=True)


class V05(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ROOT if ROOT.is_file() else ROOT / "Save - 001.sav"
        cls.s = Save(cls.p.read_bytes())
        cls.defs = catalog(cls.s.data)

    def test_catalog_all(self):
        self.assertEqual(set(options(self.s, expanded=True, full=True)), set(self.defs))

    def test_catalog_samples(self):
        for name in (
            "LoadedDice",
            "PotionOfFlying",
            "CraftingManualScrollOfFireball",
            "Ingredient_AbyssMoss",
            "BeltOfGiantFire",
        ):
            g = next(g for g, n in self.defs.items() if n == name)
            r, new, slot = add(self.s, 0, g, expanded=True, full=True)
            s = Save(r)
            self.assertTrue(
                any(
                    x["guid"] == new and x["definition"] == g
                    for x in s.heroes[0]["items"]
                )
            )
            self.assertEqual(s.coin_values, self.s.coin_values)

    def test_reputation(self):
        s = a.reputation(self.s, "Arcaneum", 100)
        self.assertEqual(a.factions(s)["Arcaneum"][0], 100)
        self.assertEqual(
            a.factions(s)["Antiquarians"][0], a.factions(self.s)["Antiquarians"][0]
        )

    def test_xp(self):
        s = a.level(self.s, 0, 4)
        self.assertEqual(s.heroes[0]["attrs"]["Experience"]["value"], 2700)
        self.assertEqual(s.heroes[0]["level"], 2)

    def test_skill(self):
        n, g = next(
            (n, g)
            for n, g in a.skill_defs(self.s).items()
            if n not in a.skills(self.s, 0)
        )
        r = a.add_skill(self.s, 0, n, g)
        self.assertEqual(a.skills(r, 0)[n], g)

    def test_feat_serialization_only(self):
        # Artificial test fixture: verifies encoding only, not an actual game definition.
        r = a.add_feat(self.s, 0, "SyntheticTestFeat", "1" * 32)
        self.assertEqual(a.feats(r, 0), {"SyntheticTestFeat": "1" * 32})
        self.assertEqual(a.feats(r, 1), {})

    def test_permanent_feat_catalog(self):
        catalog = a.feat_catalog()
        self.assertEqual(len(catalog), 48)
        self.assertEqual(a._FEAT_CATALOG_DATA["source"]["game_version_tag"], "1.5.46.4")
        self.assertEqual(len(a._FEAT_CATALOG_DATA["feature_graph"]), 77)
        self.assertEqual(
            catalog["FlawlessConcentration"],
            "cddda37251734b744a8141ff490f98c0",
        )
        self.assertEqual(
            catalog["RaiseShield"],
            "edc520c65fd669d4b9ccdcfae142118d",
        )
        self.assertEqual(
            catalog["Robust"],
            "a99eb54f255f7e64386e15da1a401d9c",
        )

    def test_feat_dependency_graph_uses_supported_game_features(self):
        graph = a._FEAT_CATALOG_DATA["feature_graph"].values()
        types = {node["type"] for node in graph}
        self.assertNotIn("FeatureDefinitionPointPool", types)
        self.assertNotIn("FeatureDefinitionCastSpell", types)
        self.assertNotIn("FeatureDefinitionBonusCantrips", types)
        self.assertNotIn("FeatureDefinitionAutoPreparedSpells", types)
        self.assertNotIn("FeatureDefinitionFeatureSet", types)

        powers = [
            power
            for feat in a._FEAT_CATALOG_DATA["feats"].values()
            for power in feat["powers"]
        ]
        self.assertEqual(len(powers), 6)
        self.assertTrue(all(power["uses_determination"] == "Fixed" for power in powers))
        self.assertTrue(all(power["fixed_uses_per_recharge"] == 1 for power in powers))
        self.assertEqual(
            {
                dependency["type"]
                for feat in a._FEAT_CATALOG_DATA["feats"].values()
                for dependency in feat["dependencies"]
            },
            {"ConditionDefinition", "ToolTypeDefinition"},
        )

    def test_raise_shield_add_remove_includes_usable_power(self):
        name, guid = "RaiseShield", a.FEAT_DEFINITIONS["RaiseShield"]["guid"]
        power, power_guid = a.FEAT_DEFINITIONS["RaiseShield"]["powers"][0]
        before = [(p, g) for p, g, _, _ in a._usable_power_definitions(self.s, 0)[1]]
        added = a.add_feat(self.s, 0, name, guid)
        self.assertEqual(a.feats(added, 0)[name], guid)
        after = [(p, g) for p, g, _, _ in a._usable_power_definitions(added, 0)[1]]
        self.assertEqual(after.count((power, power_guid)), 1)
        self.assertEqual(
            [pair for pair in after if pair != (power, power_guid)],
            [pair for pair in before if pair != (power, power_guid)],
        )
        self.assertEqual(a.add_feat(added, 0, name, guid).raw, added.raw)

        removed = a.remove_feat(added, 0, name, guid)
        self.assertNotIn(name, a.feats(removed, 0))
        self.assertNotIn(
            power,
            [p for p, _, _, _ in a._usable_power_definitions(removed, 0)[1]],
        )
        remaining = [
            (p, g) for p, g, _, _ in a._usable_power_definitions(removed, 0)[1]
        ]
        self.assertEqual(
            remaining,
            [pair for pair in before if pair != (power, power_guid)],
        )
        self.assertEqual(a.remove_feat(removed, 0, name, guid).raw, removed.raw)

    def test_reaction_feat_add_remove_and_preserve_class_power_origin(self):
        name = "BlessingOfTheElements"
        feat_guid = a.FEAT_DEFINITIONS[name]["guid"]
        power, power_guid = a.FEAT_DEFINITIONS[name]["powers"][0]
        seed = a._add_usable_power(self.s, 0, power, power_guid)
        powers_path = a._usable_power_path(seed, 0)
        item = None
        for entry in a.children(seed.data, *powers_path[-1][2:4]):
            if entry[0] != "UsablePowersItem":
                continue
            definition = a.child(seed.data, entry[2], entry[3], "PowerDefinition")
            if a.scalar_str(seed.data, *definition) == power:
                item = entry
                break
        self.assertIsNotNone(item)
        item_path = (*powers_path, item)
        origin_path = a.child(seed.data, item[2], item[3], "OriginClass")
        seed = a.splice(
            seed,
            item_path,
            origin_path[0],
            origin_path[2],
            a.scalar("OriginClass", "Rogue"),
        )
        self.assertTrue(a._usable_power_has_nonfeat_origin(seed, 0, power, power_guid))

        added = a.add_feat(seed, 0, name, feat_guid)
        self.assertEqual(a.feats(added, 0)[name], feat_guid)
        self.assertEqual(
            sum(
                entry[0] == power for entry in a._usable_power_definitions(added, 0)[1]
            ),
            1,
        )
        removed = a.remove_feat(added, 0, name, feat_guid)
        self.assertIn(
            (power, power_guid),
            [
                (entry[0], entry[1])
                for entry in a._usable_power_definitions(removed, 0)[1]
            ],
        )
        self.assertTrue(
            a._usable_power_has_nonfeat_origin(removed, 0, power, power_guid)
        )

    def test_replace_flawless_concentration_with_raise_shield(self):
        old_name = "FlawlessConcentration"
        old_guid = a.FEAT_DEFINITIONS[old_name]["guid"]
        new_name = "RaiseShield"
        new_guid = a.FEAT_DEFINITIONS[new_name]["guid"]
        with mock.patch.object(a, "repertoires", return_value=[object()]):
            seed = a.add_feat(self.s, 0, old_name, old_guid)
        replaced = a.replace_feat(seed, 0, old_name, old_guid, new_name, new_guid)
        self.assertNotIn(old_name, a.feats(replaced, 0))
        self.assertEqual(a.feats(replaced, 0), {new_name: new_guid})
        powers = [(p, g) for p, g, _, _ in a._usable_power_definitions(replaced, 0)[1]]
        for power in a.FEAT_DEFINITIONS[new_name]["powers"]:
            self.assertIn(power, powers)

    def test_original_feat_prerequisites_are_informational_only(self):
        name = "FlawlessConcentration"
        guid = a.FEAT_DEFINITIONS[name]["guid"]
        self.assertFalse(a.repertoires(self.s, 0))
        self.assertTrue(
            a.validate_feat_prerequisites(self.s, 0, name)["must_cast_spells"]
        )
        added = a.add_feat(self.s, 0, name, guid)
        self.assertEqual(a.feats(added, 0)[name], guid)

        strength_feat = "ForestallingStrength"
        self.assertEqual(self.s.heroes[0]["attrs"]["Strength"]["value"], 12)
        self.assertEqual(
            a.validate_feat_prerequisites(self.s, 0, strength_feat)[
                "minimal_ability_score"
            ],
            {"name": "Strength", "value": 13},
        )
        added = a.add_feat(
            self.s, 0, strength_feat, a.FEAT_DEFINITIONS[strength_feat]["guid"]
        )
        self.assertEqual(
            a.feats(added, 0)[strength_feat],
            a.FEAT_DEFINITIONS[strength_feat]["guid"],
        )

        armor_feat = "MightOfTheIronLegion"
        self.assertEqual(
            a.validate_feat_prerequisites(self.s, 0, armor_feat)["armor_proficiency"],
            {"category": "MediumArmorCategory"},
        )
        added = a.add_feat(
            self.s, 0, armor_feat, a.FEAT_DEFINITIONS[armor_feat]["guid"]
        )
        self.assertEqual(
            a.feats(added, 0)[armor_feat],
            a.FEAT_DEFINITIONS[armor_feat]["guid"],
        )

        race_feat = "FocusedSleeper"
        brek = a.hero_path(self.s, 2)
        race_definition = a.child(self.s.data, *brek[-1][2:4], "RaceDefinition")
        self.assertEqual(
            a.scalar_str(self.s.data, *race_definition),
            "HalfOrc",
        )
        self.assertNotIn(
            "HalfOrc",
            a.validate_feat_prerequisites(self.s, 2, race_feat)["compatible_races"],
        )
        added = a.add_feat(self.s, 2, race_feat, a.FEAT_DEFINITIONS[race_feat]["guid"])
        self.assertEqual(
            a.feats(added, 2)[race_feat],
            a.FEAT_DEFINITIONS[race_feat]["guid"],
        )

    def test_multiple_and_all_feat_operations(self):
        selected = (
            ("Robust", a.FEAT_DEFINITIONS["Robust"]["guid"]),
            (
                "BlessingOfTheElements",
                a.FEAT_DEFINITIONS["BlessingOfTheElements"]["guid"],
            ),
            ("ArcaneAppraiser", a.FEAT_DEFINITIONS["ArcaneAppraiser"]["guid"]),
        )
        batch = a.add_feats(self.s, 0, selected)
        self.assertEqual(
            {name for name, _ in selected}.intersection(a.feats(batch, 0)),
            {name for name, _ in selected},
        )
        batch_removed = a.remove_feats(batch, 0, [name for name, _ in selected])
        self.assertFalse(
            {name for name, _ in selected}.intersection(a.feats(batch_removed, 0))
        )

        before = [(p, g) for p, g, _, _ in a._usable_power_definitions(self.s, 0)[1]]
        all_added = a.add_all_feats(self.s, 0)
        self.assertEqual(set(a.feat_catalog()), set(a.feats(all_added, 0)))
        after = [(p, g) for p, g, _, _ in a._usable_power_definitions(all_added, 0)[1]]
        for feat in a.FEAT_DEFINITIONS.values():
            for power in feat["powers"]:
                self.assertEqual(after.count(power), before.count(power) + 1)
        all_removed = a.remove_all_feats(all_added, 0)
        self.assertFalse(a.feats(all_removed, 0))
        self.assertEqual(
            [(p, g) for p, g, _, _ in a._usable_power_definitions(all_removed, 0)[1]],
            before,
        )

    def test_feat_ui_bulk_and_multiselect_queue(self):
        panel = ui.AdvancedPanel.__new__(ui.AdvancedPanel)
        panel.app = SimpleNamespace(s=self.s)
        panel.hero = SimpleNamespace(current=lambda: 0)
        panel.donors = []
        panel.queue = []
        panel.defs = ui.AdvancedPanel.defs.__get__(panel)
        panel.enqueue = lambda fn, args, desc: panel.queue.append((fn, args, desc))
        panel.bulk_feats(False)
        self.assertEqual(panel.queue[-1][0], a.add_feats)
        self.assertEqual(
            {name for name, _ in panel.queue[-1][1][1]},
            set(a.feat_catalog()) - set(a.feats(self.s, 0)),
        )

        panel.choose = lambda title, choices: 0
        selected = [
            ("Robust", a.FEAT_DEFINITIONS["Robust"]["guid"]),
            ("ArcaneAppraiser", a.FEAT_DEFINITIONS["ArcaneAppraiser"]["guid"]),
        ]
        ui.AdvancedPanel.perform_feats_selected(panel, selected)
        self.assertEqual(panel.queue[-1][0], a.add_feats)
        self.assertEqual(set(panel.queue[-1][1][1]), set(selected))

        trained = a.add_feats(self.s, 0, selected)
        panel.app.s = trained
        panel.choose = lambda title, choices: 1
        ui.AdvancedPanel.perform_feats_selected(panel, selected)
        self.assertEqual(panel.queue[-1][0], a.remove_feats)
        self.assertEqual(set(panel.queue[-1][1][1]), {name for name, _ in selected})

    def test_prof(self):
        r = self.s
        for n in ("ProficiencyPaladinArmor", "ProficiencyPaladinWeapon"):
            g = a.prof_defs(self.s)[n]
            r = a.add_prof(r, 2, n, g)
            self.assertEqual(a.features(r, 2)[n], g)

    def test_armor_and_weapon_proficiency_categories_are_separate(self):
        armor = a.armor_prof_defs(self.s)
        weapons = a.weapon_prof_defs(self.s)
        self.assertIn("ProficiencyPaladinArmor", armor)
        self.assertIn("ProficiencyPaladinWeapon", weapons)
        self.assertNotIn("ProficiencyPaladinArmor", weapons)
        r = a.add_armor_category_prof(
            self.s,
            2,
            "ProficiencyPaladinArmor",
            armor["ProficiencyPaladinArmor"],
        )
        self.assertEqual(
            a.features(r, 2)["ProficiencyPaladinArmor"],
            armor["ProficiencyPaladinArmor"],
        )

    def test_spell(self):
        r = a.add_spell(
            self.s,
            0,
            0,
            "KnownCantripsCount",
            "FireBolt",
            a.spell_defs(self.s)["FireBolt"][0],
        )
        self.assertIn(
            "FireBolt",
            a.pairs(
                r, a.repertoires(r, 0)[0], "KnownCantripsCount", "SpellDefinition."
            )[0],
        )
        self.assertEqual(a.spell_defs(r)["FireBolt"], a.spell_defs(self.s)["FireBolt"])

    def test_removal(self):
        for area in ("Mochila", "Equipado"):
            item = next(t for t in self.s.heroes[0]["items"] if t["area"] == area)
            r = a.remove_item(self.s, 0, item["guid"])
            self.assertEqual(
                len(r.heroes[0]["items"]), len(self.s.heroes[0]["items"]) - 1
            )
            self.assertEqual(r.coin_values, self.s.coin_values)

    def test_attune(self):
        r = self.s
        items = [it for it in r.heroes[0]["items"] if a.attunement_eligible(r, 0, it)]
        self.assertTrue(items)
        for item in items:
            r = a.attune(r, 0, item["guid"])
            self.assertEqual(
                a.attuned_owner(r, 0, item["guid"]), self.s.heroes[0]["name"].split()[0]
            )
        r = a.attune(r, 0, item["guid"], False)
        self.assertEqual(a.attuned_owner(r, 0, item["guid"]), "")
        # v0.5.2 intentionally rejects mundane items (the historical test permitted them).
        bad = next(it for it in r.heroes[0]["items"] if it["name"] == "Backpack")
        with self.assertRaises(FormatError):
            a.attune(r, 0, bad["guid"], True)

    def test_quest(self):
        n = "Caer_Lem_Quest"
        r = a.quest_status(self.s, n, "Completed")
        self.assertEqual(a.quests(r)[n][0], "Completed")
        step = next(iter(a.outcomes(r, n)))
        r = a.quest_outcome(r, n, step, 3)
        self.assertEqual(a.outcomes(r, n)[step][0], 3)

    def test_original(self):
        self.assertEqual(self.p.read_bytes(), self.s.raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
