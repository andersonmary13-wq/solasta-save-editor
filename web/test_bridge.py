"""Browser editor regressions using only the in-memory synthetic v12 fixture."""

import json
import unittest

import advanced05 as advanced
import bridge
from editor_core import FormatError, Save, rename_descriptor
from sample import make_save
from session import dispatch


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.raw = make_save()
        bridge.labels("en")
        self.before = bridge.load(self.raw)

    def change(self, kind, **values):
        return bridge.apply({"type": kind, **values})

    def hero(self, kind, **values):
        return self.change(kind, **values)["heroes"][0]

    def reject(self, kind, **values):
        before = bridge.state()
        with self.assertRaises(FormatError):
            self.change(kind, **values)
        self.assertEqual(bridge.state(), before)

    def test_catalogs_are_serializable_and_language_independent(self):
        catalog = bridge.catalogs()
        self.assertEqual(json.loads(json.dumps(catalog)), catalog)
        self.assertEqual(catalog["xp"][16], 195000)
        self.assertIn("CastSpellWarlock", catalog["magic"]["profiles"])
        self.assertIn("Shield", catalog["magic"]["spells"])
        self.assertTrue(set(catalog["racial_bulk"]) <= set(catalog["racial"]))
        en, pt = bridge.labels("en"), bridge.labels("pt")
        self.assertEqual(en.keys(), pt.keys())
        self.assertEqual(en["Language_SpyCode"]["name"], "Spy Code")
        self.assertEqual(pt["Language_SpyCode"]["name"], "Código de espiões")
        self.assertNotEqual(
            en["Ambidextrous"]["description"], pt["Ambidextrous"]["description"]
        )
        self.assertEqual(catalog, bridge.catalogs())
        self.assertEqual(bridge.state(), self.before)

    def test_abilities_and_limits_are_distinct(self):
        self.reject("abilities", values={"Strength": 21})
        self.reject("abilities", values={"Strength": 31}, advanced=True, cap40=True)
        self.reject("abilities", values={"HitPoints": 500})
        self.reject("abilities", values={"Strength": True})
        hero = self.hero("abilities", values={"Strength": 30}, advanced=True)
        self.assertEqual(hero["limits"]["Strength"], 30)
        hero = self.hero("abilities", values={"Strength": 30}, cap40=True)
        self.assertEqual(hero["abilities"]["Strength"], 30)
        self.assertEqual(hero["limits"]["Strength"], 40)
        self.assertEqual(hero["limits"]["Dexterity"], 20)
        hero = self.hero("abilities", values={"Strength": 12})
        self.assertEqual(hero["limits"]["Strength"], 40)

    def test_healing_and_target_level(self):
        self.assertEqual(self.before["heroes"][0]["hp"], 7)
        hero = self.hero("heal")
        self.assertEqual(hero["hp"], hero["max_hp"])
        self.assertEqual(hero["level_cap"], 16)
        hero = self.hero("xp", level=16)
        self.assertEqual((hero["level"], hero["xp"]), (1, 195000))
        self.assertEqual(self.hero("xp", value=800)["xp"], 800)
        self.reject("xp", level=17)
        self.reject("xp", value=195001)
        self.reject("xp", level=5, value=100)
        self.reject("heal", hero=-1)

    def test_treasury_undo_and_reset(self):
        self.assertEqual(self.before["coins"], [1, 2, 0, 3, 4])
        changed = self.change("coins", values={"0": 0, "1": 1000000, "3": 42, "4": 90})
        self.assertEqual(changed["coins"], [0, 1000000, 0, 42, 90])
        self.reject("coins", values={"0": 10, "2": 10})
        self.reject("coins", values={"4": 1000001})
        self.reject("coins", values={"3": -1})
        self.assertEqual(self.change("coins", values={"3": 42}), changed)
        self.assertEqual(self.change("heal")["undo"], 2)
        self.assertEqual(bridge.undo(), changed)
        self.assertEqual(bridge.reset(), self.before)
        self.assertEqual(bridge.undo(), self.before)

    def test_browser_errors_follow_the_session_language(self):
        for lang, filename, spell in (
            ("pt", "sem a extensão", "Escolha uma lista"),
            ("en", "without .sav", "Select a spell list"),
        ):
            bridge.labels(lang)
            with self.assertRaisesRegex(FormatError, filename):
                bridge.export("Copy.sav")
            with self.assertRaisesRegex(FormatError, spell):
                self.change("magic", feature="CastSpellWizard", op="batch", scope=2)
            self.assertEqual(bridge.state(), self.before)

    def test_export_is_independent_and_invalid_load_is_atomic(self):
        changed = self.change("heal")
        for name in ("", "../file", "CON", "test.sav", "é" * 64):
            with self.subTest(name=name), self.assertRaises(FormatError):
                bridge.export(name)
        with self.assertRaises(FormatError):
            bridge.load(b"invalid")
        self.assertEqual(bridge.state(), changed)
        first = Save(bridge.export("Save"))
        second = Save(bridge.export("É" * 63 + "x"))
        self.assertEqual(second.data, rename_descriptor(first.data, second.name))
        self.assertEqual(first.heroes[0]["hp"], 10)
        self.assertEqual(bridge.state(), changed)
        self.assertEqual(bridge.undo(), self.before)
        self.assertEqual(Save(bridge.export("Sample")).data, Save(self.raw).data)

    def test_feature_batches(self):
        cases = {
            "feats": ["ArmorMaster", "Ambidextrous", "BurningTouch"],
            "skills": ["Religion", "Athletics"],
            "languages": ["Language_Common", "Language_Elvish"],
            "racial": ["MoveModeMove6", "SenseNormalVision"],
            "proficiencies": ["ProficiencyFighterArmor", "ProficiencyFighterWeapon"],
        }
        for kind, names in cases.items():
            with self.subTest(kind=kind):
                bridge.reset()
                self.reject(kind, names=names + ["UnknownDefinition"])
                hero = self.hero(kind, names=names + names)
                self.assertEqual(hero[kind], sorted(names))
                self.assertEqual(bridge.state()["undo"], 1)
                self.assertEqual(self.hero(kind, names=names, remove=True)[kind], [])
                self.assertEqual(bridge.undo()["heroes"][0], hero)

    def test_proficiency_removal_respects_racial_origin(self):
        racial = "ProficiencyElfWeaponTraining"
        grant = "ProficiencyFighterArmor"
        self.change("racial", names=[racial])
        both = self.hero("proficiencies", names=[racial, grant])
        self.assertEqual(both["editor_proficiencies"], [grant])
        remaining = self.hero("proficiencies", names=[racial, grant], remove=True)
        self.assertEqual(remaining["proficiencies"], [racial])
        self.assertEqual(remaining["editor_proficiencies"], [])

    def test_internal_factions_and_quests_are_protected(self):
        state = bridge.load(make_save(world=True))
        self.assertEqual(state["factions"], {"Antiquarians": 12})
        self.assertEqual(state["quests"], {"Example_Quest": "Active"})
        self.reject("reputation", name="Internal", value=100)
        self.reject("reputation", name="Antiquarians", value=101)
        self.reject("quest", name="Tutorial_Quest", status="Completed")
        self.reject("quest", name="Example_Quest", status="Unknown")
        self.change("reputation", name="Antiquarians", value=-100)
        self.change("quest", name="Example_Quest", status="Completed")
        result = Save(bridge.export("World"))
        self.assertEqual(advanced.factions(result)["Antiquarians"][0], -100)
        self.assertEqual(advanced.factions(result)["Internal"][0], 7)
        self.assertEqual(advanced.quests(result)["Example_Quest"][0], "Completed")
        self.assertEqual(advanced.quests(result)["Tutorial_Quest"][0], "Active")

    def test_add_and_remove_item(self):
        book = self.hero("add_item", name="Spellbook")["items"][0]
        self.assertEqual(book["area"], "Backpack")
        self.assertIsInstance(book["guid"], str)
        self.reject("remove_item", guid=int(book["guid"]))
        self.reject("remove_item", guid="0")
        self.reject("attune", guid=book["guid"], enable=True)
        self.reject("quantity", guid=book["guid"], value=2)
        self.assertEqual(self.hero("remove_item", guid=book["guid"])["items"], [])
        self.assertEqual(bridge.undo()["heroes"][0]["items"], [book])

    def test_quantity_and_attunement(self):
        items = bridge.load(make_save(items=True))["heroes"][0]["items"]
        arrow, cloak = items
        self.assertEqual((arrow["qty"], arrow["max"]), (5, 20))
        self.assertTrue(arrow["editable"])
        self.assertTrue(cloak["attunable"])
        self.reject("quantity", guid=arrow["guid"], value=21)
        self.reject("quantity", guid=arrow["guid"], value=0)
        self.hero("quantity", guid=arrow["guid"], value=12)
        changed = self.hero("attune", guid=cloak["guid"], enable=True)["items"]
        self.assertEqual(changed[0]["qty"], 12)
        self.assertTrue(changed[1]["attuned"])
        self.assertEqual(changed[1]["owner"], "Sample")
        cleared = self.hero("attune", guid=cloak["guid"], enable=False)["items"]
        self.assertEqual(cleared[1], cloak)

    def test_spell_grant_round_trip(self):
        action = {"feature": "CastSpellWarlock", "host": "Rogue"}
        hero = self.hero(
            "magic", op="add", names=["EldritchBlast", "ExpeditiousRetreat"], **action
        )
        self.assertEqual(hero["classes"], ["Rogue"])
        rep = hero["magic"]["repertoires"][0]
        self.assertEqual(rep["cantrips"], ["EldritchBlast"])
        self.assertEqual(rep["known"], ["ExpeditiousRetreat"])
        self.assertEqual(rep["slots"][0], 1)
        self.assertTrue(rep["removable"])
        reloaded = bridge.load(bridge.export("Casting"))
        self.assertEqual(reloaded["heroes"][0], hero)
        self.assertFalse(reloaded["dirty"])
        self.assertEqual(
            self.hero("magic", op="remove", **action)["magic"]["repertoires"], []
        )
        self.assertEqual(bridge.undo(), reloaded)


class WorkerTests(unittest.TestCase):
    def request(self, key, method, raw=None, **options):
        message = json.dumps({"id": key, "method": method, **options})
        response = dispatch(message, raw)
        return response if method in ("export", "checkpoint") else json.loads(response)

    def test_worker_recovery(self):
        self.addCleanup(self.request, "r", "close")
        raw = make_save()
        original = self.request("r", "open", raw, language="en")["state"]
        self.request("r", "apply", value={"type": "coins", "values": {"1": 1357}})
        checkpoint = self.request("r", "checkpoint")
        self.request("r", "close")
        self.request("r", "open", raw, language="en")
        recovered = self.request("r", "restore", checkpoint)
        self.assertEqual(recovered["coins"][1], 1357)
        self.assertTrue(recovered["dirty"])
        self.assertFalse(recovered["undo"])
        self.assertEqual(self.request("r", "reset"), original)

    def test_session_isolation(self):
        raw = make_save()
        for key, lang in (("a", "pt"), ("b", "en")):
            self.addCleanup(self.request, key, "close")
            self.request(key, "open", raw, language=lang)
        self.request("a", "apply", value={"type": "coins", "values": {"1": 55}})
        self.request("b", "apply", value={"type": "heal"})
        for key, gold, hp in (("a", 55, 7), ("b", 2, 10)):
            result = Save(self.request(key, "export", value="Download"))
            self.assertEqual(result.coin_values[1], gold)
            self.assertEqual(result.heroes[0]["hp"], hp)
        for key, word in (("a", "Nome reservado"), ("b", "Windows reserved")):
            with self.assertRaisesRegex(FormatError, word):
                self.request(key, "export", value="CON")
        self.assertFalse(self.request("a", "undo")["dirty"])
        self.assertTrue(self.request("b", "state")["dirty"])
        self.request("a", "close")
        self.assertFalse(self.request("b", "reset")["dirty"])


if __name__ == "__main__":
    unittest.main()
