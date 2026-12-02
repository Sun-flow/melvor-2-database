"""Skill overviews: the writing keeps its rules, every link names something real, and every check
holds against the data."""
import os
import re
import unittest

from m2db import overviews, server
from m2db.overview_text import MODULES, OPTIONAL, OVERVIEWS, PARTS, TABLE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
REF = re.compile(r"^(skill|category|type|[A-Z]\w*):[\w:-]+$")
HEDGES = ("about", "roughly", "essentially", "basically", "approximately", "vital", "crucial")


def lines(keys=None):
    """Every written line or sentence: (skill, part key, label, text, checks)."""
    for eid, written in OVERVIEWS.items():
        for key, label in PARTS:
            if keys and key not in keys:
                continue
            for text, checks in written.get(key) or []:
                yield eid, key, label, text, checks


def where(eid, label):
    return f"{MODULES[eid]}.py {label}"


def refs_of_check(check):
    """Every reference a check names, in its arguments and options."""
    _, *args = check
    found = []
    for a in args:
        values = a.values() if isinstance(a, dict) else [a]
        for v in values:
            for x in (v if isinstance(v, (list, tuple)) else [v]):
                # a value compared with the game's data, such as "MelvorBase:Mining", is not a reference
                if isinstance(x, str) and REF.match(x) and not x.startswith("MelvorBase:"):
                    found.append(x)
    return found


class WritingTest(unittest.TestCase):
    def test_every_skill_has_the_required_parts_and_nothing_else(self):
        keys = {key for key, _ in PARTS}
        for eid, written in OVERVIEWS.items():
            self.assertTrue(eid.startswith("MelvorBase:"), eid)
            self.assertLessEqual(set(written), keys, eid)
            for key in keys - set(OPTIONAL):
                self.assertTrue(written.get(key), f"{eid} has no {key} lines")

    def test_unlocks_is_optional(self):
        self.assertEqual(OPTIONAL, ("unlocks",))
        self.assertIn("unlocks", OVERVIEWS["MelvorBase:Astrology"])
        self.assertNotIn("unlocks", OVERVIEWS["MelvorBase:Mining"])

    def test_every_line_has_a_check_with_a_known_name(self):
        for eid, key, label, text, checks in lines():
            self.assertTrue(checks, f"{where(eid, label)}: no check for: {text}")
            for check in checks:
                self.assertIn(check[0], overviews.CHECKS, f"{where(eid, label)}: unknown check {check[0]}")

    def test_links_are_read_with_or_without_words(self):
        text = "[](skill:Mining) takes [bars](category:made-bars) and [](Item:Coal)."
        self.assertEqual(overviews.refs_in(text), ["skill:Mining", "category:made-bars", "Item:Coal"])

    def test_no_hedging_words(self):
        for eid, key, label, text, _ in lines():
            for word in HEDGES:
                self.assertNotRegex(text.lower(), rf"\b{word}\b", f"{where(eid, label)}: {text}")

    def test_each_table_line_has_a_link(self):
        for eid, key, label, text, _ in lines(TABLE):
            self.assertTrue(overviews.refs_in(text), f"{where(eid, label)}: no link in: {text}")

    def test_at_most_five_lines_per_row(self):
        for eid, written in OVERVIEWS.items():
            for key in TABLE:
                self.assertLessEqual(len(written.get(key) or []), 5, f"{MODULES[eid]}.py {key}")

    def test_table_lines_are_fragments_in_sentence_case(self):
        for eid, key, label, text, _ in lines(TABLE):
            self.assertFalse(text.rstrip().endswith("."), f"{where(eid, label)}: ends with a full stop: {text}")
            shown = overviews.LINK.sub(lambda m: m.group(1) or "X", text)
            self.assertTrue(shown[:1].isupper(), f"{where(eid, label)}: starts in lower case: {text}")

    def test_each_loops_line_is_a_chain(self):
        for eid, key, label, text, _ in lines(("loops",)):
            self.assertIn(" → ", text, f"{where(eid, label)}: {text}")

    def test_works_sentences_end_with_a_full_stop(self):
        for eid, key, label, text, _ in lines(("works",)):
            self.assertTrue(text.endswith("."), f"{where(eid, label)}: {text}")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class AgainstTheDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_each_modules_skill_exists(self):
        for eid in OVERVIEWS:
            with self.subTest(module=MODULES[eid]):
                found = overviews.resolve(server.q, "skill:" + eid)
                self.assertIsNotNone(found, f"{MODULES[eid]}.py: SKILL {eid} is not in the game's data")

    def test_every_link_names_a_thing_skill_or_category(self):
        for eid, key, label, text, _ in lines():
            for ref in overviews.refs_in(text):
                with self.subTest(module=MODULES[eid], ref=ref):
                    found = overviews.resolve(server.q, ref)
                    self.assertIsNotNone(found, f"{ref} in: {text}")
                    self.assertIn(found["kind"], ("skill", "category", "thing"))

    def test_every_reference_in_a_check_names_something(self):
        for eid, key, label, text, checks in lines():
            for check in checks:
                for ref in refs_of_check(check):
                    with self.subTest(module=MODULES[eid], ref=ref):
                        self.assertIsNotNone(overviews.resolve(server.q, ref), f"{ref} in {check}")

    def test_every_check_holds(self):
        for eid, key, label, text, checks in lines():
            for check in checks:
                with self.subTest(module=MODULES[eid], check=overviews.describe(check)):
                    holds, finding = overviews.run(server.q, check)
                    self.assertTrue(holds, f"{finding}\nRevisit: {text}")

    def test_a_told_sentence_names_a_known_source_and_is_marked(self):
        self.assertFalse(overviews.run(server.q, ("told", "somebody"))[0])
        ok, finding = overviews.run(server.q, ("told", "owner-play"))
        self.assertTrue(ok)
        self.assertIn("Not in the game's files", finding)
        works = next(p for p in server.api_skill("MelvorBase:Slayer")["overview"]["parts"] if p["key"] == "works")
        self.assertTrue(any(part.get("told") for part in works["parts"]))
        mining = server.api_skill("MelvorBase:Mining")["overview"]["parts"]
        self.assertFalse(any(part.get("told") for p in mining for part in (p.get("parts") or sum(p.get("lines", []), []))))

    def test_the_checks_can_fail(self):
        for check in [("takes_nothing", "skill:Smithing"),
                      ("takes_from", "skill:Smithing", "skill:Astrology"),
                      ("gives", "type:MiningRecipe", "Item:Geode", {"count": 10}),
                      ("makes", "skill:Cooking", "category:made-bars"),
                      ("used_by", "Item:Stardust", "skill:Cooking"),
                      ("used_for", "Item:DragonSpearHead", "category:tier-spears", {"by": "skill:Beastcrafting"}),
                      ("used_for", "category:made-bars", "category:made-gems"),
                      ("requires", "MiningRecipe:FallenStar", "Item:GoldenStarfallSightingsLog"),
                      ("states", "skill:Smithing", "Steps", {"high": 49}),
                      ("count", "type:AstrologyConstellation", 13),
                      ("outputs", "skill:Astrology", ["Item:Stardust"]),
                      ("level_gated", "category:made-melee-weapons", "skill:Ranged"),
                      ("level_gated", "type:MagicSpell", "skill:Magic", {"high": 96}),
                      ("currency", "type:Prayer", "Currency:SlayerCoins"),
                      ("currency", "category:use-buriable-items", "Currency:PrayerPoints"),
                      ("states", "type:SlayerMaster", "RewardCurrency", {"equals": "MelvorBase:GoldPieces"}),
                      ("gives", "Item:Geode", "Item:NoSuchItem")]:
            with self.subTest(check=overviews.describe(check)):
                self.assertFalse(overviews.run(server.q, check)[0])

    def test_used_for_counts_only_things_that_give_the_product(self):
        # Dragon Spear Head is used up in Beastcrafting, but not for spears
        self.assertTrue(overviews.run(server.q, ("used_by", "Item:DragonSpearHead", "skill:Beastcrafting"))[0])
        self.assertTrue(overviews.run(server.q, ("used_for", "Item:DragonSpearHead", "category:tier-spears",
                                                 {"by": "skill:Fletching"}))[0])

    def test_a_link_becomes_a_part_the_page_can_follow(self):
        problems = []
        parts = overviews.parts_of(server.q, "[](skill:Mining) gives [](Item:Coal) for [bars](category:made-bars).", problems)
        self.assertEqual(problems, [])
        self.assertEqual(parts[0], {"t": "Mining", "entity": "MelvorBase:Mining"})
        self.assertEqual(parts[2]["t"], "Coal")
        self.assertIn("uid", parts[2])
        self.assertEqual(parts[4], {"t": "bars", "path": "category/made-bars"})

    def test_the_skill_does_not_link_to_its_own_page(self):
        parts = overviews.parts_of(server.q, "[](skill:Mining) and [](skill:Smithing)", [], page="MelvorBase:Mining")
        self.assertEqual(parts[0], {"t": "Mining"})
        self.assertEqual(parts[2]["entity"], "MelvorBase:Smithing")

    def test_a_missing_target_is_a_problem_not_a_link(self):
        problems = []
        parts = overviews.parts_of(server.q, "See [this](Item:NoSuchItem).", problems)
        self.assertEqual(parts[1], {"t": "this"})
        self.assertEqual(len(problems), 1)

    def test_the_skill_page_carries_its_overview(self):
        for eid, written in OVERVIEWS.items():
            with self.subTest(skill=eid):
                ov = server.api_skill(eid)["overview"]
                present = [(key, label) for key, label in PARTS if written.get(key)]
                self.assertEqual([(p["key"], p["label"]) for p in ov["parts"]], present)
                self.assertEqual(ov["problems"], [])
                self.assertTrue(all(c["holds"] for e in ov["evidence"] for c in e["checks"]))
                self.assertEqual(len(ov["evidence"]), sum(len(written[k]) for k, _ in present))
                for p in ov["parts"]:
                    if p["key"] in TABLE:
                        # one entry per written line, each its own list of parts
                        self.assertEqual(len(p["lines"]), len(written[p["key"]]))
                        self.assertNotIn("parts", p)
                        self.assertTrue(all(any("t" in x for x in line) for line in p["lines"]))
                    else:
                        self.assertNotIn("lines", p)
                        self.assertTrue(p["parts"])

    def test_a_skill_with_no_overview_has_none(self):
        # every skill now has one; the Shop's page is built the same way and has none
        self.assertNotIn("MelvorBase:Shop", OVERVIEWS)
        self.assertIsNone(server.api_skill("MelvorBase:Shop")["overview"])


if __name__ == "__main__":
    unittest.main()
