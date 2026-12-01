"""Combat areas list their monsters, dungeons their waves, Slayer masters their areas and block
slots, and a Locations list names only places where the thing is found."""
import json
import os
import sqlite3
import unittest

from m2db import areas, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class WaveShareTest(unittest.TestCase):
    def test_a_wave_with_one_monster_has_no_share(self):
        got = areas.wave_shares([{"Enemies": [{"Enemy": "MelvorBase:GasBall", "Weight": 1}], "Count": 3}])
        self.assertEqual(got[0]["count"], 3)
        self.assertFalse(got[0]["several"])
        self.assertIsNone(got[0]["options"][0]["share"])

    def test_several_monsters_get_their_share_of_the_weights(self):
        got = areas.wave_shares([{"Enemies": [{"Enemy": "A", "Weight": 3}, {"Enemy": "B", "Weight": 1}], "Count": 2}])
        self.assertTrue(got[0]["several"])
        self.assertEqual([o["share"] for o in got[0]["options"]], [0.75, 0.25])

    def test_missing_weights_give_no_share(self):
        got = areas.wave_shares([{"Enemies": [{"Enemy": "A"}, {"Enemy": "B", "Weight": 1}], "Count": 1}])
        self.assertFalse(got[0]["several"])
        self.assertEqual([o["share"] for o in got[0]["options"]], [None, None])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class AreaPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def uid(self, type_, name):
        row = server.q1("SELECT uid FROM objects WHERE type=? AND name=?", type_, name)
        self.assertIsNotNone(row, name)
        return row["uid"]

    def test_a_combat_area_lists_its_monsters_with_their_levels(self):
        area = server.api_object(self.uid("CombatArea", "Golbin Forest"))["area"]
        names = [m["monster"]["name"] for m in area["monsters"]]
        self.assertEqual(names, ["Golbin", "Golbin Scout", "Mind Golbin", "Golbin Ambusher", "Hobgolbin"])
        self.assertTrue(all(m["monster"]["uid"] for m in area["monsters"]))
        self.assertEqual(area["monsters"][0]["levels"]["Hitpoints"], 2)
        self.assertIn("Hitpoints", area["level_names"])
        self.assertIn({"part": "contents", "id": "monsters", "label": "Monsters", "count": "5"}, area["toc"])

    def test_every_area_monster_list_matches_its_data(self):
        for r in server.q("SELECT uid, json FROM objects WHERE type='CombatArea'"):
            raw = json.loads(r["json"])
            area = server.api_object(r["uid"]).get("area") or {"monsters": []}
            self.assertEqual(len(area["monsters"]), len(raw.get("Enemies") or []), r["uid"])
            self.assertTrue(all(m["monster"]["uid"] for m in area["monsters"]), r["uid"])

    def test_a_dungeon_shows_its_waves_in_order_with_counts(self):
        area = server.api_object(self.uid("Dungeon", "Blackstone Gauntlet"))["area"]
        got = [(w["n"], w["count"], [m["monster"]["name"] for m in w["monsters"]]) for w in area["waves"]]
        self.assertEqual(got, [(1, 3, ["Gas Ball"]), (2, 1, ["Blackstone Golem"]),
                               (3, 1, ["Magmor, the Molten Behemoth"])])
        self.assertFalse(area["weighted"])

    def test_every_dungeon_has_its_waves(self):
        for r in server.q("SELECT uid, json FROM objects WHERE type='Dungeon'"):
            raw = json.loads(r["json"])
            area = server.api_object(r["uid"])["area"]
            self.assertEqual(len(area["waves"]), len(raw["Enemies"]), r["uid"])
            self.assertTrue(all(m["monster"]["uid"] for w in area["waves"] for m in w["monsters"]), r["uid"])

    def test_a_slayer_master_lists_its_areas_and_block_slots(self):
        master = server.api_object(self.uid("SlayerMaster", "Kuren"))["area"]
        self.assertEqual([t["area"]["name"] for t in master["task_areas"]], ["Golbin Forest", "Corrupted Farmlands"])
        self.assertIn("Hobgolbin", [m["name"] for m in master["task_areas"][0]["monsters"]])
        slots = [(s["n"], [r["text"] for r in s["requirements"]]) for s in master["block_slots"]]
        self.assertEqual(slots[:2], [(1, ["Complete 5 tasks for Kuren"]), (2, ["Complete 20 tasks for Kuren"])])
        self.assertEqual(len(slots), 3)
        self.assertEqual(len(slots[2][1]), 1)

    def test_every_block_slot_requirement_is_shown_once(self):
        stated = server.q1("SELECT count(*) AS n FROM requirements WHERE field=?", areas.BLOCK_SLOT_FIELD)["n"]
        shown = 0
        for r in server.q("SELECT uid FROM objects WHERE type='SlayerMaster'"):
            shown += sum(len(s["requirements"]) for s in server.api_object(r["uid"])["area"]["block_slots"])
        self.assertEqual(shown, stated)

    def test_areas_and_monsters_name_the_masters_that_assign_them(self):
        area = server.api_object(self.uid("CombatArea", "Golbin Forest"))["area"]
        self.assertEqual([m["master"]["name"] for m in area["masters"]], ["Kuren"])
        monster = server.api_object(self.uid("Enemy", "Golbin"))["area"]
        self.assertEqual([(m["master"]["name"], [a["name"] for a in m["via"]]) for m in monster["masters"]],
                         [("Kuren", ["Golbin Forest"])])

    def test_quest_areas_show_their_display_requirements(self):
        area = server.api_object(self.uid("CombatArea", "Act 1 - Pointy Preparation"))["area"]
        self.assertEqual(len(area["display_requirements"]), 1)
        self.assertTrue(area["display_requirements"][0]["text"])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class LocationsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        con = sqlite3.connect(DB)
        effects = [r[0] for r in con.execute("SELECT DISTINCT type FROM objects WHERE type LIKE '%Effect'")]
        cls.no_places = con.execute(
            f"SELECT uid, type, name FROM objects WHERE type IN ('Currency', {','.join('?' * len(effects))})",
            effects).fetchall()
        con.close()

    def test_no_currency_or_effect_has_a_locations_list(self):
        self.assertTrue(self.no_places)
        for uid, type_, name in self.no_places:
            self.assertEqual(server.locations_for(uid), [], f"{type_} {name}")

    def test_a_monster_is_found_in_its_areas_and_dungeons(self):
        uid = server.q1("SELECT uid FROM objects WHERE type='Enemy' AND name='Golbin'")["uid"]
        got = [(l["type"], l["name"]) for l in server.locations_for(uid)]
        self.assertEqual(got, [("CombatArea", "Golbin Forest"), ("Dungeon", "Hobgolbin Camp")])

    def test_only_found_there_relations_make_a_location(self):
        allowed = set(server.LOCATION_RELATIONS)
        for r in server.q("""SELECT DISTINCT e.dst_uid FROM edges e JOIN objects o ON o.uid=e.src_uid
                             WHERE o.type IN ('CombatArea','Dungeon','SlayerMaster','AgilityCourse',
                             'AgilityLocation','ThievingLocation','FishingLocation','HuntingLocation')"""):
            for loc in server.locations_for(r["dst_uid"]):
                self.assertIn((loc["type"], loc["rel"]), allowed)
                self.assertNotIn(loc["rel"], ("Stat", "Type"))

    def test_quests_items_and_agility_locations_have_no_locations(self):
        for type_ in ("Quest", "AgilityLocation", "AgilityTechnique"):
            for r in server.q("SELECT uid FROM objects WHERE type=?", type_):
                self.assertEqual(server.locations_for(r["uid"]), [], type_)
        chest = server.q1("SELECT uid FROM objects WHERE type='Item' AND name='Blackstone Chest'")["uid"]
        self.assertEqual(server.locations_for(chest), [])


if __name__ == "__main__":
    unittest.main()
