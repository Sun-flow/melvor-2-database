"""Firemaking's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Firemaking"

OVERVIEW = {
    "receives": [
        ("[Logs](category:kind-logs) from [](skill:Woodcutting), also [](skill:Farming) and [](skill:Thieving)", [
            ("takes_from", "skill:Firemaking", "skill:Woodcutting", {"items": ["category:kind-logs"]}),
            ("takes_from", "skill:Firemaking", "skill:Farming", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
            ("takes_from", "skill:Firemaking", "skill:Thieving", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
        ]),
        ("[Lanterns](category:made-lanterns) from [](skill:Smithing)", [
            ("takes_from", "skill:Firemaking", "skill:Smithing", {"items": ["category:made-lanterns"]}),
            ("used_by", "category:made-lanterns", "RecipeCategory:Lanterns"),
        ]),
        ("[](Item:BlessedLog), [](Item:BlessedOakLog), [](Item:BlessedWillowLog), [](Item:BlessedCore) and "
         "[](Item:BlessedIronCore) from [](skill:Combat)", [
            ("takes_from", "skill:Firemaking", "skill:Combat",
             {"items": ["Item:BlessedLog", "Item:BlessedOakLog", "Item:BlessedWillowLog", "Item:BlessedCore",
                        "Item:BlessedIronCore"]}),
            ("used_by", ["Item:BlessedLog", "Item:BlessedOakLog", "Item:BlessedWillowLog", "Item:BlessedCore",
                         "Item:BlessedIronCore"], "RecipeCategory:Prayer"),
        ]),
    ],
    "feeds": [
        ("[](Item:MoltenGlass) from burning [](Item:BlessedCore) and [](Item:BlessedIronCore) to [](skill:Crafting)", [
            ("gives", "FiremakingRecipe:BlessedCore", "Item:MoltenGlass"),
            ("gives", "FiremakingRecipe:BlessedIronCore", "Item:MoltenGlass"),
            ("gives_to", "skill:Firemaking", "skill:Crafting", {"items": ["Item:MoltenGlass"]}),
        ]),
        ("[](Item:Ash), [](Item:Charcoal), [](Item:Soot) and [](Item:Cinder) to [](skill:Herblore) for "
         "[Firemaking potions](category:made-firemaking-potion) and "
         "[super Firemaking potions](category:made-super-firemaking-potion)", [
            ("gives_to", "skill:Firemaking", "skill:Herblore",
             {"items": ["Item:Ash", "Item:Charcoal", "Item:Soot", "Item:Cinder"]}),
            ("used_for", ["Item:Ash", "Item:Charcoal"], "category:made-firemaking-potion", {"by": "skill:Herblore"}),
            ("used_for", ["Item:Soot", "Item:Cinder"], "category:made-super-firemaking-potion", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:Charcoal) to [](skill:Farming) for [](Item:SuperCompost) and [](Item:UltraCompost)", [
            ("gives_to", "skill:Firemaking", "skill:Farming", {"items": ["Item:Charcoal"]}),
            ("used_by", "Item:Charcoal", "FarmingRecipe:SuperCompost"),
            ("used_by", "Item:Charcoal", "FarmingRecipe:UltraCompost"),
        ]),
        ("[](Item:Soot) and [](Item:Cinder) to the [](skill:Shop) for upgrades such as "
         "[](ShopPurchase:MithrilSpiritLantern) and [](ShopPurchase:BolsteredAxeBinding)", [
            ("gives_to", "skill:Firemaking", "skill:Shop", {"items": ["Item:Soot", "Item:Cinder"]}),
            ("used_by", "Item:Soot", "ShopPurchase:MithrilSpiritLantern"),
            ("used_by", "Item:Cinder", "ShopPurchase:BolsteredAxeBinding"),
        ]),
        ("[Lit lanterns](category:tier-lanterns) and [](Currency:PrayerPoints) to [](skill:Combat), for Light in "
         "[](CombatAreaCategory:DarkAreas) and for [prayers](type:Prayer) such as [](Prayer:Guard)", [
            ("makes", "skill:Firemaking", "category:tier-lanterns"),
            ("bonus", "skill:Combat", {"stat": "FlatLight", "source": "category:tier-lanterns"}),
            ("says", "Item:SteelLanternLit", "Capabilities", {"contains": "MelvorBase:DarkAreas"}),
            ("states", "RecipeCategory:Prayer", "CurrencyReward.Currency"),
            ("says", "FiremakingRecipe:BlessedLog", "CurrencyReward.Currency", {"equals": "MelvorBase:PrayerPoints"}),
            ("says", "Prayer:Guard", "Cost.Currency", {"equals": "MelvorBase:PrayerPoints"}),
        ]),
        ("[Sightings logs](category:toolbelt-sightings-log-slots) from [](FiremakingEvent:Starfall), "
         "[](FiremakingEvent:GoldenStarfall) and [](FiremakingEvent:MeteorShower) to [](skill:Mining)", [
            ("gives", "FiremakingEvent:Starfall", "Item:StarfallSightingsLog"),
            ("gives", "FiremakingEvent:GoldenStarfall", "Item:GoldenStarfallSightingsLog"),
            ("gives", "FiremakingEvent:MeteorShower", "Item:MeteoriteSightingsLog"),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:GoldenFallenStar", "Item:GoldenStarfallSightingsLog"),
            ("requires", "MiningRecipe:MeteoriteOre", "Item:MeteoriteSightingsLog"),
        ]),
    ],
    "loops": [
        ("[](skill:Woodcutting) → [logs](category:kind-logs) → [](skill:Firemaking) → [](Item:Ash) → "
         "[](skill:Herblore) → [Firemaking potions](category:made-firemaking-potion) → [](skill:Firemaking)", [
            ("takes_from", "skill:Firemaking", "skill:Woodcutting", {"items": ["Item:NormalLog"]}),
            ("used_for", "Item:Ash", "category:made-firemaking-potion", {"by": "skill:Herblore"}),
            ("bonus", "skill:Firemaking", {"source": "category:made-firemaking-potion"}),
        ]),
        ("[](skill:Smithing) → [lanterns](category:made-lanterns) → [](skill:Firemaking) → "
         "[lit lanterns](category:tier-lanterns) → [](skill:Combat)", [
            ("makes", "skill:Smithing", "category:made-lanterns"),
            ("used_for", "category:made-lanterns", "category:tier-lanterns", {"by": "skill:Firemaking"}),
            ("bonus", "skill:Combat", {"stat": "FlatLight", "source": "category:tier-lanterns"}),
        ]),
        ("[](skill:Firemaking) → [sightings logs](category:toolbelt-sightings-log-slots) → [](skill:Mining) → "
         "[](Item:Stardust)", [
            ("gives", "type:FiremakingEvent", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
        ]),
    ],
    "works": [
        ("Burning a log gives a chance of [](Item:Ash) and [](Item:Charcoal), and some logs also give "
         "[](Item:Soot) or [](Item:Cinder).", [
            ("gives", "RecipeCategory:Logs", "Item:Ash", {"count": 11}),
            ("gives", "RecipeCategory:Logs", "Item:Charcoal", {"count": 11}),
            ("gives", "RecipeCategory:Logs", "Item:Soot", {"count": 3}),
            ("gives", "RecipeCategory:Logs", "Item:Cinder", {"count": 2}),
        ]),
        ("After [](ShopPurchase:UnlockBonfire) in the [](skill:Shop), a bonfire gives global XP and raises the chance of "
         "[](Item:Ash) and [](Item:Charcoal); there are 8 bonfires, and each after the first costs [GP](Currency:GoldPieces) and follows the one before.", [
            ("bonus", "skill:Firemaking", {"stat": "FlatBonfireUnlocked", "source": "ShopPurchase:UnlockBonfire"}),
            ("count", "type:FiremakingBonfire", 8),
            ("says", "FiremakingBonfire:Normal", "Bonuses.Global", {"contains": "GlobalPercentXpGained"}),
            ("says", "FiremakingBonfire:Redwood", "Costs", {"contains": "MelvorBase:GoldPieces"}),
            ("says", "FiremakingBonfire:Oak", "Bonuses.Component", {"contains": "IncreasedProductChance"}),
            ("says", "FiremakingBonfire:Oak", "Costs", {"contains": "MelvorBase:GoldPieces"}),
            ("says", "FiremakingBonfire:Oak", "PreviousBonfire", {"equals": "MelvorBase:Normal"}),
        ]),
        ("Four events, each with a stated chance and unlocked by major nodes of "
         "[](AstrologyConstellation:Ameria) in [](skill:Astrology), give [sightings logs](category:toolbelt-sightings-log-slots) or a [](Item:Firefly).", [
            ("count", "type:FiremakingEvent", 4),
            ("states", "type:FiremakingEvent", "Chance"),
            ("requires", "FiremakingEvent:Starfall", "AstrologyNode:AmeriaMajor3"),
            ("requires", "FiremakingEvent:Fireflies", "AstrologyNode:AmeriaMajor4"),
            ("gives", "FiremakingEvent:Fireflies", "Item:Firefly"),
        ]),
    ],
}
