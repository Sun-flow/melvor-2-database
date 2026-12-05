"""Groups of items the explorer defines, each by a rule over the game's data ("By kind").

How to add a group
------------------
Add one entry to KINDS:

    Kind("Label", "One sentence saying what the group is.", rule),

The group's page is category/kind-<label in kebab case>, and the sentence the page shows
for "An item is here when ..." is written from the rule. A rule is built from these:

    given_by(skill, category=, subcategory=, field=, what="recipe")
        items a recipe or action of the skill gives ("a Mining recipe gives it")
    made_by(skill, category=, subcategory=)
        items a recipe of the skill makes ("a Smithing recipe makes it")
    used_by(skill, category=, subcategory=, what="recipe")
        items a recipe or action of the skill uses up ("a Cooking recipe uses it up")
    has_capability(name)
        items with this capability, such as "Compost"
    kind(label)
        items in another group of this table
    all_of(rule, ...), any_of(rule, ...), minus(rule, rule_to_take_away)

skill is the skill's name as the game gives it ("Mining"), or a list of names. category and
subcategory are the recipe's category or subcategory id, with or without "MelvorBase:"; a
string or a list. field is the list the item sits in on the source, such as "Product",
"Products" or "RandomProductsPerHit". what is the noun for the source in the sentence
("recipe", "animal"). Only sources and users the game uses count (objects.in_game = 1).

A group that comes out empty is an error. A group is never a hand list of items and never
goes by item names.
"""
from __future__ import annotations

import re

from . import query


def _list(x):
    if x is None:
        return []
    return [x] if isinstance(x, str) else list(x)


def _ref(x):
    return x if ":" in x else "MelvorBase:" + x


def _or(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


class Ctx:
    """The database helper plus lookups the rules share."""

    def __init__(self, q, kinds):
        self.q = q
        self.kinds = {k.label: k for k in kinds}
        self.resolved = {}
        self.skill_ids = {r["name"]: r["id"] for r in q("SELECT id, name FROM entities")}
        self.cache = {}

    def first_target(self, rel, each="target_uid"):
        """{subject: its first target} of a relation's tags, read once."""
        if rel not in self.cache:
            out = {}
            for r in query.select(self.q, rel=rel, columns=("uid", each)):
                out.setdefault(r["uid"], r[each])
            self.cache[rel] = out
        return self.cache[rel]

    def ref(self, uid):
        if "refs" not in self.cache:
            self.cache["refs"] = {r["uid"]: r["ref"] for r in self.q("SELECT uid, ref FROM objects")}
        return self.cache["refs"].get(uid)

    def skill(self, name):
        if name not in self.skill_ids:
            raise ValueError(f"no skill or system named {name!r}")
        return self.skill_ids[name]

    def name_of(self, ref, kind, skills):
        """The game's name for a recipe category or subcategory id."""
        rows = self.q("SELECT type, name FROM objects WHERE ref=? AND type LIKE ?", ref,
                      "%Subcategory" if kind == "subcategory" else "%Category")
        if not rows:
            raise ValueError(f"no recipe {kind} {ref!r}")
        for r in rows:   # the same id can name a category of more than one skill
            if any(r["type"].startswith(s) for s in skills):
                return r["name"]
        return rows[0]["name"]

    def items(self, label):
        if label not in self.resolved:
            if label not in self.kinds:
                raise ValueError(f"no group named {label!r} in KINDS")
            self.resolved[label] = None   # marks a group being worked out, to catch loops
            self.resolved[label] = self.kinds[label].rule.items(self)
        if self.resolved[label] is None:
            raise ValueError(f"group {label!r} refers to itself")
        return self.resolved[label]


class _Recipes:
    """given_by, made_by and used_by: items tied to the recipes or actions of a skill."""
    verb = ""

    def __init__(self, skill, category=None, subcategory=None, field=None, what="recipe"):
        self.skills, self.what = _list(skill), what
        self.categories, self.subcategories = [_ref(c) for c in _list(category)], [_ref(c) for c in _list(subcategory)]
        self.field = field

    def keeps(self, ctx, source):
        """Whether a source (a recipe, an action, an animal) is one this rule names: of one of its
        skills (its owned_by tag), in one of its categories and subcategories (parent tags)."""
        ids = {ctx.skill(s) for s in self.skills}
        if ctx.first_target("owned_by", "target_entity").get(source) not in ids:
            return False
        for rel, refs in (("parent.category", self.categories), ("parent.subcategory", self.subcategories)):
            if refs and ctx.ref(ctx.first_target(rel).get(source)) not in refs:
                return False
        return True

    def matches(self, ctx, rel, field_column):
        """The items of the tags of rel whose source is in the game and kept, and whose list is the field."""
        rows = query.select(ctx.q, rel=rel, where={"in_game": 1}, columns=("uid", "target_uid", field_column))
        return {r["target_uid"] for r in rows if self.keeps(ctx, r["uid"])
                and (not self.field or _field_of(r[field_column]) == self.field)}

    def describe(self, ctx):
        text = f"a {_or(self.skills)} {self.what}"
        for kind, refs in (("category", self.categories), ("subcategory", self.subcategories)):
            if refs:
                names = [ctx.name_of(r, kind, self.skills) for r in refs]
                text += f" in the {_or(names)} {kind}"
        text += f" {self.verb}"
        if self.field:
            words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", self.field).lower()
            text += " as its product" if self.field == "Product" else f" in its {words} list"
        return text


def _field_of(detail):
    return (detail or "").split(".")[0].replace("[]", "")


class given_by(_Recipes):
    verb = "gives it"
    method = None

    def items(self, ctx):
        # The source's produces tags; the list it names the item in is the tag's "field" detail.
        return self.matches(ctx, f"produces.{self.method}" if self.method else "produces.*", "detail.field")


class made_by(given_by):
    verb = "makes it"
    method = "craft"


class used_by(_Recipes):
    verb = "uses it up"

    def items(self, ctx):
        # The user's uses_up.item tags; the list it names the item in is the tag's qualifier.
        return self.matches(ctx, "uses_up.item", "qualifier")


class has_capability:
    def __init__(self, name):
        self.name = name

    def items(self, ctx):
        return {r["uid"] for r in query.select(ctx.q, rel="capability", target=_ref(self.name))}

    def describe(self, ctx):
        return f"it has a {self.name} capability"


class kind:
    def __init__(self, label):
        self.label = label

    def items(self, ctx):
        return ctx.items(self.label)

    def describe(self, ctx):
        return f"it is in {self.label}"


class all_of:
    def __init__(self, *rules):
        self.rules = rules

    def items(self, ctx):
        sets = [r.items(ctx) for r in self.rules]
        return set.intersection(*sets)

    def describe(self, ctx):
        return ", and ".join(r.describe(ctx) for r in self.rules)


class any_of:
    def __init__(self, *rules):
        self.rules = rules

    def items(self, ctx):
        return set().union(*(r.items(ctx) for r in self.rules))

    def describe(self, ctx):
        return _or([r.describe(ctx) for r in self.rules])


class minus:
    def __init__(self, rule, take_away):
        self.rule, self.take_away = rule, take_away

    def items(self, ctx):
        return self.rule.items(ctx) - self.take_away.items(ctx)

    def describe(self, ctx):
        return f"{self.rule.describe(ctx)}, unless {self.take_away.describe(ctx)}"


class Kind:
    def __init__(self, label, description, rule):
        self.label, self.description, self.rule = label, description, rule


# The groups, one entry each. Labels are linked to from other pages by key, so keep them.
KINDS = [
    Kind("Ores", "What Mining's ore veins give.",
         given_by("Mining", category="Ore", field="Product")),
    Kind("Uncut gems", "What Mining's gem veins give.",
         given_by("Mining", category="Gem", field="Product")),
    Kind("Essence", "What Mining's essence veins give.",
         given_by("Mining", category="Essence", field="Product")),
    Kind("Logs", "What Woodcutting's trees give that Firemaking uses.",
         all_of(given_by("Woodcutting", category="Trees"), used_by("Firemaking", category="Logs"))),
    Kind("Nests", "What Woodcutting's trees can give on a hit.",
         given_by("Woodcutting", category="Trees", field="RandomProductsPerHit")),
    Kind("Raw fish", "What Fishing catches that Cooking uses.",
         all_of(given_by("Fishing"), used_by("Cooking"))),
    Kind("Crops", "What Farming grows in allotments, herb patches, the mill farm and orchards.",
         given_by("Farming", category=["Allotments", "Herbs", "MillFarm", "Orchard"])),
    Kind("Meat", "What Hunting and Ranching animals give that Cooking's Proteins recipes use.",
         all_of(given_by(["Hunting", "Ranching"], what="animal"), used_by("Cooking", subcategory="CookingFish"))),
    Kind("Animal products", "What Ranching animals give that Cooking uses, other than meat.",
         minus(all_of(given_by("Ranching", what="animal"), used_by("Cooking")), kind("Meat"))),
    Kind("Animal feed", "What Ranching's animals eat.",
         used_by("Ranching", field="Eats", what="animal")),
    Kind("Animal treats", "What Ranching's animals take as a treat.",
         used_by("Ranching", field="Treats", what="animal")),
    Kind("Hunting products", "What Hunting's animals give.",
         given_by("Hunting", field="Products", what="animal")),
    Kind("Hides", "What Crafting tans into leather.",
         used_by("Crafting", category="LeatherTanning")),
    Kind("Arrowtips", "Smithing components that Fletching makes arrows from.",
         all_of(made_by("Smithing", subcategory="SmithingComponents"), used_by("Fletching", category="Arrows"))),
    Kind("Javelin heads", "Smithing components that Fletching makes javelins from.",
         all_of(made_by("Smithing", subcategory="SmithingComponents"), used_by("Fletching", category="Javelins"))),
    Kind("Spear heads", "Smithing components that Fletching makes spears from.",
         all_of(made_by("Smithing", subcategory="SmithingComponents"), used_by("Fletching", category="Spears"))),
    Kind("Crossbow heads", "Smithing components that Fletching makes crossbows from.",
         all_of(made_by("Smithing", subcategory="SmithingComponents"), used_by("Fletching", category="Crossbows"))),
    Kind("Beast gear", "Armour and weapons made in Beastcrafting.",
         made_by("Beastcrafting", category=["BeastArmour", "BeastWeapons"])),
]


def resolve(q, kinds=None):
    """[{label, description, basis, items: set of item uids}] for every group, in table order.
    Raises ValueError for a rule that names something the data does not have, or an empty group."""
    kinds = KINDS if kinds is None else kinds
    ctx = Ctx(q, kinds)
    out = []
    for k in kinds:
        items = ctx.items(k.label)
        if not items:
            raise ValueError(f"group {k.label!r} has no items")
        out.append({"label": k.label, "description": k.description, "basis": k.rule.describe(ctx), "items": items})
    return out
