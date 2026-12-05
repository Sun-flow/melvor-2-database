"""Claims the pages make about the game's data file hold for the data file itself.

An item page that says "nothing in the game's data file gives this item" is checked here against
every place the data file names the item, not only the fields the explorer reads sources from.
"""
import json
import os
import re
import sqlite3
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
RAW = os.path.join(ROOT, "data", "extracted", "MelvorBase.json")
# Fields that name an item without giving it: a requirement to have or have used it.
NOT_GIVING = re.compile(r"Requirements\[\]\.Data\.Item$")


@unittest.skipUnless(os.path.isfile(DB) and os.path.isfile(RAW), "run python -m m2db.build first")
class NoSourceClaimTest(unittest.TestCase):
    def test_an_item_with_no_source_is_named_nowhere_that_gives_it(self):
        con = sqlite3.connect(DB)
        unknown = {"MelvorBase:" + r[0]: r[1] for r in con.execute(
            "SELECT id, name FROM objects o WHERE type='Item' AND NOT EXISTS "
            "(SELECT 1 FROM item_sources s WHERE s.item_uid=o.uid)")}
        self.assertTrue(unknown)
        with open(RAW, encoding="utf-8-sig") as f:
            data = json.load(f)
        found = []

        def walk(node, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(node, list):
                for v in node:
                    walk(v, f"{path}[]")
            elif isinstance(node, str) and node in unknown:
                found.append((unknown[node], path))
        walk(data, "")
        # The walk reaches the requirements that name them (the Gold Keys of the heist bonuses).
        self.assertTrue(any(NOT_GIVING.search(path) for _, path in found))
        giving = [(name, path) for name, path in found if not NOT_GIVING.search(path)]
        self.assertEqual(giving, [])


if __name__ == "__main__":
    unittest.main()
