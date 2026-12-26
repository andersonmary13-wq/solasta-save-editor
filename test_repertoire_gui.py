"""Exercise the integrated controls and actual .sav + backup round trips."""

from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

import advanced05 as a
from advanced_rules052 import spell_label
from editor import App
from editor_core import Save
import i18n
from mystic_arcanum import extra_spells
import racial_features as rf
from test_support import path_argument
import wizard_spellbook as wb

BASE = path_argument()


@unittest.skipUnless(BASE, "Clean level-one laboratory required")
class RepertoireGui(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.LANG)
        i18n.set_language("pt")
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.directory = Path(stack.enter_context(TemporaryDirectory()))
        self.info = stack.enter_context(patch("editor.messagebox.showinfo"))
        self.error = stack.enter_context(patch("editor.messagebox.showerror"))
        self.confirm = stack.enter_context(
            patch("editor.messagebox.askyesno", return_value=True)
        )
        self.failures = []
        self.root.report_callback_exception = lambda _, e, tb: self.failures.append(e)
        self.app = App(self.root)
        self.app.open(BASE)
        self.panel = self.app.extra
        self.root.update()

    def tearDown(self):
        self.error.assert_not_called()
        self.assertEqual(self.failures, [])

    def select(self, name, hero=0, kind=10):
        x = self.panel
        x.hero.current(hero)
        x.kind.current(kind)
        x.query.set(name)
        (rid,) = [rid for rid, row in x.rows.items() if row[0] == name]
        x.tree.selection_set(rid)

    def action(self, label, *answers):
        x = self.panel
        bar = x.profile_actions if x.kind.current() == 10 else x.cantrip_actions
        self.assertEqual(bar.winfo_manager(), "pack")
        (btn,) = [b for b in bar.winfo_children() if b["text"] == label]
        order = iter(answers)

        def choose(_, choices):
            answer = next(order)
            return None if answer is None else choices.index(answer)

        with patch.object(x, "choose", side_effect=choose) as dialog:
            btn.invoke()
        self.assertEqual(self.failures, [])
        self.error.assert_not_called()
        self.assertEqual(dialog.call_count, len(answers))

    def export(self, file):
        before = self.app.src.read_bytes()
        self.confirm.reset_mock()
        dst = self.directory / (file + ".sav")
        with patch("editor.filedialog.asksaveasfilename", return_value=str(dst)):
            self.app.export()
        self.error.assert_not_called()
        self.assertEqual(self.app.src.read_bytes(), before)
        self.assertEqual(dst.with_suffix(".original.bak").read_bytes(), before)
        self.app.open(dst)
        self.panel = self.app.extra
        return Save(dst.read_bytes())

    def queue_pact(self):
        self.select("CastSpellWarlock")
        self.action("Conceder repertório")
        self.select("EldritchBlast", 0, 3)
        self.action("Adicionar truques selecionados")
        self.select("CastSpellWarlock")
        self.action(
            "Magias e lotes",
            "Adicionar magia individual",
            "1 | " + spell_label("ExpeditiousRetreat"),
        )

    def assert_pact(self, save, planned):
        self.assertEqual(
            a.repertoire_info(save, 0), [(0, "Rogue", "", "CastSpellWarlock")]
        )
        self.assertEqual(a.progression_classes(save, 0), {"Rogue"})
        (path,) = a.repertoires(save, 0)
        cantrips = {"EldritchBlast"}
        spells = {"ExpeditiousRetreat"}
        if planned:
            cantrips.add("ChillTouch")
            spells.update(("CharmPerson", "HellishRebuke"))
        for key, names in (
            ("KnownCantripsCount", cantrips),
            ("KnownSpellsCount", spells),
            ("PreparedSpellsCount", set()),
        ):
            actual, _, _, count = a.pairs(save, path, key, "SpellDefinition.")
            self.assertEqual(count, len(names))
            self.assertEqual(
                actual, {name: a.spell_definition(name)["guid"] for name in names}
            )
        self.assertFalse(extra_spells(save, 0, 0))

    def test_plan_queued_pact_round_trip_and_repeat(self):
        self.queue_pact()
        self.select("CastSpellWarlock")
        self.action(
            "Magias e lotes",
            "Antecipar escolhas do próximo nível",
            spell_label("ChillTouch"),
            "1 | " + spell_label("CharmPerson"),
            "1 | " + spell_label("HellishRebuke"),
        )
        pending = list(self.panel.queue)
        self.select("CastSpellWarlock")
        self.action("Magias e lotes", "Antecipar escolhas do próximo nível")
        self.assertEqual(self.panel.queue, pending)
        self.assert_pact(self.export("PactoPlanejado"), planned=True)
        self.assert_pact(self.app.s, planned=True)
        self.select("CastSpellWarlock")
        self.action("Magias e lotes", "Antecipar escolhas do próximo nível")
        self.assertFalse(self.panel.queue)

    def test_plan_saved_pact_in_english(self):
        self.queue_pact()
        self.assert_pact(self.export("InitialPact"), planned=False)
        self.app.lang_choice.current(0)
        self.app.switch_language()
        self.panel = self.app.extra
        self.select("CastSpellWarlock")
        self.action(
            "Spells and batches",
            "Plan next-level choices",
            spell_label("ChillTouch"),
            "1 | " + spell_label("CharmPerson"),
            "1 | " + spell_label("HellishRebuke"),
        )
        self.assert_pact(self.export("PlannedPact"), planned=True)
        self.assert_pact(self.app.s, planned=True)

    def test_plan_cancel_last_spell_leaves_no_partial_choices(self):
        self.queue_pact()
        pending = list(self.panel.queue)
        before = bytes(self.app.s.data)
        self.select("CastSpellWarlock")
        self.action(
            "Magias e lotes",
            "Antecipar escolhas do próximo nível",
            spell_label("ChillTouch"),
            "1 | " + spell_label("CharmPerson"),
            None,
        )
        self.assertEqual(self.panel.queue, pending)
        self.assertEqual(self.app.s.data, before)
        self.assert_pact(self.export("PactoCancelado"), planned=False)

    def test_plan_refuses_native_origin(self):
        before = bytes(self.app.s.data)
        self.select("CastSpellSorcerer", 3)
        self.info.reset_mock()
        self.action("Magias e lotes", "Antecipar escolhas do próximo nível")
        self.info.assert_called_once()
        self.assertFalse(self.panel.queue)
        self.assertEqual(self.app.s.data, before)

    def test_plan_refuses_origin_shared_with_native_or_queued_repertoire(self):
        self.select("CastSpellWarlock", 2)
        self.action("Conceder repertório")
        self.export("PactoDruida")
        self.queue_pact()
        self.select("CastSpellBard")
        self.action("Conceder repertório")
        pending = list(self.panel.queue)
        before = bytes(self.app.s.data)
        for hero in (2, 0):
            with self.subTest(hero=hero):
                self.select("CastSpellWarlock", hero)
                self.info.reset_mock()
                self.action("Magias e lotes", "Antecipar escolhas do próximo nível")
                self.info.assert_called_once()
                self.assertEqual(self.panel.queue, pending)
                self.assertEqual(self.app.s.data, before)

    def test_plan_does_not_recreate_pact_pending_removal(self):
        self.queue_pact()
        self.export("PactoAntesDaRemocao")
        self.select("CastSpellWarlock")
        self.action("Remover repertório do editor")
        pending = list(self.panel.queue)
        self.assertEqual(len(pending), 1)
        self.select("CastSpellWarlock")
        self.action("Magias e lotes", "Antecipar escolhas do próximo nível")
        self.assertEqual(self.panel.queue, pending)
        out = self.export("PactoRemovido")
        self.assertFalse(a.repertoire_info(out, 0))
        self.assertFalse(a.repertoire_info(self.app.s, 0))

    def test_warlock_on_native_druid_and_selective_removal(self):
        key = (2, "CastSpellWarlock", "Druid")
        original = self.app.s
        self.select(key[1], 2)
        self.action("Detalhes")
        self.assertIn("descanso curto", self.info.call_args.args[1])
        self.assertIn("Carisma", self.info.call_args.args[1])
        self.assertIn("Espaços básicos por círculo", self.info.call_args.args[1])
        self.action("Conceder repertório")
        self.select("EldritchBlast", 2, 3)
        self.action("Adicionar truques selecionados", "CastSpellWarlock / Druid")
        self.select(key[1], 2)
        self.action(
            "Magias e lotes",
            "Adicionar magia individual",
            "1 | " + spell_label("MagicMissile"),
        )
        self.select(key[1], 2)
        self.action(
            "Magias e lotes",
            "Mystic Arcanum",
            "Uma magia de 6º a 8º círculo",
            "6 | " + spell_label("Heal"),
        )
        out = self.export("Pacto")
        rep = rf._class_spell_repertoire_index(out, *key)
        self.assertEqual(set(extra_spells(out, 2, rep)["MysticArcanum"]), {"Heal"})
        path = a.repertoires(out, 2)[rep]
        self.assertEqual(
            set(a.pairs(out, path, "KnownSpellsCount", "SpellDefinition.")[0]),
            {"MagicMissile"},
        )
        self.assertEqual(
            set(a.pairs(out, path, "KnownCantripsCount", "SpellDefinition.")[0]),
            {"EldritchBlast"},
        )
        self.assertIn("múltiplos repertórios", self.confirm.call_args.args[1])
        self.select("CastSpellDruid", 2)
        self.action("Remover repertório do editor")
        self.assertFalse(self.panel.queue)
        self.select(key[1], 2)
        self.action(
            "Magias e lotes", "Remover magia individual", "6 | " + spell_label("Heal")
        )
        out = self.export("SemArcano")
        self.assertFalse(extra_spells(out, 2, rep))
        self.select(key[1], 2)
        self.action("Remover repertório do editor")
        out = self.export("Nativo")
        self.assertEqual(a.repertoire_info(out, 2), a.repertoire_info(original, 2))

        def native(save):
            _, p, _, z = a.repertoires(save, 2)[0][-1]
            return save.data[p:z]

        self.assertEqual(native(original), native(out))

    def test_queue_cancellation_individual_removal_and_second_destination(self):
        for feature in ("CastSpellBard", "CastSpellSorcerer", "CastSpellRanger"):
            self.select(feature)
            self.action("Conceder repertório")
            self.assertEqual(
                "Cast Spell" in self.panel.hint.get(), feature != "CastSpellBard"
            )
        self.select("CastSpellRanger")
        self.confirm.return_value = False
        self.action("Remover repertório do editor")
        self.assertEqual(len(self.panel.queue), 3)
        self.confirm.return_value = True
        self.action("Remover repertório do editor")
        self.assertEqual(len(self.panel.queue), 2)
        self.select("FireBolt", 0, 3)
        self.action("Adicionar truques selecionados", "CastSpellBard / Rogue")
        self.export("Bardo")
        self.select("FireBolt", 0, 3)
        self.action("Adicionar truques selecionados", "CastSpellSorcerer / Rogue")
        out = self.export("Ambos")
        self.assertIn("sem botão de conjuração", self.confirm.call_args.args[1])
        self.assertTrue(
            all(
                "FireBolt"
                in a.pairs(out, p, "KnownCantripsCount", "SpellDefinition.")[0]
                for p in a.repertoires(out, 0)
            )
        )
        self.select("FireBolt", 0, 3)
        self.action("Remover truques selecionados", "Rogue / CastSpellBard")
        self.select("CastSpellBard")
        self.action("Remover repertório do editor")
        self.assertEqual(len(self.panel.queue), 1)
        out = self.export("Feiticeiro")
        self.assertNotIn("Cast Spell", self.panel.hint.get())
        self.assertEqual(
            a.repertoire_info(out, 0), [(0, "Rogue", "", "CastSpellSorcerer")]
        )
        self.assertIn(
            "FireBolt",
            a.pairs(
                out, a.repertoires(out, 0)[0], "KnownCantripsCount", "SpellDefinition."
            )[0],
        )

    def test_paladin_without_slots_and_conditional_notices(self):
        self.select("CastSpellPaladin")
        self.action(
            "Magias e lotes",
            "Lista nativa completa, incluindo truques",
            "Preparar todas (experimental)",
        )
        self.select("CastSpellPaladin")
        self.action(
            "Magias e lotes",
            "Adicionar magia individual",
            "1 | " + spell_label("Shield"),
        )
        self.select("FireBolt", 0, 3)
        self.action("Adicionar truques selecionados")
        out = self.export("Paladino")
        self.assertIn("oculta truques", self.confirm.call_args.args[1])
        self.assertIn("reações", self.confirm.call_args.args[1])
        (p,) = a.repertoires(out, 0)
        self.assertFalse(a.pairs(out, p, "KnownSpellsCount", "SpellDefinition.")[0])
        self.assertEqual(
            len(a.pairs(out, p, "PreparedSpellsCount", "SpellDefinition.")[0]), 23
        )
        self.select("CastSpellPaladin")
        self.action("Detalhes")
        self.assertIn("sem espaços", self.info.call_args.args[1])

    def test_subclass_preflight_and_wizard_books(self):
        self.select("CastSpellShadowcaster")
        self.action("Conceder repertório")
        self.select("CastSpellWizard")
        self.action(
            "Magias e lotes",
            "Outras opções / lote experimental",
            "Adicionar magia individual",
            "1 | " + spell_label("MagicMissile"),
        )
        first = self.export("Sombra")
        self.assertIn("subclasse", self.confirm.call_args.args[1])
        self.assertTrue(wb.contains(first, 0, "MagicMissile"))
        self.select("CastSpellWizard")
        self.action("Remover repertório do editor")
        out = self.export("SemMago")
        self.assertTrue(wb.contains(out, 0, "MagicMissile"))
        self.assertEqual(
            a.repertoire_info(out, 0), [(0, "Rogue", "", "CastSpellShadowcaster")]
        )

    def test_real_filter_preserves_original_index(self):
        def descendants(w):
            for child in w.winfo_children():
                yield child
                yield from descendants(child)

        def choose_by_filter():
            (popup,) = [
                item for item in descendants(self.root) if isinstance(item, tk.Toplevel)
            ]
            try:
                controls = list(descendants(popup))
                (entry,) = [item for item in controls if isinstance(item, ttk.Entry)]
                entry.insert(0, "magicos misseis")
                (button,) = [item for item in controls if isinstance(item, ttk.Button)]
                button.invoke()
            finally:
                if popup.winfo_exists():
                    popup.destroy()

        self.root.after_idle(choose_by_filter)
        self.assertEqual(
            self.panel.choose(
                "Filtro", [str(i) for i in range(30)] + ["1 | Mísseis mágicos"]
            ),
            30,
        )

    def test_switch_language_keeps_queue_and_saved_spell_details(self):
        self.select("CastSpellWarlock")
        self.action("Magias e lotes", "Lista nativa completa, incluindo truques")
        self.app.lang_choice.current(0)
        self.app.switch_language()
        self.panel = self.app.extra
        self.assertEqual(len(self.panel.queue), 1)
        self.export("FullPact")
        self.select("CastSpellWarlock")
        self.action("View saved spells", "8 | Dominate Monster · MysticArcanum")
        self.assertFalse(self.panel.queue)
        self.action("Remove editor repertoire")
        out = self.export("Clean")
        self.assertFalse(a.repertoire_info(out, 0))

    def test_native_wizard_keeps_legitimate_inscription_and_racial_record(self):
        fixture = BASE.parents[1] / "03_magia" / "As 4 classes spellcaster.sav"
        if not fixture.is_file():
            self.skipTest("Native wizard fixture unavailable")
        self.app.open(fixture)
        self.panel = self.app.extra
        self.select("CastSpellWizard", 3)
        self.action("Remover repertório do editor")
        self.assertFalse(self.panel.queue)

        def book_record(s):
            (book,) = wb.books(s, 3)
            _, (pos, _, end), _ = a.item_path(s, 3, book["guid"])
            return s.data[pos:end]

        before = book_record(self.app.s)
        with patch("editor.messagebox.askyesnocancel", return_value=False) as ask:
            self.action(
                "Magias e lotes",
                "Outras opções / lote experimental",
                "Remover magia individual",
                "1 | Mísseis mágicos",
            )
        ask.assert_called_once()
        out = self.export("LivroPreservado")
        self.assertEqual(book_record(out), before)
        self.assertTrue(wb.contains(out, 3, "MagicMissile"))
        self.assertNotIn(
            "MagicMissile",
            a.pairs(
                out, a.repertoires(out, 3)[1], "PreparedSpellsCount", "SpellDefinition."
            )[0],
        )
        self.assertEqual(
            a.repertoire_info(out, 3)[0][2:], ("ElfHigh", "CastSpellElfHigh")
        )

    def test_subclass_supplement_and_automatic_preparation(self):
        feature = "CastSpellCleric"
        self.select(feature)
        row = next(
            x
            for x in a.spellcasting_profiles()[feature]["supplements"]
            if x["subclass"] == "DomainLife"
        )
        label = f"{row['subclass']} · {row['feature']} ({len(row['spells'])})"
        self.action(
            "Magias e lotes",
            "Lista adicional de subclasse",
            label,
            "Preparar pelo atributo e nível, sem bônus adicionais",
        )
        out = self.export("Dominio")
        (path,) = a.repertoires(out, 0)
        prepared = a.pairs(out, path, "PreparedSpellsCount", "SpellDefinition.")[0]
        self.assertTrue(prepared)
        self.assertTrue(set(prepared) <= set(row["spells"]))
        self.assertTrue(all(a.spell_definition(n)["level"] == 1 for n in prepared))
        self.assertFalse(a.hero_subclasses(out, 0))
        self.assertEqual(a.progression_classes(out, 0), {"Rogue"})
        self.assertNotIn(row["feature"], a.features(out, 0))
