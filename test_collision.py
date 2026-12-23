"""Regression: exact user save + mixed batch, raw-byte guard preserved."""

import os

os.environ["SOLASTA_LANG"] = "pt"
import sys
import unittest
import struct
import re
from pathlib import Path
from create_item import add, options, catalog, Save
from add_item import allocate_guid, path_to_slot
from inventory import child
from editor_core import field, tag, FormatError

ROOT = Path(sys.argv.pop(1))


def counter(s):
    path, *_ = path_to_slot(s, 0)
    game = path[0]
    mp, ma, me = child(s.data, game[2], game[3], "RulesetEntityManager")
    return struct.unpack_from(
        "<Q",
        s.data,
        field(s.data, mp + len(tag("RulesetEntityManager")) + 8, ma, "CurrentGuid", 8),
    )[0]


class CollisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ROOT / "BOTA_TESTE0000000000000.sav"
        cls.s = Save(cls.p.read_bytes())

    def test_exact_blocked_candidate(self):
        b = self.s.data
        self.assertIn(struct.pack("<Q", 2032), b)
        new, pat = allocate_guid(b, 2031)
        self.assertNotEqual(new, 2032)
        self.assertGreater(new, 2032)
        self.assertNotIn(pat + struct.pack("<Q", 2032), b)

    def test_reject_inconsistent_counter(self):
        with self.assertRaises(FormatError):
            allocate_guid(self.s.data, 1)

    def test_full_batch(self):
        s = self.s
        defs = catalog(s.data)
        g = next(g for g, n in defs.items() if n == "Longsword+2")
        ids = []
        for j in range(20):
            # 20 consecutive insertions across four inventories, same reproduction as old bug.
            c = counter(s)
            raw, new, slot = add(s, j % 4, g)
            self.assertGreater(new, c)
            self.assertNotIn(struct.pack("<Q", new), s.data)
            self.assertNotIn(struct.pack("<Q", new + 1), s.data)
            s = Save(raw)
            self.assertEqual(counter(s), new + 1)
            ids.append(new)
        self.assertEqual(len(set(ids)), 20)
        self.assertNotIn(2032, ids)
        self.assertEqual(s.coin_values, self.s.coin_values)
        self.assertEqual(
            [len(h["items"]) for h in s.heroes],
            [len(h["items"]) + 5 for h in self.s.heroes],
        )
        self.assertEqual(self.p.read_bytes(), self.s.raw)
        print("IDs:", ids)

    def test_skip_reserved_successor(self):
        # Both candidate and reserved successor must be absent, even at unaligned offsets.
        b = self.s.data
        start = 50000
        b += b"X" + struct.pack("<Q", start + 2) + b"Y"
        new, _ = allocate_guid(b, start)
        self.assertGreaterEqual(new, start + 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
