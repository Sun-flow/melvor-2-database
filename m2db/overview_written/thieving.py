"""Thieving's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Thieving"

OVERVIEW = {
    "receives": [
        ("[](skill:Thieving) uses up no items", [
            ("takes_nothing", "skill:Thieving"),
        ]),
        ("[](Item:ApplePie) from [](skill:Cooking) / [](Item:AirBattlestaff) from [](skill:Runecrafting), for "
         "[distractions](ShopSubcategory:ThievingDistractions) in the [](skill:Shop)", [
            ("either", ["Item:ApplePie", "Item:AirBattlestaff"], None, {"by": "ShopSubcategory:ThievingDistractions"}),
            ("used_by", ["Item:ApplePie", "Item:AirBattlestaff"], "ShopSubcategory:ThievingDistractions"),
            ("makes", "skill:Cooking", "Item:ApplePie"),
            ("makes", "skill:Runecrafting", "Item:AirBattlestaff"),
            ("bonus", "skill:Thieving", {"source": "type:ThievingDistraction"}),
        ]),
        ("Fewer heist stages from [](skill:Agility) levels and [techniques](type:AgilityTechnique), through heist bonuses such as "
         "[](ThievingHeistBonus:ForbiddenLibrary2)", [
            ("bonus", "skill:Thieving", {"stat": "FlatStages", "source": "type:ThievingHeistBonus"}),
            ("says", "ThievingHeistBonus:ForbiddenLibrary1", "Requirements", {"contains": '"Entity": "MelvorBase:Agility"'}),
            ("says", "ThievingHeistBonus:ForbiddenLibrary2", "Requirements", {"contains": "MelvorBase:AgilityTechniqueLevel"}),
        ]),
    ],
    "feeds": [
        ("[Seeds](category:use-seeds) to [](skill:Farming)", [
            ("gives_to", "skill:Thieving", "skill:Farming",
             {"items": ["Item:PotatoSeed", "Item:AppleTreeSeed", "Item:PenrilHerbSeed"]}),
            ("used_by", ["Item:PotatoSeed", "Item:AppleTreeSeed", "Item:PenrilHerbSeed"], "skill:Farming"),
        ]),
        ("[Ores](category:kind-ores) and [](Item:Coal) to [](skill:Smithing) for [bars](category:made-bars)", [
            ("gives_to", "skill:Thieving", "skill:Smithing", {"items": ["Item:IronOre", "Item:Coal"]}),
            ("used_for", ["Item:IronOre", "Item:Coal"], "category:made-bars", {"by": "skill:Smithing"}),
        ]),
        ("[Logs](category:kind-logs) to [](skill:Firemaking) and [](skill:Fletching)", [
            ("gives_to", "skill:Thieving", "skill:Firemaking", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
            ("gives_to", "skill:Thieving", "skill:Fletching", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
        ]),
        ("[Runes](category:tier-standard-runes) to [](skill:Combat)", [
            ("gives_to", "skill:Thieving", "skill:Combat", {"items": ["Item:AirRune", "Item:DeathRune"]}),
            ("used_by", ["Item:AirRune", "Item:DeathRune"], "skill:Combat"),
        ]),
        ("[](Currency:GoldPieces) to the [](skill:Shop)", [
            ("states", "skill:Thieving", "CurrencyReward.Currency"),
            ("says", "ThievingRecipe:Citizen", "CurrencyReward.Currency", {"equals": "MelvorBase:GoldPieces"}),
            ("says", "ShopPurchase:UnlockBonfire", "Costs", {"contains": "MelvorBase:GoldPieces"}),
        ]),
    ],
    "unlocks": [
        ("[](AgilityCourse:ToragGroundsTrail) in [](skill:Agility), after finding a [](Item:MapToToragGrounds)", [
            ("requires", "AgilityCourse:ToragGroundsTrail", "Item:MapToToragGrounds"),
            ("gives", "ThievingRecipe:LockedBeastChest", "Item:MapToToragGrounds"),
        ]),
        ("[](ArtisanRecipe:AbyssalVaultKey) in [](skill:Smithing), with an [](Item:AbyssalVaultKeyMould) "
         "from the [](ThievingRecipe:LowerFloors) heist", [
            ("requires", "ArtisanRecipe:AbyssalVaultKey", "Item:AbyssalVaultKeyMould"),
            ("gives", "ThievingRecipe:LowerFloors", "Item:AbyssalVaultKeyMould"),
        ]),
    ],
    "loops": [
        ("[](skill:Thieving) → [seeds](category:use-seeds) → [](skill:Farming) → [crops](category:kind-crops) → "
         "[](skill:Cooking)", [
            ("gives_to", "skill:Thieving", "skill:Farming", {"items": ["Item:PotatoSeed"]}),
            ("used_for", "Item:PotatoSeed", "category:kind-crops", {"by": "skill:Farming"}),
            ("used_by", "Item:Potato", "skill:Cooking"),
        ]),
        ("[](skill:Thieving) → [](Item:AbyssalVaultKeyMould) → [](skill:Smithing) → [](Item:AbyssalVaultKey) → "
         "[](ThievingRecipe:AbyssalVaultDoor)", [
            ("gives", "ThievingRecipe:LowerFloors", "Item:AbyssalVaultKeyMould"),
            ("requires", "ArtisanRecipe:AbyssalVaultKey", "Item:AbyssalVaultKeyMould"),
            ("makes", "skill:Smithing", "Item:AbyssalVaultKey"),
            ("requires", "ThievingRecipe:AbyssalVaultDoor", "Item:AbyssalVaultKey"),
        ]),
        ("[](skill:Cooking) → [](Item:ApplePie) → [](skill:Shop) → "
         "[distractions](ShopSubcategory:ThievingDistractions) → [](skill:Thieving)", [
            ("makes", "skill:Cooking", "Item:ApplePie"),
            ("used_by", "Item:ApplePie", "ShopSubcategory:ThievingDistractions"),
            ("says", "ThievingDistraction:PebbleSling", "LinkedShopPurchase", {"equals": "MelvorBase:PebbleSling"}),
            ("bonus", "skill:Thieving", {"source": "type:ThievingDistraction"}),
        ]),
    ],
    "works": [
        ("Thieving has four kinds of target, [NPCs](ThievingRecipeType:NPC), [stalls](ThievingRecipeType:Stall), "
         "[locked chests](ThievingRecipeType:Chest) and [heists](ThievingRecipeType:Heist), across 11 locations.", [
            ("count", "type:ThievingRecipeType", 4),
            ("states", "skill:Thieving", "RecipeType"),
            ("count", "type:ThievingLocation", 11),
        ]),
        ("Each target states a perception and a damage, and gives [GP](Currency:GoldPieces), common loot and rare loot by stated "
         "chances; bonuses add Stealth or a chance to avoid stuns.", [
            ("states", "skill:Thieving", "Perception"),
            ("states", "skill:Thieving", "Damage"),
            ("states", "skill:Thieving", "BaseCurrencyLootChance"),
            ("states", "skill:Thieving", "BaseCommonLootChance"),
            ("states", "skill:Thieving", "BaseRareLootChance"),
            ("bonus", "skill:Thieving", {"stat": "FlatStealth"}),
            ("bonus", "skill:Thieving", {"stat": "StunAvoidanceChance"}),
        ]),
        ("Locked chests need a [](Item:Lockpick), which [thugs](ThievingRecipe:Thug) and "
         "[bandits](ThievingRecipe:Bandit) drop.", [
            ("says", "ThievingRecipe:LockedThugChest", "AccessRequirements", {"contains": "MelvorBase:Lockpick"}),
            ("gives", "ThievingRecipe:Thug", "Item:Lockpick"),
            ("gives", "ThievingRecipe:Bandit", "Item:Lockpick"),
        ]),
        ("Heists take from 10 to 30 stages and end with completion loot, such as [](Item:Diamond) from the "
         "[](ThievingRecipe:DeepMine).", [
            ("says", "ThievingRecipe:ForbiddenLibrary", "Stages", {"equals": 10}),
            ("says", "ThievingRecipe:LowerFloors", "Stages", {"equals": 30}),
            ("states", "skill:Thieving", "Stages", {"low": 1, "high": 30}),
            ("says", "ThievingRecipe:DeepMine", "CompletionDropTable", {"contains": "MelvorBase:Diamond"}),
        ]),
    ],
}
