"""Groups of items: "Torso", "Wands", "Bars", "Seeds".

The game's data has no single list of item categories, so each family here is read from
something the data does say about an item: the slot it is worn in, its weapon type, the
toolbelt slot it fits, the ammo type it is, the recipe group that makes it, or what it can
do (be eaten, opened, buried, planted). The grouping is the explorer's; every membership
comes from a field of the item or of a recipe, and `basis` on each category says which.

`build(q)` takes the database helper from m2db.server.
"""
from __future__ import annotations

import json
import re

from . import combat

# The families, in page order: key, label, what the family is.
FAMILIES = [
    ("slot", "Equipment by slot", "Equipment, grouped by the slot it is worn in."),
    ("weapon", "Weapons by type", "Weapons, grouped by the game's weapon types."),
    ("ammo", "Ammunition by type", "Ammunition, grouped by the game's ammo types."),
    ("toolbelt", "Toolbelt items by slot", "Items that go in the toolbelt, grouped by the slot they fit."),
    ("made", "Made by recipe group", "Items made with a recipe, grouped by the game's recipe groups."),
    ("use", "By what an item does", "Items grouped by something they can do."),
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


def kebab(text):
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def build(q):
    """Every item category with its items. {"families": [...], "categories": [...]}"""
    cats = {}

    def category(family, ident, label, description, basis, thing=None):
        # Keyed by what the data names, so two groups never merge by accident. The page
        # address is made from the label once every label is known (see the end of build).
        key = f"{family}-{kebab(ident)}"
        if key not in cats:
            cats[key] = {"family": family, "family_label": FAMILY_LABEL[family], "label": label,
                         "description": description, "basis": basis, "thing": thing, "items": {}}
        return cats[key]

    def ref_category(family, ref, types, describe, basis):
        thing = combat.named(q, ref, *types)
        return category(family, ref.split(":")[-1], thing["name"], describe(thing["name"]), basis, thing if thing.get("uid") else None)

    items = q(f"SELECT {combat.SUMMARY}, o.ref, o.description, o.json FROM objects o WHERE o.type='Item' ORDER BY o.name")
    by_uid = {}
    for it in items:
        raw = json.loads(it.pop("json"))
        caps = raw.get("Capabilities") if isinstance(raw.get("Capabilities"), dict) else {}
        by_uid[it["uid"]] = it
        eq, weapon, belt = caps.get("MelvorBase:Equipment"), caps.get("MelvorBase:Weapon"), caps.get("MelvorBase:Toolbelt")
        if isinstance(eq, dict) and eq.get("Type"):
            ref_category("slot", eq["Type"], ("EquipmentType",), lambda n: f"Equipment worn in the {n} slot.",
                         "Capabilities.Equipment.Type")["items"][it["uid"]] = it
        if isinstance(eq, dict) and eq.get("AmmoType"):
            ref_category("ammo", eq["AmmoType"], ("AmmoType",), lambda n: f"Ammunition of the {n} type.",
                         "Capabilities.Equipment.AmmoType")["items"][it["uid"]] = it
        if isinstance(weapon, dict) and weapon.get("Type"):
            ref_category("weapon", weapon["Type"], ("WeaponType",), lambda n: f"Weapons of the {n} type.",
                         "Capabilities.Weapon.Type")["items"][it["uid"]] = it
        if isinstance(belt, dict) and belt.get("FitsInSlot"):
            ref_category("toolbelt", belt["FitsInSlot"], ("ToolbeltSlotType",),
                         lambda n: f"Items that fit a {n} slot of the toolbelt.",
                         "Capabilities.Toolbelt.FitsInSlot")["items"][it["uid"]] = it
        for cap, use in CAPABILITY_USE.items():
            if cap in caps:
                label, sentence, basis = USES[use]
                category("use", use, label, sentence, basis)["items"][it["uid"]] = it

    # Seeds: what a Farming recipe takes to plant, leaving out the recipes that make compost
    # (compost bins are Farming recipes too, and take ordinary items such as Coal).
    label, sentence, basis = USES["seeds"]
    compost = {it["ref"] for it in cats.get("use-compost", {"items": {}})["items"].values()}
    for row in q("""SELECT u.item_uid, o.json FROM item_uses u JOIN objects o ON o.uid = u.object_uid
                    WHERE o.type='FarmingRecipe' AND u.role='consume' AND u.detail LIKE 'Ingredients%'"""):
        recipe = json.loads(row["json"])
        product = recipe.get("Product")
        makes = product.get("Item") if isinstance(product, dict) else None
        if makes in compost or row["item_uid"] not in by_uid:
            continue
        category("use", "seeds", label, sentence, basis)["items"][row["item_uid"]] = by_uid[row["item_uid"]]
        # A subgroup for each kind of plot the seed is planted in: the Farming recipe's category.
        plot = recipe.get("Category")
        if isinstance(plot, str):
            kind = combat.named(q, plot, "FarmingCategory")
            sub = category("use", "seeds-" + plot.split(":")[-1], f"Seeds: {kind['name']}",
                           f"Seeds planted in {kind['name']} in Farming.",
                           "the item is a planting cost of a Farming recipe in this Farming category",
                           kind if kind.get("uid") else None)
            sub["parent"] = "use-seeds"
            sub["items"][row["item_uid"]] = by_uid[row["item_uid"]]

    # Made by a recipe group: the recipe's subcategory, or its category when it has none.
    made = q("""SELECT DISTINCT s.item_uid, coalesce(r.subcategory, r.category) AS grp, r.skill
                FROM item_sources s JOIN recipes r ON r.object_uid = s.source_uid
                WHERE s.method='craft' AND coalesce(r.subcategory, r.category) IS NOT NULL""")
    skill_names = {r["id"]: r["name"] for r in q("SELECT id, name FROM entities")}
    group_names = {}
    for row in made:
        thing = combat.named(q, row["grp"], "RecipeSubcategory", "RecipeCategory")
        group_names[(row["grp"], row["skill"])] = thing
    shared = {}
    for (grp, skill), thing in group_names.items():
        shared.setdefault(thing["name"], set()).add(skill)
    for row in made:
        if row["item_uid"] not in by_uid:
            continue
        thing = group_names[(row["grp"], row["skill"])]
        skill = skill_names.get(row["skill"]) or (row["skill"] or "").split(":")[-1]
        label = thing["name"] + (f" ({skill})" if len(shared[thing["name"]]) > 1 and skill else "")
        where = f" in {skill}" if skill else ""
        cat = category("made", f"{row['grp'].split(':')[-1]}-{skill}", label,
                       f"Items made by {thing['name']} recipes{where}.",
                       "the recipe that makes the item has this Subcategory, or this Category when it has no subcategory",
                       thing if thing.get("uid") else None)
        cat["skill"], cat["skill_name"] = row["skill"], skill
        cat["items"][row["item_uid"]] = by_uid[row["item_uid"]]

    out, taken = [], set()
    for family, _, _ in FAMILIES:
        group = [c for c in cats.values() if c["family"] == family]
        for c in sorted(group, key=lambda c: c["label"].lower()):
            key = f"{family}-{kebab(c['label'])}"
            while key in taken:
                key += "-2"
            taken.add(key)
            c["key"], c["path"] = key, "category/" + key
    # A subgroup points at its parent by the parent's final key, and a parent lists its subgroups.
    for c in cats.values():
        parent = cats.get(c.get("parent"))
        c["parent"] = {"key": parent["key"], "path": parent["path"], "label": parent["label"]} if parent else None
        c["children"] = []
    for c in sorted(cats.values(), key=lambda c: c["label"].lower()):
        if c["parent"]:
            holder = next(x for x in cats.values() if x["key"] == c["parent"]["key"])
            holder["children"].append({"key": c["key"], "path": c["path"], "label": c["label"], "count": len(c["items"])})
    for family, _, _ in FAMILIES:
        for c in sorted((c for c in cats.values() if c["family"] == family), key=lambda c: c["label"].lower()):
            c["items"] = sorted(c["items"].values(), key=lambda i: i["name"].lower())
            c["count"] = len(c["items"])
            out.append(c)
    return {"families": [{"key": k, "label": label, "blurb": blurb} for k, label, blurb in FAMILIES],
            "categories": out,
            "note": "The grouping is the explorer's. Each item is in a category because of a field of its own data, or of the recipe that makes it."}


def of_items(result):
    """{item uid: [the categories it is in]} from a build() result."""
    found = {}
    for c in result["categories"]:
        for it in c["items"]:
            found.setdefault(it["uid"], []).append(
                {"key": c["key"], "path": c["path"], "label": c["label"], "family": c["family"],
                 "family_label": c["family_label"], "parent": (c.get("parent") or {}).get("key")})
    # An item in a subgroup is listed under the subgroup only, not also under its parent.
    for uid, groups in found.items():
        parents = {g["parent"] for g in groups if g["parent"]}
        found[uid] = [g for g in groups if g["key"] not in parents]
    return found
