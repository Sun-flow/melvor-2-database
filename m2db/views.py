"""Page definitions: which tags pick a view's rows, and which shared builders fill its columns.

A definition is plain data (it can be written out as JSON; m2db.export writes every one to
definitions.json):

    rows      the tag predicate. Two shapes:
              {"rel": ..., "each": "target_entity" | "target_uid"} makes one view per target of
              the relation (one per skill or system for "boosts"), each holding the subjects
              tagged with it, in the order the tags were written (members()).
              {"rel": ..., "target_text" | "target_entity" | "target_uid" | "qualifier": ...,
              "and": [more such conditions], "order": "id" | "list_no"} makes one list: the
              subjects of the first condition's rows, in that order, that also have a row of
              every condition in "and" (rows()).
              "in_game": 1 keeps things in the game only; leave it out (or None) to keep every thing.
              "where": {column: value} more tests on the tag rows (qualifier, target_text, ...).
              An `each` definition can also go by "target_text"; pairs() reads it as (subject,
              target) pairs in tag order.
    detail    the named source of each row's own data, where the tag alone does not carry it;
    row_detail  the same, read one row at a time (ctx.detail).
    columns   in page order: key, label (with {name}, the target's name), kind (the builder's
              name where it is left out), the builder that fills it (a name in BUILDERS), its
              args, and "only" where the column belongs to one target's view.
    sort      what the rows are ordered by.
    pick      a "Show only" list read from one column.
    compare   the columns of the comparison made from the same rows.
    feeds     the outputs made from this definition.

The builders delegate to the functions that already did the work; a renderer (tables.item_boosts,
compare.boost_groups, compare.relation_groups, tables.render) asks a builder for a value and lays
it out its own way. Where a piece is not data (the bonus-kind columns of a comparison, named from
the bonuses the rows give), it stays a named builder rather than a set of options. docs/tags.md
says how to write one.
"""
from __future__ import annotations

from . import boosts, query, quests

BOOSTS = {
    "key": "boosts",
    "rows": {"rel": "boosts", "each": "target_entity", "in_game": 1, "qualifier": "groups"},
    "detail": "boost_rows",
    "columns": [
        {"key": "slot", "label": "Used as", "kind": "fact", "builder": "used_as"},
        {"key": "skills", "label": "Boosts", "kind": "fact", "builder": "combat_groups", "only": boosts.COMBAT},
        {"key": "bonuses", "label": "Bonuses to {name}", "kind": "bonuses", "builder": "bonuses_to"},
        {"key": "sources", "label": "Sources", "kind": "sources", "builder": "sources", "args": {"lines": 3}},
    ],
    "sort": ["slot", "name"],
    "pick": {"column": "skills", "label": "Show only", "all": "Every item"},
    "compare": {"columns": [
        {"key": "used-as", "label": "Used as", "builder": "used_as"},
        {"key": "skills", "label": "Boosts", "builder": "combat_groups", "only": boosts.COMBAT},
        {"key": "bonus-*", "builder": "bonus_kinds"},
    ]},
    "feeds": ["the skill page's Items that boost table (tables.item_boosts)",
              "the Boosts item categories (categories.build)",
              "the Boosts by skill comparisons (compare.boost_groups)"],
}

# The families of item categories that say what an item is, in the order the Item categories
# page lists them: a Found in or Used in comparison puts each item under the first of these its
# page shows (categories.main_kinds). The other families group items by skill or by a finer mark.
KIND_FAMILIES = ["slot", "toolbelt", "made", "potion", "use", "kind"]

# Found in and Used in: one view per BankTagCategory (target_uid), holding the items the game
# tags with it, in the game or not. The item category, its comparison and the item page's tag all
# read these members. A comparison row's figures come from the item's sources (or uses) that
# belong to the tag's skill or system (row_detail).
FOUND_IN = {
    "key": "found_in",
    "rows": {"rel": "found_in", "each": "target_uid", "in_game": None},
    "category": {"family": "found", "label": "{name}", "description": "Items the game tags as found in {name}.",
                 "basis": "the item has this bank tag with IsProduct set"},
    "row_detail": "tag_sources",
    "columns": [
        {"key": "level", "label": "{name} level", "kind": "number", "builder": "source_level"},
        {"key": "source-list", "label": "{name} sources", "kind": "lines", "builder": "source_list"},
        {"key": "sells-for", "label": "Sells for", "kind": "number", "builder": "sells_for", "currency_in_label": True},
        {"key": "sources", "label": "Number of sources", "kind": "number", "builder": "source_count", "default": False,
         "has_rows": True},
        {"key": "best-chance", "label": "Best chance", "kind": "number", "builder": "best_chance", "default": False},
    ],
    "pick": {"key": "way", "builder": "source_ways", "label": "Given by", "none": "No source in {name}"},
    "sections": {"by": "main_kind", "families": KIND_FAMILIES,
                 "other": {"key": "other", "label": "Other items"},
                 "unsourced": {"key": "unsourced", "short": "No {name} source matched",
                               "label": "Tagged as found in {name}; the explorer has not matched a {name} source"}},
    "by_source": True,
    "compare": {"family": "found", "family_label": "Found in by skill", "label": "Items found in {name}",
                "description": "Items the game tags as found in {name}, by kind, with where {name} gives each one.",
                "plain_description": "Items the game tags as found in {name}.",
                "read_from": "the item's sources in {name}"},
    "feeds": ["the Found in item categories (categories.build)",
              "the item page's Found in tags (categories.of_items)",
              "the Found in by skill comparisons and their by-source view (compare.relation_groups)"],
}
USED_IN = {
    "key": "used_in",
    "rows": {"rel": "used_in", "each": "target_uid", "in_game": None},
    "category": {"family": "used", "label": "{name}", "description": "Items the game tags as used in {name}.",
                 "basis": "the item has this bank tag with IsIngredient set"},
    "row_detail": "tag_uses",
    "columns": [
        {"key": "level", "label": "{name} level", "kind": "number", "builder": "use_level"},
        {"key": "use-list", "label": "{name} uses", "kind": "lines", "builder": "use_list"},
        {"key": "sells-for", "label": "Sells for", "kind": "number", "builder": "sells_for", "currency_in_label": True},
        {"key": "uses", "label": "Number of uses", "kind": "number", "builder": "use_count", "default": False,
         "has_rows": True},
    ],
    "pick": {"key": "way", "builder": "use_ways", "label": "Used as", "none": "No use in {name}"},
    "sections": {"by": "main_kind", "families": KIND_FAMILIES,
                 "other": {"key": "other", "label": "Other items"},
                 "unsourced": {"key": "unsourced", "short": "No {name} use matched",
                               "label": "Tagged as used in {name}; the explorer has not matched a {name} use"}},
    "by_source": False,
    "compare": {"family": "used", "family_label": "Used in by skill", "label": "Items used in {name}",
                "description": "Items the game tags as used in {name}, by kind, with what in {name} uses each one.",
                "plain_description": "Items the game tags as used in {name}.",
                "read_from": "the things in {name} that use the item"},
    "feeds": ["the Used in item categories (categories.build)",
              "the item page's Used in tags (categories.of_items)",
              "the Used in by skill comparisons (compare.relation_groups)"],
}

# --- Item categories read from tags (categories.build) ---------------------------------------------
# One category per target of the relation, holding the items tagged with it: the slot an item is
# worn in, its ammo type, its weapon type and its weapon's elements. "describe" is the category's
# sentence ({name}, the target's name), "basis" the field the tag is read from.
ITEM_TAG_FAMILIES = [
    {"key": "category_slot", "family": "slot", "rows": {"rel": "equipment_slot", "each": "target_uid", "in_game": None},
     "types": ["EquipmentType"], "describe": "Equipment worn in the {name} slot.", "basis": "Capabilities.Equipment.Type"},
    {"key": "category_ammo", "family": "ammo", "rows": {"rel": "ammo_type", "each": "target_uid", "in_game": None},
     "types": ["AmmoType"], "describe": "Ammunition of the {name} type.", "basis": "Capabilities.Equipment.AmmoType"},
    {"key": "category_weapon", "family": "weapon", "rows": {"rel": "weapon_type", "each": "target_uid", "in_game": None},
     "types": ["WeaponType"], "describe": "Weapons of the {name} type.", "basis": "Capabilities.Weapon.Type"},
    {"key": "category_element", "family": "element", "rows": {"rel": "element", "each": "target_uid", "in_game": None},
     "types": ["Element"], "describe": "Weapons of the {name} element.", "basis": "Capabilities.Weapon.Elements"},
]
for _d in ITEM_TAG_FAMILIES:
    _d["feeds"] = [f"the {_d['family']} item categories (categories.build)"]

# The other families of item categories (categories.build), read from tags. Each names the tags
# its categories come from; categories.build applies the family's rule (its basis on each page).
# Toolbelt: the slot an item fits, and that slot's own category (the kind of slot).
CATEGORY_TOOLBELT = {"key": "category_toolbelt", "family": "toolbelt",
                     "rows": {"rel": "fits_in_slot", "each": "target_uid", "in_game": None},
                     "kind": {"rel": "parent.category", "each": "target_uid", "in_game": None}}
# By what an item does: its capabilities, the two-slot and special-attack equipment, food with a
# bonus, a trap's type (the trap type's list of traps), and seeds: what a Farming recipe takes to
# plant (its Ingredients), unless the recipe makes compost.
CATEGORY_USE = {"key": "category_use", "family": "use",
                "rows": {"rel": "capability", "each": "target_text", "in_game": None},
                "two_slots": {"rel": "also_fills", "in_game": None},
                "special_attack": {"rel": "special_attack", "in_game": None},
                "food_bonus": {"rel": "food_bonus", "in_game": None},
                "trap_type": {"rel": "member_of", "each": "target_uid", "in_game": None,
                              "where": {"qualifier": "HuntingTrapType.traps"}},
                "seeds": {"rel": "uses_up.item", "each": "target_uid", "in_game": None,
                          "where": {"qualifier": "Ingredients.Items[].Item"}, "subject_type": "FarmingRecipe"}}
# Equipment sets: the set's Items list.
CATEGORY_SET = {"key": "category_set", "family": "set", "rows": {"rel": "in_set", "each": "target_uid", "in_game": None}}
# Made by a recipe: what each crafting recipe makes, with the recipe's category (tier), subcategory
# (made), skill and, for Herblore, potency (potion); an upgraded item with the items it is
# upgraded from (references.item RootItems[] and produces.upgrade of one ItemUpgrade).
CATEGORY_MADE = {"key": "category_made", "family": "made",
                 "rows": {"rel": "produces.craft", "each": "target_uid", "in_game": None},
                 "category": {"rel": "parent.category", "each": "target_uid", "in_game": None},
                 "subcategory": {"rel": "parent.subcategory", "each": "target_uid", "in_game": None},
                 "skill": {"rel": "owned_by", "each": "target_entity", "in_game": None},
                 "potency": {"rel": "potency", "each": "target_uid", "in_game": None},
                 "upgraded": {"rel": "produces.upgrade", "each": "target_uid", "in_game": None},
                 "upgraded_from": {"rel": "references.item", "each": "target_uid", "in_game": None,
                                   "where": {"qualifier": "RootItems[]"}}}
CATEGORY_FAMILIES = [CATEGORY_TOOLBELT, CATEGORY_USE, CATEGORY_SET, CATEGORY_MADE]
for _d in CATEGORY_FAMILIES:
    _d["feeds"] = [f"the {_d['family']} item categories (categories.build)"]
CATEGORY_MADE["feeds"] += ["the tier and potion item categories (categories.build)"]

# --- A skill's by-level table (server.api_skill_progression) -----------------------------------------
# Its rows: the skill's own things in the game (owned_by), of a type some of whose things need a
# level in the skill; each with its highest level tag in the skill, its XP and time (the figure
# tags), its criteria and products. "elsewhere": things of other skills or systems whose
# requirements, of any field, name a level in the skill.
PROGRESSION = {"key": "progression", "rows": {"rel": "owned_by", "each": "target_entity", "in_game": 1},
               "level": "unlocked_by.level", "figures": ["experience", "interval"],
               "elsewhere": ["unlocked_by.level", "shown_when.level", "feature_needs.level"],
               "feeds": ["the skill page's by-level table (server.api_skill_progression)"]}

# --- The stat comparisons (compare.equipment_groups, monster_group, food_group) ------------------
# Rows: equipment by its slot and weapons by their type, one comparison per target (members()), and
# every monster (rows()). Each row's figures are its figure tags (m2db.figures), read by
# compare.Figures: combat stats and ratings, monster levels and healing. A column's cell is the
# figure as the stat block writes it; the other columns (special attack, element, ammo, areas,
# levels needed) are read by compare from the thing's data.
STAT_FIGURES = ("stat", "power_rating", "protection_rating", "enemy_level", "heals")
COMPARE_SLOTS = {"key": "compare_slots", "rows": {"rel": "equipment_slot", "each": "target_uid", "in_game": None},
                 "figures": list(STAT_FIGURES[:3]),
                 "feeds": ["the Equipment by slot comparisons (compare.equipment_groups)"]}
COMPARE_WEAPONS = {"key": "compare_weapons", "rows": {"rel": "weapon_type", "each": "target_uid", "in_game": None},
                   "figures": list(STAT_FIGURES[:3]),
                   "feeds": ["the Weapons by type comparisons (compare.equipment_groups)"]}
# Food: every item the game gives a Food capability (its capability tag); its figure is what it heals.
COMPARE_FOOD = {"key": "compare_food", "rows": {"rel": "capability", "target_text": "MelvorBase:Food", "in_game": None},
                "figures": ["heals"], "feeds": ["the Food comparison (compare.food_group)"]}
COMPARE_MONSTERS = {"key": "compare_monsters", "rows": {"rel": "type", "target_text": "Enemy", "in_game": None},
                    "figures": ["stat", "power_rating", "protection_rating", "enemy_level"],
                    "feeds": ["the Monsters comparison (compare.monster_group)"]}

# --- Skill tables and the quest table --------------------------------------------------------------
# One list each (rows()), drawn by tables.render: under "Skill unlocks" on the owner's page and on
# the type's list page (overviews.TYPE_LISTS gives its key, title and noun). Each builder returns
# the table's cell. "basis" says what ties the rows to the skill and what the first column is:
# level (a level in the owner), criteria (filed under the owner; its unlock criteria) or quests.
# "owner": None makes a table that spans skills: each skill's page shows its own rows.
LEVEL_ORDER = [["cells.level.v", 0], ["thing.name", ""]]

PRAYERS = {
    "key": "prayers", "type": "Prayer", "owner": "MelvorBase:Prayer", "basis": "level",
    "rows": {"rel": "type", "target_text": "Prayer", "in_game": 1,
             "and": [{"rel": "unlocked_by.level", "target_entity": "MelvorBase:Prayer"}]},
    "columns": [
        {"key": "level", "label": "Level", "builder": "level"},
        {"key": "needs", "label": "Also needs", "builder": "needs"},
        {"key": "cost", "label": "Cost", "builder": "cost"},
        {"key": "when", "label": "Used up on", "builder": "fact", "args": {"key": "ConsumesOn"}},
        {"key": "bonuses", "label": "Bonuses", "builder": "bonuses"},
    ],
    "sort": LEVEL_ORDER,
}
SPELLS = {
    "key": "spells", "type": "MagicSpell", "owner": "MelvorBase:Magic", "basis": "level",
    "rows": {"rel": "type", "target_text": "MagicSpell", "in_game": 1,
             "and": [{"rel": "unlocked_by.level", "target_entity": "MelvorBase:Magic"}]},
    "columns": [
        {"key": "level", "label": "Level", "builder": "level"},
        {"key": "needs", "label": "Also needs", "builder": "needs"},
        {"key": "book", "label": "Spellbook", "builder": "fact", "args": {"key": "Book"}},
        {"key": "element", "label": "Element", "builder": "fact", "args": {"key": "Element"}},
        {"key": "runes", "label": "Runes", "builder": "uses"},
        {"key": "max_hit", "label": "Max hit", "builder": "stat", "args": {"name": "Spell Max Hit"}},
        {"key": "attack", "label": "Attack", "builder": "fact", "args": {"key": "AttackOverride"}},
    ],
    "sort": LEVEL_ORDER,
}
IMBUEMENTS = {
    "key": "imbuements", "type": "Imbuement", "owner": "MelvorBase:Magic", "basis": "level",
    "rows": {"rel": "type", "target_text": "Imbuement", "in_game": 1,
             "and": [{"rel": "unlocked_by.level", "target_entity": "MelvorBase:Magic"}]},
    "columns": [
        {"key": "level", "label": "Level", "builder": "level"},
        {"key": "needs", "label": "Also needs", "builder": "needs"},
        {"key": "element", "label": "Element", "builder": "fact", "args": {"key": "Element"}},
        {"key": "runes", "label": "Runes", "builder": "uses"},
        {"key": "effects", "label": "Effect", "builder": "effects"},
    ],
    "sort": LEVEL_ORDER,
}
DISTRACTIONS = {
    "key": "distractions", "type": "ThievingDistraction", "owner": "MelvorBase:Thieving", "basis": "criteria",
    "rows": {"rel": "type", "target_text": "ThievingDistraction", "in_game": 1,
             "and": [{"rel": "owned_by", "target_entity": "MelvorBase:Thieving"}]},
    "columns": [
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "locations", "label": "Locations", "builder": "locations"},
        {"key": "bonuses", "label": "Bonuses", "builder": "bonuses"},
    ],
}
HEIST_BONUSES = {
    "key": "heist-bonuses", "type": "ThievingHeistBonus", "owner": "MelvorBase:Thieving", "basis": "criteria",
    "rows": {"rel": "type", "target_text": "ThievingHeistBonus", "in_game": 1,
             "and": [{"rel": "owned_by", "target_entity": "MelvorBase:Thieving"}]},
    "columns": [
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "heists", "label": "Heists", "builder": "heists"},
        {"key": "bonuses", "label": "Bonuses", "builder": "bonuses"},
    ],
}
TOOLBELT_SLOTS = {
    "key": "toolbelt-slots", "type": "ToolbeltSlot", "owner": None, "basis": "criteria",
    "rows": {"rel": "type", "target_text": "ToolbeltSlot", "in_game": 1, "and": [{"rel": "owned_by"}]},
    "columns": [
        {"key": "skill", "label": "Skill", "builder": "skill"},
        {"key": "slot_type", "label": "Slot type", "builder": "fact", "args": {"key": "FitsType"}},
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "fits", "label": "Items that fit", "builder": "fits"},
    ],
    "sort": [["thing.entity_name", ""]],
}
QUESTS = {
    "key": "quests", "type": "Quest", "owner": quests.ENTITY, "basis": "quests",
    "rows": {"rel": "listed_by", "target_entity": quests.ENTITY, "qualifier": "Quests", "in_game": 1,
             "and": [{"rel": "type", "target_text": "Quest"}], "order": "list_no"},
    "columns": [
        {"key": "category", "label": "Category", "kind": "fact", "builder": "quest_category"},
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "rewards", "label": "Rewards", "kind": "lines", "builder": "rewards"},
        {"key": "during", "label": "During the quest", "kind": "lines", "builder": "during"},
        {"key": "after", "label": "After the quest", "kind": "lines", "builder": "after"},
        {"key": "characters", "label": "Characters", "kind": "lines", "builder": "characters"},
    ],
    "table": {"section": True, "standalone": True, "lead": quests.LEAD},
    "row_entity": False,
}
# Agility techniques: a table that needed no code, its rows from the tags and its columns existing
# builders. docs/tags.md shows it as the example of adding a table.
AGILITY_TECHNIQUES = {
    "key": "agility-techniques", "type": "AgilityTechnique", "owner": "MelvorBase:Agility", "basis": "criteria",
    "rows": {"rel": "type", "target_text": "AgilityTechnique", "in_game": 1,
             "and": [{"rel": "owned_by", "target_entity": "MelvorBase:Agility"}]},
    "columns": [
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "cap", "label": "Level cap", "builder": "fact", "args": {"key": "LevelCap"}},
        {"key": "bonuses", "label": "Bonuses", "builder": "bonuses"},
    ],
}
EXAMPLE_TABLE = AGILITY_TECHNIQUES
# The skill tables, in the order they are drawn; the quest table comes after them.
TABLES = [PRAYERS, SPELLS, IMBUEMENTS, DISTRACTIONS, HEIST_BONUSES, AGILITY_TECHNIQUES, TOOLBELT_SLOTS]


# --- Row details ---------------------------------------------------------------------------------
def boost_rows(q):
    """{skill or system: {item uid: {"name", "raw", "rows"}}}: each item's bonus rows that name
    the skill. The tags say which items; the bonus rows themselves stay with the rule."""
    return boosts.by_entity(q)


DETAILS = {"boost_rows": boost_rows}


def members(q, definition):
    """{target: {uid: item}} for an `each` definition, read from the tags in the order they were
    written. An item is its detail row ({} where the definition names none); with
    "qualifier": "groups", "groups" is read from the tag's qualifier (a list of entity ids, None
    for "generic"), or None where the tag has none."""
    spec = definition["rows"]
    each = spec.get("each")
    if each not in ("target_entity", "target_uid", "target_text"):
        raise ValueError("an `each` definition makes one view per target_entity, target_uid or target_text")
    detail = DETAILS[definition["detail"]](q) if definition.get("detail") else {}
    out = {}
    for r in _select(q, spec, ("uid", each, "qualifier")):
        r["target"] = r[each]
        item = dict(detail[r["target"]][r["uid"]]) if detail else {}
        if spec.get("qualifier") == "groups":
            item["groups"] = ([None if g == "generic" else g for g in r["qualifier"].split(",")]
                              if r["qualifier"] is not None else None)
        out.setdefault(r["target"], {})[r["uid"]] = item
    return out


def _select(q, spec, columns):
    """The tag rows of a definition's rows (or one of its other tag specs): its relation, in_game
    and "where" tests, of subjects of "subject_type" where it names one."""
    where = dict(spec.get("where") or {})
    if spec.get("in_game") is not None:
        where["in_game"] = spec["in_game"]
    found = query.select(q, rel=spec["rel"], where=where, columns=columns)
    if spec.get("subject_type"):
        typed = {r["uid"] for r in query.select(q, rel="type", target=spec["subject_type"])}
        found = [r for r in found if r["uid"] in typed]
    return found


def pairs(q, spec):
    """[(subject, target)] of a tag spec ({"rel", "each", "in_game", "where", "subject_type"}), in
    tag order; a spec with no "each" gives (subject, None)."""
    each = spec.get("each")
    return [(r["uid"], r[each] if each else None) for r in _select(q, spec, ("uid",) + ((each,) if each else ()))]


TARGETS = ("target_uid", "target_entity", "target_text", "qualifier")


def _tag_rows(q, cond, in_game, order="id"):
    """The tags of one condition, through query.select."""
    where = {k: cond[k] for k in TARGETS if k in cond}
    if in_game is not None:
        where["in_game"] = in_game
    return query.select(q, rel=cond["rel"], where=where, columns=("uid", "id"), order=order)


def rows(q, definition):
    """The uids of a list definition, in its order: the subjects of the first condition's tag
    rows that also have a tag row of every condition in "and". A thing listed twice is listed twice."""
    spec = definition["rows"]
    if spec.get("each"):
        raise ValueError("an `each` definition makes one view per target: call members()")
    first = _tag_rows(q, spec, spec.get("in_game"), spec.get("order", "id"))
    keep = None
    for cond in spec.get("and") or []:
        have = {r["uid"] for r in _tag_rows(q, cond, spec.get("in_game"))}
        keep = have if keep is None else keep & have
    return [r["uid"] for r in first if keep is None or r["uid"] in keep]


def columns_for(columns, target):
    """The columns of one target's view: those with no "only", and those whose "only" it is."""
    return [c for c in columns if c.get("only") in (None, target)]


# --- Column builders -----------------------------------------------------------------------------
# Each takes (ctx, target, uid, item, **args). ctx holds q, summary, entity_name, item_guide
# (server.api_item_guide) and item_uses (server.api_item_uses), and keeps what a builder reads
# once for the rest (ctx.once).
class Context:
    def __init__(self, q, summary=None, entity_name=None, item_guide=None, item_uses=None, api_object=None):
        self.q, self.summary, self.entity_name, self.item_guide = q, summary, entity_name, item_guide
        self.item_uses, self.api_object = item_uses, api_object
        self.cache = {}

    def page(self, uid):
        """The thing's own page data (server.api_object), read once."""
        return self.once(("page", uid), lambda: self.api_object(uid))

    def entity_of(self, uid):
        """The skill or system the thing is filed under: its owned_by tag, None where it has none."""
        def read():
            r = self.q("SELECT uid, target_entity FROM tags WHERE uid=? AND rel='owned_by'", uid)
            return r[0]["target_entity"] if r else None
        return self.once(("entity", uid), read)

    def once(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def ref(self, uid):
        """A thing's ref (a bank tag's "MelvorBase:Mining")."""
        return self.once(("ref", uid), lambda: (self.q("SELECT ref FROM objects WHERE uid=?", uid) or [{"ref": None}])[0]["ref"])

    def own_level(self, uid, entity):
        """The level a thing needs in a skill, as server.own_level reads it."""
        def read():
            r = self.q("""SELECT max(level) AS lv FROM requirements WHERE object_uid=? AND type='Level' AND entity=?
                          AND field IN ('Requirements','UnlockRequirements','AccessRequirements')""", uid, entity)
            return r[0]["lv"] if r else None
        return self.once(("own_level", uid, entity), read)

    def requires(self, uid, entity):
        """Whether the thing needs a level in the skill (own_level), or, for Quests, has a requirement of
        any kind in any field there (a quest step active, a quest completed)."""
        if entity in REQUIRES_ANY:
            def read():
                got = {}
                for r in self.q("SELECT object_uid, entity FROM requirements WHERE entity IS NOT NULL"):
                    got.setdefault(r["object_uid"], set()).add(r["entity"])
                return got
            if entity in self.once("requires", read).get(uid, ()):
                return True
        return self.own_level(uid, entity) is not None

    def detail(self, definition, target, uid):
        """The row's own data, from the definition's row_detail, read once."""
        name = definition["row_detail"]
        return self.once((name, target, uid), lambda: ROW_DETAILS[name](self, target, uid))


# --- Found in and Used in ------------------------------------------------------------------------
# A row's detail: the item's sources (or uses) that belong to the bank tag's skill or system
# (compare.belongs), from the item's own page.
# A source or use belongs to the tag's skill or system by its owner (compare.belongs), or where
# the thing needs a level in it (a spell owned by Combat needs a Magic level), or for Quests where
# it has any requirement there (a recipe shown while a quest step is active). A requirement in the
# Shop or Astrology (a purchase, a node) does not make a thing theirs. A source that is a container belongs
# where the container is got (Bird Nest's seeds, found where the nest is), up to CONTAINER_DEPTH.
CONTAINER_DEPTH = 3
REQUIRES_ANY = ("MelvorBase:Quests",)


def _belongs(ctx, ref, thing, owner):
    from . import compare
    return compare.belongs(ref, thing, owner) or (thing.get("uid") is not None and ctx.requires(thing["uid"], ref))


def _container_belongs(ctx, ref, uid, depth):
    """Whether the container item uid is got where the tag is: a source of its own belongs."""
    if depth <= 0:
        return False
    guide = ctx.once(("guide", uid), lambda: ctx.item_guide(uid) or {"groups": []})
    for grp in guide["groups"]:
        for o in grp["options"]:
            s = o["source"]
            if _belongs(ctx, ref, s, s["entity"]) or (
                    grp["key"] == "container" and s["uid"] != uid and _container_belongs(ctx, ref, s["uid"], depth - 1)):
                return True
    return False


def tag_sources(ctx, target, uid):
    """[(way, option)]: the item's sources (server.api_item_guide) that belong to the tag."""
    ref = ctx.ref(target)
    guide = ctx.once(("guide", uid), lambda: ctx.item_guide(uid) or {"groups": []})
    return [(grp, o) for grp in guide["groups"] for o in grp["options"]
            if _belongs(ctx, ref, o["source"], o["source"]["entity"])
            or (grp["key"] == "container" and o["source"]["uid"] != uid
                and _container_belongs(ctx, ref, o["source"]["uid"], CONTAINER_DEPTH))]


# The uses a Used in comparison counts: what uses the item up, what the item's capabilities make it
# (bait, a trap, compost, a toolbelt item: role "use") and an animal's preferred bait.
USE_ROLES = ("consume", "use")


def tag_uses(ctx, target, uid):
    """[(way, row)]: what uses the item (server.api_item_uses) and belongs to the tag."""
    from . import labels
    ref = ctx.ref(target)
    uses = ctx.once(("uses", uid), lambda: ctx.item_uses(uid) or {"groups": []})
    return [(grp, r) for grp in uses["groups"] for r in grp["rows"]
            if (r["role"] in USE_ROLES or (r["role"] == "reference" and r["detail"] in labels.USE_REFERENCES))
            and _belongs(ctx, ref, r, r["activity"])]


ROW_DETAILS = {"tag_sources": tag_sources, "tag_uses": tag_uses}


def _number_cell(v):
    from . import compare
    return {"v": v, "t": compare.number_text(v)} if v is not None else None


def source_level(ctx, target, uid, item):
    """The lowest level among the item's sources there."""
    levels = [o["level"] for _, o in ctx.detail(FOUND_IN, target, uid) if o["level"] is not None]
    return _number_cell(min(levels)) if levels else None


def use_level(ctx, target, uid, item):
    """The lowest level the things there that use the item up need in the tag's skill."""
    ref = ctx.ref(target)
    levels = [lv for lv in (ctx.own_level(r["uid"], ref) for _, r in ctx.detail(USED_IN, target, uid)) if lv is not None]
    return _number_cell(min(levels)) if levels else None


def source_count(ctx, target, uid, item):
    """How many sources there give the item (a source listed under two ways counts once)."""
    return _number_cell(len({o["source"]["uid"] for _, o in ctx.detail(FOUND_IN, target, uid)}) or None)


def use_count(ctx, target, uid, item):
    """How many things there use the item up."""
    return _number_cell(len({r["uid"] for _, r in ctx.detail(USED_IN, target, uid)}) or None)


def source_list(ctx, target, uid, item, lines=None):
    """The sources there, a line each (compare.source_lines), as a list cell."""
    from . import compare, tables
    found = compare.source_lines(ctx.detail(FOUND_IN, target, uid))
    return compare.lines_cell(found, lines or tables.SOURCE_LINES) if found else None


def use_list(ctx, target, uid, item, lines=None):
    """The things there that use the item up, a line each (compare.use_lines), as a list cell."""
    from . import compare, tables
    found = compare.use_lines(ctx.detail(USED_IN, target, uid), ctx.ref(target), ctx.own_level)
    return compare.lines_cell(found, lines or tables.SOURCE_LINES) if found else None


def best_chance(ctx, target, uid, item):
    """The best chance among the sources there that have one, as the item page writes it."""
    from . import compare
    chances = [o["chance_estimate"] for grp, o in ctx.detail(FOUND_IN, target, uid)
               if grp["key"] in compare.CHANCE_WAYS and o["chance_estimate"] is not None]
    return {"v": max(chances), "t": compare.chance_text(max(chances))} if chances else None


def sells_for(ctx, target, uid, item):
    """What the item sells for: {"v", "t", "cur"}; the renderer names the currency in the
    column's label when every row shares one (currency_in_label), else after the figure."""
    from . import compare

    def read():
        return {r["uid"]: (r["sells"], r["cur"]) for r in ctx.q(
            """SELECT o.uid, i.sells_for_quantity AS sells, c.name AS cur FROM objects o JOIN items i ON i.object_uid=o.uid
               LEFT JOIN objects c ON c.ref=i.sells_for_currency AND c.type='Currency' WHERE o.type='Item'""")}
    sells, cur = ctx.once("sales", read).get(uid, (None, None))
    return {"v": sells, "t": compare.number_text(sells), "cur": cur} if sells is not None else None


def source_ways(ctx, target, uid, item):
    """The ways the item is got there (the item page's headings), each once: the "Given by" pick."""
    ways = []
    for grp, _ in ctx.detail(FOUND_IN, target, uid):
        if grp["label"] not in ways:
            ways.append(grp["label"])
    return ways


def use_ways(ctx, target, uid, item):
    """The ways the item is used up there, each once: the "Used as" pick."""
    ways = []
    for grp, _ in ctx.detail(USED_IN, target, uid):
        if grp["label"] not in ways:
            ways.append(grp["label"])
    return ways


def source_pairs(ctx, target, uid):
    """[(way key, option)]: each source there once, for the comparison's by-source view."""
    listed, out = set(), []
    for grp, o in ctx.detail(FOUND_IN, target, uid):
        if o["source"]["uid"] not in listed:
            listed.add(o["source"]["uid"])
            out.append((grp["key"], o))
    return out


def used_as(ctx, target, uid, item):
    """{"text", "thing"?}: the slot the item goes in, or the kind of use that carries the bonus."""
    from . import tables
    return tables.slot_cell(ctx.q, ctx.summary, item)


def bonuses_to(ctx, target, uid, item):
    """The item's bonus sentences that name the target, a line each."""
    from . import tables
    return tables.bonus_lines(item)


def sources(ctx, target, uid, item, lines=None):
    """How the item is got, a line per way, the first `lines` of them."""
    from . import tables
    return tables.source_lines(ctx.item_guide(uid), lines or tables.SOURCE_LINES)


def combat_groups(ctx, target, uid, item):
    """The combat skills the item's bonuses name, then None for a bonus naming none (from the tag)."""
    return item["groups"]


def bonus_kinds(ctx, target, uid, item):
    """Not a per-row value: the comparison's columns are named from every row's bonuses at once
    (compare.boost_columns). Listed here so the definition can name it."""
    raise TypeError("bonus_kinds builds a whole comparison's columns: call compare.boost_columns")


# --- Skill tables and quests ---------------------------------------------------------------------
# target is the table's owner (None for a table that spans skills). Each returns the table's cell,
# None where the thing has nothing to show; tables.cell and m2db/quests.py do the work.
def _cell(kind):
    def build(ctx, target, uid, item):
        from . import tables
        return tables.cell(kind, ctx.page(uid), target, ctx.summary)
    build.__name__ = kind
    build.__doc__ = f"tables.cell('{kind}'): " + {
        "level": "the level it needs in the table's owner.",
        "needs": "every other requirement, a line each.",
        "cost": "the currencies it uses up.",
        "uses": "the items it uses up.",
        "bonuses": "the bonuses it gives, a line each.",
        "effects": "the effects it applies: the effect, its chance, its trigger and what it sets.",
        "locations": "the Thieving locations that list it.",
        "heists": "the Thieving targets that list it as a heist bonus.",
        "fits": "how many items fit its slot type, linking to the slot type's list of them.",
        "skill": "the skill it is filed under (in a table that spans skills).",
    }[kind]
    return build


def fact(ctx, target, uid, item, key):
    """One of the thing's facts, as its own page words it (tables.cell('fact:Key'))."""
    from . import tables
    return tables.cell("fact:" + key, ctx.page(uid), target, ctx.summary)


def stat(ctx, target, uid, item, name):
    """One of its combat stats, by the stat's name (tables.cell('stat:Name'))."""
    from . import tables
    return tables.cell("stat:" + name, ctx.page(uid), target, ctx.summary)


def criteria(ctx, target, uid, item):
    """Its unlock criteria, worded as on the skill's by-level table (server.unlock_criteria), in
    the table's owner, or in the skill it is filed under where the table spans skills."""
    from . import server
    crit = server.unlock_criteria(uid, target or ctx.entity_of(uid))
    return {"lines": crit["lines"], "blocks": crit["blocks"]}


def _gates(ctx, uid):
    return ctx.once(("gates", uid), lambda: quests.gates(uid))


def quest_category(ctx, target, uid, item):
    """The quest's category (quests.category)."""
    cat = quests.category(uid)
    return {"text": cat["name"], "thing": cat} if cat else None


def rewards(ctx, target, uid, item):
    """The quest's rewards, a line each (quests.reward_lines)."""
    lines = quests.reward_lines(uid)
    return {"lines": lines} if lines else None


def during(ctx, target, uid, item):
    """What the quest shows or unlocks while one of its steps is active (quests.gate_lines)."""
    g = _gates(ctx, uid)
    lines = quests.gate_lines(uid, g["during"], "gates-" + quests.step_key(g["during"][0]["n"]) if g["during"] else None,
                              step_of=lambda s: s["n"])
    return {"lines": lines} if lines else None


def after(ctx, target, uid, item):
    """What needs the quest complete (quests.gate_lines)."""
    lines = quests.gate_lines(uid, [{"things": _gates(ctx, uid)["after"]}], "gates-after")
    return {"lines": lines} if lines else None


def characters(ctx, target, uid, item):
    """Who speaks in the quest's dialogue (quests.characters)."""
    lines = quests.characters(uid)
    return {"lines": lines} if lines else None


BUILDERS = {"used_as": used_as, "bonuses_to": bonuses_to, "sources": sources, "combat_groups": combat_groups,
            "bonus_kinds": bonus_kinds,
            **{k: _cell(k) for k in ("level", "needs", "cost", "uses", "bonuses", "effects", "locations", "heists",
                                     "fits", "skill")},
            "fact": fact, "stat": stat, "criteria": criteria, "quest_category": quest_category, "rewards": rewards,
            "during": during, "after": after, "characters": characters,
            "source_level": source_level, "use_level": use_level, "source_count": source_count, "use_count": use_count,
            "source_list": source_list, "use_list": use_list, "best_chance": best_chance, "sells_for": sells_for,
            "source_ways": source_ways, "use_ways": use_ways}


def value(column, ctx, target, uid, item):
    return BUILDERS[column["builder"]](ctx, target, uid, item, **column.get("args", {}))


# Every definition, in the order definitions.json lists them.
DEFINITIONS = ([BOOSTS, FOUND_IN, USED_IN] + TABLES + [QUESTS, COMPARE_SLOTS, COMPARE_WEAPONS, COMPARE_MONSTERS, COMPARE_FOOD]
               + ITEM_TAG_FAMILIES + CATEGORY_FAMILIES + [PROGRESSION])


def as_data():
    """Every definition and every builder, as plain data (m2db.export writes it to definitions.json):
    {"definitions": [...], "builders": {name: what it gives}, "row_details": {...}, "details": {...}}."""
    import json

    def doc(fn):
        return " ".join((fn.__doc__ or "").split())
    data = {"definitions": DEFINITIONS,
            "builders": {name: doc(fn) for name, fn in BUILDERS.items()},
            "row_details": {name: doc(fn) for name, fn in ROW_DETAILS.items()},
            "details": {name: doc(fn) for name, fn in DETAILS.items()}}
    return json.loads(json.dumps(data))   # fails on anything that is not plain data
