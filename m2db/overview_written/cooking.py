"""Cooking's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Cooking"

OVERVIEW = {
    "receives": [
        ("[Raw fish](category:kind-raw-fish) from [](skill:Fishing)", [
            ("takes_from", "skill:Cooking", "skill:Fishing", {"items": ["category:kind-raw-fish"]}),
        ]),
        ("[Crops](category:kind-crops) from [](skill:Farming) + [recipe bases](category:tier-recipe-bases) from the "
         "[](skill:Shop), for dishes such as [](Item:ApplePie)", [
            ("together", ["category:kind-crops", "category:tier-recipe-bases"], "Item:ApplePie", {"by": "skill:Cooking"}),
            ("takes_from", "skill:Cooking", "skill:Shop", {"items": ["Item:Bread", "Item:Cheese"]}),
            ("used_by", "category:tier-recipe-bases", "skill:Cooking"),
            ("takes_from", "skill:Cooking", "skill:Farming", {"items": ["Item:Tomato"]}),
        ]),
        ("[](Item:Milk), [](Item:Egg), [](Item:Honey) and [meat](category:kind-meat) from [](skill:Ranching)", [
            ("takes_from", "skill:Cooking", "skill:Ranching",
             {"items": ["Item:Milk", "Item:Egg", "Item:Honey", "Item:RawBeef"]}),
        ]),
        ("[Meat](category:kind-meat) from [](skill:Hunting)", [
            ("takes_from", "skill:Cooking", "skill:Hunting", {"items": ["category:kind-meat"]}),
        ]),
        ("[](Item:BucketofWater) from the [](skill:Shop)", [
            ("takes_from", "skill:Cooking", "skill:Shop", {"items": ["Item:BucketofWater"]}),
        ]),
    ],
    "feeds": [
        ("[Food](category:use-food) for healing, [34 with a bonus](category:use-food-with-a-bonus) to "
         "[](skill:Combat), [](skill:Thieving) or [](skill:Agility)", [
            ("makes", "skill:Cooking", "category:use-food", {"count": 57}),
            ("states", "category:use-food", "Capabilities.MelvorBase:Food.BaseHealing"),
            ("makes", "skill:Cooking", "category:use-food-with-a-bonus", {"count": 34}),
            ("bonus", "skill:Combat", {"source": "category:use-food-with-a-bonus"}),
            ("bonus", "skill:Thieving", {"source": "category:use-food-with-a-bonus"}),
            ("bonus", "skill:Agility", {"source": "category:use-food-with-a-bonus"}),
        ]),
        ("[Fishing bait](category:use-fishing-bait) to [](skill:Fishing)", [
            ("makes", "skill:Cooking", "category:use-fishing-bait"),
            ("bonus", "skill:Fishing", {"source": "category:use-fishing-bait"}),
        ]),
        ("[Hunting bait](category:made-hunting-bait) to [](skill:Hunting)", [
            ("makes", "skill:Cooking", "category:made-hunting-bait"),
            ("used_by", "category:made-hunting-bait", "type:HuntingAnimal", {"role": "reference"}),
        ]),
        ("[Food](category:use-food) to [](skill:Herblore) for [cooking potions](category:made-cooking-potion)", [
            ("gives_to", "skill:Cooking", "skill:Herblore", {"items": ["Item:Beef"]}),
            ("used_for", "category:use-food", "category:made-cooking-potion", {"by": "skill:Herblore", "some": True}),
        ]),
    ],
    "loops": [
        ("[](skill:Fishing), [](skill:Farming), [](skill:Ranching), [](skill:Hunting) → "
         "[ingredients](category:used-cooking) → [](skill:Cooking) → [food](category:use-food)", [
            ("takes_from", "skill:Cooking", "skill:Fishing", {"items": ["Item:RawShrimp"]}),
            ("takes_from", "skill:Cooking", "skill:Farming", {"items": ["Item:Tomato"]}),
            ("takes_from", "skill:Cooking", "skill:Ranching", {"items": ["Item:Milk"]}),
            ("takes_from", "skill:Cooking", "skill:Hunting", {"items": ["Item:RawMeat"]}),
            ("used_by", "category:used-cooking", "skill:Cooking"),
            ("makes", "skill:Cooking", "category:use-food"),
        ]),
        ("[](skill:Cooking) → [bait](category:tier-bait) → [](skill:Fishing) and [](skill:Hunting) → "
         "[raw fish](category:kind-raw-fish) and [meat](category:kind-meat) → [](skill:Cooking)", [
            ("makes", "skill:Cooking", "category:tier-bait"),
            ("bonus", "skill:Fishing", {"source": "category:use-fishing-bait"}),
            ("used_by", "category:made-hunting-bait", "type:HuntingAnimal", {"role": "reference"}),
            ("takes_from", "skill:Cooking", "skill:Fishing", {"items": ["Item:RawShrimp"]}),
            ("takes_from", "skill:Cooking", "skill:Hunting", {"items": ["Item:RawMeat"]}),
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
}
