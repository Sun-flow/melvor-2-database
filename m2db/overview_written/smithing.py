"""Smithing's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Smithing"

OVERVIEW = {
    "receives": [
        ("[Ores](category:kind-ores) and [](Item:Coal) from [](skill:Mining), also [](skill:Thieving) and "
         "[](skill:Combat)", [
            ("takes_from", "skill:Smithing", "skill:Mining", {"items": ["Item:Coal", "Item:IronOre"]}),
            ("takes_from", "skill:Smithing", "skill:Thieving", {"items": ["Item:Coal", "Item:IronOre"]}),
            ("takes_from", "skill:Smithing", "skill:Combat", {"items": ["Item:Coal", "Item:AdamantiteOre"]}),
        ]),
        ("[](Item:EmptyLantern) from the [](skill:Shop) + [bars](category:made-bars), for "
         "[lanterns](category:made-lanterns)", [
            ("takes_from", "skill:Smithing", "skill:Shop", {"items": ["Item:EmptyLantern"]}),
            ("together", ["Item:EmptyLantern", "category:made-bars"], "category:made-lanterns", {"by": "skill:Smithing"}),
        ]),
        ("[](Item:BucketofSand) from the [](skill:Shop), for [](Item:MoltenGlass)", [
            ("takes_from", "skill:Smithing", "skill:Shop", {"items": ["Item:BucketofSand"]}),
            ("used_for", "Item:BucketofSand", "Item:MoltenGlass", {"by": "skill:Smithing"}),
        ]),
    ],
    "feeds": [
        ("[Armour](category:made-armour) and [melee weapons](category:made-melee-weapons) to [](skill:Combat)", [
            ("makes", "skill:Smithing", "category:made-armour"),
            ("makes", "skill:Smithing", "category:made-melee-weapons"),
            ("states", "category:made-armour", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:made-melee-weapons", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[Arrowtips](category:kind-arrowtips), [javelin heads](category:kind-javelin-heads) and "
         "[spear heads](category:kind-spear-heads) to [](skill:Fletching) for [arrows](category:tier-arrows), "
         "[javelins](category:tier-javelins) and [spears](category:tier-spears)", [
            ("makes", "skill:Smithing",
             ["category:kind-arrowtips", "category:kind-javelin-heads", "category:kind-spear-heads"]),
            ("used_for", "category:kind-arrowtips", "category:tier-arrows", {"by": "skill:Fletching"}),
            ("used_for", "category:kind-javelin-heads", "category:tier-javelins", {"by": "skill:Fletching"}),
            ("used_for", "category:kind-spear-heads", "category:tier-spears", {"by": "skill:Fletching"}),
        ]),
        ("[Lanterns](category:made-lanterns) to [](skill:Firemaking) for [lit lanterns](category:tier-lanterns)", [
            ("used_for", "category:made-lanterns", "category:tier-lanterns", {"by": "skill:Firemaking"}),
        ]),
        ("[Bars](category:made-bars) to [](skill:Crafting) for [rings](RecipeCategory:Rings) and "
         "[amulets](RecipeCategory:Amulets) / to [](skill:Beastcrafting) for [beast gear](category:kind-beast-gear) / "
         "to the [](skill:Shop) for skill upgrades such as [](ShopPurchase:IronPickaxeHead)", [
            ("used_by", "Item:GoldBar", "RecipeCategory:Rings"),
            ("used_by", "Item:GoldBar", "RecipeCategory:Amulets"),
            ("gives_to", "skill:Smithing", "skill:Beastcrafting", {"items": ["Item:DragoniteBar"]}),
            ("used_for", "category:made-bars", "category:kind-beast-gear", {"by": "skill:Beastcrafting", "some": True}),
            ("used_by", "Item:IronBar", "ShopPurchase:IronPickaxeHead"),
        ]),
        ("[](Item:MoltenGlass) to [](skill:Crafting) for [](Item:EmptyVial) / to the [](skill:Shop) for "
         "[](ShopPurchase:IronTelescope)", [
            ("makes", "skill:Smithing", "Item:MoltenGlass"),
            ("used_for", "Item:MoltenGlass", "Item:EmptyVial", {"by": "skill:Crafting"}),
            ("used_by", "Item:MoltenGlass", "ShopPurchase:IronTelescope"),
        ]),
    ],
    "loops": [
        ("[](skill:Mining) → [ore](category:kind-ores) → [](skill:Smithing) → [bars](category:made-bars) → "
         "[armour](category:made-armour) → [](skill:Combat)", [
            ("takes_from", "skill:Smithing", "skill:Mining", {"items": ["Item:IronOre"]}),
            ("used_for", "Item:IronOre", "category:made-bars", {"by": "skill:Smithing"}),
            ("used_for", "category:made-bars", "category:made-armour", {"by": "skill:Smithing", "some": True}),
            ("states", "category:made-armour", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[](skill:Smithing) → [bars](category:made-bars) → [](skill:Shop) → [anvils](ShopSubcategory:SmithingTools) → "
         "[](skill:Smithing)", [
            ("used_by", "Item:IronBar", "ShopSubcategory:SmithingTools"),
            ("bonus", "skill:Smithing", {"stat": "SkipStepChance", "source": "ShopSubcategory:SmithingTools"}),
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
}
