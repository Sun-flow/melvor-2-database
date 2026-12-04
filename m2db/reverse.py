"""Reverse lookups: lists a page can only get by asking what points at it.

- `contains`: the members of a category or location (a shop subcategory's purchases, a
  spellbook's spells), from one table of (container type, relation, member types, heading).
- `unlocks`: the things whose requirements name this thing.
- `currency_flows`: where a currency is earned and where it is spent.
- `named_in`: quest goals and Mastery Guild tasks that name this thing.

`page_extras(o)` returns only the keys that have something in them, so most pages gain
nothing. Lookups that every page asks are loaded once per database and kept.
"""
from __future__ import annotations

import json

from . import labels

GATING_FIELDS = ("Requirements", "UnlockRequirements", "AccessRequirements")
RECIPES = ("ArtisanRecipe", "HerbloreRecipe", "CookingRecipe", "FiremakingRecipe")

# What each kind of container lists. `paths` are the json paths of the edge, as the edges
# table writes them; `out` means the container names its members (the edge starts at the
# container), otherwise each member names its container. `members` of None takes any type.
# CombatStat is left out on purpose: a stat named by hundreds of items is a different list.
CONTAINS = [
    {"container": "ShopCategory", "key": "subcategories", "heading": "Subcategories",
     "rel": "Category", "paths": (".Category",), "members": ("ShopSubcategory",)},
    {"container": "ShopSubcategory", "key": "purchases", "heading": "Purchases",
     "rel": "Subcategory", "paths": (".Subcategory",), "members": ("ShopPurchase",)},
    {"container": "SpellBook", "key": "spells", "heading": "Spells",
     "rel": "Book", "paths": (".Book",), "members": ("MagicSpell",)},
    {"container": "MasteryGuildCategory", "key": "tasks", "heading": "Tasks",
     "rel": "Category", "paths": (".Category",), "members": ("MasteryGuildTask",)},
    {"container": "FarmingCategory", "key": "plots", "heading": "Plots",
     "rel": "Category", "paths": (".Category",), "members": ("FarmingPlot",)},
    {"container": "FarmingCategory", "key": "crops", "heading": "Crops",
     "rel": "Category", "paths": (".Category",), "members": ("FarmingRecipe",)},
    {"container": "ThievingLocation", "key": "targets", "heading": "Targets",
     "rel": "Category", "paths": (".Category",), "members": ("ThievingRecipe",)},
    {"container": "ThievingLocation", "key": "distractions", "heading": "Distractions",
     "rel": "AvailableDistractions", "paths": (".AvailableDistractions[]",), "members": ("ThievingDistraction",),
     "out": True},
    {"container": "HuntingLocation", "key": "animals", "heading": "Animals",
     "rel": "Location", "paths": (".Location",), "members": ("HuntingAnimal",)},
    {"container": "FishingLocation", "key": "spots", "heading": "Fishing spots",
     "rel": "Location", "paths": (".Location",), "members": ("FishingRecipe",)},
    {"container": "AgilityLocation", "key": "courses", "heading": "Courses",
     "rel": "Location", "paths": (".Location",), "members": ("AgilityCourse",)},
    {"container": "RecipeCategory", "key": "recipes", "heading": "Recipes",
     "rel": "Category", "paths": (".Category",), "members": RECIPES},
    {"container": "RecipeCategory", "key": "potion-groups", "heading": "Potion groups",
     "rel": "Category", "paths": (".Category",), "members": ("HerblorePotionGroup",)},
    {"container": "RecipeCategory", "key": "constellations", "heading": "Constellations",
     "rel": "Category", "paths": (".Category",), "members": ("AstrologyConstellation",)},
    {"container": "RecipeSubcategory", "key": "recipes", "heading": "Recipes",
     "rel": "Subcategory", "paths": (".Subcategory",), "members": RECIPES},
    {"container": "MiningRecipeCategory", "key": "recipes", "heading": "Recipes",
     "rel": "Category", "paths": (".Category",), "members": ("MiningRecipe",)},
    {"container": "WoodcuttingRecipeCategory", "key": "recipes", "heading": "Recipes",
     "rel": "Category", "paths": (".Category",), "members": ("WoodcuttingRecipe",)},
    {"container": "FarmingMillCategory", "key": "recipes", "heading": "Recipes",
     "rel": "Category", "paths": (".Category",), "members": ("GrainMillRecipe",)},
    {"container": "RecipeGoalCategory", "key": "recipes", "heading": "Recipes",
     "rel": "GoalCategories", "paths": (".GoalCategories[]",), "members": ("ArtisanRecipe",)},
    {"container": "HerblorePotionGroup", "key": "potions", "heading": "Potions",
     "rel": "PotionGroup", "paths": (".PotionGroup",), "members": ("HerbloreRecipe",)},
    {"container": "CombatAreaCategory", "key": "areas", "heading": "Combat areas",
     "rel": "Category", "paths": (".Category",), "members": ("CombatArea",)},
    {"container": "CombatAreaCategory", "key": "dungeons", "heading": "Dungeons",
     "rel": "Category", "paths": (".Category",), "members": ("Dungeon",)},
    {"container": "QuestCategory", "key": "quests", "heading": "Quests",
     "rel": "Category", "paths": (".Category",), "members": ("Quest",)},
    {"container": "HuntingTool", "key": "animals", "heading": "Animals hunted with this tool",
     "rel": "Tool", "paths": (".Tool",), "members": ("HuntingAnimal",)},
    {"container": "HuntingTrapType", "key": "animals", "heading": "Animals caught with this trap type",
     "rel": "TrapType", "paths": (".TrapType",), "members": ("HuntingAnimal",)},
    {"container": "HuntingTrapType", "key": "traps", "heading": "Traps of this type",
     "rel": "TrapType", "paths": (".Capabilities.<cap>.TrapType",), "members": ("Item",)},
    {"container": "NPC", "key": "quests", "heading": "Quests this character speaks in",
     "rel": "Npc", "paths": (".Steps[].Dialogue[].Npc", ".CompletionDialogue[].Npc"), "members": ("Quest",),
     "count_label": "Lines"},
    {"container": "WeaponType", "key": "weapons", "heading": "Weapons",
     "rel": "Type", "paths": (".Capabilities.<cap>.Type",), "members": ("Item",)},
    {"container": "EquipmentType", "key": "items", "heading": "Items",
     "rel": "Type", "paths": (".Capabilities.<cap>.Type",), "members": ("Item",)},
    {"container": "EquipmentType", "key": "slots", "heading": "Slots",
     "rel": "FitsType", "paths": (".FitsType",), "members": ("EquipmentSlot",)},
    {"container": "AmmoType", "key": "ammo", "heading": "Ammo of this type",
     "rel": "AmmoType", "paths": (".Capabilities.<cap>.AmmoType",), "members": ("Item",)},
    {"container": "AmmoType", "key": "weapons", "heading": "Weapons that use this ammo",
     "rel": "RequiredAmmoType", "paths": (".Capabilities.<cap>.RequiredAmmoType",), "members": ("Item",)},
    {"container": "ToolbeltSlotCategory", "key": "slot-types", "heading": "Slot types",
     "rel": "Category", "paths": (".Category",), "members": ("ToolbeltSlotType",)},
    {"container": "ToolbeltSlotType", "key": "items", "heading": "Items that fit",
     "rel": "FitsInSlot", "paths": (".Capabilities.<cap>.FitsInSlot",), "members": ("Item",)},
    {"container": "ToolbeltSlotType", "key": "slots", "heading": "Slots",
     "rel": "FitsType", "paths": (".FitsType",), "members": ("ToolbeltSlot",)},
    {"container": "RanchingCategory", "key": "animals", "heading": "Animals",
     "rel": "Category", "paths": (".Category",), "members": ("RanchingAnimal",)},
    {"container": "RanchingCategory", "key": "enclosures", "heading": "Enclosures",
     "rel": "Category", "paths": (".Category",), "members": ("RanchingEnclosure",)},
    {"container": "BankTagCategory", "key": "items", "heading": "Items",
     "rel": "BankTag", "paths": (".BankTags[].BankTag",), "members": ("Item",)},
    {"container": "ThievingRecipeType", "key": "targets", "heading": "Targets",
     "rel": "RecipeType", "paths": (".RecipeType",), "members": ("ThievingRecipe",)},
    {"container": "AstrologyEventType", "key": "events", "heading": "Events",
     "rel": "EventType", "paths": (".EventType",), "members": None},
    {"container": "PrayerSlotType", "key": "prayers", "heading": "Prayers",
     "rel": "FitsInSlot", "paths": (".FitsInSlot",), "members": ("Prayer",)},
    {"container": "PrayerSlotType", "key": "slots", "heading": "Slots",
     "rel": "FitsType", "paths": (".FitsType",), "members": ("PrayerSlot",)},
    {"container": "CombatStatCategory", "key": "stats", "heading": "Stats",
     "rel": "Category", "paths": (".Category",), "members": ("CombatStat",)},
    {"container": "RanchingAnimal", "key": "enclosures", "heading": "Enclosures",
     "rel": "Animals", "paths": (".Animals[]",), "members": ("RanchingEnclosure",)},
    {"container": "RanchingEnclosure", "key": "animals", "heading": "Animals",
     "rel": "Animals", "paths": (".Animals[]",), "members": ("RanchingAnimal",), "out": True},
    {"container": "ThievingRecipe", "key": "heist-bonuses", "heading": "Heist bonuses",
     "rel": "HeistBonuses", "paths": (".HeistBonuses[]",), "members": ("ThievingHeistBonus",), "out": True},
    {"container": "ThievingHeistBonus", "key": "heists", "heading": "Heists",
     "rel": "HeistBonuses", "paths": (".HeistBonuses[]",), "members": ("ThievingRecipe",)},
]
CONTAINS_BY_TYPE: dict = {}
for _spec in CONTAINS:
    CONTAINS_BY_TYPE.setdefault(_spec["container"], []).append(_spec)

# A list keeps at most this many rows (the largest, a Mastery Guild difficulty's tasks, has
# 859, all kept so the table's filter finds any of them). A list longer than BY_SKILL_FROM
# also gets a count by skill.
LIST_CAP = 1000
BY_SKILL_FROM = 50
COST_PARTS = 3

# Requirement fields that do not gate the thing itself, and what they are for, read from the
# side of the thing they name.
OTHER_FIELDS = {
    "AutomationRequirements": "Needed to automate",
    "FreeAutoWateringRequirements": "Needed for free automatic watering",
    "TraplessRequirements": "Needed to hunt without a trap",
    "BlockSlots.UnlockRequirements": "Needed to unlock a task block slot",
    "DisplayRequirements": "Needed for these to be shown",
    "HighlightRequirements": "Needed for these to be highlighted",
    "SecondaryRequirements": "Secondary requirements of",
    "PriorityRequirements": "Priority requirements of",
}

# Where a currency is earned or spent, by the kind of thing the row belongs to. A row's
# group is (role, object type) or, where one type pays in two ways, (role, type, detail).
FLOW_GROUPS = [
    ("produce", "Item", "SellsFor", "sale", "Item sale values"),
    ("produce", "Enemy", None, "monsters", "Monsters"),
    ("produce", "Dungeon", None, "dungeons", "Dungeons"),
    ("produce", "ThievingRecipe", None, "thieving", "Thieving"),
    ("produce", "Quest", None, "quests", "Quests"),
    ("produce", "FiremakingRecipe", None, "firemaking", "Firemaking"),
    ("produce", "Item", None, "items", "Items that give it when used"),
    ("produce", "SlayerMaster", None, "slayer", "Slayer tasks"),
    ("consume", "ShopPurchase", None, "shop", "Shop"),
    ("consume", "ItemUpgrade", None, "upgrades", "Item upgrades"),
    ("consume", "FarmingPlot", None, "plots", "Farming plots"),
    ("consume", "Quest", None, "quests", "Quests"),
    ("consume", "RanchingAnimal", None, "ranch-animals", "Ranch animals"),
    ("consume", "RanchingLand", None, "ranch-land", "Ranch land"),
    ("consume", "FiremakingBonfire", None, "bonfires", "Bonfires"),
    ("consume", "Prayer", None, "prayers", "Prayers"),
    ("consume", "SlayerMaster", "RerollCost", "slayer-reroll", "Slayer task rerolls"),
    ("consume", "SlayerMaster", "BlockCost", "slayer-block", "Slayer task blocks"),
]
SALE_CAP = 100
# Edges that name a currency as a reward without an amount: (relation, source type).
REWARD_EDGES = [("RewardCurrency", "SlayerMaster")]

# Quest goals and guild task goals, by the start of their json path.
GOAL_PATHS = {
    "Quest": (".Steps[].TasksInOrder[].Goals[].",),
    "MasteryGuildTask": (".Goal.", ".ConditionGoal.", ".TriggerGoal."),
}
NAMED_IN_LISTS = [("Quest", "quests", "Named in quest goals"),
                  ("MasteryGuildTask", "tasks", "Named in Mastery Guild tasks")]
NAMED_CAP = 100

_cache: dict = {}


def _srv():
    from . import server
    return server


def _loaded(name, build):
    """A lookup built once per database file."""
    key = (_srv().DB_PATH, name)
    if key not in _cache:
        _cache[key] = build()
    return _cache[key]


def _entity_names():
    return _loaded("entities", lambda: {r["id"]: r["name"] for r in _srv().q("SELECT id, name FROM entities")})


def _qty(v):
    if v is None:
        return ""
    return f"{int(v):,}" if float(v).is_integer() else f"{v:g}"


def _in(values):
    return ",".join("?" * len(values))


# ---------------------------------------------------------------- members of a container

def _needs(uids):
    """{uid: [{entity, name, level}]}: the skill levels each thing needs to be used."""
    out = {}
    if not uids:
        return out
    names = _entity_names()
    rows = _srv().q(f"""SELECT object_uid, entity, max(level) AS level, min(id) AS id FROM requirements r
                        WHERE type='Level' AND entity IS NOT NULL AND level IS NOT NULL
                        AND field IN {tuple(GATING_FIELDS)} AND object_uid IN ({_in(uids)})
                        AND level = (SELECT max(level) FROM requirements x WHERE x.object_uid=r.object_uid
                                     AND x.entity=r.entity AND x.type='Level' AND x.field IN {tuple(GATING_FIELDS)})
                        GROUP BY 1, 2 ORDER BY 1, 3 DESC""", *uids)
    for r in rows:
        out.setdefault(r["object_uid"], []).append(
            {"entity": r["entity"], "name": names.get(r["entity"], r["entity"].split(":")[-1]), "level": r["level"],
             "req": _srv().reqs.brief(r["id"])})
    return out


def _other_needs(uids):
    """{uid: {"lines": [...], "more": n}}: each thing's gating requirements besides skill levels, in words."""
    out = {}
    if not uids:
        return out
    srv = _srv()
    rows = srv.q(f"""SELECT * FROM requirements WHERE type<>'Level' AND field IN {tuple(GATING_FIELDS)}
                     AND object_uid IN ({_in(uids)}) ORDER BY id""", *uids)
    for r in rows:
        c = out.setdefault(r["object_uid"], {"lines": [], "more": 0})
        if len(c["lines"]) >= COST_PARTS:
            c["more"] += 1
            continue
        parts = srv.req_parts(r)
        c["lines"].append(dict({"parts": parts, "text": srv.parts_text(parts), "is_or": r["is_or"], "req": srv.reqs.of(r["id"])},
                               **_or_group(srv, r)))
    for c in out.values():
        srv.reqs.slim_lines(c["lines"])
    return out


def _or_group(srv, r):
    """{"or_group": ...} for a requirement in an "or" run (reqs.or_group), so its alternatives go with it; else {}."""
    group = srv.reqs.or_group(r["id"])
    return {"or_group": group} if group else {}


def _costs(uids):
    """{uid: {"parts": [...], "more": n}}: currencies and items each thing uses up."""
    out = {}
    if not uids:
        return out
    srv = _srv()
    rows = srv.q(f"""SELECT c.object_uid, c.qty_min, c.qty_max, o.uid, o.name, o.type FROM currency_amounts c
                     JOIN objects o ON o.uid=c.currency_uid WHERE c.role='consume' AND c.object_uid IN ({_in(uids)})
                     ORDER BY c.id""", *uids)
    rows += srv.q(f"""SELECT u.object_uid, u.quantity AS qty_min, u.quantity AS qty_max, o.uid, o.name, o.type
                      FROM item_uses u JOIN objects o ON o.uid=u.item_uid
                      WHERE u.role='consume' AND coalesce(u.detail,'') NOT LIKE 'AutomationCosts%'
                      AND u.object_uid IN ({_in(uids)}) ORDER BY u.id""", *uids)
    for r in rows:
        c = out.setdefault(r["object_uid"], {"parts": [], "more": 0})
        if len(c["parts"]) >= COST_PARTS:
            c["more"] += 1
            continue
        amount = _qty(r["qty_min"]) + ("–" + _qty(r["qty_max"]) if r["qty_max"] not in (None, r["qty_min"]) else "")
        sep = " × " if r["type"] == "Item" else " "
        c["parts"].append({"amount": amount + sep if amount else "", "uid": r["uid"], "name": r["name"], "type": r["type"]})
    return out


def _member_rows(spec, uid):
    """The things a container lists, each with n, the number of its tags there (m2db.tags: the
    parent relation or member_of tags the list reads, tags.contains_rel), through query.select."""
    from . import query, tags
    srv = _srv()
    rel = tags.contains_rel(spec)
    where = {"qualifier": tags.contains_key(spec)} if rel == "member_of" else {}
    counts = {}
    for r in query.select(srv.q, rel=rel, target=uid, where=where, columns=("uid",)):
        counts[r["uid"]] = counts.get(r["uid"], 0) + 1
    if not counts:
        return []
    members = spec["members"]
    type_filter = f"AND o.type IN ({_in(members)})" if members else ""
    rows = srv.q(f"SELECT {srv.SUMMARY} FROM objects o WHERE o.uid IN ({_in(list(counts))}) {type_filter}",
                 *counts, *(members or ()))
    for r in rows:
        r["n"] = counts[r["uid"]]
    return rows


def contains(uid, type_name):
    """The member lists of a container, one per matching row of CONTAINS."""
    out = []
    for spec in CONTAINS_BY_TYPE.get(type_name, []):
        rows = _member_rows(spec, uid)
        if not rows:
            continue
        uids = [r["uid"] for r in rows]
        needs = _needs(uids)
        for r in rows:
            r["needs"] = needs.get(r["uid"], [])
        rows.sort(key=lambda r: (max((n["level"] for n in r["needs"]), default=-1), r["entity_name"] or "",
                                 r["name"].lower(), r["uid"]))
        total = len(rows)
        kept = rows[:LIST_CAP]
        costs = _costs([r["uid"] for r in kept])
        others = _other_needs([r["uid"] for r in kept])
        for r in kept:
            c = costs.get(r["uid"])
            r["cost"] = c["parts"] if c else []
            r["cost_more"] = c["more"] if c else 0
            n = others.get(r["uid"])
            r["requires"] = n["lines"] if n else []
            r["requires_more"] = n["more"] if n else 0
            if not spec.get("count_label"):
                r.pop("n")
        entry = {"key": spec["key"], "heading": spec["heading"], "total": total, "rows": kept,
                 "member_types": sorted({r["type"] for r in rows}), "rel": spec["rel"], "paths": list(spec["paths"]),
                 "direction": "out" if spec.get("out") else "in"}
        if spec.get("count_label"):
            entry["count_label"] = spec["count_label"]
        by = {}
        for r in rows:
            if r["entity"]:
                by.setdefault(r["entity"], {"entity": r["entity"], "name": r["entity_name"], "count": 0})["count"] += 1
        if total > BY_SKILL_FROM and len(by) > 1:
            entry["by_skill"] = sorted(by.values(), key=lambda x: (-x["count"], x["name"] or ""))
        out.append(entry)
    return out


# ---------------------------------------------------------------- unlocks

def _unlock_rows():
    srv = _srv()
    rows = srv.q("SELECT * FROM requirements WHERE target_uid IS NOT NULL ORDER BY object_uid, id")
    by = {}
    for r in rows:
        if r["object_uid"] == r["target_uid"]:
            continue  # a thing's requirement naming itself is on its own Requirements list
        by.setdefault(r["target_uid"], []).append(r)
    return by


def unlocks(uid):
    """Things whose requirements name this thing: those it gates, then other requirement fields."""
    rows = _loaded("unlocks", _unlock_rows).get(uid)
    if not rows:
        return None
    srv = _srv()
    things = {r["object_uid"] for r in rows}
    found = {o["uid"]: o for o in srv.q(f"SELECT {srv.SUMMARY} FROM objects o WHERE o.uid IN ({_in(things)})", *things)}
    gives, gives_more = {}, {}
    for m in srv.q(f"""SELECT object_uid, description, description_parts FROM modifiers
                       WHERE object_uid IN ({_in(things)}) AND description IS NOT NULL ORDER BY id""", *things):
        g = gives.setdefault(m["object_uid"], [])
        if len(g) < 3:
            g.append({"text": m["description"],
                      "parts": json.loads(m["description_parts"]) if m["description_parts"] else None})
        else:
            gives_more[m["object_uid"]] = gives_more.get(m["object_uid"], 0) + 1
    gating, other = {}, {}
    for r in rows:
        line = {"parts": srv.req_parts(r), "is_or": r["is_or"], "field": r["field"], "json_path": r["json_path"],
                "req": srv.reqs.of(r["id"]), **_or_group(srv, r)}
        line["text"] = srv.parts_text(line["parts"])
        bucket = gating if r["field"] in GATING_FIELDS else other.setdefault(r["field"], {})
        entry = bucket.get(r["object_uid"])
        if entry is None:
            entry = bucket[r["object_uid"]] = {"thing": found.get(r["object_uid"]), "requirements": [],
                                               "gives": gives.get(r["object_uid"], []),
                                               "gives_more": gives_more.get(r["object_uid"], 0)}
        entry["requirements"].append(line)

    for bucket in [gating, *other.values()]:
        for entry in bucket.values():
            srv.reqs.slim_lines(entry["requirements"])

    def ordered(bucket):
        return sorted(bucket.values(), key=lambda e: (e["thing"]["type"], e["thing"]["name"].lower()))
    out = {"gating": ordered(gating), "other": []}
    for field in sorted(other, key=lambda f: list(OTHER_FIELDS).index(f) if f in OTHER_FIELDS else 99):
        label = OTHER_FIELDS.get(field) or labels.split_words(field.split(".")[-1])
        out["other"].append({"field": field, "label": label, "rows": ordered(other[field])})
    out["total"] = len(out["gating"]) + sum(len(g["rows"]) for g in out["other"])
    return out


# ---------------------------------------------------------------- currencies

def _flow_group(role, type_name, detail):
    for g_role, g_type, g_detail, key, label in FLOW_GROUPS:
        if g_role == role and g_type == type_name and (g_detail is None or (detail or "").startswith(g_detail)):
            return key, label
    return type_name, labels.type_label(type_name)


def currency_flows(uid):
    """Where a currency is earned and where it is spent, grouped by kind of source."""
    srv = _srv()
    rows = srv.q(f"""SELECT {srv.SUMMARY}, c.role, c.detail, c.qty_min, c.qty_max, c.json_path
                     FROM currency_amounts c JOIN objects o ON o.uid=c.object_uid
                     WHERE c.currency_uid=? AND c.role IN ('produce','consume')""", uid)
    paid = {(r["uid"]) for r in rows if r["role"] == "produce"}
    for rel, src_type in REWARD_EDGES:
        for r in srv.q(f"""SELECT {srv.SUMMARY}, e.json_path FROM edges e JOIN objects o ON o.uid=e.src_uid
                           WHERE e.dst_uid=? AND e.rel=? AND o.type=?""", uid, rel, src_type):
            if r["uid"] not in paid:
                r.update(role="produce", detail=rel, qty_min=None, qty_max=None, amount_unknown=True)
                rows.append(r)
    if not rows:
        return None
    out = {"earned": [], "spent": []}
    groups = {}
    for r in rows:
        key, label = _flow_group(r["role"], r["type"], r["detail"])
        side = "earned" if r["role"] == "produce" else "spent"
        g = groups.get((side, key))
        if g is None:
            g = groups[(side, key)] = {"key": side + "-" + key, "label": label, "rows": []}
            out[side].append(g)
        g["rows"].append(r)
    for side in ("earned", "spent"):
        for g in out[side]:
            g["rows"].sort(key=lambda r: (-(r["qty_max"] if r["qty_max"] is not None else -1), r["name"].lower()))
            g["count"] = len(g["rows"])
            if any(r.get("amount_unknown") for r in g["rows"]):
                g["note"] = ("The game's data names this currency as the reward but gives no amount, "
                             "so the amount is unknown.")
            if g["key"] == "earned-sale" and g["count"] > SALE_CAP:
                g["rows"] = g["rows"][:SALE_CAP]
                g["note"] = f"The {SALE_CAP} highest sale values are listed; {g['count'] - SALE_CAP:,} more are left out."
        out[side].sort(key=lambda g: -g["count"])
    out["earned_total"] = sum(g["count"] for g in out["earned"])
    out["spent_total"] = sum(g["count"] for g in out["spent"])
    return out


# ---------------------------------------------------------------- named in goals

def _goal_edges():
    srv = _srv()
    by = {}
    for src_type, prefixes in GOAL_PATHS.items():
        likes = " OR ".join("e.path LIKE ?" for _ in prefixes)
        rows = srv.q(f"""SELECT e.dst_uid, e.src_uid, e.path FROM edges e JOIN objects s ON s.uid=e.src_uid
                         WHERE s.type=? AND ({likes})""", src_type, *[p + "%" for p in prefixes])
        for r in rows:
            by.setdefault(r["dst_uid"], {}).setdefault(r["src_uid"], r["path"])
    return by


def named_in(uid, type_name):
    """Quest goals and Mastery Guild tasks that name this thing. Items are left out: their
    Uses section already lists the goals and tasks that name them."""
    if type_name == "Item":
        return None
    hits = _loaded("goals", _goal_edges).get(uid)
    if not hits:
        return None
    srv = _srv()
    srcs = list(hits)
    rows = srv.q(f"SELECT {srv.SUMMARY} FROM objects o WHERE o.uid IN ({_in(srcs)}) ORDER BY o.name", *srcs)
    out = []
    for src_type, key, heading in NAMED_IN_LISTS:
        mine = [dict(r, path=hits[r["uid"]], needs=[], cost=[], cost_more=0, requires=[], requires_more=0)
                for r in rows if r["type"] == src_type]
        if mine:
            out.append({"key": key, "heading": heading, "total": len(mine), "rows": mine[:NAMED_CAP],
                        "member_types": [src_type], "rel": None, "paths": sorted({r["path"] for r in mine}),
                        "direction": "in"})
    return out or None


def page_extras(o):
    """The reverse lookups for one thing's page, only those with something in them."""
    out = {}
    lists = contains(o["uid"], o["type"])
    if lists:
        out["contains"] = lists
    u = unlocks(o["uid"])
    if u:
        out["unlocks"] = u
    if o["type"] == "Currency":
        flows = currency_flows(o["uid"])
        if flows:
            out["currency_flows"] = flows
    n = named_in(o["uid"], o["type"])
    if n:
        out["named_in"] = n
    return out
