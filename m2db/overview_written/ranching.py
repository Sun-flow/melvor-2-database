"""Ranching's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Ranching"

OVERVIEW = {
    "receives": [
        ("[Logs](category:kind-logs) from [](skill:Woodcutting) + [bars](category:made-bars) from "
         "[](skill:Smithing), to build [enclosures](RanchingCategory:Enclosures)", [
            ("together", ["category:kind-logs", "category:made-bars"], None, {"by": "type:RanchingEnclosure"}),
            ("used_by", ["Item:OakLog", "Item:RedwoodLog"], "type:RanchingEnclosure"),
            ("used_by", ["Item:RuniteBar", "Item:DragoniteBar"], "type:RanchingEnclosure"),
            ("makes", "skill:Woodcutting", ["Item:OakLog", "Item:RedwoodLog"]),
            ("makes", "skill:Smithing", ["Item:RuniteBar", "Item:DragoniteBar"]),
        ]),
        ("[](Item:Grain) from [](skill:Farming), for [chickens](RanchingAnimal:Chicken) and [pigs](RanchingAnimal:Pig)", [
            ("makes", "skill:Farming", "Item:Grain"),
            ("says", "RanchingAnimal:Chicken", "Eats", {"contains": "MelvorBase:Grain"}),
            ("says", "RanchingAnimal:Pig", "Eats", {"contains": "MelvorBase:Grain"}),
        ]),
        ("[](Item:AmbervineLeaf) and [](Item:SpikemossLeaf) from [](skill:Woodcutting), for "
         "[bees](RanchingAnimal:Bee), [silkworms](RanchingAnimal:Silkworm) and [mealworms](RanchingAnimal:Mealworm)", [
            ("makes", "skill:Woodcutting", ["Item:AmbervineLeaf", "Item:SpikemossLeaf"]),
            ("says", "RanchingAnimal:Bee", "Eats", {"contains": "MelvorBase:AmbervineLeaf"}),
            ("says", "RanchingAnimal:Silkworm", "Eats", {"contains": "MelvorBase:AmbervineLeaf"}),
            ("says", "RanchingAnimal:Mealworm", "Eats", {"contains": "MelvorBase:SpikemossLeaf"}),
        ]),
        ("[](Item:RawMeat) from [](skill:Hunting) and [Ranching's](skill:Ranching) own animals, for [wolves](RanchingAnimal:Wolf) "
         "and dragons such as [](RanchingAnimal:GreenDragon)", [
            ("gives", "skill:Hunting", "Item:RawMeat"),
            ("gives", "RanchingAnimal:Pig", "Item:RawMeat"),
            ("says", "RanchingAnimal:Wolf", "Eats", {"contains": "MelvorBase:RawMeat"}),
            ("says", "RanchingAnimal:GreenDragon", "Eats", {"contains": "MelvorBase:RawMeat"}),
        ]),
        ("[](Item:GeodeDust) from a [](Item:Geode), for golems such as [](RanchingAnimal:TopazGolem)", [
            ("gives", "Item:Geode", "Item:GeodeDust"),
            ("says", "RanchingAnimal:TopazGolem", "Eats", {"contains": "MelvorBase:GeodeDust"}),
        ]),
    ],
    "feeds": [
        ("[Animal products](category:kind-animal-products) and [meat](category:kind-meat) to [](skill:Cooking)", [
            ("used_by", ["category:kind-animal-products", "Item:RawBeef", "Item:RawChicken"], "skill:Cooking"),
            ("gives", "type:RanchingAnimal", "Item:Milk"),
            ("gives", "type:RanchingAnimal", "Item:RawBeef"),
            ("gives", "type:RanchingAnimal", "Item:RawChicken"),
        ]),
        ("[Hides](category:kind-hides) to [](skill:Crafting) for [leather](category:tier-leather-tanning)", [
            ("gives", "type:RanchingAnimal", "Item:Cowhide"),
            ("gives", "type:RanchingAnimal", "Item:GreenDragonhide"),
            ("used_for", ["Item:Cowhide", "Item:GreenDragonhide"], "category:tier-leather-tanning",
             {"by": "skill:Crafting"}),
        ]),
        ("[Uncut gems](category:kind-uncut-gems) from golems to [](skill:Crafting) for [cut gems](category:made-gems)", [
            ("gives", "RanchingAnimal:TopazGolem", "Item:UncutTopaz"),
            ("gives", "RanchingAnimal:JadestoneGolem", "Item:UncutJadestone"),
            ("used_for", "category:kind-uncut-gems", "category:made-gems", {"by": "skill:Crafting"}),
        ]),
        ("[](Item:Wool) and [](Item:Silk) to [](skill:Runecrafting) for [basic](category:tier-basic-magic-gear) "
         "and [intermediate wizard gear](category:tier-intermediate-wizard-gear)", [
            ("gives", "RanchingAnimal:Sheep", "Item:Wool"),
            ("gives", "RanchingAnimal:Silkworm", "Item:Silk"),
            ("used_for", "Item:Wool", "category:tier-basic-magic-gear", {"by": "skill:Runecrafting"}),
            ("used_for", "Item:Silk", "category:tier-intermediate-wizard-gear", {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:WolfFur), [](Item:SmallGreenDragonscale) and [](Item:ElkAntler) to [](skill:Beastcrafting) for "
         "[beast gear](category:kind-beast-gear) and [beast consumables](category:tier-beast-consumables)", [
            ("gives", "type:RanchingAnimal", "Item:ElkAntler"),
            ("gives", "type:RanchingAnimal", "Item:WolfFur"),
            ("gives", "type:RanchingAnimal", "Item:SmallGreenDragonscale"),
            ("used_for", ["Item:WolfFur", "Item:SmallGreenDragonscale"], "category:kind-beast-gear",
             {"by": "skill:Beastcrafting"}),
            ("used_for", "Item:ElkAntler", "category:tier-beast-consumables", {"by": "skill:Beastcrafting"}),
        ]),
    ],
    "loops": [
        ("[](skill:Farming) → [](Item:Grain) → [](skill:Ranching) → [](Item:Egg) and [](Item:RawChicken) → "
         "[](skill:Cooking)", [
            ("makes", "skill:Farming", "Item:Grain"),
            ("says", "RanchingAnimal:Chicken", "Eats", {"contains": "MelvorBase:Grain"}),
            ("gives", "RanchingAnimal:Chicken", "Item:Egg"),
            ("gives", "RanchingAnimal:Chicken", "Item:RawChicken"),
            ("used_by", ["Item:Egg", "Item:RawChicken"], "skill:Cooking"),
        ]),
        ("[](skill:Woodcutting) → [logs](category:kind-logs) → [enclosures](RanchingCategory:Enclosures) → "
         "[](skill:Ranching) → [hides](category:kind-hides) → [](skill:Crafting)", [
            ("used_by", "Item:OakLog", "type:RanchingEnclosure"),
            ("states", "type:RanchingEnclosure", "Animals"),
            ("gives", "type:RanchingAnimal", "Item:Cowhide"),
            ("used_by", "Item:Cowhide", "skill:Crafting"),
        ]),
        ("[](RanchingAnimal:Pig) → [](Item:RawMeat) → [](RanchingAnimal:GreenDragon) → [](Item:GreenDragonhide) "
         "→ [](skill:Crafting)", [
            ("gives", "RanchingAnimal:Pig", "Item:RawMeat"),
            ("says", "RanchingAnimal:GreenDragon", "Eats", {"contains": "MelvorBase:RawMeat"}),
            ("gives", "RanchingAnimal:GreenDragon", "Item:GreenDragonhide"),
            ("used_by", "Item:GreenDragonhide", "skill:Crafting"),
        ]),
    ],
    "works": [
        ("Animals are bought with [GP](Currency:GoldPieces) and kept in [enclosures](RanchingCategory:Enclosures), each with an animal "
         "limit and a build cost in items.", [
            ("states", "type:RanchingAnimal", "PurchaseCosts.Currencies", {"size": 1}),
            ("says", "RanchingAnimal:Cow", "PurchaseCosts", {"contains": "MelvorBase:GoldPieces"}),
            ("states", "type:RanchingEnclosure", "AnimalLimit"),
            ("states", "type:RanchingEnclosure", "Costs.Items"),
            ("used_by", ["Item:OakLog", "Item:RuniteBar", "Item:Stone"], "type:RanchingEnclosure"),
        ]),
        ("Each animal gives its products on a set interval over a set lifespan; some also eat food, and treats "
         "raise satisfaction.", [
            ("states", "type:RanchingAnimal", "ProductInterval"),
            ("states", "type:RanchingAnimal", "LifespanInterval"),
            ("says", "RanchingAnimal:Chicken", "Eats", {"contains": "MelvorBase:Grain"}),
            ("says", "RanchingAnimal:Cow", "Treats", {"contains": "Satisfaction"}),
            ("bonus", "skill:Ranching", {"stat": "FoodPreservationChance"}),
        ]),
        ("Each animal starts as its child variant, which gives half the XP and products, then takes one of several "
         "weighted variants, such as the rarely weighted [](RanchingAnimalVariant:CowShiny).", [
            ("says", "RanchingAnimal:Cow", "BaseVariant", {"equals": "MelvorBase:CowChild"}),
            ("says", "RanchingAnimalVariant:CowChild", "SelfBonuses", {"contains": '"Value": -0.5'}),
            ("states", "type:RanchingAnimal", "BaseVariantInterval"),
            ("says", "RanchingAnimal:Cow", "Variants", {"contains": '"Variant": "MelvorBase:CowShiny", "Weight": 1}'}),
        ]),
    ],
}
