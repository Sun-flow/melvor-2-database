"""Mining's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Mining"

OVERVIEW = {
    "receives": [
        ("[Sightings logs](category:toolbelt-sightings-log-slots) from [](skill:Astrology) and [](skill:Firemaking), "
         "to mine [](MiningRecipe:FallenStar), [](MiningRecipe:GoldenFallenStar) and [](MiningRecipe:MeteoriteOre)", [
            ("gives", "AstrologyItemEvent:Starfall", "Item:StarfallSightingsLog"),
            ("gives", "type:FiremakingEvent", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:GoldenFallenStar", "Item:GoldenStarfallSightingsLog"),
            ("requires", "MiningRecipe:MeteoriteOre", "Item:MeteoriteSightingsLog"),
        ]),
        ("[](skill:Mining) uses up no items", [
            ("takes_nothing", "skill:Mining"),
        ]),
    ],
    "feeds": [
        ("[Ores](category:kind-ores) and [](Item:Coal) to [](skill:Smithing) for [bars](category:made-bars)", [
            ("gives_to", "skill:Mining", "skill:Smithing", {"items": ["Item:Coal", "Item:IronOre"]}),
            ("used_for", ["Item:IronOre", "Item:Coal"], "category:made-bars", {"by": "skill:Smithing"}),
        ]),
        ("[Uncut gems](category:kind-uncut-gems) to [](skill:Crafting) for [cut gems](category:made-gems)", [
            ("gives_to", "skill:Mining", "skill:Crafting", {"items": ["category:kind-uncut-gems"]}),
            ("used_for", "category:kind-uncut-gems", "category:made-gems", {"by": "skill:Crafting"}),
        ]),
        ("[](Item:RuneEssence) and [](Item:PureEssence) to [](skill:Runecrafting) for "
         "[runes](category:tier-standard-runes)", [
            ("gives_to", "skill:Mining", "skill:Runecrafting", {"items": ["Item:RuneEssence", "Item:PureEssence"]}),
            ("used_for", ["Item:RuneEssence", "Item:PureEssence"], "category:tier-standard-runes",
             {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:Stardust) to [](skill:Crafting) for [astral jewellery](category:tier-astral-jewellery)", [
            ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
            ("used_for", "Item:Stardust", "category:tier-astral-jewellery", {"by": "skill:Crafting"}),
        ]),
    ],
    "loops": [
        ("[](skill:Mining) → [ore](category:kind-ores) → [](skill:Smithing) → [bars](category:made-bars) → "
         "[](skill:Shop) → [Mining upgrades](ShopCategory:MiningUpgrades)", [
            ("gives_to", "skill:Mining", "skill:Smithing", {"items": ["Item:IronOre"]}),
            ("used_for", "Item:IronOre", "category:made-bars", {"by": "skill:Smithing"}),
            ("used_by", "Item:IronBar", "ShopCategory:MiningUpgrades"),
            ("bonus", "skill:Mining", {"source": "ShopCategory:MiningUpgrades"}),
        ]),
        ("[](skill:Astrology) → [sightings log](category:toolbelt-sightings-log-slots) → [](skill:Mining) → "
         "[](Item:Stardust) → [](skill:Crafting)", [
            ("gives", "AstrologyItemEvent:Starfall", "Item:StarfallSightingsLog"),
            ("requires", "MiningRecipe:FallenStar", "Item:StarfallSightingsLog"),
            ("gives", "MiningRecipe:FallenStar", "Item:Stardust"),
            ("used_by", "Item:Stardust", "skill:Crafting"),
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
}
