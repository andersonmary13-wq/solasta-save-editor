"""Fixture-free checks of the final racial movement guard."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import racial_features as rf


class MovementTests(unittest.TestCase):
    def setUp(self):
        self.save = SimpleNamespace(heroes=[{"name": "Hero"}])

    def check(self, definitions):
        with patch.object(rf, "racial", return_value=definitions):
            rf.validate_movement(self.save, [0])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            self.check({})

    def test_affinity_is_not_movement(self):
        with self.assertRaises(ValueError):
            self.check({"MovementAffinityHeavyArmorImmunity": "guid"})

    def test_zero_rejected(self):
        with self.assertRaises(ValueError):
            self.check({"MoveModeMove0": "guid"})

    def test_observed_movement_allowed(self):
        for name in ("MoveModeMove5", "MoveModeMove6"):
            self.check({name: "guid"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
