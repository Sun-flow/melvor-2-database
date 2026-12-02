"""Astrology's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Astrology"

OVERVIEW = {
    "receives": [
        ("[](skill:Astrology) uses up no items", [
            ("takes_nothing", "skill:Astrology"),
        ]),
        ("[Bars](category:made-bars) + [](Item:MoltenGlass) from [](skill:Smithing), for "
         "[telescopes](ShopCategory:AstrologyUpgrades) in the [](skill:Shop)", [
            ("together", ["category:made-bars", "Item:MoltenGlass"], None, {"by": "ShopCategory:AstrologyUpgrades"}),
            ("used_by", ["Item:IronBar", "Item:MoltenGlass"], "ShopCategory:AstrologyUpgrades"),
            ("makes", "skill:Smithing", ["Item:IronBar", "Item:MoltenGlass"]),
        ]),
    ],
    "feeds": [
        ("[Sightings logs](category:toolbelt-sightings-log-slots) to [](skill:Mining) for [](Item:Stardust), "
         "[](Item:GoldenStardust) and [](Item:MeteoriteOre)", [
            ("outputs", "skill:Astrology", ["Item:StarfallSightingsLog", "Item:GoldenStarfallSightingsLog",
                                            "Item:MeteoriteSightingsLog"]),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:GoldenFallenStar", "Item:GoldenStarfallSightingsLog"),
            ("requires", "MiningRecipe:MeteoriteOre", "Item:MeteoriteSightingsLog"),
            ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
            ("gives", "MiningRecipe:GoldenFallenStar", "Item:GoldenStardust"),
            ("gives", "MiningRecipe:MeteoriteOre", "Item:MeteoriteOre"),
        ]),
        ("Bonuses from all 12 constellations, such as [](AstrologyConstellation:Deedree) to [](skill:Woodcutting) "
         "and [](skill:Farming)", [
            ("count", "type:AstrologyConstellation", 12),
            ("says", "AstrologyConstellation:Deedree", "Entities",
             {"equals": ["MelvorBase:Woodcutting", "MelvorBase:Farming"]}),
            ("bonus", "skill:Woodcutting", {"source": "AstrologyConstellation:Deedree"}),
            ("bonus", "skill:Farming", {"source": "AstrologyConstellation:Deedree"}),
        ]),
    ],
    "unlocks": [
        ("[Star Forge](category:made-star-forge) and [](SacrificialAnvilRewardMode:SacrificialAnvil) in "
         "[](skill:Smithing)", [
            ("requires", "ArtisanRecipe:IronsteelBar", "AstrologyNode:IridanMajor2"),
            ("makes", "skill:Smithing", "category:made-star-forge"),
            ("requires", "SacrificialAnvilRewardMode:SacrificialAnvil", "AstrologyNode:IridanMajor1"),
        ]),
        ("[Astral jewellery](category:tier-astral-jewellery) in [](skill:Crafting)", [
            ("requires", "RecipeCategory:AstralJewellery", "AstrologyNode:HydenMajor2"),
            ("makes", "skill:Crafting", "category:tier-astral-jewellery"),
        ]),
        ("[](AstralOfferingsRewardMode:AstralOfferings) in [](skill:Beastcrafting)", [
            ("requires", "AstralOfferingsRewardMode:AstralOfferings", "AstrologyNode:CeedyrMajor4"),
            ("says", "AstrologyNode:CeedyrMajor4", "Description", {"contains": "in Beastcrafting"}),
        ]),
        ("[](FiremakingEvent:Starfall), [](FiremakingEvent:GoldenStarfall), [](FiremakingEvent:MeteorShower) and "
         "[](FiremakingEvent:Fireflies) in [](skill:Firemaking)", [
            ("count", "type:FiremakingEvent", 4),
            ("requires", "FiremakingEvent:Starfall", "AstrologyNode:AmeriaMajor3"),
            ("requires", "FiremakingEvent:GoldenStarfall", "AstrologyNode:AmeriaMajor3"),
            ("requires", "FiremakingEvent:MeteorShower", "AstrologyNode:AmeriaMajor3"),
            ("requires", "FiremakingEvent:Fireflies", "AstrologyNode:AmeriaMajor4"),
        ]),
        ("[](AgilityLocation:NightSprints) in [](skill:Agility)", [
            ("requires", "AgilityLocation:NightSprints", "AstrologyNode:KoMajor4"),
        ]),
    ],
    "loops": [
        ("[](skill:Astrology) → [sightings log](category:toolbelt-sightings-log-slots) → [](skill:Mining) → "
         "[](Item:Stardust) → [astral jewellery](category:tier-astral-jewellery), "
         "[Astrology potions](category:made-astrology-potion), [](Item:AstralRune)", [
            ("gives", "AstrologyItemEvent:Starfall", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
            ("used_for", "Item:Stardust", "category:tier-astral-jewellery", {"by": "skill:Crafting"}),
            ("used_for", "Item:Stardust", "category:made-astrology-potion", {"by": "skill:Herblore"}),
            ("used_for", "Item:Stardust", "Item:AstralRune", {"by": "skill:Runecrafting"}),
        ]),
        ("[](skill:Astrology) → Knowledge → [](AstrologyConstellation:Deedree) nodes → [](skill:Woodcutting) and "
         "[](skill:Farming) bonuses", [
            ("states", "type:AstrologyConstellation", "BaseKnowledge"),
            ("states", "type:AstrologyConstellation", "MinorNodeUnlockKnowledge", {"size": 16}),
            ("bonus", "skill:Woodcutting", {"source": "AstrologyConstellation:Deedree"}),
            ("bonus", "skill:Farming", {"source": "AstrologyConstellation:Deedree"}),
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
}
