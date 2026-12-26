"""Public tests: no game save required."""

import unittest
import i18n
import catalog_ui
import advanced_rules052 as rules


class LocalizationTests(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("en")

    def test_languages(self):
        i18n.set_language("pt")
        self.assertEqual(i18n.tr("Personagens"), "Personagens")
        i18n.set_language("en")
        self.assertEqual(i18n.tr("Personagens"), "Characters")

    def test_internal_ids_unchanged(self):
        for lang in ("en", "pt"):
            i18n.set_language(lang)
            self.assertEqual(
                i18n.tr("ProficiencyPaladinArmor"), "ProficiencyPaladinArmor"
            )
            self.assertEqual(i18n.tr("ab" * 16), "ab" * 16)

    def test_catalog_search(self):
        for lang in ("en", "pt"):
            i18n.set_language(lang)
            self.assertTrue(catalog_ui.matches("Longsword+2", "espada longa", "Armas"))
            self.assertTrue(catalog_ui.matches("Longsword+2", "longsword", "Armas"))
            self.assertTrue(catalog_ui.matches("Spellbook", "grimorio", "Todas"))
            self.assertTrue(catalog_ui.matches("Spellbook", "spellbook", "Todas"))
            self.assertFalse(
                catalog_ui.matches("Longsword+2", "longsword", "Ingredientes")
            )

    def test_english_labels(self):
        i18n.set_language("en")
        self.assertEqual(catalog_ui.label("Longsword+2"), "Longsword +2")
        self.assertEqual(rules.spell_label("MagicMissile"), "Magic Missile")

    def test_pt_labels(self):
        i18n.set_language("pt")
        self.assertEqual(catalog_ui.label("Longsword+2"), "Espada longa +2")
        self.assertEqual(rules.spell_label("MagicMissile"), "Mísseis mágicos")

    def test_risks(self):
        for lang, word in [("en", "delayed"), ("pt", "adiante")]:
            i18n.set_language(lang)
            self.assertIn(word, i18n.risk_warning())
            warnings = [i18n.feature_warning(i) for i in range(11)]
            self.assertTrue(all(warnings))
            self.assertIn("subclasse" if lang == "pt" else "subclass", warnings[10])

    def test_spellbook_label(self):
        for lang, expected in (
            ("pt", "Exp: grimório vazio"),
            ("en", "Experimental: empty spellbook"),
        ):
            i18n.set_language(lang)
            self.assertEqual(i18n.tr("Exp: grimório vazio"), expected)

    def test_racial_warning(self):
        for lang, word in (("en", "racial"), ("pt", "raciais")):
            i18n.set_language(lang)
            self.assertIn(word, i18n.feature_warning(8))

    def test_attunement_policy_unchanged(self):
        for lang in ("en", "pt"):
            i18n.set_language(lang)
            self.assertFalse(rules.compatible("Food_Ration"))
            self.assertFalse(rules.compatible("Backpack"))
            self.assertTrue(rules.compatible("RingRegeneration"))

    def test_quest_policy_unchanged(self):
        for lang in ("en", "pt"):
            i18n.set_language(lang)
            self.assertEqual(
                rules.quest_kind("ConjurationForestCompatibilityScenario"),
                "Compatibilidade interna",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
