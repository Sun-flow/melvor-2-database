"""Extract Melvor Idle 2's data package from the game install and load it into SQLite.

Usage:  python -m m2db.build [--game-dir DIR] [--db data/melvor2.db]

Strict sourcing rule: every row comes from files inside the Melvor Idle 2 install.
Nothing is taken from the original Melvor Idle, any wiki, or the web. Where the loader
*derives* something (ownership inferred from references, rendered modifier text), the
row says so in an explicit column.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import sqlite3
import sys

from . import gametext, labels, pck

DATA_PACKAGE = "Data/Packages/MelvorBase.json"
REF_RE = re.compile(r"^MelvorBase:(\w+)$")

# Keys whose string values are namespaced names of code-defined things, not data objects.
# Two of them sometimes name a data object instead, and are handled in Loader._walk:
# `Stat` (a combat stat in a stat list) and `Type` (a weapon's or equipment's type).
NON_OBJECT_KEYS = {"Type", "StatsType", "Statistic", "Stat", "Key", "Name", "StatGroup"}
# The value the game leaves in a bonus's context for whatever holds the bonus to fill in.
PLACEHOLDER = "Placeholder:Placeholder"
CAPABILITY_TYPE_RE = re.compile(r"\['MelvorBase:(\w+)'\]\.Type$")
INFERRED_BASIS = "inferred: only referenced by objects of this entity"
TIMED_BASIS = ("the timed reward's Chance, given when the action is finished within its TimeInMS "
               "(item_sources.time_limit_ms)")
# A thing no list names, of a type no list names and nothing refers to, whose own references all
# lead into the game. Recorded beside in_game (which stays 0), for the site to use later.
OUTWARD_ONLY_BASIS = ("outward only: no list in the game's data names it, every object of its type is "
                      "unlisted, nothing refers to it or to any object of its type, and everything it "
                      "refers to is in the game")
# Keys that always point at an Item.
ITEM_KEYS = {"Item", "Items", "RootItems", "UpgradedItem", "JunkItem", "PreferredBait",
             "Rune", "BarItem", "StorageItems"}
# Path segments that mean "this is context for a bonus/goal", never an acquisition or a cost.
CONTEXT_SEGS = {"LocalContext", "Bonuses", "Modifiers", "Goal", "Goals", "ConditionGoal",
                "ConditionGoals", "TriggerGoal", "Conditions", "Condition", "ConsumesOn",
                "FromContext", "TrapBonuses", "FailBonuses"}
PRODUCE_RE = re.compile(r"(Products?|Rewards?|Provides|Drops|DropTable|AlwaysDrops|Collectables"
                        r"|RandomProductsPerHit|RandomProductsPerCut)$")
PRODUCE_KEYS = {"UpgradedItem", "JunkItem"}
CONSUME_RE = re.compile(r"(Costs?|Ingredients|Eats|Treats)$")
REQUIRE_RE = re.compile(r"Requirements$")
# Object-level field holding the roll chance of a drop list (same object, sibling field).
ROLL_CHANCE_FIELD = {"CommonDropTable": "BaseCommonLootChance", "RareDropTable": "BaseRareLootChance",
                     "RandomProducts": "FishChance"}
# Types that have no EntityConfig membership but are unambiguously combat data.
# Requirement fields that gate access to a thing (as opposed to display or automation rules).
GATING_FIELDS = {"Requirements", "UnlockRequirements", "AccessRequirements"}
COMBAT_TYPES = {"Enemy", "Dungeon", "CombatArea", "Attack", "CombatPassive"}
SHARED_TYPES = {"Item", "Currency", "CombatStat", "Element", "DamageType", "CombatStyle"}

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE source_files (
  id INTEGER PRIMARY KEY, archive_path TEXT, container TEXT, container_kind TEXT,
  byte_offset INTEGER, size INTEGER, sha256 TEXT, origin TEXT);
CREATE TABLE entities (
  id TEXT PRIMARY KEY, name TEXT, is_skill INTEGER, config_keys TEXT,
  source_file_id INTEGER, json_path TEXT);
CREATE TABLE objects (
  uid INTEGER PRIMARY KEY, type TEXT, id TEXT, ref TEXT, name TEXT, name_is_id INTEGER,
  description TEXT, icon TEXT, entity TEXT, entity_basis TEXT, about_entity TEXT,
  registered INTEGER, in_game INTEGER, in_game_basis TEXT,
  outward_only INTEGER, outward_only_basis TEXT,
  json TEXT, source_file_id INTEGER, json_path TEXT);
CREATE INDEX objects_type ON objects(type);
CREATE INDEX objects_ref ON objects(ref);
CREATE INDEX objects_entity ON objects(entity);
-- combat.by_ref looks a thing up by its id on every reference it names.
CREATE INDEX objects_id ON objects(id);
-- What a skill or system holds (overviews, the item page's uses): its about_entity, else its entity.
CREATE INDEX objects_activity ON objects(coalesce(about_entity, entity));
CREATE TABLE entity_members (
  entity TEXT, list_key TEXT, object_uid INTEGER, priority INTEGER,
  source_file_id INTEGER, json_path TEXT);
CREATE INDEX em_entity ON entity_members(entity);
CREATE INDEX em_obj ON entity_members(object_uid);
CREATE TABLE items (
  object_uid INTEGER PRIMARY KEY, sells_for_currency TEXT, sells_for_quantity REAL,
  capabilities TEXT, ignore_completion INTEGER, source_file_id INTEGER, json_path TEXT);
CREATE TABLE monsters (
  object_uid INTEGER PRIMARY KEY, levels TEXT, damage_type TEXT, element TEXT,
  source_file_id INTEGER, json_path TEXT);
CREATE TABLE recipes (
  object_uid INTEGER PRIMARY KEY, recipe_type TEXT, skill TEXT, category TEXT, subcategory TEXT,
  base_experience REAL, base_interval REAL, level_required INTEGER,
  source_file_id INTEGER, json_path TEXT);
CREATE TABLE shop_purchases (
  object_uid INTEGER PRIMARY KEY, category TEXT, subcategory TEXT, default_buy_limit INTEGER,
  allow_bulk INTEGER, source_file_id INTEGER, json_path TEXT);
CREATE TABLE drop_tables (
  id INTEGER PRIMARY KEY, owner_uid INTEGER, label TEXT, kind TEXT, roll_chance REAL,
  roll_chance_field TEXT, total_weight REAL, source_file_id INTEGER, json_path TEXT);
CREATE INDEX dt_owner ON drop_tables(owner_uid);
CREATE TABLE item_sources (
  id INTEGER PRIMARY KEY, item_uid INTEGER, source_uid INTEGER, method TEXT, detail TEXT,
  qty_min REAL, qty_max REAL, chance REAL, weight REAL, weight_share REAL,
  chance_estimate REAL, chance_basis TEXT, time_limit_ms REAL,
  drop_table_id INTEGER, source_file_id INTEGER, json_path TEXT);
CREATE INDEX is_item ON item_sources(item_uid);
CREATE INDEX is_source ON item_sources(source_uid);
CREATE TABLE item_uses (
  id INTEGER PRIMARY KEY, item_uid INTEGER, object_uid INTEGER, role TEXT, detail TEXT,
  quantity REAL, source_file_id INTEGER, json_path TEXT);
CREATE INDEX iu_item ON item_uses(item_uid);
CREATE INDEX iu_obj ON item_uses(object_uid);
CREATE TABLE currency_amounts (
  id INTEGER PRIMARY KEY, object_uid INTEGER, role TEXT, detail TEXT, currency_uid INTEGER,
  qty_min REAL, qty_max REAL, source_file_id INTEGER, json_path TEXT);
CREATE INDEX ca_obj ON currency_amounts(object_uid);
CREATE TABLE requirements (
  id INTEGER PRIMARY KEY, object_uid INTEGER, field TEXT, type TEXT, entity TEXT, level INTEGER,
  target_uid INTEGER, value REAL, is_or INTEGER, data TEXT, source_file_id INTEGER, json_path TEXT);
CREATE INDEX rq_obj ON requirements(object_uid);
CREATE INDEX rq_entity ON requirements(entity);
CREATE INDEX rq_target ON requirements(target_uid);
CREATE TABLE modifiers (
  id INTEGER PRIMARY KEY, object_uid INTEGER, scope TEXT, stats_type TEXT, stat_name TEXT,
  value REAL, target_entity TEXT, context TEXT, description TEXT, description_basis TEXT,
  description_parts TEXT,
  source_file_id INTEGER, json_path TEXT);
CREATE INDEX md_obj ON modifiers(object_uid);
CREATE INDEX md_target ON modifiers(target_entity);
CREATE TABLE edges (
  id INTEGER PRIMARY KEY, src_uid INTEGER, dst_uid INTEGER, rel TEXT, path TEXT,
  source_file_id INTEGER, json_path TEXT);
CREATE INDEX ed_src ON edges(src_uid);
CREATE INDEX ed_dst ON edges(dst_uid);
CREATE TABLE entity_refs (
  id INTEGER PRIMARY KEY, src_uid INTEGER, entity TEXT, path TEXT,
  source_file_id INTEGER, json_path TEXT);
CREATE INDEX er_entity ON entity_refs(entity);
CREATE TABLE unresolved_refs (
  id INTEGER PRIMARY KEY, src_uid INTEGER, value TEXT, rel TEXT, path TEXT, candidates TEXT,
  reason TEXT, source_file_id INTEGER, json_path TEXT);
-- Derived: how one skill/entity feeds another. Every row points at the row it was derived from.
CREATE TABLE skill_links (
  id INTEGER PRIMARY KEY, from_entity TEXT, to_entity TEXT, kind TEXT, object_uid INTEGER,
  via_uid INTEGER, detail TEXT, derived_from_table TEXT, derived_from_id INTEGER);
CREATE INDEX sl_from ON skill_links(from_entity);
CREATE INDEX sl_to ON skill_links(to_entity);
CREATE VIRTUAL TABLE objects_fts USING fts5(name, id, type, description, content='', tokenize='unicode61');
CREATE VIEW skills AS SELECT * FROM entities WHERE is_skill = 1;
-- Readable views: plain column names, no joins needed.
CREATE VIEW how_to_get AS
  SELECT i.name AS item, i.id AS item_id,
         CASE WHEN s.method = 'craft' AND src.type = 'FarmingRecipe' THEN 'Farming'
              WHEN s.method = 'craft' THEN 'Recipes'
              WHEN s.method = 'upgrade' THEN 'Upgrading'
              WHEN s.method = 'skill_action' AND src.type = 'ThievingRecipe' THEN 'Thieving'
              WHEN s.method = 'skill_action' AND src.type = 'RanchingAnimal' THEN 'Ranching'
              WHEN s.method = 'skill_action' THEN 'Gathering'
              WHEN s.method = 'monster_drop' THEN 'Combat'
              WHEN s.method = 'dungeon_reward' THEN 'Dungeon rewards'
              WHEN s.method = 'shop' THEN 'Shop'
              WHEN s.method = 'open_container' THEN 'Containers'
              WHEN s.method = 'quest_reward' THEN 'Quest rewards'
              WHEN s.method = 'event' THEN 'Random events'
              ELSE 'Skill reward modes' END AS way,
         s.method, src.name AS source, src.type AS source_type,
         (SELECT name FROM entities e WHERE e.id = src.entity) AS skill,
         (SELECT max(r.level) FROM requirements r WHERE r.object_uid = src.uid AND r.type = 'Level'
            AND r.entity = src.entity
            AND r.field IN ('Requirements','UnlockRequirements','AccessRequirements')) AS level_required,
         s.qty_min, s.qty_max, s.chance_estimate AS chance_per_action, s.chance_basis,
         s.json_path AS found_at
  FROM item_sources s JOIN objects i ON i.uid = s.item_uid JOIN objects src ON src.uid = s.source_uid;
CREATE VIEW monster_drops AS
  SELECT m.name AS monster, i.name AS item, s.qty_min, s.qty_max,
         s.chance_estimate AS chance_per_kill, s.chance_basis, t.label AS drop_list,
         s.json_path AS found_at
  FROM item_sources s JOIN objects m ON m.uid = s.source_uid JOIN objects i ON i.uid = s.item_uid
  LEFT JOIN drop_tables t ON t.id = s.drop_table_id WHERE m.type = 'Enemy';
CREATE VIEW recipe_book AS
  SELECT (SELECT name FROM entities e WHERE e.id = r.skill) AS skill, o.name AS recipe,
         r.recipe_type, r.level_required, r.base_experience AS experience,
         r.base_interval / 1000.0 AS seconds,
         (SELECT group_concat(CAST(u.quantity AS INTEGER) || ' x ' || io.name, ', ')
            FROM item_uses u JOIN objects io ON io.uid = u.item_uid
            WHERE u.object_uid = o.uid AND u.role = 'consume') AS ingredients,
         (SELECT group_concat(po.name, ', ') FROM item_sources s JOIN objects po ON po.uid = s.item_uid
            WHERE s.source_uid = o.uid) AS products,
         o.json_path AS found_at
  FROM recipes r JOIN objects o ON o.uid = r.object_uid;
CREATE VIEW shop_catalogue AS
  SELECT o.name AS purchase, o.description,
         (SELECT c.name FROM objects c WHERE c.type = 'ShopCategory' AND c.ref = p.category) AS category,
         (SELECT sc.name FROM objects sc WHERE sc.type = 'ShopSubcategory' AND sc.ref = p.subcategory) AS section,
         (SELECT group_concat(CAST(c.qty_min AS INTEGER) || ' ' || co.name, ', ')
            FROM currency_amounts c JOIN objects co ON co.uid = c.currency_uid
            WHERE c.object_uid = o.uid AND c.role = 'consume') AS price,
         (SELECT group_concat(CAST(u.quantity AS INTEGER) || ' x ' || io.name, ', ')
            FROM item_uses u JOIN objects io ON io.uid = u.item_uid
            WHERE u.object_uid = o.uid AND u.role = 'consume') AS item_cost,
         (SELECT group_concat(po.name, ', ') FROM item_sources s JOIN objects po ON po.uid = s.item_uid
            WHERE s.source_uid = o.uid) AS gives_items,
         (SELECT count(*) FROM modifiers m WHERE m.object_uid = o.uid) AS bonuses,
         p.default_buy_limit AS buy_limit, o.in_game AS listed_in_shop, o.json_path AS found_at
  FROM shop_purchases p JOIN objects o ON o.uid = p.object_uid;
CREATE VIEW skill_unlocks AS
  SELECT (SELECT name FROM entities e WHERE e.id = r.entity) AS skill, r.level,
         o.name AS unlocks, o.type AS kind,
         (SELECT name FROM entities e WHERE e.id = o.entity) AS belongs_to, r.field AS requirement_field,
         r.json_path AS found_at
  FROM requirements r JOIN objects o ON o.uid = r.object_uid
  WHERE r.type = 'Level' AND r.entity IS NOT NULL;
CREATE VIEW drop_table_entries AS
  SELECT s.drop_table_id, s.item_uid, s.qty_min, s.qty_max, s.weight, s.weight_share, s.chance,
         s.source_file_id, s.json_path
  FROM item_sources s WHERE s.drop_table_id IS NOT NULL;
"""


def display_name(o):
    dn = o.get("DisplayName")
    if isinstance(dn, dict):
        dn = dn.get("Singular") or dn.get("Plural")
    return dn if isinstance(dn, str) and dn.strip() else None


def singular(key):
    if key.endswith("ies"):
        return key[:-3] + "y"
    if key.endswith("s"):
        return key[:-1]
    return key


def last_word(name):
    parts = re.findall(r"[A-Z][a-z0-9]*", name)
    return parts[-1] if parts else name


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def camel_words(name):
    return re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", name)


def field_name_match(cands, key):
    """The one candidate type whose own name the field's name ends with, or None.

    The words all candidates share at the front are set aside, and what is left of each type
    name must end the field's name: AstrologyNode and AstrologyStarNode leave "Node" and
    "StarNode", so a field called MajorNode names an AstrologyNode and StarNodes an
    AstrologyStarNode. Where several are left, the longest wins; a tie is no answer.
    """
    words = {t: camel_words(t) for t in cands}
    prefix = 0
    first = next(iter(words.values()))
    while all(len(w) > prefix + 1 and w[prefix] == first[prefix] for w in words.values()):
        prefix += 1
    key_words = camel_words(singular(key))
    fits = [(len(w) - prefix, t) for t, w in words.items()
            if len(w) > prefix and key_words[-(len(w) - prefix):] == w[prefix:]]
    if not fits:
        return None
    fits.sort(reverse=True)
    if len(fits) > 1 and fits[0][0] == fits[1][0]:
        return None
    return fits[0][1]


class Loader:
    def __init__(self, data, sfid):
        self.d = data
        self.sfid = sfid
        self.objects = []            # dict rows
        self.by_type_id = {}         # (type, id) -> uid
        self.types_of_id = collections.defaultdict(list)
        self.owner = {}              # uid -> entity
        self.entities = {}
        self.rows = collections.defaultdict(list)
        self.path_values = collections.defaultdict(list)   # (type, npath) -> [id,...]
        self.path_cover = {}
        self.drop_tables = {}        # list json path -> row dict
        self.unclassified_item_paths = collections.Counter()
        self.placeholder_rows = {}   # modifiers row index -> sentence parts still holding a placeholder
        self.placeholder_counts = collections.Counter()

    # ---------- pass 0: objects and entity membership ----------
    def load_objects(self):
        for t, objs in self.d["Objects"].items():
            for i, o in enumerate(objs):
                uid = len(self.objects) + 1
                name = display_name(o)
                desc = o.get("Description") or o.get("CustomDescription")
                self.objects.append({
                    "uid": uid, "type": t, "id": o["Id"], "ref": "MelvorBase:" + o["Id"],
                    "name": name or o["Id"], "name_is_id": 0 if name else 1,
                    # The game's text without its formatting marks; the raw text stays in `json`.
                    "description": labels.plain_text(desc) or None if isinstance(desc, str) else None,
                    "icon": o.get("Icon") or o.get("Media") or o.get("Sprite"),
                    "entity": None, "entity_basis": None, "about_entity": None, "registered": 0,
                    "in_game": 0, "in_game_basis": None, "outward_only": 0, "outward_only_basis": None,
                    "raw": o, "json_path": f"$.Objects.{t}[{i}]",
                })
                self.by_type_id[(t, o["Id"])] = uid
                self.types_of_id[o["Id"]].append(t)

    def name_upgrades(self):
        """An ItemUpgrade has no name in the file; call it after the item it produces."""
        for o in self.objects:
            if o["type"] == "ItemUpgrade" and o["name_is_id"]:
                m = REF_RE.match(o["raw"].get("UpgradedItem") or "")
                uid = self.by_type_id.get(("Item", m.group(1))) if m else None
                if uid:
                    o["name"] = self.objects[uid - 1]["name"]
                    o["name_is_id"] = 2   # 2 = name composed by the loader, not given by the game

    def load_entities(self):
        memberships = collections.defaultdict(set)
        for ent, cfg in self.d["EntityConfig"].items():
            short = ent.split(":")[1]
            # an entity has no display name of its own; a navigation option may supply one later
            self.entities[ent] = {"id": ent, "name": labels.split_words(short), "is_skill": 0,
                                  "config_keys": json.dumps(list(cfg.keys())),
                                  "json_path": f"$.EntityConfig['{ent}']"}
            for key, lst in cfg.items():
                if not isinstance(lst, list):
                    continue
                ids = []
                for e in lst:
                    v = e.get("Id") if isinstance(e, dict) else e
                    m = REF_RE.match(v) if isinstance(v, str) else None
                    ids.append(m.group(1) if m else None)
                known = [i for i in ids if i and i in self.types_of_id]
                if not known:
                    continue  # ids of code-defined things (statistics etc.), not data objects
                cover = None
                for i in known:
                    s = set(self.types_of_id[i])
                    cover = s if cover is None else cover & s
                target, reason = None, None
                if len(cover) == 1:
                    target = next(iter(cover))
                elif cover:
                    sing = singular(key)
                    scored = sorted(((3 * t.endswith(sing) + 2 * t.startswith(short) + (sing in t)
                                      + (last_word(t) == last_word(sing)), t)
                                     for t in cover), reverse=True)
                    if scored[0][0] > 0 and scored[0][0] > scored[1][0]:
                        target = scored[0][1]
                    else:
                        reason = "ambiguous list type: " + ",".join(sorted(cover))
                else:
                    reason = "mixed list and this id exists in several object types"
                for idx, (e, i) in enumerate(zip(lst, ids)):
                    jp = f"$.EntityConfig['{ent}'].{key}[{idx}]"
                    uid = self.by_type_id.get((target, i)) if target and i else None
                    if uid is None and not target and i and len(self.types_of_id.get(i, [])) == 1:
                        uid = self.by_type_id[(self.types_of_id[i][0], i)]  # mixed-type list, unique id
                    if uid is None:
                        if i and i in self.types_of_id:
                            self.rows["unresolved_refs"].append(
                                (None, "MelvorBase:" + i, key, f"EntityConfig.{short}.{key}[]",
                                 ",".join(self.types_of_id[i]), reason or "id not in resolved type",
                                 self.sfid, jp))
                        continue
                    prio = e.get("Priority") if isinstance(e, dict) else None
                    self.rows["entity_members"].append((ent, key, uid, prio, self.sfid, jp))
                    memberships[uid].add(ent)
        for uid, ents in memberships.items():
            o = self.objects[uid - 1]
            o["registered"] = 1
            if len(ents) == 1 and o["type"] not in SHARED_TYPES:
                o["entity"] = next(iter(ents))
                o["entity_basis"] = "EntityConfig membership"
                self.owner[uid] = o["entity"]
        for o in self.objects:
            if o["type"].endswith("NavigationOption"):
                ent = o["raw"].get("Entity")
                if isinstance(ent, str) and ent in self.entities:
                    o["about_entity"] = ent
                    if "Skill" in o["type"]:
                        self.entities[ent]["is_skill"] = 1
                        dn = display_name(o["raw"])
                        if dn and not o["type"].startswith("Legacy"):
                            self.entities[ent]["name"] = dn

    # ---------- reference resolution ----------
    def resolve(self, src_type, key, npath, ident, ctx_entity, stated=None):
        """Return (uid, candidates, reason). uid None when unknown/ambiguous: we never guess.

        `stated` is a type name the data spells out next to the reference (see stated_type);
        when it is one of the candidates it settles the question.
        """
        cands = self.types_of_id.get(ident, [])
        if not cands:
            return None, [], "no data object has this id (code-defined or missing)"
        if stated in cands:
            return self.by_type_id[(stated, ident)], cands, None
        if key in ITEM_KEYS and "Item" in cands:
            return self.by_type_id[("Item", ident)], cands, None
        if len(cands) == 1:
            return self.by_type_id[(cands[0], ident)], cands, None
        cover = self.path_cover.get((src_type, npath), set())
        best, best_score, tie = None, 0, False
        for t in cands:
            s = 0
            if t == key:
                s += 4
            elif t.endswith(key) or key.endswith(t):
                s += 3
            elif last_word(t) == last_word(singular(key)):
                s += 1
            if t in cover:
                s += 2
            if ctx_entity and self.owner.get(self.by_type_id[(t, ident)]) == ctx_entity:
                s += 2
            if s > best_score:
                best, best_score, tie = t, s, False
            elif s == best_score:
                tie = True
        if best is None or tie:
            by_name = field_name_match(cands, key)
            if by_name:
                return self.by_type_id[(by_name, ident)], cands, None
            return None, cands, "ambiguous: id exists in several object types"
        return self.by_type_id[(best, ident)], cands, None

    @staticmethod
    def stated_type(key, jpath, parents):
        """A type name the data spells out beside a reference, or None.

        Two shapes do this. An effect is written {"Type": "MelvorBase:DamageOverTime",
        "Data": {"Effect": ...}}: the effect kind plus the field name gives the type
        (DamageOverTime + Effect = DamageOverTimeEffect). An item capability is written
        {"MelvorBase:Weapon": {"Type": ...}}: the capability plus the field name gives the type
        (Weapon + Type = WeaponType). The name only counts if a type of that name holds the id.
        """
        if key == "Type":
            m = CAPABILITY_TYPE_RE.search(jpath)
            return m.group(1) + "Type" if m else None
        if len(parents) >= 2 and isinstance(parents[-2], dict) and parents[-2].get("Data") is parents[-1]:
            m = REF_RE.match(parents[-2].get("Type") or "") if isinstance(parents[-2].get("Type"), str) else None
            if m:
                return m.group(1) + key
        return None

    def collect_path_values(self):
        def walk(node, npath, t, key):
            if isinstance(node, dict):
                for k, v in node.items():
                    kk = "<cap>" if REF_RE.match(k) else k
                    walk(v, f"{npath}.{kk}", t, kk)
            elif isinstance(node, list):
                for v in node:
                    walk(v, npath + "[]", t, key)
            elif isinstance(node, str) and key not in NON_OBJECT_KEYS and key != "Entity":
                m = REF_RE.match(node)
                if m:
                    self.path_values[(t, npath)].append(m.group(1))
        for o in self.objects:
            walk(o["raw"], "", o["type"], None)
        for k, vals in self.path_values.items():
            c = collections.Counter()
            for v in vals:
                for t in self.types_of_id.get(v, []):
                    c[t] += 1
            self.path_cover[k] = {t for t, n in c.items() if n == len(vals)}

    # ---------- pass 2: everything else ----------
    @staticmethod
    def classify_item_role(segs):
        for s in segs:
            if s in CONTEXT_SEGS:
                return "reference", s
        for s in reversed(segs):
            if REQUIRE_RE.search(s):
                return "requirement", s
            if s in PRODUCE_KEYS or PRODUCE_RE.search(s):
                return "produce", s
            if CONSUME_RE.search(s):
                return "consume", s
        return "reference", segs[-1] if segs else ""

    @staticmethod
    def method_for(o):
        t, raw = o["type"], o["raw"]
        fixed = {"Enemy": "monster_drop", "Dungeon": "dungeon_reward", "Item": "open_container",
                 "ShopPurchase": "shop", "Quest": "quest_reward", "ItemUpgrade": "upgrade"}
        if t in fixed:
            return fixed[t]
        ing = raw.get("Ingredients")
        if isinstance(ing, dict) and ing.get("Items"):
            return "craft"
        if "Event" in t:
            return "event"
        if "RewardMode" in t:
            return "reward_mode"
        return "skill_action"

    def process(self):
        for o in self.objects:
            self._walk(o, o["raw"], o["json_path"], "", None, [], [], self.owner.get(o["uid"]))

    def _walk(self, o, node, jpath, npath, key, segs, parents, ctx):
        if isinstance(node, dict):
            comp = node.get("Component")
            if isinstance(comp, dict) and isinstance(comp.get("Entity"), str):
                ctx = comp["Entity"]
            lc = node.get("LocalContext")
            mod_ctx = None
            if isinstance(lc, dict) and isinstance(lc.get("Component"), dict):
                mod_ctx = lc["Component"].get("Entity")
            # requirement
            if isinstance(node.get("Type"), str) and isinstance(node.get("Data"), dict) \
                    and segs and REQUIRE_RE.search(segs[-1]):
                self._requirement(o, node, jpath, self.requirement_field(npath))
            # modifier
            st = node.get("Stat")
            if isinstance(st, dict) and "StatsType" in st and "Name" in st and "Value" in node:
                self._modifier(o, node, jpath, mod_ctx)
            elif "StatGroup" in node and "Value" in node:
                self.rows["modifiers"].append(
                    (o["uid"], "global", None, node["StatGroup"], num(node["Value"]), None,
                     None, self.global_desc(node), "game template (GlobalModifierDescriptions)"
                     if self.global_desc(node) else None, None, self.sfid, jpath))
            # currency amount
            if isinstance(node.get("Currency"), str) and \
                    any(k in node for k in ("Quantity", "MinQuantity", "MaxQuantity")):
                self._currency(o, node, jpath, segs)
            parents = parents + [node]
            for k, v in node.items():
                kk = "<cap>" if REF_RE.match(k) else k
                self._walk(o, v, f"{jpath}.{k}" if not REF_RE.match(k) else f"{jpath}['{k}']",
                           f"{npath}.{kk}", kk, segs + [kk], parents, ctx)
        elif isinstance(node, list):
            parents = parents + [node]
            for i, v in enumerate(node):
                self._walk(o, v, f"{jpath}[{i}]", npath + "[]", key, segs, parents, ctx)
        elif isinstance(node, str):
            m = REF_RE.match(node)
            if not m:
                return
            if key in ("Entity", "Entities"):
                if node in self.entities:
                    self.rows["entity_refs"].append((o["uid"], node, npath, self.sfid, jpath))
                    return
            stated = self.stated_type(key, jpath, parents)
            if key in NON_OBJECT_KEYS:
                # Mostly names of code-defined things. Two keys can name a data object; they
                # are recorded only when that object is certain, and are silent otherwise.
                if key == "Stat":
                    uid, _, _ = self.resolve(o["type"], key, npath, m.group(1), ctx)
                elif key == "Type" and stated in self.types_of_id.get(m.group(1), ()):
                    uid = self.by_type_id[(stated, m.group(1))]
                else:
                    uid = None
                if uid and uid != o["uid"]:
                    self.rows["edges"].append((o["uid"], uid, key, npath, self.sfid, jpath))
                return
            uid, cands, reason = self.resolve(o["type"], key, npath, m.group(1), ctx, stated)
            if uid is None:
                if node in self.entities:
                    self.rows["entity_refs"].append((o["uid"], node, npath, self.sfid, jpath))
                else:
                    self.rows["unresolved_refs"].append(
                        (o["uid"], node, key, npath, ",".join(cands), reason, self.sfid, jpath))
                return
            if uid != o["uid"]:
                self.rows["edges"].append((o["uid"], uid, key, npath, self.sfid, jpath))
            if self.objects[uid - 1]["type"] == "Item":
                self._item_ref(o, uid, node, jpath, npath, key, segs, parents)

    def _item_ref(self, o, item_uid, node, jpath, npath, key, segs, parents):
        role, seg = self.classify_item_role(segs)
        if o["type"] == "AstrologyItemEvent" and npath == ".Item":
            role, seg = "produce", "Item"
        entry = parents[-1] if parents and isinstance(parents[-1], dict) and key == "Item" else {}
        q = num(entry.get("Quantity"))
        qmin = num(entry.get("MinQuantity")) if entry.get("MinQuantity") is not None else q
        qmax = num(entry.get("MaxQuantity")) if entry.get("MaxQuantity") is not None else q
        if key == "UpgradedItem" and num(o["raw"].get("QuantityPerUpgrade")) is not None:
            qmin = qmax = o["raw"]["QuantityPerUpgrade"]
        if role == "produce":
            table_id = None
            is_table = entry and len(parents) >= 2 and isinstance(parents[-2], list) and (
                not o["type"].endswith("Recipe")
                or any(isinstance(e, dict) and e.get("Weight") is not None for e in parents[-2]))
            if is_table:
                list_jpath = jpath.rsplit("[", 1)[0]
                list_jpath = list_jpath if not jpath.endswith(".Item") else jpath[:-5].rsplit("[", 1)[0]
                dt = self.drop_tables.get(list_jpath)
                if dt is None:
                    holder = parents[-3] if len(parents) >= 3 and isinstance(parents[-3], dict) else {}
                    lst = parents[-2]
                    weighted = any(isinstance(e, dict) and e.get("Weight") is not None for e in lst)
                    roll, roll_field = None, None
                    list_key = segs[-2] if len(segs) >= 2 else ""
                    if list_key == "Table" and num(holder.get("Chance")) is not None:
                        roll, roll_field = holder["Chance"], "Chance"
                    elif list_key == "Collectables":
                        # A reward mode rolls one of three weighted outcomes; this list is one of them.
                        ws = [num(o["raw"].get(k)) for k in ("BonusXpWeight", "BonusSaleValueWeight", "CollectableWeight")]
                        if all(w is not None for w in ws) and sum(ws) > 0:
                            roll = ws[2] / sum(ws)
                            roll_field = "CollectableWeight / (BonusXpWeight + BonusSaleValueWeight + CollectableWeight)"
                    elif list_key in ROLL_CHANCE_FIELD and num(o["raw"].get(ROLL_CHANCE_FIELD[list_key])) is not None:
                        roll_field = ROLL_CHANCE_FIELD[list_key]
                        roll = o["raw"][roll_field]
                    total = sum(e.get("Weight") or 0 for e in lst if isinstance(e, dict)) if weighted else None
                    dt = {"id": len(self.drop_tables) + 1, "owner_uid": o["uid"],
                          "label": npath[:-5].lstrip(".") if npath.endswith(".Item") else npath.lstrip("."),
                          "kind": "weighted" if weighted else "fixed", "roll_chance": roll,
                          "roll_chance_field": roll_field, "total_weight": total, "json_path": list_jpath}
                    self.drop_tables[list_jpath] = dt
                table_id = dt["id"]
                w = num(entry.get("Weight"))
                share = (w / dt["total_weight"]) if (w is not None and dt["total_weight"]) else None
            else:
                w, share, dt = None, None, None
            chance = num(entry.get("Chance"))
            est, basis = self.estimate_chance(o, key, chance, share, dt)
            timed = self.timed_reward(entry, segs, parents)
            if timed:
                chance, time_ms = timed
                est, basis = self.estimate_chance(o, key, chance, share, dt)
                basis = TIMED_BASIS if basis == "entry Chance" else basis
            else:
                time_ms = None
            self.rows["item_sources"].append(
                (item_uid, o["uid"], self.method_for(o), npath.lstrip("."), qmin, qmax,
                 chance, w, share, est, basis, time_ms, table_id, self.sfid, jpath))
        else:
            if role == "reference" and not any(s in CONTEXT_SEGS for s in segs):
                self.unclassified_item_paths[(o["type"], npath)] += 1
            self.rows["item_uses"].append(
                (item_uid, o["uid"], role, npath.lstrip("."), q, self.sfid, jpath))

    @staticmethod
    def timed_reward(entry, segs, parents):
        """(Chance, TimeInMS) when the item sits in the Items list of a timed reward.

        A timed reward ({TimeInMS, Chance, Items: [{Item, Quantity}]}) states its chance once, for
        every item in its list, and the time the action must be finished within. The entry itself
        has no Chance, so without this the item would read as always given.
        """
        if entry.get("Chance") is not None or len(segs) < 2 or segs[-2] != "Items" or len(parents) < 3:
            return None
        holder = parents[-3]
        if not isinstance(holder, dict) or num(holder.get("TimeInMS")) is None or num(holder.get("Chance")) is None:
            return None
        return num(holder["Chance"]), num(holder["TimeInMS"])

    @staticmethod
    def estimate_chance(o, key, chance, share, dt):
        """Chance per action, multiplied out of the pieces the file gives. Returns (estimate, basis).

        The estimate is NULL when a piece is missing (a weighted list with no roll chance),
        so a partial figure is never presented as the full odds.
        """
        if key == "JunkItem":
            fish = num(o["raw"].get("FishChance"))
            if fish is None:
                return None, "junk catch; FishChance not given"
            return 1 - fish, "1 − FishChance (assumed: the junk item is caught whenever the fish roll fails)"
        pieces, est = [], 1.0
        if chance is not None and not 0 <= chance <= 1:
            return None, f"the file gives Chance = {chance:g}, which is not a probability; shown as written"
        if chance is not None:
            est *= chance
            pieces.append("entry Chance")
        if share is not None:
            est *= share
            pieces.append("share of the list's total Weight")
            roll = dt["roll_chance"] if dt else None
            if roll is not None:
                est *= roll
                pieces.append(f"the list's roll chance ({dt['roll_chance_field']})")
            elif o["type"] == "Item":
                pieces.append("one roll per container opened (assumed: the file gives no roll chance)")
            else:
                return None, "share of the list's total Weight only; the file gives no roll chance for this list"
        if not pieces:
            return 1.0, "listed without a chance or weight, so treated as always given"
        return est, " × ".join(pieces)

    def _currency(self, o, node, jpath, segs):
        m = REF_RE.match(node["Currency"])
        uid = self.by_type_id.get(("Currency", m.group(1))) if m else None
        if uid is None:
            return
        role, _ = self.classify_item_role(segs)
        if segs and segs[-1] in ("SellsFor", "CurrencyGain", "CurrencyReward"):
            role = "produce"
        q = num(node.get("Quantity"))
        qmin = num(node.get("MinQuantity")) if node.get("MinQuantity") is not None else q
        qmax = num(node.get("MaxQuantity")) if node.get("MaxQuantity") is not None else q
        self.rows["currency_amounts"].append(
            (o["uid"], role, ".".join(segs), uid, qmin, qmax, self.sfid, jpath))

    @staticmethod
    def requirement_field(npath):
        """The field a requirement list sits in, as recorded in requirements.field.

        A list directly on the object (or on one of its capabilities) is the object's own:
        "UnlockRequirements". A list inside an entry of another list belongs to that entry, so
        the field keeps the outer list's name: a slayer master's block slot gives
        "BlockSlots.UnlockRequirements", and the slot's index is in the row's json_path.
        """
        segs = npath.lstrip(".").split(".")
        segs[-1] = segs[-1].removesuffix("[]")
        for i, s in enumerate(segs[:-1]):
            if s.endswith("[]"):
                return ".".join(x.removesuffix("[]") for x in segs[i:])
        return segs[-1]

    def _requirement(self, o, node, jpath, field):
        data = node["Data"]
        comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
        ent = comp.get("Entity")
        rtype = node["Type"].split(":")[-1]
        target = None
        for k, v in data.items():
            if isinstance(v, str) and k not in NON_OBJECT_KEYS:
                m = REF_RE.match(v)
                if m:
                    uid, _, _ = self.resolve(o["type"], k, "", m.group(1), ent)
                    if uid:
                        target = uid
                        break
        value = None
        for k in ("Value", "Amount", "Count", "Quantity"):
            if num(data.get(k)) is not None:
                value = data[k]
                break
        self.rows["requirements"].append(
            (o["uid"], field, rtype, ent, data.get("Level") if num(data.get("Level")) is not None else None,
             target, value, 1 if data.get("IsOr") else 0, json.dumps(data), self.sfid, jpath))

    # ---------- modifier descriptions (rendered from the game's own templates) ----------
    def build_templates(self):
        self.templates = collections.defaultdict(list)
        for e in self.d.get("ComponentModifierDescriptions", []):
            k = e["Key"]
            st = k["Stat"]
            self.templates[(st["StatsType"], st["Name"])].append(
                (frozenset(k.get("LocalContextObjectCombination") or []), e["TemplateString"]))
        self.global_templates = {e["StatGroup"]: e["TemplateString"]
                                 for e in self.d.get("GlobalModifierDescriptions", [])}

    @staticmethod
    def fmt_value(v, fmt):
        """Render a value the way a game template's format asks.

        Handles the formats the data file uses: "+0.##%;-#.##%" style number patterns,
        "cond:<0?A|>=0?B" (a word chosen by the value's sign), "intervaltime:" (milliseconds
        shown as seconds) and .NET "N0" / "P0". Anything else falls back to the plain number.
        """
        if v is None:
            return "?"
        fmt = fmt or ""
        if fmt.startswith("cond:"):
            for rule in fmt[5:].split("|"):
                test, _, text = rule.partition("?")
                if (test == "<0" and v < 0) or (test == ">=0" and v >= 0):
                    return text
            return ""
        if fmt.startswith("intervaltime"):
            return f"{v / 1000:.2f}".rstrip("0").rstrip(".") + "s"
        fmt = fmt.split(";")[0]
        pct = "%" in fmt or fmt.startswith("P")
        x = v * 100 if pct else v
        if "," in fmt or fmt.startswith("N"):
            s = f"{x:,.2f}".rstrip("0").rstrip(".")
        else:
            s = f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)
        if fmt.startswith("+") and x >= 0:
            s = "+" + s
        return s + ("%" if pct else "")

    def combat_stat_value(self, v, stat_ref):
        """A combat stat bonus, formatted by the stat's own NumberFormat with a sign in front.

        The template says only "{0:combatStatModifier:}", which is a formatter in game code.
        The explorer's reading: the stat's NumberFormat gives the unit, and a gain shows "+".
        """
        m = REF_RE.match(stat_ref) if isinstance(stat_ref, str) else None
        uid = self.by_type_id.get(("CombatStat", m.group(1))) if m else None
        if v is None or not uid:
            return None
        inner = re.match(r"\{0:([^{}]*)\}", self.objects[uid - 1]["raw"].get("NumberFormat") or "")
        text = self.fmt_value(v, inner.group(1) if inner else "")
        return text if v < 0 or text.startswith("+") else "+" + text

    def global_desc(self, node):
        tpl = self.global_templates.get(node.get("StatGroup"))
        if not tpl:
            return None
        return re.sub(r"\{Value(?::([^{}]*))?\}", lambda m: self.fmt_value(num(node.get("Value")), m.group(1)), tpl)

    def context_part(self, o, field, value, target_entity):
        """A bonus context value as a sentence part: the named object, or None if it is not a reference.

        When the id belongs to several types the reference stays unresolved, but if every one of
        those objects carries the same name (Bleed), that name is what the sentence says.
        """
        mm = REF_RE.match(value) if isinstance(value, str) else None
        if not mm:
            return None
        uid, cands, _ = self.resolve(o["type"], field, "", mm.group(1), target_entity)
        if uid:
            t = self.objects[uid - 1]
            return {"t": t["name"], "uid": uid, "type": t["type"]}
        names = {self.objects[self.by_type_id[(t, mm.group(1))] - 1]["name"] for t in cands}
        return {"t": names.pop()} if len(names) == 1 else {"t": mm.group(1)}

    def fill_placeholders(self):
        """Finish bonus sentences whose context the game leaves for the holder to fill.

        The data writes "Placeholder:Placeholder" where the game puts in whatever holds the bonus
        (a thieving location for its distractions, a heist for its heist bonuses). When exactly
        one object in the data lists the bonus's owner, its name goes in; otherwise the sentence
        says "its location" or similar, from the context field's own name. Either way the
        description basis says the explorer filled it in.
        """
        holders = collections.defaultdict(set)
        for src, dst, _rel, npath, *_ in self.rows["edges"]:
            segs = {s.removesuffix("[]") for s in npath.split(".")}
            if src != dst and not segs & CONTEXT_SEGS:
                holders[dst].add(src)
        self.placeholder_counts = collections.Counter()
        for idx, parts in self.placeholder_rows.items():
            row = list(self.rows["modifiers"][idx])
            held_by = sorted(holders.get(row[0], ()))
            notes = set()
            for i, p in enumerate(parts):
                if "placeholder" not in p:
                    continue
                if len(held_by) == 1:
                    h = self.objects[held_by[0] - 1]
                    parts[i] = {"t": h["name"], "uid": h["uid"], "type": h["type"]}
                    notes.add("the one object that lists this")
                    self.placeholder_counts["named from its one holder"] += 1
                else:
                    parts[i] = {"t": "its " + labels.split_words(p["placeholder"]).lower()}
                    notes.add("neutral words, as the data names no single holder")
                    self.placeholder_counts["neutral wording"] += 1
            row[7] = "".join(p["t"] for p in parts)
            row[8] = ("game template (ComponentModifierDescriptions); the part the game fills in from "
                      "the bonus's holder is filled in by the explorer: " + "; ".join(sorted(notes)))
            row[9] = json.dumps(parts) if any(len(p) > 1 for p in parts) else None
            self.rows["modifiers"][idx] = tuple(row)

    def plain_modifier_text(self):
        """Take the game's formatting marks ([b], [color=...], [img]...[/img]) out of every bonus
        sentence and its linkable parts. The templates carry them for the game's own text boxes."""
        for i, row in enumerate(self.rows["modifiers"]):
            desc, parts = row[7], row[9]
            if not desc or "[" not in desc:
                continue
            row = list(row)
            row[7] = labels.plain_text(desc)
            if parts:
                kept = []
                for p in json.loads(parts):
                    p["t"] = labels.strip_marks(p["t"])
                    if p["t"]:
                        kept.append(p)
                row[9] = json.dumps(kept)
                row[7] = labels.plain_text("".join(p["t"] for p in kept))
            self.rows["modifiers"][i] = tuple(row)

    def _modifier(self, o, node, jpath, target_entity):
        st = node["Stat"]
        lc = node.get("LocalContext") if isinstance(node.get("LocalContext"), dict) else {}
        nonnull = frozenset(k for k, v in lc.items() if v is not None)
        tpl = None
        options = self.templates.get((st["StatsType"], st["Name"]), [])
        for combo, t in options:
            if combo == nonnull:
                tpl = t
                break
        if tpl is None:
            subs = [(len(c), t) for c, t in options if c <= nonnull]
            if subs:
                tpl = max(subs)[1]
        desc, parts = None, []
        if tpl:
            def rep(m):
                expr, fmt = m.group(1), m.group(2)
                if expr == "Value":
                    return self.fmt_value(num(node.get("Value")), fmt)
                if expr == "0" and (fmt or "").startswith("combatStatModifier"):
                    return self.combat_stat_value(num(node.get("Value")), lc.get("CombatStat")) or m.group(0)
                names = expr.split(".")
                if names[0] == "LocalContext" and len(names) >= 2:
                    if names[1] == "Component":
                        e = self.entities.get(target_entity)
                        return {"t": e["name"], "entity": target_entity} if e else str(target_entity)
                    v = lc.get(names[1])
                    if v == PLACEHOLDER:
                        # Filled in from whatever holds this bonus, once every reference is known.
                        return {"t": m.group(0), "placeholder": names[1]}
                    return self.context_part(o, names[1], v, target_entity) or m.group(0)
                if names[0] == "FromContext" and len(names) >= 3:
                    # FromContext.Component.Entity.DisplayName reads FromContext.Data.Component.Entity.
                    fc = node.get("FromContext")
                    v = fc.get("Data") if isinstance(fc, dict) else None
                    for n in names[1:-1]:
                        v = v.get(n) if isinstance(v, dict) else None
                    if isinstance(v, str) and v in self.entities:
                        return {"t": self.entities[v]["name"], "entity": v}
                    return self.context_part(o, names[-2], v, target_entity) or m.group(0)
                return m.group(0)
            # Keep the sentence both as text and as parts, so pages can link the names in it.
            pos = 0
            for m in re.finditer(r"\{([^{}:]+)(?::([^{}]*))?\}", tpl):
                parts.append({"t": tpl[pos:m.start()]})
                piece = rep(m)
                parts.append(piece if isinstance(piece, dict) else {"t": piece})
                pos = m.end()
            parts.append({"t": tpl[pos:]})
            parts = [p for p in parts if p["t"]]
            desc = "".join(p["t"] for p in parts)
            if any("placeholder" in p for p in parts):
                self.placeholder_rows[len(self.rows["modifiers"])] = parts
        self.rows["modifiers"].append(
            (o["uid"], "component", st["StatsType"].split(":")[-1], st["Name"], num(node.get("Value")),
             target_entity, json.dumps({k: v for k, v in lc.items() if v is not None}),
             desc, "game template (ComponentModifierDescriptions)" if desc else None,
             json.dumps(parts) if desc and any(len(p) > 1 for p in parts) else None, self.sfid, jpath))

    # ---------- ownership inference ----------
    def infer_owners(self):
        for _ in range(3):
            refs = collections.defaultdict(set)
            for src, dst, *_ in self.rows["edges"]:
                e = self.owner.get(src)
                if e:
                    refs[dst].add(e)
            changed = False
            for o in self.objects:
                if o["entity"] or o["type"] in SHARED_TYPES or o["registered"]:
                    continue
                ents = refs.get(o["uid"], set())
                if len(ents) == 1:
                    o["entity"] = next(iter(ents))
                    o["entity_basis"] = INFERRED_BASIS
                    self.owner[o["uid"]] = o["entity"]
                    changed = True
            if not changed:
                break
        for o in self.objects:
            if not o["entity"] and o["type"] in COMBAT_TYPES:
                o["entity"] = "MelvorBase:Combat"
                o["entity_basis"] = f"loader rule: every {o['type']} is combat data"
                self.owner[o["uid"]] = o["entity"]

    def fill_owners(self):
        """Give an owner to objects the game's lists never name, from their own data.

        Every rule records its basis, so Data view can show the owner was derived.
        """
        own_levels = collections.defaultdict(set)
        for r in self.rows["requirements"]:
            if r[2] == "Level" and r[1] in GATING_FIELDS and r[3] in self.entities:
                own_levels[r[0]].add(r[3])
        by_type = collections.defaultdict(set)
        for o in self.objects:
            if o["entity"]:
                by_type[o["type"]].add(o["entity"])

        def assign(o, entity, basis):
            o["entity"], o["entity_basis"] = entity, basis
            self.owner[o["uid"]] = entity

        for o in self.objects:
            if o["entity"] or o["type"] in SHARED_TYPES:
                continue
            t = o["type"]
            if t.endswith("Recipe") and len(own_levels.get(o["uid"], ())) == 1:
                assign(o, next(iter(own_levels[o["uid"]])), "derived: its only level requirement is in this skill")
            elif t == "MasteryGuildTask":
                # The skill its goals name, as m2db.guild ties a task. The start of a task's id is
                # only how the id is spelled, so a task whose goals name no skill gets no owner.
                named = self.task_goal_entity(o["raw"])
                if named:
                    assign(o, named, "derived: the task's goal names this skill")
            elif len(by_type.get(t, ())) == 1:
                assign(o, next(iter(by_type[t])), f"derived: every other {t} belongs to this entity")

    def task_goal_entity(self, raw):
        """The one entity a task's goal slots name in Data.Component.Entity, or None if none or several."""
        found = set()
        for slot in labels.TASK_SLOTS:
            goal = raw.get(slot)
            data = goal.get("Data") if isinstance(goal, dict) and isinstance(goal.get("Data"), dict) else {}
            comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
            if isinstance(comp.get("Entity"), str):
                found.add(comp["Entity"])
        return next(iter(found)) if len(found) == 1 and next(iter(found)) in self.entities else None

    def name_tasks(self):
        """A Mastery Guild task has no name in the file; name it after its goals.

        Each goal slot (Goal, ConditionGoal, TriggerGoal) becomes a short phrase from
        labels.TASK_PHRASES; a goal type with no phrase falls back to its own name split
        into words. The phrases are the explorer's wording over the goal's own fields.
        """
        self.task_goal_types_without_phrase = collections.Counter()
        for o in self.objects:
            if o["type"] != "MasteryGuildTask" or not o["name_is_id"]:
                continue
            phrases = []
            for slot in labels.TASK_SLOTS:
                goal = o["raw"].get(slot)
                if not isinstance(goal, dict) or not isinstance(goal.get("Data"), dict):
                    continue
                data = goal["Data"]
                comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
                ent = comp.get("Entity")
                skill = self.entities[ent]["name"] if ent in self.entities else None

                def name_of(field, value, ent=ent):
                    m = REF_RE.match(value)
                    if not m:
                        return value
                    uid, cands, _ = self.resolve(o["type"], field, "", m.group(1), ent)
                    if uid:
                        return self.objects[uid - 1]["name"]
                    # ambiguous between object types: fine if they all carry the same name
                    names = {self.objects[self.by_type_id[(t, m.group(1))] - 1]["name"] for t in cands}
                    return names.pop() if len(names) == 1 else None

                stat = data.get("Statistic") if isinstance(data.get("Statistic"), str) else None
                key = labels.task_phrase_key(goal.get("Type", ""), stat)
                phrase = labels.render_task_phrase(labels.TASK_PHRASES[key], data, name_of, skill) if key else None
                if not phrase:
                    label = (stat or goal.get("Type", "")).split(":")[-1]
                    self.task_goal_types_without_phrase[label] += 1
                    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label).lower()
                    n = next((num(data.get(k)) for k in ("MaxProgress", "Value", "Count", "Level")
                              if num(data.get(k)) is not None), None)
                    phrase = words[:1].upper() + words[1:] + (f": {int(n):,}" if n is not None else "")
                phrases.append(phrase)
            if phrases:
                # Many tasks share a goal at different difficulties; the task's own category tells them apart.
                m = REF_RE.match(o["raw"].get("Category") or "")
                cat = self.by_type_id.get(("MasteryGuildCategory", m.group(1))) if m else None
                suffix = f" ({self.objects[cat - 1]['name']})" if cat else ""
                o["name"], o["name_is_id"] = labels.TASK_JOIN.join(phrases) + suffix, 2

    # ---------- is the object reachable from the game's own lists? ----------
    def mark_in_game(self):
        """An object counts as in the game when an EntityConfig list names it, or when
        something that is in the game refers to it (a combat area listing a monster)."""
        out = collections.defaultdict(list)
        for src, dst, *_ in self.rows["edges"]:
            out[src].append(dst)
        frontier = []
        for o in self.objects:
            if o["registered"]:
                o["in_game"], o["in_game_basis"] = 1, "named in an EntityConfig list"
                frontier.append(o["uid"])
        while frontier:
            nxt = []
            for uid in frontier:
                for dst in out.get(uid, ()):
                    t = self.objects[dst - 1]
                    if not t["in_game"]:
                        t["in_game"] = 1
                        t["in_game_basis"] = "derived: referred to by an object that is in the game"
                        nxt.append(dst)
            frontier = nxt
        self.mark_outward_only(out)

    def mark_outward_only(self, out):
        """Record the things that only point outward (see outward_only_rule), with their basis.

        in_game stays 0 for them, so nothing that tests in_game changes.
        """
        has_in = {dst for dsts in out.values() for dst in dsts}
        for uid in self.outward_only_rule(self.objects, out, has_in):
            o = self.objects[uid - 1]
            o["outward_only"], o["outward_only_basis"] = 1, OUTWARD_ONLY_BASIS

    @staticmethod
    def outward_only_rule(objects, out, has_in):
        """uids of the things that only point outward. A thing qualifies when all of these hold:
        1. no EntityConfig list names it (registered 0) and it is not in the game (in_game 0);
        2. no object of its type is named by a list;
        3. nothing refers to it, and nothing refers to any object of its type;
        4. it refers to at least one thing, and every thing it refers to is in the game.
        `out` is {src uid: [dst uid, ...]} over every edge; `has_in` the uids some edge points at."""
        by_type = collections.defaultdict(list)
        for o in objects:
            by_type[o["type"]].append(o)
        found = []
        for objs in by_type.values():
            if any(o["registered"] or o["uid"] in has_in for o in objs):
                continue
            for o in objs:
                dsts = out.get(o["uid"], ())
                if not o["in_game"] and dsts and all(objects[d - 1]["in_game"] == 1 for d in dsts):
                    found.append(o["uid"])
        return found

    # ---------- derived cross-skill links ----------
    def skill_links(self):
        out = self.rows["skill_links"]
        eff = lambda uid: self.objects[uid - 1]["about_entity"] or self.owner.get(uid)
        # Items and shop purchases belong to no skill; what they *affect* is given by the
        # target entities of their own bonuses, so a requirement on them links to those.
        mod_targets = collections.defaultdict(set)
        for r in self.rows["modifiers"]:
            if r[5] in self.entities:
                mod_targets[r[0]].add(r[5])

        def targets(uid):
            o = self.objects[uid - 1]
            if o["type"] in ("Item", "ShopPurchase") and mod_targets.get(uid):
                return [(t, " (gates a bonus that applies here)") for t in sorted(mod_targets[uid])]
            return [(eff(uid), "")]
        for i, r in enumerate(self.rows["requirements"], 1):
            obj_uid, field, rtype, ent, level, target = r[0], r[1], r[2], r[3], r[4], r[5]
            for to, note in targets(obj_uid):
                if rtype == "Level" and ent:
                    out.append((ent, to, "level_requirement", obj_uid, None,
                                f"{field}: level {level}{note}", "requirements", i))
                elif target:
                    frm = self.owner.get(target) or ent
                    if frm:
                        out.append((frm, to, "object_requirement", obj_uid, target,
                                    f"{field}: {rtype}{note}", "requirements", i))
                elif ent:
                    out.append((ent, to, "object_requirement", obj_uid, None,
                                f"{field}: {rtype}{note}", "requirements", i))
        for i, r in enumerate(self.rows["modifiers"], 1):
            obj_uid, target_entity = r[0], r[5]
            frm = eff(obj_uid)
            if frm and target_entity in self.entities:
                out.append((frm, target_entity, "modifier", obj_uid, None, r[7] or r[3], "modifiers", i))
        produced = collections.defaultdict(set)
        for r in self.rows["item_sources"]:
            e = self.owner.get(r[1])
            if e:
                produced[r[0]].add(e)
        seen = set()
        for i, r in enumerate(self.rows["item_uses"], 1):
            item_uid, obj_uid, role = r[0], r[1], r[2]
            if role != "consume":
                continue
            to = eff(obj_uid)
            if not to:
                continue
            # By the skill's name, as the skill list orders skills (a set has no order of its own).
            for frm in sorted(produced.get(item_uid, ()), key=lambda e: ((self.entities.get(e) or {}).get("name") or e, e)):
                k = (frm, to, item_uid, obj_uid)
                if k not in seen:
                    seen.add(k)
                    out.append((frm, to, "item_flow", obj_uid, item_uid, r[3], "item_uses", i))

    # ---------- typed tables ----------
    def typed_tables(self):
        lvl = {}
        for r in self.rows["requirements"]:
            if r[2] == "Level" and r[1] in GATING_FIELDS and r[3] == self.owner.get(r[0]) and r[4] is not None:
                lvl[r[0]] = max(lvl.get(r[0], 0), r[4])
        # A purchase names only its subcategory; the subcategory object names the category.
        shop_category = {"MelvorBase:" + sc["Id"]: sc.get("Category")
                         for sc in self.d["Objects"].get("ShopSubcategory", [])}
        for o in self.objects:
            raw, t, jp = o["raw"], o["type"], o["json_path"]
            if t == "Item":
                sf = raw.get("SellsFor") or {}
                self.rows["items"].append(
                    (o["uid"], sf.get("Currency"), num(sf.get("Quantity")),
                     json.dumps([k.split(":")[-1] for k in (raw.get("Capabilities") or {})]),
                     1 if raw.get("IgnoreCompletion") else 0, self.sfid, jp))
            elif t == "Enemy":
                self.rows["monsters"].append(
                    (o["uid"], json.dumps({e["Key"].split(":")[-1]: e["Value"] for e in raw.get("Levels") or []}),
                     raw.get("DamageType"), raw.get("Element"), self.sfid, jp))
            elif t == "ShopPurchase":
                sub = raw.get("Subcategory")
                self.rows["shop_purchases"].append(
                    (o["uid"], shop_category.get(sub), sub, raw.get("DefaultBuyLimit"),
                     1 if raw.get("AllowBulkPurchase") else 0, self.sfid, jp))
            if t.endswith("Recipe"):
                interval = raw.get("BaseInterval")
                self.rows["recipes"].append(
                    (o["uid"], t, o["entity"], raw.get("Category") or raw.get("Location"),
                     raw.get("Subcategory"), num(raw.get("BaseExperience")), num(interval),
                     lvl.get(o["uid"]), self.sfid, jp))


def build(game_dir: str | None, db_path: str, keep_extract: bool = True):
    game_dir = pck.find_game_dir(game_dir)
    exe = os.path.join(game_dir, "Melvor2.exe")
    info = pck.read_index(exe)
    raw = pck.read_file(info, DATA_PACKAGE)
    sha = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8-sig"))
    entry = info.entries[DATA_PACKAGE]

    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    if keep_extract:
        ext_dir = os.path.join(os.path.dirname(os.path.abspath(db_path)), "extracted")
        os.makedirs(ext_dir, exist_ok=True)
        with open(os.path.join(ext_dir, "MelvorBase.json"), "wb") as f:
            f.write(raw)

    tmp = db_path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    db = sqlite3.connect(tmp)
    db.executescript(SCHEMA)
    origin = "Melvor Idle 2 game install (read-only)"
    db.execute("INSERT INTO source_files VALUES (1,?,?,?,?,?,?,?)",
               ("res://" + DATA_PACKAGE, exe, f"Godot PCK v{info.format_version} embedded in executable",
                entry.offset, entry.size, sha, origin))

    # The game's own goal and condition text (Locale/en_GB.po in the PCK); the table is empty, and
    # meta says why, where the catalog is missing or unreadable.
    text = gametext.load(db, info, pck.read_file, 2)

    L = Loader(data, 1)
    L.build_templates()
    L.load_objects()
    L.name_upgrades()
    L.load_entities()
    L.collect_path_values()
    L.process()
    L.fill_placeholders()
    L.plain_modifier_text()
    L.infer_owners()
    L.fill_owners()
    L.name_tasks()
    L.mark_in_game()
    L.typed_tables()
    L.skill_links()

    st = os.stat(exe)
    meta = {
        "game": "Melvor Idle 2",
        "game_dir": game_dir,
        "executable": exe,
        "executable_size": st.st_size,
        "executable_mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "godot_version": info.godot_version,
        "data_namespace": data.get("Namespace"),
        "data_package": "res://" + DATA_PACKAGE,
        "data_package_sha256": sha,
        "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "sourcing_rule": "Nothing comes from the original Melvor Idle, any wiki or the web.",
        "game_text": text["status"],
        "game_text_catalog": "res://" + gametext.CATALOG,
        "game_text_catalog_sha256": text.get("sha256") or "",
        "game_text_rows": text.get("rows", 0),
        "task_goal_types_without_phrase": json.dumps(dict(L.task_goal_types_without_phrase)),
        "unclassified_item_paths": json.dumps(
            [{"type": t, "path": p, "count": n} for (t, p), n in L.unclassified_item_paths.most_common()]),
    }
    db.executemany("INSERT INTO meta VALUES (?,?)", [(k, str(v)) for k, v in meta.items()])
    db.executemany("INSERT INTO entities VALUES (?,?,?,?,1,?)",
                   [(e["id"], e["name"], e["is_skill"], e["config_keys"], e["json_path"])
                    for e in L.entities.values()])
    db.executemany(
        "INSERT INTO objects VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)",
        [(o["uid"], o["type"], o["id"], o["ref"], o["name"], o["name_is_id"], o["description"], o["icon"],
          o["entity"], o["entity_basis"], o["about_entity"], o["registered"],
          o["in_game"], o["in_game_basis"], o["outward_only"], o["outward_only_basis"],
          json.dumps(o["raw"], ensure_ascii=False), o["json_path"]) for o in L.objects])
    db.executemany("INSERT INTO objects_fts(rowid,name,id,type,description) VALUES (?,?,?,?,?)",
                   [(o["uid"], o["name"], re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", o["id"]), o["type"],
                     o["description"] or "") for o in L.objects])
    db.executemany("INSERT INTO drop_tables VALUES (?,?,?,?,?,?,?,1,?)",
                   [(t["id"], t["owner_uid"], t["label"], t["kind"], t["roll_chance"], t["roll_chance_field"],
                     t["total_weight"], t["json_path"]) for t in L.drop_tables.values()])
    simple = {
        "entity_members": 6, "items": 7, "monsters": 6, "recipes": 10, "shop_purchases": 7,
    }
    for table, n in simple.items():
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * n)})", L.rows[table])
    auto = {"item_sources": 15, "item_uses": 7, "currency_amounts": 8, "requirements": 11,
            "modifiers": 12, "edges": 6, "entity_refs": 5, "unresolved_refs": 8, "skill_links": 8}
    for table, n in auto.items():
        db.executemany(f"INSERT INTO {table} VALUES (NULL,{','.join('?' * n)})", L.rows[table])
    # shop category comes from the subcategory object where the file gives one
    db.commit()
    # The tags table reads the tables above (and the explorer's rules over them), so it comes last.
    from . import tags
    tags.build(db)
    db.commit()
    db.execute("VACUUM")
    db.close()
    try:
        os.replace(tmp, db_path)
    except PermissionError:
        sys.exit(f"Could not replace {db_path}: it is open in another program, most likely the explorer "
                 f"server. Stop the server and run the build again. (The new database is at {tmp}.)")
    return report(db_path)


def report(db_path):
    db = sqlite3.connect(db_path)
    lines = []
    for t in ("objects", "entities", "items", "monsters", "recipes", "shop_purchases", "drop_tables",
              "item_sources", "item_uses", "requirements", "modifiers", "edges", "unresolved_refs",
              "skill_links", "tags", "game_text"):
        lines.append(f"{t:18} {db.execute(f'SELECT count(*) FROM {t}').fetchone()[0]}")
    unknown = db.execute("SELECT count(*) FROM items i WHERE NOT EXISTS "
                         "(SELECT 1 FROM item_sources s WHERE s.item_uid=i.object_uid)").fetchone()[0]
    lines.append(f"items with no acquisition source in the game files: {unknown}")
    status = db.execute("SELECT value FROM meta WHERE key='game_text'").fetchone()
    lines.append(f"game text: {status[0] if status else 'not read'}")
    db.close()
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--game-dir", help="Melvor Idle 2 install folder (contains Melvor2.exe)")
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    args = ap.parse_args(argv)
    print(build(args.game_dir, args.db))


if __name__ == "__main__":
    sys.exit(main())
