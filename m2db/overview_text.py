"""The skill overviews: what the explorer writes at the top of a skill page, line by line,
each line with the checks that hold it to the game's data.

How to write one
================
Each skill's overview is its own module in m2db/overview_written/, named after the skill
(mining.py, smithing.py, ...). To add a skill, drop in a module; nothing else needs editing.
A module defines two names:

    SKILL = "MelvorBase:Mining"          the skill's entity id
    OVERVIEW = {
        "receives": [line, ...],         required
        "feeds":    [line, ...],         required
        "unlocks":  [line, ...],         optional: only for a skill that gates parts of others
        "loops":    [line, ...],         required
        "works":    [sentence, ...],     required
    }

Every line or sentence is written as

    ("Text with [links](reference)", [check, check, ...]),

and has at least one check.

The page
--------
The first four parts are a glance table at the top of the skill page, under the heading
"Overview, written by the explorer from the game's data". Each part is one row, and each
line is shown on its own line:

    Receives              one flow per line: "<item class> from <skill>", with an optional
                          short purpose ("..., for Molten Glass and lanterns"). A skill that
                          uses up no items says so in one line.
    Feeds                 one flow per line: "<item class> to <skill> for <output class>".
                          The Shop and Combat count as sources and destinations.
    Unlocks               one unlock per line: a part of another skill this skill gates,
                          "<thing> in <skill>". Leave the key out when there are none.
    Core resource loops   one chain per line, steps joined by " → ":
                          "Mining → ore → Smithing → bars → Shop → Mining upgrades".

"works" is the section "Core gameplay loops" further down the page: full sentences, each
ending with a full stop, joined into one paragraph.

Rules for the table lines
-------------------------
- Signs the page draws: in Receives, "A from X + B from Y, for C" when one recipe takes both
  (check: together) and "A from X / B from Y, for C" when either does the job (check: either).
  In Feeds, "A to X for b / to Y for c" gives one item a row per place it goes.
- At most six lines per row. Only the few flows that matter most; nothing extraneous.
- Fragments: sentence case, no full stop at the end.
- No hedging words (about, roughly, essentially, basically, approximately, vital, crucial).
- Every loops line contains " → ".
- Every entity a line names is a link: every skill, every item, every class of items (to its
  group page), every named thing. A class of items with no group page is a reason to name one
  or two specific linked things instead of an unlinked class word.
- Every game fact comes from Melvor Idle 2's own data, checked below. Never from the original
  Melvor Idle, a wiki, or a guess from a name.

Links
-----
A link is [words](reference). Leave the words out, [](Item:Coal), to show the thing's own
name from the game, so the text follows the game if the name changes. A link to the skill
whose page it is shows as plain text. References:

    skill:Mining                  a skill or system page (also skill:Shop, skill:Combat)
    category:made-bars            an item group page; the key is the end of its address,
                                  /category/made-bars/ (data/export/categories.json, field key)
    Item:Coal                     a thing's page, by its type and its id in the game's data
                                  (Data view on any page shows both). Things that are not
                                  items link the same way: MiningRecipe:FallenStar,
                                  ShopCategory:MiningUpgrades, ShopSubcategory:SmithingTools,
                                  ShopPurchase:IronTelescope, AgilityLocation:NightSprints,
                                  RecipeCategory:Rings, AstrologyConstellation:Terra
    type:Enemy                    every thing of a type; for checks, not links

Checks
------
A check is (name, arguments..., {options}). The options dict is last and can be left out.
The functions are the check_ functions in m2db/overviews.py. Wherever a check takes `items`,
it accepts one reference (an item or a category) or a list of them. A "place" is a skill, a
type, a recipe category or subcategory, a mining recipe category, a shop category or
subcategory, a constellation (its nodes), a combat area category such as
CombatAreaCategory:SlayerZones (its areas and dungeons), or one thing.

    takes_nothing(skill)
        No in-game thing of the skill uses up an item or a currency.
    takes_from(skill, source, {items})
        Some items the skill's recipes use up are given by `source` (a place); with `items`,
        every one of them is.
    gives_to(skill, user, {items})
        Some items the skill's recipes make are used up by `user` (a place); with `items`,
        every one of them is.
    makes(skill, items, {count})
        Every one of `items` is made by the skill's recipes; `count` is how many items there are.
    used_by(items, user, {role, some, count})
        Every one of `items` is used up by `user` (a place). role="reference" or
        role="requirement" tests a mention or a requirement instead of using up; some=True
        needs only one of the items; `count` is how many of the place's things use one of
        them (count = the skill's recipe count says every recipe does).
    used_for(items, products, {by, some})
        Every one of `items` is used up by an in-game thing that gives one of `products`;
        with `by` (a place), only that place's things count; some=True needs only one of the
        items. The check for "<items> to <skill> for <products>".
    gives(source, item, {chance, count})
        `source` (a place) gives `item`; `chance` is its stated chance; `count` is how many of
        the place's things give it.
    requires(thing, target)
        `thing` has a requirement that names `target` (an Astrology node, an item, ...).
    states(subject, field, {low, high, size, equals, contains})
        Every recipe of a skill, or every thing of a place or item of a category, states
        `field` (a dotted path, keys may contain colons). `low` and `high` are a number's
        lowest and highest; `size` is the length of every list; every value equals `equals`,
        or holds the text `contains` (a list or dict is read as its JSON text).
    says(thing, field, {contains, equals})
        One field of one thing holds the text `contains`, or equals the value `equals`.
    bonus(target, {stat, source, count})
        In-game things give a bonus for `target` (a skill or system); of the stat `stat`; from
        `source` (a place or a category); `count` is how many things give it.
    count(subject, n)
        A skill has n recipes, or a type, recipe category or other place has n things.
    outputs(skill, items)
        The items the skill's in-game things give are exactly `items`.
    level_gated(things, skill, {count, low, high, some})
        Every in-game thing of `things` (a place or category, or a list of them) has a level
        requirement on `skill`: equipment, spells, prayers, areas, shop purchases, nodes.
        some=True needs only one; `count` is how many have one; `low` and `high` are the
        lowest and highest level asked. The check for "<skill> gates <things>".
    currency(things, currency, {role, count, some})
        Every in-game thing of `things` (a place or category, or a list of them) uses up the
        currency (Currency:SlayerCoins, Currency:PrayerPoints, ...), or with role="produce"
        gives it. some=True needs only one; `count` is how many do.

`python -m unittest tests.test_overviews` runs every check, resolves every link and tests the
rules above. When a game update breaks a check, the test names the line to revisit. Data view
on the skill page shows each line with its checks and what the data says.

A worked example
----------------
m2db/overview_written/smithing.py, shortened to one line per part:

    SKILL = "MelvorBase:Smithing"

    OVERVIEW = {
        "receives": [
            ("[](Item:BucketofSand) and [](Item:EmptyLantern) from the [](skill:Shop), for "
             "[](Item:MoltenGlass) and [lanterns](category:made-lanterns)", [
                ("takes_from", "skill:Smithing", "skill:Shop",
                 {"items": ["Item:BucketofSand", "Item:EmptyLantern"]}),
                ("used_for", "Item:BucketofSand", "Item:MoltenGlass", {"by": "skill:Smithing"}),
                ("used_for", "Item:EmptyLantern", "category:made-lanterns", {"by": "skill:Smithing"}),
            ]),
        ],
        "feeds": [
            ("[Lanterns](category:made-lanterns) to [](skill:Firemaking) for "
             "[lit lanterns](category:tier-lanterns)", [
                ("used_for", "category:made-lanterns", "category:tier-lanterns",
                 {"by": "skill:Firemaking"}),
            ]),
        ],
        "loops": [
            ("[](skill:Smithing) → [bars](category:made-bars) → [](skill:Shop) → "
             "[anvils](ShopSubcategory:SmithingTools) → [](skill:Smithing)", [
                ("used_by", "Item:IronBar", "ShopSubcategory:SmithingTools"),
                ("bonus", "skill:Smithing",
                 {"stat": "SkipStepChance", "source": "ShopSubcategory:SmithingTools"}),
            ]),
        ],
        "works": [
            ("Smithing smelts ores into [bars](category:made-bars), then works bars into gear.", [
                ("makes", "skill:Smithing", "category:made-bars"),
                ("used_by", "Item:IronOre", "RecipeSubcategory:SmithingBars"),
            ]),
        ],
    }

Facts from outside the game's files
-----------------------------------
A sentence that the game's files do not state, but someone who plays the game has told us,
carries the check ("told", "owner-play"). The sources are listed in overviews.TOLD. The page
marks such a sentence with a dagger and a note saying where it comes from. Keep these as
sentences of their own, apart from sentences the data backs, and never use `told` for a
claim the data could test.
"""
import importlib
import pkgutil

from . import overview_written

# The parts, in page order: (key, label).
PARTS = (("receives", "Receives"), ("feeds", "Feeds"), ("unlocks", "Unlocks"),
         ("loops", "Core resource loops"), ("works", "How it works"))
# The parts shown as the glance table, one line per row line; the rest are paragraphs.
TABLE = ("receives", "feeds", "unlocks", "loops")
# The parts a skill may leave out.
OPTIONAL = ("unlocks",)


def _discover():
    """({skill entity id: overview}, {skill entity id: module name}) from every module in
    m2db/overview_written/."""
    found, names = {}, {}
    for info in sorted(pkgutil.iter_modules(overview_written.__path__), key=lambda m: m.name):
        module = importlib.import_module(f"{overview_written.__name__}.{info.name}")
        if hasattr(module, "SKILL") and hasattr(module, "OVERVIEW"):
            if module.SKILL in found:
                raise ValueError(f"{info.name} and {names[module.SKILL]} both write {module.SKILL}")
            found[module.SKILL] = module.OVERVIEW
            names[module.SKILL] = info.name
    return found, names


# OVERVIEWS: {skill entity id: overview}. MODULES: which module wrote each, for messages.
OVERVIEWS, MODULES = _discover()
