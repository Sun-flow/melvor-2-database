# BACKUP, not used by the site: the long overviews as first written (Takes / How it works /
# Gives), kept whole so parts can be brought back. The live text is m2db/overview_text.py.

"""The skill overviews: what the explorer writes at the top of a skill page, sentence by
sentence, each with the checks that hold it to the game's data.

How to edit
-----------
Each skill has three parts, in page order: what it takes, how it works, and what it gives
and where that goes. A part is a list of sentences. Each sentence is written as

    ("The sentence, with [links](reference).", [check, check, ...]),

and every sentence has at least one check. The page joins a part's sentences into one
paragraph.

A link is [words](reference). Leave the words out, [](Item:Coal), to show the thing's own
name from the game. References:

    skill:Mining              a skill or system page
    category:made-bars        an item group page; the key is the end of its address,
                              /category/made-bars/
    Item:Coal                 a thing's page, by its type and its id in the game's data
                              (Data view on any page shows both)
    type:Enemy                every thing of a type; for checks, not links

A check is (name, arguments..., {options}). The names and what they test are the check_
functions in m2db/overviews.py; in short:

    takes_nothing(skill)                      nothing of the skill uses up an item or currency
    takes_from(skill, source, {items})        the skill's recipes use up items that source gives
    gives_to(skill, user, {items})            items the skill's recipes make are used up by user
    makes(skill, items, {count})              the skill's recipes make every one of these items
    used_by(items, user, {role, some})        every one of these items is used up by user
    gives(source, item, {chance, count})      source gives the item
    requires(thing, target)                   thing has a requirement naming target
    states(subject, field, {low, high, size}) every recipe or thing states the field
    says(thing, field, {contains, equals})    one field of one thing says this
    bonus(target, {stat, source, count})      things give a bonus for target
    count(subject, n)                         how many recipes or things there are
    outputs(skill, items)                     the only items the skill's things give

`python -m unittest tests.test_overviews` runs every check and resolves every link. When a
game update breaks one, the test names the sentence to revisit.

To add a skill, add its id to OVERVIEWS with the same three parts.
"""

# The three parts, in page order: (key, label).
PARTS = (("takes", "Takes"), ("works", "How it works"), ("gives", "Gives"))

OVERVIEWS = {
    "MelvorBase:Mining": {
        "takes": [
            ("[](skill:Mining) uses up no items.", [
                ("takes_nothing", "skill:Mining"),
            ]),
            ("Three rocks need a sightings log in Mining's toolbelt: [](MiningRecipe:FallenStar) needs a "
             "[](Item:StarfallSightingsLog), and [](MiningRecipe:GoldenFallenStar) and [](MiningRecipe:MeteoriteOre) "
             "need the [golden](Item:GoldenStarfallSightingsLog) and [meteorite](Item:MeteoriteSightingsLog) logs.", [
                ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
                ("requires", "MiningRecipe:GoldenFallenStar", "Item:GoldenStarfallSightingsLog"),
                ("requires", "MiningRecipe:MeteoriteOre", "Item:MeteoriteSightingsLog"),
            ]),
            ("The logs come from sightings in [](skill:Astrology) and [](skill:Firemaking).", [
                ("gives", "AstrologyItemEvent:Starfall", "Item:StarfallSightingsLog"),
                ("gives", "type:FiremakingEvent", "Item:StarfallSightingsLog"),
            ]),
            ("Mining's upgrades in the shop cost, among other things, [bars](category:made-bars) made in "
             "[](skill:Smithing) and logs from [](skill:Woodcutting).", [
                ("gives_to", "skill:Smithing", "ShopCategory:MiningUpgrades", {"items": ["Item:IronBar"]}),
                ("gives_to", "skill:Woodcutting", "ShopCategory:MiningUpgrades", {"items": ["Item:NormalLog"]}),
            ]),
        ],
        "works": [
            ("Each hit on a rock gives its product only by chance, which the game calls a rock break.", [
                ("states", "skill:Mining", "BaseProductChance", {"low": 0.01, "high": 0.4}),
                ("bonus", "skill:Mining", {"stat": "PercentIncreaseRockBreakChance"}),
            ]),
            ("Nine ore rocks also have a 0.25% chance per hit to give a [](Item:Geode).", [
                ("gives", "type:MiningRecipe", "Item:Geode", {"chance": 0.0025, "count": 9}),
            ]),
            ("A Geode opens for ores, uncut gems, [](Item:Stone), [](Item:Coal) and damaged pickaxes, which "
             "Smithing turns into [Mining tools](category:made-mining-tools).", [
                ("gives", "Item:Geode", "Item:MithrilOre"),
                ("gives", "Item:Geode", "Item:UncutTopaz"),
                ("gives", "Item:Geode", "Item:Stone"),
                ("gives", "Item:Geode", "Item:Coal"),
                ("gives", "Item:Geode", "Item:StonersPickaxeDamaged"),
                ("used_by", "Item:StonersPickaxeDamaged", "skill:Smithing"),
                ("makes", "skill:Smithing", "category:made-mining-tools"),
            ]),
        ],
        "gives": [
            ("Ores and [](Item:Coal) go to [](skill:Smithing), which smelts them into [bars](category:made-bars).", [
                ("gives_to", "skill:Mining", "skill:Smithing", {"items": ["Item:Coal", "Item:IronOre"]}),
                ("used_by", ["Item:IronOre", "Item:Coal"], "RecipeSubcategory:SmithingBars"),
            ]),
            ("Uncut gems go to [](skill:Crafting).", [
                ("used_by", ["Item:UncutTopaz", "Item:UncutSapphire", "Item:UncutRuby", "Item:UncutEmerald",
                             "Item:UncutDiamond", "Item:UncutJadestone"], "skill:Crafting"),
            ]),
            ("[](Item:RuneEssence) and [](Item:PureEssence) go to [](skill:Runecrafting), and "
             "[](Item:AttunedEssence) to [](skill:Herblore).", [
                ("used_by", ["Item:RuneEssence", "Item:PureEssence"], "skill:Runecrafting"),
                ("used_by", "Item:AttunedEssence", "skill:Herblore"),
            ]),
            ("[](Item:Stardust) goes to Crafting's [astral jewellery](category:tier-astral-jewellery), and "
             "[](Item:GoldenStardust) to Smithing's [](Item:RefinedMeteoriteBar).", [
                ("used_by", "Item:Stardust", "RecipeCategory:AstralJewellery"),
                ("used_by", "Item:GoldenStardust", "ArtisanRecipe:RefinedMeteoriteBar"),
            ]),
        ],
    },

    "MelvorBase:Smithing": {
        "takes": [
            ("[](skill:Smithing) takes ores and [](Item:Coal) from [](skill:Mining).", [
                ("takes_from", "skill:Smithing", "skill:Mining", {"items": ["Item:Coal", "Item:IronOre"]}),
            ]),
            ("[](skill:Thieving) and monsters also give ores and bars.", [
                ("takes_from", "skill:Smithing", "skill:Thieving", {"items": ["Item:IronOre", "Item:RuniteBar"]}),
                ("takes_from", "skill:Smithing", "type:Enemy", {"items": ["Item:AdamantiteOre", "Item:RuniteBar"]}),
            ]),
            ("[](Item:BucketofSand), for [](Item:MoltenGlass), and [](Item:EmptyLantern), for lanterns, "
             "are bought in the [shop](skill:Shop).", [
                ("takes_from", "skill:Smithing", "skill:Shop", {"items": ["Item:BucketofSand", "Item:EmptyLantern"]}),
                ("used_by", "Item:BucketofSand", "ArtisanRecipe:MoltenGlass"),
                ("used_by", "Item:EmptyLantern", "RecipeSubcategory:SmithingLanterns"),
            ]),
        ],
        "works": [
            ("Smithing smelts ores into [bars](category:made-bars), then works bars into gear.", [
                ("makes", "skill:Smithing", "category:made-bars"),
                ("used_by", "Item:IronOre", "RecipeSubcategory:SmithingBars"),
                ("used_by", "Item:SteelBar", "RecipeSubcategory:SmithingArmour"),
            ]),
            ("Each recipe states a number of steps, from 1 to 50, and bonuses such as the shop's anvils "
             "give a chance to skip a step.", [
                ("states", "skill:Smithing", "Steps", {"low": 1, "high": 50}),
                ("bonus", "skill:Smithing", {"stat": "SkipStepChance", "source": "ShopCategory:SmithingUpgrades"}),
            ]),
            ("Two major nodes of the [](AstrologyConstellation:Iridan) constellation in [](skill:Astrology) unlock "
             "more: the [Star Forge](category:made-star-forge) for alloy bars such as [](Item:IronsteelBar), and the "
             "[](SacrificialAnvilRewardMode:SacrificialAnvil), which trades a smithed item for extra XP, GP or a "
             "collectable.", [
                ("makes", "skill:Smithing", "category:made-star-forge"),
                ("requires", "ArtisanRecipe:IronsteelBar", "AstrologyNode:IridanMajor2"),
                ("requires", "SacrificialAnvilRewardMode:SacrificialAnvil", "AstrologyNode:IridanMajor1"),
                ("says", "AstrologyNode:IridanMajor1", "Description", {"contains": "extra Skill XP, GP or a rare Collectable"}),
                ("gives", "SacrificialAnvilRewardMode:SacrificialAnvil", "Item:MithrilHelmetCollectable"),
            ]),
        ],
        "gives": [
            ("It makes 82 pieces of [armour](category:made-armour), 48 [melee weapons](category:made-melee-weapons) "
             "and 5 [throwing hammers](category:made-ranged-weapons).", [
                ("makes", "skill:Smithing", "category:made-armour", {"count": 82}),
                ("makes", "skill:Smithing", "category:made-melee-weapons", {"count": 48}),
                ("makes", "skill:Smithing", "category:made-ranged-weapons", {"count": 5}),
            ]),
            ("Its [components](category:made-components), such as arrowtips and javelin heads, go to "
             "[](skill:Fletching) and [](skill:Beastcrafting).", [
                ("gives_to", "skill:Smithing", "skill:Fletching", {"items": ["Item:IronArrowtips"]}),
                ("gives_to", "skill:Smithing", "skill:Beastcrafting", {"items": ["Item:DragonSpearHead"]}),
            ]),
            ("[Lanterns](category:made-lanterns) go to [](skill:Firemaking), which lights them.", [
                ("used_by", "category:made-lanterns", "skill:Firemaking"),
            ]),
            ("Bars also go to [](skill:Crafting), Beastcrafting and [](skill:Ranching), and pay for the shop's "
             "upgrades to Mining, Cooking, Astrology and Smithing itself, such as pickaxe heads and telescopes.", [
                ("gives_to", "skill:Smithing", "skill:Crafting", {"items": ["Item:GoldBar"]}),
                ("gives_to", "skill:Smithing", "skill:Beastcrafting", {"items": ["Item:DragoniteBar"]}),
                ("gives_to", "skill:Smithing", "skill:Ranching", {"items": ["Item:RuniteBar"]}),
                ("used_by", "Item:IronBar", "ShopCategory:MiningUpgrades"),
                ("used_by", "Item:IronBar", "ShopCategory:CookingUpgrades"),
                ("used_by", "Item:IronBar", "ShopCategory:AstrologyUpgrades"),
                ("used_by", "Item:IronBar", "ShopCategory:SmithingUpgrades"),
            ]),
        ],
    },

    "MelvorBase:Astrology": {
        "takes": [
            ("[](skill:Astrology) uses up no items.", [
                ("takes_nothing", "skill:Astrology"),
            ]),
            ("Its upgrades in the shop are telescopes, which cost [bars](category:made-bars) and "
             "[](Item:MoltenGlass), both made in [](skill:Smithing).", [
                ("used_by", ["Item:IronBar", "Item:MoltenGlass"], "ShopCategory:AstrologyUpgrades"),
                ("makes", "skill:Smithing", ["Item:IronBar", "Item:MoltenGlass"]),
            ]),
        ],
        "works": [
            ("Each of the 12 constellations is tied to two skills, such as [](AstrologyConstellation:Terra) "
             "to Mining and Strength.", [
                ("count", "type:AstrologyConstellation", 12),
                ("states", "type:AstrologyConstellation", "Entities", {"size": 2}),
                ("says", "AstrologyConstellation:Terra", "Entities",
                 {"equals": ["MelvorBase:Mining", "MelvorBase:Strength"]}),
            ]),
            ("Each action on a constellation gives Astrology XP and Knowledge.", [
                ("states", "type:AstrologyConstellation", "BaseExperience"),
                ("states", "type:AstrologyConstellation", "BaseKnowledge"),
            ]),
            ("Set amounts of Knowledge unlock a constellation's 16 minor nodes, which give bonuses such as "
             "Mining XP from Terra.", [
                ("states", "type:AstrologyConstellation", "MinorNodes", {"size": 16}),
                ("states", "type:AstrologyConstellation", "MinorNodeUnlockKnowledge", {"size": 16}),
                ("bonus", "skill:Mining", {"stat": "PercentXPGained", "source": "AstrologyConstellation:Terra"}),
            ]),
            ("Each constellation also has 4 major nodes, and some of them unlock parts of other skills, such as "
             "the [Star Forge](category:made-star-forge) in Smithing, "
             "[astral jewellery](category:tier-astral-jewellery) in Crafting and "
             "[](AgilityLocation:NightSprints) in Agility.", [
                ("states", "type:AstrologyConstellation", "MajorNodes", {"size": 4}),
                ("requires", "ArtisanRecipe:IronsteelBar", "AstrologyNode:IridanMajor2"),
                ("requires", "RecipeCategory:AstralJewellery", "AstrologyNode:HydenMajor2"),
                ("requires", "AgilityLocation:NightSprints", "AstrologyNode:KoMajor4"),
            ]),
        ],
        "gives": [
            ("Astrology's only items are three sightings logs, from the [](AstrologyItemEvent:Starfall), "
             "[](AstrologyItemEvent:GoldenStarfall) and [](AstrologyItemEvent:MeteorShower) sightings.", [
                ("outputs", "skill:Astrology", ["Item:StarfallSightingsLog", "Item:GoldenStarfallSightingsLog",
                                                "Item:MeteoriteSightingsLog"]),
                ("gives", "AstrologyItemEvent:Starfall", "Item:StarfallSightingsLog"),
                ("gives", "AstrologyItemEvent:GoldenStarfall", "Item:GoldenStarfallSightingsLog"),
                ("gives", "AstrologyItemEvent:MeteorShower", "Item:MeteoriteSightingsLog"),
            ]),
            ("[](skill:Mining) needs them in its toolbelt to mine [](MiningRecipe:FallenStar), "
             "[](MiningRecipe:GoldenFallenStar) and [](MiningRecipe:MeteoriteOre), which give "
             "[](Item:Stardust), [](Item:GoldenStardust) and [](Item:MeteoriteOre).", [
                ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
                ("requires", "MiningRecipe:GoldenFallenStar", "Item:GoldenStarfallSightingsLog"),
                ("requires", "MiningRecipe:MeteoriteOre", "Item:MeteoriteSightingsLog"),
                ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
                ("gives", "MiningRecipe:GoldenFallenStar", "Item:GoldenStardust"),
                ("gives", "MiningRecipe:MeteoriteOre", "Item:MeteoriteOre"),
            ]),
            ("Stardust goes to Crafting's [astral jewellery](category:tier-astral-jewellery), Herblore's "
             "[Astrology potions](category:made-astrology-potion) and the [](ArtisanRecipe:AstralRune) in "
             "Runecrafting.", [
                ("used_by", "Item:Stardust", "RecipeCategory:AstralJewellery"),
                ("used_by", "Item:Stardust", "skill:Herblore"),
                ("used_by", "Item:Stardust", "ArtisanRecipe:AstralRune"),
            ]),
        ],
    },

    "MelvorBase:Cooking": {
        "takes": [
            ("[](skill:Cooking) takes raw fish from [](skill:Fishing), crops from [](skill:Farming), milk, eggs "
             "and honey from [](skill:Ranching), and meat from [](skill:Hunting) and Ranching.", [
                ("takes_from", "skill:Cooking", "skill:Fishing", {"items": ["Item:RawShrimp"]}),
                ("takes_from", "skill:Cooking", "skill:Farming", {"items": ["Item:Tomato", "Item:Flour"]}),
                ("takes_from", "skill:Cooking", "skill:Ranching",
                 {"items": ["Item:Milk", "Item:Egg", "Item:Honey", "Item:RawBeef"]}),
                ("takes_from", "skill:Cooking", "skill:Hunting", {"items": ["Item:RawBeef", "Item:RawMeat"]}),
            ]),
            ("[](skill:Thieving) and monsters also give some of them.", [
                ("takes_from", "skill:Cooking", "skill:Thieving", {"items": ["Item:Milk", "Item:RawShrimp"]}),
                ("takes_from", "skill:Cooking", "type:Enemy", {"items": ["Item:RawBeef"]}),
            ]),
            ("[Recipe bases](category:tier-recipe-bases) such as [](Item:Bread) and [](Item:Cheese) are cooked "
             "here or bought in the [shop](skill:Shop), and [](Item:BucketofWater) is bought there too.", [
                ("makes", "skill:Cooking", "category:tier-recipe-bases"),
                ("takes_from", "skill:Cooking", "skill:Shop",
                 {"items": ["Item:Bread", "Item:Cheese", "Item:BucketofWater"]}),
            ]),
        ],
        "works": [
            ("Recipes make [basic](category:tier-basic-food), [intermediate](category:tier-intermediate-food) and "
             "[advanced food](category:tier-advanced-food), recipe bases for other recipes, and "
             "[bait](category:tier-bait).", [
                ("makes", "skill:Cooking", "category:tier-basic-food"),
                ("makes", "skill:Cooking", "category:tier-intermediate-food"),
                ("makes", "skill:Cooking", "category:tier-advanced-food"),
                ("makes", "skill:Cooking", "category:tier-bait"),
                ("used_by", "category:tier-recipe-bases", "skill:Cooking"),
            ]),
            ("Each recipe states a Difficulty, and bonuses such as the shop's cookstations add "
             "Cooking Proficiency.", [
                ("states", "skill:Cooking", "Difficulty"),
                ("bonus", "skill:Cooking", {"stat": "FlatProficiency", "source": "ShopCategory:CookingUpgrades"}),
            ]),
            ("Cooking can fail, and some bonuses keep the inputs when it does.", [
                ("bonus", "skill:Cooking", {"stat": "PreservationChanceOnFail"}),
            ]),
        ],
        "gives": [
            ("Every one of the 57 [foods](category:use-food) in the game is cooked here.", [
                ("makes", "skill:Cooking", "category:use-food", {"count": 57}),
            ]),
            ("Each heals, and 34 also give a [bonus](category:use-food-with-a-bonus) to combat, "
             "[](skill:Thieving) or [](skill:Agility).", [
                ("states", "category:use-food", "Capabilities.MelvorBase:Food.BaseHealing"),
                ("makes", "skill:Cooking", "category:use-food-with-a-bonus", {"count": 34}),
                ("bonus", "skill:Combat", {"source": "category:use-food-with-a-bonus"}),
                ("bonus", "skill:Thieving", {"source": "category:use-food-with-a-bonus"}),
                ("bonus", "skill:Agility", {"source": "category:use-food-with-a-bonus"}),
            ]),
            ("[Fishing bait](category:use-fishing-bait) gives [](skill:Fishing) bonuses, and "
             "[hunting bait](category:made-hunting-bait) is the preferred bait of animals in [](skill:Hunting).", [
                ("bonus", "skill:Fishing", {"source": "category:use-fishing-bait"}),
                ("used_by", "category:made-hunting-bait", "type:HuntingAnimal", {"role": "reference"}),
            ]),
            ("A few of its products go to [](skill:Herblore) for [cooking potions](category:made-cooking-potion), "
             "to [](skill:Ranching) animals as treats, and to quests.", [
                ("gives_to", "skill:Cooking", "skill:Herblore", {"items": ["Item:Beef"]}),
                ("used_by", "Item:Beef", "RecipeSubcategory:CookingPotion"),
                ("gives_to", "skill:Cooking", "skill:Ranching", {"items": ["Item:GriffinSteak"]}),
                ("gives_to", "skill:Cooking", "type:Quest"),
            ]),
        ],
    },
}
