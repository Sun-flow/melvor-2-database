"""Woodcutting's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Woodcutting"

OVERVIEW = {
    "receives": [
        ("[](skill:Woodcutting) uses up no items", [
            ("takes_nothing", "skill:Woodcutting"),
        ]),
        ("[Bars](category:made-bars) from [](skill:Smithing) / [logs](category:kind-logs), for "
         "[Woodcutting tools](ShopSubcategory:WoodcuttingTools) in the [](skill:Shop)", [
            ("either", ["category:made-bars", "category:kind-logs"], None, {"by": "ShopSubcategory:WoodcuttingTools"}),
            ("used_by", ["Item:IronBar", "Item:OakLog"], "ShopSubcategory:WoodcuttingTools"),
            ("makes", "skill:Smithing", "Item:IronBar"),
            ("bonus", "skill:Woodcutting", {"source": "ShopSubcategory:WoodcuttingTools"}),
        ]),
    ],
    "feeds": [
        ("[Logs](category:kind-logs) to [](skill:Firemaking) for [](Item:Ash) and [](Item:Charcoal) / to "
         "[](skill:Fletching) for [bows](category:tier-bows), [crossbows](category:tier-crossbows) and "
         "[javelins](category:tier-javelins) / to [](skill:Ranching) for [enclosures](RanchingCategory:Enclosures)", [
            ("gives_to", "skill:Woodcutting", "skill:Firemaking", {"items": ["category:kind-logs"]}),
            ("used_for", "category:kind-logs", "Item:Ash", {"by": "skill:Firemaking"}),
            ("used_for", "category:kind-logs", "Item:Charcoal", {"by": "skill:Firemaking"}),
            ("used_by", ["Item:OakLog", "Item:YewLog"], "type:RanchingEnclosure"),
            ("gives_to", "skill:Woodcutting", "skill:Fletching", {"items": ["Item:OakLog", "Item:YewLog"]}),
            ("used_for", "category:kind-logs", "category:tier-bows", {"by": "skill:Fletching", "some": True}),
            ("used_for", "Item:OakLog", "category:tier-crossbows", {"by": "skill:Fletching"}),
            ("used_for", "Item:OakLog", "category:tier-javelins", {"by": "skill:Fletching"}),
        ]),
        ("Leaves such as [](Item:AmbervineLeaf) to [](skill:Ranching) as [animal feed](category:kind-animal-feed)", [
            ("used_by", "Item:AmbervineLeaf", "type:RanchingAnimal"),
            ("says", "RanchingAnimal:Bee", "Eats", {"contains": "MelvorBase:AmbervineLeaf"}),
        ]),
        ("[](Item:Stick) and [](Item:Flax) to [](skill:Crafting) for [hunting traps](category:tier-hunting-traps) "
         "and [string](category:made-string-fibres)", [
            ("gives_to", "skill:Woodcutting", "skill:Crafting", {"items": ["Item:Stick", "Item:Flax"]}),
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("used_for", "Item:Flax", "category:made-string-fibres", {"by": "skill:Crafting"}),
        ]),
        ("[Tree seeds](category:use-seeds-trees) and seeds from [nests](category:kind-nests) to [](skill:Farming)", [
            ("makes", "skill:Woodcutting", ["category:use-seeds-trees", "category:kind-nests"]),
            ("used_by", "category:use-seeds-trees", "skill:Farming"),
            ("gives", "Item:BirdNest", "Item:PotatoSeed"),
            ("gives", "Item:EagleNest", "Item:TomatoSeed"),
            ("used_by", ["Item:PotatoSeed", "Item:TomatoSeed"], "skill:Farming"),
        ]),
    ],
    "unlocks": [
        ("[](skill:Firemaking) and [](skill:Ranching) themselves, after 50 and 200 [](Item:NormalLog) cut", [
            ("requires", "SkillNavigationOption:Firemaking", "Item:NormalLog"),
            ("says", "SkillNavigationOption:Firemaking", "Requirements",
             {"contains": '"Value": 50, "Statistic": "MelvorBase:WoodcuttingItemGained"'}),
            ("requires", "SkillNavigationOption:Ranching", "Item:NormalLog"),
            ("says", "SkillNavigationOption:Ranching", "Requirements",
             {"contains": '"Value": 200, "Statistic": "MelvorBase:WoodcuttingItemGained"'}),
        ]),
        ("[](skill:Farming) itself, after a [](Item:BirdNest) from [](skill:Woodcutting)", [
            ("requires", "SkillNavigationOption:Farming", "Item:BirdNest"),
            ("says", "SkillNavigationOption:Farming", "Requirements",
             {"contains": '"Statistic": "MelvorBase:WoodcuttingItemGained", "Item": "MelvorBase:BirdNest"'}),
        ]),
    ],
    "loops": [
        ("[](skill:Woodcutting) → [tree seeds](category:use-seeds-trees) → [](skill:Farming) → "
         "[logs](category:tier-trees)", [
            ("makes", "skill:Woodcutting", "category:use-seeds-trees"),
            ("used_for", "category:use-seeds-trees", "category:tier-trees", {"by": "skill:Farming"}),
            ("makes", "skill:Farming", "category:tier-trees"),
        ]),
        ("[](skill:Woodcutting) → [logs](category:kind-logs) → [](skill:Shop) → "
         "[axe parts](ShopSubcategory:WoodcuttingTools) → [](skill:Woodcutting)", [
            ("used_by", "Item:OakLog", "ShopSubcategory:WoodcuttingTools"),
            ("bonus", "skill:Woodcutting", {"stat": "InstantCutChance", "source": "ShopSubcategory:WoodcuttingTools"}),
        ]),
        ("[](skill:Woodcutting) → [](Item:Stick) → [](skill:Crafting) → [traps](category:tier-hunting-traps) → "
         "[](skill:Hunting)", [
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("states", "category:tier-hunting-traps", "Capabilities.MelvorBase:HuntingTrap.TrapType"),
            ("states", "type:HuntingAnimal", "TrapType"),
        ]),
    ],
    "works": [
        ("Each tree and bush has a health that hits wear down until it is felled, and bonuses can double "
         "a hit's damage or fell it at once.", [
            ("states", "skill:Woodcutting", "BaseMaxHealth"),
            ("bonus", "skill:Woodcutting", {"stat": "DoubleDamageChance"}),
            ("bonus", "skill:Woodcutting", {"stat": "InstantCutChance"}),
        ]),
        ("Trees give [logs](category:kind-logs), a chance of a [nest](category:kind-nests) on each hit and a chance of "
         "their own [seed](category:use-seeds-trees) when cut.", [
            ("makes", "skill:Woodcutting", "category:kind-logs"),
            ("says", "WoodcuttingRecipe:OakTree", "RandomProductsPerHit", {"contains": "MelvorBase:BirdNest"}),
            ("says", "WoodcuttingRecipe:OakTree", "RandomProductsPerCut", {"contains": "MelvorBase:OakTreeSeed"}),
        ]),
        ("Bushes give leaves such as [](Item:AmbervineLeaf), or [](Item:Flax), with a chance of a [](Item:Stick) on each hit, and a major node "
         "of [](AstrologyConstellation:Deedree) in [](skill:Astrology) lets hits on trees add "
         "[](OvergrowthEffect:BushOvergrowth) stacks that raise what bushes give.", [
            ("gives", "type:WoodcuttingRecipe", "Item:Stick", {"count": 4}),
            ("says", "WoodcuttingRecipe:FlaxBush", "Category", {"equals": "MelvorBase:Bushes"}),
            ("bonus", "skill:Woodcutting", {"stat": "ApplicationChance", "source": "AstrologyNode:DeedreeMajor1"}),
            ("says", "AstrologyConstellation:Deedree", "MajorNodes", {"contains": "MelvorBase:DeedreeMajor1"}),
            ("says", "OvergrowthEffect:BushOvergrowth", "AppliesToCategory", {"equals": "MelvorBase:Bushes"}),
            ("says", "OvergrowthEffect:BushOvergrowth", "Bonuses", {"contains": "FlatProductQuantity"}),
        ]),
    ],
}
