"""docs/verbs-to-review.md: written from the words, ticks and changed words kept, changes read back."""
import json
import os
import sqlite3
import tempfile
import unittest

from m2db import tags, verbsdoc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class VerbsDocTest(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(DB)
        self.con.row_factory = sqlite3.Row
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "verbs.md")

    def tearDown(self):
        self.con.close()

    def test_every_verb_and_word_has_a_line(self):
        verbsdoc.write(self.con, self.path)
        keys = set(verbsdoc.read(self.path))
        self.assertLessEqual({f"statistic_verb:{k}" for k in tags.STATISTIC_VERBS}, keys)
        self.assertLessEqual({f"display_word:{k}" for k in tags.DISPLAY_WORDS}, keys)
        self.assertLessEqual({f"icon_word:{k}" for k in tags.LEAD_ICONS}, keys)
        self.assertIn("lead_word:equip", keys)
        text = open(self.path, encoding="utf8").read()
        self.assertLess(text.index("## Unsure"), text.index("`statistic_verb:MelvorBase:WoodcuttingItemGained`"))
        self.assertLess(text.index("`statistic_verb:MelvorBase:WoodcuttingItemGained`"), text.index("## Settled so far"))

    def test_a_refresh_keeps_ticks_and_changed_words_and_apply_reads_them_back(self):
        verbsdoc.write(self.con, self.path)
        text = open(self.path, encoding="utf8").read()
        text = text.replace("- [ ] `statistic_verb:MelvorBase:CombatItemGained` → **loot**",
                            "- [x] `statistic_verb:MelvorBase:CombatItemGained` → **pick up**")
        text = text.replace("- [ ] `lead_word:equip` → **equip**", "- [x] `lead_word:equip` → **equip**")
        open(self.path, "w", encoding="utf8").write(text)
        verbsdoc.write(self.con, self.path)
        got = verbsdoc.read(self.path)
        self.assertEqual(got["statistic_verb:MelvorBase:CombatItemGained"], (True, "pick up"))
        self.assertEqual(got["lead_word:equip"], (True, "equip"))
        edits = os.path.join(self.dir, "edits.json")
        changed = verbsdoc.apply(self.path, edits)
        self.assertEqual(changed, {"statistic_verb": {"MelvorBase:CombatItemGained": "pick up"}})
        self.assertEqual(json.load(open(edits, encoding="utf8"))["statistic_verb"]["MelvorBase:CombatItemGained"], "pick up")

    def test_edits_replace_the_explorer_s_words(self):
        saved = dict(tags.EDITS)
        try:
            tags.EDITS.clear()
            tags.EDITS.update({"lead_word": {"equip": "wear"}, "statistic_verb": {"MelvorBase:CombatItemGained": "pick up"}})
            self.assertEqual(tags.with_edited_words({"lead": {"word": "equip"}})["lead"]["word"], "wear")
            self.assertEqual(tags.edited("statistic_verb", {"MelvorBase:CombatItemGained": "loot"}),
                             {"MelvorBase:CombatItemGained": "pick up"})
        finally:
            tags.EDITS.clear()
            tags.EDITS.update(saved)


if __name__ == "__main__":
    unittest.main()
