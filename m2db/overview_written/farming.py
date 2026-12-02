"""Farming's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Farming"

OVERVIEW = {
    "receives": [
        ("[Seeds](category:use-seeds) from [](skill:Thieving), [](skill:Combat), [](skill:Woodcutting) and "
         "[](skill:Hunting)", [
            ("used_by", "category:use-seeds", "skill:Farming"),
            ("takes_from", "skill:Farming", "skill:Thieving", {"items": ["Item:PotatoSeed", "Item:PenrilHerbSeed"]}),
            ("takes_from", "skill:Farming", "skill:Combat", {"items": ["Item:PotatoSeed", "Item:PenrilHerbSeed"]}),
            ("takes_from", "skill:Farming", "skill:Woodcutting", {"items": ["category:use-seeds-trees"]}),
            ("takes_from", "skill:Farming", "skill:Hunting", {"items": ["category:use-seeds-herbs"]}),
        ]),
        ("[](Item:Charcoal) from [](skill:Firemaking) / [](Item:Coal) from [](skill:Mining), for "
         "[compost](category:tier-compost-bins)", [
            ("either", ["Item:Charcoal", "Item:Coal"], "category:tier-compost-bins", {"by": "skill:Farming"}),
            ("takes_from", "skill:Farming", "skill:Firemaking", {"items": ["Item:Charcoal"]}),
            ("takes_from", "skill:Farming", "skill:Mining", {"items": ["Item:Coal"]}),
            ("used_for", ["Item:Charcoal", "Item:Coal"], "category:tier-compost-bins", {"by": "skill:Farming"}),
        ]),
        ("[](Item:Wine) from the [](skill:Shop), to automate plots after [](ShopPurchase:FarmhandI)", [
            ("takes_from", "skill:Farming", "skill:Shop", {"items": ["Item:Wine"]}),
            ("says", "FarmingRecipe:Potato", "AutomationCosts", {"contains": "MelvorBase:Wine"}),
            ("requires", "FarmingRecipe:Potato", "ShopPurchase:FarmhandI"),
        ]),
    ],
    "feeds": [
        ("[Crops](category:kind-crops), [](Item:Flour) and [](Item:Sugar) to [](skill:Cooking) for "
         "[food](category:use-food) and [recipe bases](category:tier-recipe-bases)", [
            ("makes", "skill:Farming", ["category:kind-crops", "Item:Flour", "Item:Sugar"]),
            ("gives_to", "skill:Farming", "skill:Cooking", {"items": ["Item:Tomato", "Item:Apple"]}),
            ("used_for", "category:kind-crops", "category:use-food", {"by": "skill:Cooking", "some": True}),
            ("used_for", ["Item:Flour", "Item:Sugar"], "category:tier-recipe-bases", {"by": "skill:Cooking"}),
        ]),
        ("[Herbs](category:tier-herbs) to [](skill:Herblore) for [potions](category:potion-potions)", [
            ("makes", "skill:Farming", "category:tier-herbs"),
            ("used_for", "category:tier-herbs", "category:potion-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:Grain) and crops such as [](Item:Apple) to [](skill:Ranching) as [animal feed](category:kind-animal-feed) and [treats](category:kind-animal-treats)", [
            ("gives_to", "skill:Farming", "skill:Ranching", {"items": ["Item:Grain", "Item:Apple"]}),
            ("says", "RanchingAnimal:Chicken", "Eats", {"contains": "MelvorBase:Grain"}),
            ("says", "RanchingAnimal:Sheep", "Treats", {"contains": "MelvorBase:Apple"}),
        ]),
        ("[Logs](category:tier-trees) from tree plots to [](skill:Firemaking), [](skill:Fletching) and "
         "[](skill:Crafting)", [
            ("makes", "skill:Farming", "category:tier-trees"),
            ("gives_to", "skill:Farming", "skill:Firemaking", {"items": ["category:tier-trees"]}),
            ("gives_to", "skill:Farming", "skill:Fletching", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
            ("gives_to", "skill:Farming", "skill:Crafting", {"items": ["Item:OakLog", "Item:RedwoodLog"]}),
        ]),
    ],
    "unlocks": [
        ("[](skill:Herblore) itself, after a [](FarmingRecipe:PenrilHerb) harvest", [
            ("requires", "SkillNavigationOption:Herblore", "FarmingRecipe:PenrilHerb"),
            ("says", "SkillNavigationOption:Herblore", "Requirements",
             {"contains": '"Statistic": "MelvorBase:FarmingRecipeHarvested", "Recipe": "MelvorBase:PenrilHerb"'}),
        ]),
    ],
    "loops": [
        ("[](skill:Farming) → [crops](category:kind-crops) → [compost](category:tier-compost-bins) → "
         "[](skill:Farming)", [
            ("used_for", ["Item:Onion", "Item:Corn"], "category:tier-compost-bins", {"by": "skill:Farming"}),
            ("states", "category:tier-compost-bins", "Capabilities.MelvorBase:Compost.CompostModifierTemplate"),
        ]),
        ("[](skill:Farming) → [](Item:Grain) → [](skill:Ranching) → [](Item:Egg) → [](skill:Cooking)", [
            ("makes", "skill:Farming", "Item:Grain"),
            ("says", "RanchingAnimal:Chicken", "Eats", {"contains": "MelvorBase:Grain"}),
            ("gives", "RanchingAnimal:Chicken", "Item:Egg"),
            ("used_by", "Item:Egg", "skill:Cooking"),
        ]),
        ("[](skill:Thieving) → [seeds](category:use-seeds) → [](skill:Farming) → [herbs](category:tier-herbs) → "
         "[](skill:Herblore)", [
            ("takes_from", "skill:Farming", "skill:Thieving", {"items": ["Item:PenrilHerbSeed"]}),
            ("used_for", "Item:PenrilHerbSeed", "category:tier-herbs", {"by": "skill:Farming"}),
            ("used_by", "category:tier-herbs", "skill:Herblore"),
        ]),
    ],
    "works": [
        ("Seeds planted in the 47 plots, each bought with [GP](Currency:GoldPieces), grow over a set interval into a harvest.", [
            ("count", "type:FarmingPlot", 47),
            ("states", "type:FarmingPlot", "Costs.Currencies", {"size": 1}),
            ("says", "FarmingPlot:Allotment1", "Costs", {"contains": "MelvorBase:GoldPieces"}),
            ("states", "type:FarmingRecipe", "BaseInterval"),
            ("used_by", "category:use-seeds", "type:FarmingRecipe"),
        ]),
        ("Crops can attract disease and pests, which bonuses such as grown [flowers](category:use-seeds-flowers) "
         "protect against, and compost raises the harvest.", [
            ("says", "FarmingRecipe:OakTree", "AttractsDisease", {"equals": True}),
            ("says", "FarmingRecipe:OakTree", "AttractsPests", {"equals": True}),
            ("says", "FarmingRecipe:Sunflower", "BonusesWhenGrown", {"contains": "FlatDiseaseProtection"}),
            ("used_by", "category:use-seeds-flowers", "type:FarmingRecipe"),
            ("says", "Item:Compost", "Capabilities", {"contains": "PercentProductQuantity"}),
        ]),
        ("[](ShopPurchase:FarmhandI) and later farmhands in the [](skill:Shop) let plots be automated, at a cost in "
         "[](Item:Wine).", [
            ("requires", "FarmingRecipe:Potato", "ShopPurchase:FarmhandI"),
            ("states", "type:FarmingRecipe", "AutomationCosts"),
            ("says", "FarmingRecipe:Potato", "AutomationCosts", {"contains": "MelvorBase:Wine"}),
        ]),
        ("The [](GrainMill:GrainMill), bought in the [](skill:Shop), mills [](Item:Wheat), [](Item:Sugarcane) and "
         "[](Item:Corn) into [](Item:Flour), [](Item:Sugar) and [](Item:Grain).", [
            ("requires", "GrainMill:GrainMill", "ShopPurchase:GrainMill"),
            ("used_by", ["Item:Wheat", "Item:Sugarcane", "Item:Corn"], "type:GrainMillRecipe"),
            ("makes", "skill:Farming", ["Item:Flour", "Item:Sugar", "Item:Grain"]),
            ("count", "type:GrainMillRecipe", 6),
        ]),
    ],
}
