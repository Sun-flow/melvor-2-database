"""Groups of items, used as tags: "Torso", "Wand", "Dragon Gear", "Seeds", "Found in Smithing".

The game's data has no single list of item categories, so each family here is read from
something the data does say about an item: its bank tags, the slot it is worn in, its
weapon type, the recipe that makes it, what it can do, or the skill its bonus names. The grouping is the explorer's;
every membership comes from a field of the item or of a recipe, and `basis` on each
category says which. An item can be in any number of categories.

`build(q)` takes the database helper from m2db.server.
"""
from __future__ import annotations

import re

from . import boosts, combat, kinds, query, views

# The families, in page order: key, label, what the family is.
FAMILIES = [
    ("found", "Found in", "Items the game tags as a product of a skill or system. These are the game's own bank tags."),
    ("used", "Used in", "Items the game tags as an ingredient for a skill or system. These are the game's own bank tags."),
    ("boosts", "Boosts", "Items with a bonus that names a skill or system, grouped by that skill or system."),
    ("slot", "Equipment by slot", "Equipment, grouped by the slot it is worn in."),
    ("set", "Equipment sets", "The game's equipment sets: items that give a bonus when enough of them are worn together."),
    ("weapon", "Weapons by type", "Weapons, grouped by the game's weapon types."),
    ("element", "Weapons by element", "Weapons, grouped by element."),
    ("ammo", "Ammunition by type", "Ammunition, grouped by the game's ammo types."),
    ("toolbelt", "Toolbelt items by slot", "Items that go in the toolbelt, grouped by the kind of slot and then the slot they fit."),
    ("tier", "Made by recipe category", "Items made with a recipe, grouped by the recipe's category, such as Dragon Gear or Leather Armour. An upgraded item is grouped with the item it is upgraded from, and a variant named after an item, such as Mithril Helmet (c), with that item."),
    ("made", "Made by recipe group", "Items made with a recipe, grouped by the recipe's subcategory, such as Armour or Arrows."),
    ("name", "Equipment by name", "Equipment that no recipe category or set ties together, grouped by the first word of its name. This is the one family that goes by name alone."),
    ("potion", "Potions by tier", "Potions made in Herblore, grouped by tier."),
    ("use", "By what an item does", "Items grouped by something they can do."),
    ("kind", "By kind", "Groups such as Ores or Raw fish, each defined by a rule over what gives, makes or uses the item. The rule is on each group's page."),
]
FAMILY_LABEL = {key: label for key, label, _ in FAMILIES}

# family "use": key -> (label, sentence, the data rule in words)
USES = {
    "food": ("Food", "Items that can be eaten to heal.", "the item has a Food capability"),
    "containers": ("Containers", "Items that can be opened for other items.", "the item has an Openable capability"),
    "hunting-traps": ("Hunting traps", "Items used as traps in Hunting.", "the item has a HuntingTrap capability"),
    "buriable": ("Buriable items", "Items that can be buried.", "the item has a Bury capability"),
    "compost": ("Compost", "Items used as compost in Farming.", "the item has a Compost capability"),
    "fishing-bait": ("Fishing bait", "Items used as bait in Fishing.", "the item has a FishingBait capability"),
    "seeds": ("Seeds", "Items planted in Farming to grow a crop.",
              "the item is a planting cost of a Farming recipe whose product is not compost"),
}
CAPABILITY_USE = {"MelvorBase:Food": "food", "MelvorBase:Openable": "containers", "MelvorBase:HuntingTrap": "hunting-traps",
                  "MelvorBase:Bury": "buriable", "MelvorBase:Compost": "compost", "MelvorBase:FishingBait": "fishing-bait"}
# When two categories hold exactly the same items, an item shows one tag for them. This is
# which family's category is kept, first to last. Found in, Used in and Boosts are separate
# rows of tags and are never merged with the rest.
KEEP_ORDER = ("set", "slot", "weapon", "element", "ammo", "use", "potion", "toolbelt", "tier", "made", "kind", "name")
# The rules of ours that put an item in a category, beyond reading one field of the game's data:
# key -> (family, origin, basis). relations.json lists them (category_rules); each category's
# basis on its page says the same.
EXPLORER_RULES = {
    "name": ("name", "explorer",
             "equipment in no recipe category or set, grouped by the first word of its name where at least "
             "NAME_GROUP_MIN_ITEMS items across NAME_GROUP_MIN_SLOTS equipment slots share it; the game's data does not "
             "tie these items together"),
    "variant": ("tier", "explorer",
                "an item named after another item with a bracketed suffix, such as Mithril Helmet (c), joins that "
                "item's recipe-category groups where it is in none of its own; only the name links the two"),
    "upgrade": ("tier", "explorer",
                "an upgraded item joins the recipe-category groups of the items it is upgraded from (an ItemUpgrade's "
                "RootItems and UpgradedItem)"),
    "potion_tier": ("potion", "explorer",
                    "a Herblore potion's tier: the number at the end of its recipe's Potency, and whether the recipe's "
                    "Category id starts with Super (POTION_TIERS)"),
    "kind": ("kind", "explorer",
             "each By kind group is a rule in m2db/kinds.py over the produces, uses_up.item, owned_by, parent and "
             "capability tags; the rule is on the group's page"),
    "seeds": ("use", "explorer",
              "what a Farming recipe takes to plant (its Ingredients), unless the recipe makes compost"),
}
NAME_GROUP_MIN_ITEMS = 3   # a name group needs this many items...
NAME_GROUP_MIN_SLOTS = 2   # ...across this many equipment slots, so one-slot look-alikes do not form a group
POTION_TIERS = {  # (made by a "Super" recipe category, potency number) -> tier label
    (False, 1): "Tier 1", (False, 2): "Tier 2", (True, 1): "Super", (True, 2): "Super 2",
}


def kebab(text):
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Groups:
    """Collects categories while the data is read. Keys here are internal; see finish()."""

    def __init__(self, q):
        self.q = q
        self.cats = {}

    def add(self, family, ident, label, description, basis, thing=None, parent=None, skill=None, skill_name=None):
        key = f"{family}-{kebab(ident)}"
        if key not in self.cats:
            self.cats[key] = {"family": family, "family_label": FAMILY_LABEL[family], "label": label, "base_label": label,
                              "description": description, "basis": basis, "thing": thing if thing and thing.get("uid") else None,
                              "parent": parent, "skill": skill, "skill_name": skill_name, "items": {}}
        return self.cats[key]

    def named(self, family, ref, types, describe, basis, **more):
        thing = combat.named(self.q, ref, *types)
        return self.add(family, ref.split(":")[-1], thing["name"], describe(thing["name"]), basis, thing, **more)

    def finish(self):
        cats = self.cats
        # Two groups of one family that share a name are told apart by their skill.
        seen = {}
        for c in cats.values():
            seen.setdefault((c["family"], c["base_label"]), []).append(c)
        for same in seen.values():
            if len(same) > 1:
                for c in same:
                    if c["skill_name"]:
                        c["label"] = f"{c['base_label']} ({c['skill_name']})"
        # Page addresses come from the final labels.
        taken = set()
        for family, _, _ in FAMILIES:
            for c in sorted((c for c in cats.values() if c["family"] == family), key=lambda c: c["label"].lower()):
                key = f"{family}-{kebab(c['label'])}"
                while key in taken:
                    key += "-2"
                taken.add(key)
                c["key"], c["path"] = key, "category/" + key
        # A subgroup points at its parent by the parent's final key, and a parent lists its subgroups.
        for c in cats.values():
            parent = cats.get(c["parent"])
            c["parent"] = {"key": parent["key"], "path": parent["path"], "label": parent["label"]} if parent else None
            c["children"] = []
        by_final = {c["key"]: c for c in cats.values()}
        for c in sorted(cats.values(), key=lambda c: c["label"].lower()):
            if c["parent"]:
                by_final[c["parent"]["key"]]["children"].append(
                    {"key": c["key"], "path": c["path"], "label": c["label"], "count": len(c["items"]), "skill": c["skill"]})
        out = []
        for family, _, _ in FAMILIES:
            for c in sorted((c for c in cats.values() if c["family"] == family), key=lambda c: c["label"].lower()):
                c["items"] = sorted(c["items"].values(), key=lambda i: i["name"].lower())
                c["count"] = len(c["items"])
                del c["base_label"]
                c["same_as"], c["also"] = None, []
                if c["count"]:
                    out.append(c)
        # Categories with exactly the same items: one is kept as the tag, the others point at it.
        twins = {}
        for c in out:
            if c["family"] in KEEP_ORDER:
                twins.setdefault(frozenset(i["uid"] for i in c["items"]), []).append(c)
        for same in twins.values():
            if len(same) < 2:
                continue
            same.sort(key=lambda c: (KEEP_ORDER.index(c["family"]), 0 if c["parent"] else 1, c["label"].lower()))
            kept = same[0]
            for other in same[1:]:
                other["same_as"] = {"key": kept["key"], "path": kept["path"], "label": kept["label"], "family_label": kept["family_label"]}
                kept["also"].append({"key": other["key"], "path": other["path"], "label": other["label"], "family_label": other["family_label"]})
        return out


def build(q):
    """Every item category with its items. {"families": [...], "categories": [...]}"""
    g = Groups(q)
    skill_names = {r["id"]: r["name"] for r in q("SELECT id, name FROM entities")}
    refs = {r["uid"]: r["ref"] for r in q("SELECT uid, ref FROM objects")}

    def first(spec):
        """{subject: its first target} of a tag spec of a definition."""
        out = {}
        for uid, target in views.pairs(q, spec):
            out.setdefault(uid, target)
        return out

    def subjects(spec):
        return {uid for uid, _ in views.pairs(q, spec)}

    # The other families' tags (views.CATEGORY_*): the slot an item fits and the slot's kind, the
    # item's capabilities and what it does, and its trap type.
    does = views.CATEGORY_USE
    belt_slot = first(views.CATEGORY_TOOLBELT["rows"])
    slot_kind = first(views.CATEGORY_TOOLBELT["kind"])
    caps_of = {}
    for uid, cap in views.pairs(q, does["rows"]):
        caps_of.setdefault(uid, set()).add(cap)
    two_slots, special, food_bonus = subjects(does["two_slots"]), subjects(does["special_attack"]), subjects(does["food_bonus"])
    trap_type = first(does["trap_type"])

    # Found in and Used in: the members of views.FOUND_IN and views.USED_IN, read from the
    # found_in and used_in tags, as the comparisons and the item pages read them.
    tag_refs = {r["uid"]: r["ref"] for r in q("SELECT uid, ref FROM objects WHERE type='BankTagCategory'")}
    bank_tags = {}   # item uid -> [(definition, the bank tag's ref)]
    for d in (views.FOUND_IN, views.USED_IN):
        for target, members in views.members(q, d).items():
            for uid in members:
                bank_tags.setdefault(uid, []).append((d, tag_refs[target]))

    # Slot, ammo, weapon and element: the members of views.ITEM_TAG_FAMILIES, read from their tags.
    tagged = {}   # item uid -> [(definition, the target's ref)], in the tags' order
    for d in views.ITEM_TAG_FAMILIES:
        for target, members in views.members(q, d).items():
            for uid in members:
                tagged.setdefault(uid, []).append((d, refs[target]))

    items = q(f"SELECT {combat.SUMMARY}, o.ref, o.description FROM objects o WHERE o.type='Item' ORDER BY o.name")
    by_uid, by_ref = {}, {}
    for it in items:
        uid = it["uid"]
        caps = caps_of.get(uid, set())
        by_uid[it["uid"]] = it
        by_ref[it["ref"]] = it

        def put(cat, it=it):
            cat["items"][it["uid"]] = it

        # The game's own tags: a product of, or an ingredient for, a skill or system.
        for d, ref in bank_tags.get(it["uid"], ()):
            spec = d["category"]
            put(g.named(spec["family"], ref, ("BankTagCategory",),
                        lambda n, spec=spec: spec["description"].format(name=n), spec["basis"]))

        for d in views.ITEM_TAG_FAMILIES[:2]:
            for dd, ref in tagged.get(it["uid"], ()):
                if dd is d:
                    put(g.named(d["family"], ref, tuple(d["types"]), lambda n, d=d: d["describe"].format(name=n), d["basis"]))
        if "MelvorBase:Equipment" in caps:
            if uid in two_slots:
                put(g.add("use", "two-slots", "Equipment that fills two slots", "Equipment that also takes up a second slot.",
                          "Capabilities.Equipment.OccupiesSlots is not empty"))
            if uid in special:
                put(g.add("use", "special-attack", "Equipment with a special attack", "Equipment that has a special attack of its own.",
                          "Capabilities.Equipment.Attacks is not empty"))
        for d in views.ITEM_TAG_FAMILIES[2:]:
            for dd, ref in tagged.get(it["uid"], ()):
                if dd is d:
                    put(g.named(d["family"], ref, tuple(d["types"]), lambda n, d=d: d["describe"].format(name=n), d["basis"]))
        if "MelvorBase:Toolbelt" in caps and uid in belt_slot:
            parent = None
            fits = refs[belt_slot[uid]]
            kind_ref = refs.get(slot_kind.get(belt_slot[uid]))
            if kind_ref:
                kind = g.named("toolbelt", "kind-" + kind_ref.split(":")[-1], ("ToolbeltSlotCategory",),
                               lambda n: n, "the toolbelt slot's Category")
                # g.named built the label from the whole ident; name it after the slot kind instead.
                thing = combat.named(q, kind_ref, "ToolbeltSlotCategory")
                kind.update(label=thing["name"] + " slots", base_label=thing["name"] + " slots",
                            description=f"Items that fit a toolbelt slot of the {thing['name']} kind.",
                            thing=thing if thing.get("uid") else None)
                put(kind)
                parent = "toolbelt-" + kebab("kind-" + kind_ref.split(":")[-1])
            put(g.named("toolbelt", fits, ("ToolbeltSlotType",), lambda n: f"Items that fit a {n} slot of the toolbelt.",
                        "Capabilities.Toolbelt.FitsInSlot", parent=parent))
        for cap, use in CAPABILITY_USE.items():
            if cap in caps:
                label, sentence, basis = USES[use]
                put(g.add("use", use, label, sentence, basis))
        if uid in food_bonus:
            put(g.add("use", "food-bonus", "Food: with a bonus", "Food that gives a bonus as well as healing.",
                      "Capabilities.Food.Bonuses is not empty", parent="use-food"))
        if "MelvorBase:HuntingTrap" in caps and uid in trap_type:
            trap_ref = refs[trap_type[uid]]
            put(g.named("use", "trap-" + trap_ref.split(":")[-1], (), lambda n: n, "Capabilities.HuntingTrap.TrapType",
                        parent="use-hunting-traps"))
            kind = combat.named(q, trap_ref)
            g.cats["use-" + kebab("trap-" + trap_ref.split(":")[-1])].update(
                label=f"Hunting traps: {kind['name']}", base_label=f"Hunting traps: {kind['name']}",
                description=f"Hunting traps of the {kind['name']} type.", thing=kind if kind.get("uid") else None)

    # Boosts: the items with a bonus that names a skill or system. The same rows as the skill
    # page's "Items that boost" table: the members of views.BOOSTS, read from the boosts tags.
    # A combat skill's category is a subgroup of Combat's (boosts.parent_of), which holds all its items.
    for eid, boosting in views.members(q, views.BOOSTS).items():
        name = skill_names.get(eid) or eid.split(":")[-1]
        parent = boosts.parent_of(eid)
        cat = g.add("boosts", eid.split(":")[-1], name, f"Items with a bonus to {name}.",
                    "the item has a bonus that names this skill or system", skill=eid, skill_name=name,
                    parent="boosts-" + kebab(parent.split(":")[-1]) if parent else None)
        for uid in boosting:
            if uid in by_uid:
                cat["items"][uid] = by_uid[uid]

    # Seeds: what a Farming recipe takes to plant, leaving out the recipes that make compost
    # (compost bins are Farming recipes too, and take ordinary items such as Coal).
    label, sentence, basis = USES["seeds"]
    compost = set(g.cats.get("use-compost", {"items": {}})["items"])
    made = views.CATEGORY_MADE
    makes = {}
    for recipe, item in views.pairs(q, made["rows"]):
        makes.setdefault(recipe, []).append(item)
    category_of = first(made["category"])
    for recipe, item in views.pairs(q, does["seeds"]):
        if compost & set(makes.get(recipe, ())) or item not in by_uid:
            continue
        seed = by_uid[item]
        g.add("use", "seeds", label, sentence, basis)["items"][seed["uid"]] = seed
        plot = refs.get(category_of.get(recipe))
        if plot:   # a subgroup for each kind of plot the seed is planted in
            kind = combat.named(q, plot, "FarmingCategory")
            g.add("use", "seeds-" + plot.split(":")[-1], f"Seeds: {kind['name']}", f"Seeds planted in {kind['name']} in Farming.",
                  "the item is a planting cost of a Farming recipe in this Farming category", kind,
                  parent="use-seeds")["items"][seed["uid"]] = seed

    # The explorer's groups by kind, each from a rule in m2db/kinds.py.
    for k in kinds.resolve(q):
        cat = g.add("kind", k["label"], k["label"], k["description"], k["basis"])
        for uid in k["items"]:
            if uid in by_uid:
                cat["items"][uid] = by_uid[uid]

    # Equipment sets, as the game lists them.
    sets = {r["uid"]: r for r in q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.type='EquipmentSetBonus'")}
    for target, members in views.members(q, views.CATEGORY_SET).items():
        row = sets[target]
        cat = g.add("set", row["id"], row["name"], f"The items of the {row['name']} equipment set.",
                    "the set's Items list names the item", row)
        for uid in members:
            if uid in by_uid:
                cat["items"][uid] = by_uid[uid]

    # Made by a recipe: its category (a tier or kind, such as Dragon Gear), its subcategory
    # (a group, such as Armour), and for Herblore the potion's tier.
    tiers_of = {}
    subcategory_of, skill_of, potency_of = first(made["subcategory"]), first(made["skill"]), first(made["potency"])
    herblore = {r["uid"] for r in query.select(q, rel="type", target="HerbloreRecipe")}
    for recipe, item_uid in views.pairs(q, made["rows"]):
        item = by_uid.get(item_uid)
        if not item:
            continue
        row = {"category": refs.get(category_of.get(recipe)), "subcategory": refs.get(subcategory_of.get(recipe)),
               "skill": skill_of.get(recipe)}
        skill = skill_names.get(row["skill"]) or (row["skill"] or "").split(":")[-1] or None
        where = f" in {skill}" if skill else ""
        if row["category"]:
            thing = combat.named(q, row["category"], "RecipeCategory")
            cat = g.add("tier", f"{row['category'].split(':')[-1]}-{skill}", thing["name"],
                        f"Items made by {thing['name']} recipes{where}.", "the recipe that makes the item has this Category",
                        thing, skill=row["skill"], skill_name=skill)
            cat["items"][item["uid"]] = item
            tiers_of.setdefault(item["uid"], set()).add(f"tier-{kebab(row['category'].split(':')[-1] + '-' + str(skill))}")
        if row["subcategory"]:
            thing = combat.named(q, row["subcategory"], "RecipeSubcategory")
            g.add("made", f"{row['subcategory'].split(':')[-1]}-{skill}", thing["name"],
                  f"Items made by {thing['name']} recipes{where}.", "the recipe that makes the item has this Subcategory",
                  thing, skill=row["skill"], skill_name=skill)["items"][item["uid"]] = item
        potency = re.search(r"(\d+)$", str(refs.get(potency_of.get(recipe)) or ""))
        if recipe in herblore and potency:
            is_super = str(row["category"] or "").split(":")[-1].startswith("Super")
            tier = POTION_TIERS.get((is_super, int(potency.group(1))))
            if tier:
                g.add("potion", "all", "Potions", "Potions made in Herblore.", "the item is made by a Herblore recipe that has a Potency"
                      )["items"][item["uid"]] = item
                g.add("potion", tier, f"Potions: {tier}",
                      f"{tier} potions: {'Super' if is_super else 'ordinary'} potions of potency {potency.group(1)}."
                      + (" Tier 2 covers both the A and B classes." if tier == "Tier 2" else "")
                      + (" Super 2 covers both the A and B classes." if tier == "Super 2" else ""),
                      "the Herblore recipe's Potency, and whether its Category is one of the Super potion categories",
                      parent="potion-all")["items"][item["uid"]] = item

    # An upgraded item joins the recipe-category groups of the item it is upgraded from.
    upgraded_of = first(made["upgraded"])
    for upgrade, root in views.pairs(q, made["upgraded_from"]):
        upgraded = by_uid.get(upgraded_of.get(upgrade))
        if upgraded and root in by_uid:
            for key in tiers_of.get(root, ()):
                g.cats[key]["items"][upgraded["uid"]] = upgraded

    # A variant named after an item, "Mithril Helmet (c)", joins the recipe-category groups of
    # that item. Only the name links the two, so this applies only when the base item exists
    # and is itself in a group.
    by_name = {it["name"]: it for it in items}
    for it in items:
        m = re.match(r"^(.+) \((\w+)\)$", it["name"])
        base = by_name.get(m.group(1)) if m else None
        if base and it["uid"] not in tiers_of:
            for key in tiers_of.get(base["uid"], ()):
                g.cats[key]["items"][it["uid"]] = it

    # Equipment that neither a recipe category nor a set ties together, by the first word of its name.
    tied = {uid for c in g.cats.values() if c["family"] in ("tier", "set") for uid in c["items"]}
    slot_of = {uid: c["label"] for c in g.cats.values() if c["family"] == "slot" for uid in c["items"]}
    by_word = {}
    for uid in slot_of:
        if uid not in tied:
            by_word.setdefault(by_uid[uid]["name"].split(" ")[0], []).append(uid)
    for word, uids in by_word.items():
        if len(uids) >= NAME_GROUP_MIN_ITEMS and len({slot_of[u] for u in uids}) >= NAME_GROUP_MIN_SLOTS:
            cat = g.add("name", word, word, f"Equipment whose name starts with {word}. Grouped by name only: the game's data does not tie these items together.",
                        "the item is equipment in no recipe category or set, and its name starts with this word")
            for u in uids:
                cat["items"][u] = by_uid[u]

    cats = g.finish()
    # Combat's subgroups in the order of its combat skills, not by name.
    for c in cats:
        if c["family"] == "boosts":
            c["children"].sort(key=lambda k: boosts.child_rank(k["skill"]))
    return {"families": [{"key": k, "label": label, "blurb": blurb} for k, label, blurb in FAMILIES],
            "categories": cats,
            "note": "The grouping is the explorer's. Each item is in a category because of a field of its own data, or of the recipes and actions that make, give or use it."}


# The families that say what an item is, as the Found in and Used in comparisons group their
# items (the sections the definitions views.FOUND_IN and views.USED_IN declare). The others group
# items by skill (Found in, Used in, Boosts) or by a finer mark (set, weapon type, element, ammo
# type, recipe category, name).
KIND_FAMILIES = tuple(views.KIND_FAMILIES)


def main_kinds(result):
    """{item uid: its kind}: the first of the item's categories (the ones its page shows) in
    the Item categories page's order, among KIND_FAMILIES, a subgroup counted as its parent.
    An item in none of them is left out. A kind: {key, label, path, family, family_label, order},
    order being the category's place on that page."""
    order = {c["key"]: i for i, c in enumerate(result["categories"])}
    by_key = {c["key"]: c for c in result["categories"]}
    out = {}
    for uid, tags in of_items(result).items():
        best = None
        for t in tags:
            if t["family"] not in KIND_FAMILIES:
                continue
            c = by_key[t["key"]]
            top = by_key.get((c.get("parent") or {}).get("key")) or c
            if best is None or order[top["key"]] < order[best["key"]]:
                best = top
        if best:
            out[uid] = dict({k: best[k] for k in ("key", "label", "path", "family", "family_label")}, order=order[best["key"]])
    return out


def of_items(result):
    """{item uid: [the categories it is in]} from a build() result."""
    found = {}
    for c in result["categories"]:
        if c.get("same_as"):   # its twin carries the tag
            continue
        for it in c["items"]:
            found.setdefault(it["uid"], []).append(
                {"key": c["key"], "path": c["path"], "label": c["label"], "family": c["family"],
                 "family_label": c["family_label"], "parent": (c.get("parent") or {}).get("key"),
                 "thing_uid": (c.get("thing") or {}).get("uid"), "skill": c.get("skill")})
    # An item in a subgroup is listed under the subgroup only, not also under its parent. A Boosts
    # subgroup is the exception: Combat's boosts gather its combat skills', so both tags stay.
    for uid, groups in found.items():
        parents = {x["parent"] for x in groups if x["parent"] and x["family"] != "boosts"}
        found[uid] = [x for x in groups if x["key"] not in parents]
    return found
