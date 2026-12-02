"""Fishing's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Fishing"

OVERVIEW = {
    "receives": [
        ("[Fishing bait](category:use-fishing-bait) from [](skill:Cooking)", [
            ("makes", "skill:Cooking", "category:use-fishing-bait"),
            ("bonus", "skill:Fishing", {"stat": "FlatFishChance", "source": "category:use-fishing-bait"}),
        ]),
        ("[Bars](category:made-bars) from [](skill:Smithing) / [logs](category:kind-logs) from "
         "[](skill:Woodcutting), for [fishing tools](ShopSubcategory:FishingTools) in the [](skill:Shop)", [
            ("either", ["category:made-bars", "category:kind-logs"], None, {"by": "ShopSubcategory:FishingTools"}),
            ("makes", "skill:Woodcutting", "Item:OakLog"),
            ("used_by", ["Item:IronBar", "Item:OakLog"], "ShopSubcategory:FishingTools"),
            ("makes", "skill:Smithing", "Item:IronBar"),
            ("bonus", "skill:Fishing", {"source": "ShopSubcategory:FishingTools"}),
        ]),
    ],
    "feeds": [
        ("[Raw fish](category:kind-raw-fish) to [](skill:Cooking) for [food](category:use-food) and "
         "[fishing bait](category:use-fishing-bait)", [
            ("gives_to", "skill:Fishing", "skill:Cooking", {"items": ["category:kind-raw-fish"]}),
            ("used_for", "category:kind-raw-fish", "category:use-food", {"by": "skill:Cooking"}),
            ("used_for", ["Item:RawShrimp", "Item:RawCod"], "category:use-fishing-bait", {"by": "skill:Cooking"}),
        ]),
        ("[](Item:GlowSpore) and some [raw fish](category:kind-raw-fish) to [](skill:Herblore) for "
         "[super skilling potions](category:tier-super-skilling-potions)", [
            ("gives_to", "skill:Fishing", "skill:Herblore", {"items": ["Item:GlowSpore", "Item:RawCod"]}),
            ("used_for", ["Item:GlowSpore", "Item:RawCod"], "category:tier-super-skilling-potions",
             {"by": "skill:Herblore"}),
        ]),
        ("[](Item:Rope) to [](skill:Crafting) for [hunting traps](category:tier-hunting-traps)", [
            ("gives_to", "skill:Fishing", "skill:Crafting", {"items": ["Item:Rope"]}),
            ("used_for", "Item:Rope", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
        ]),
    ],
    "unlocks": [
        ("[](skill:Cooking) itself, after 20 [](Item:RawShrimp) caught", [
            ("requires", "SkillNavigationOption:Cooking", "Item:RawShrimp"),
            ("says", "SkillNavigationOption:Cooking", "Requirements",
             {"contains": '"Value": 20, "Statistic": "MelvorBase:FishingItemGained"'}),
        ]),
        ("[](ThievingDistraction:RareCatch) in [](skill:Thieving), after finding a [](Item:RustyAncientDagger)", [
            ("requires", "ThievingDistraction:RareCatch", "Item:RustyAncientDagger"),
            ("gives", "FishingRecipe:PebbleBank", "Item:RustyAncientDagger"),
        ]),
    ],
    "loops": [
        ("[](skill:Fishing) → [raw fish](category:kind-raw-fish) → [](skill:Cooking) → "
         "[fishing bait](category:use-fishing-bait) → [](skill:Fishing)", [
            ("used_for", "Item:RawShrimp", "category:use-fishing-bait", {"by": "skill:Cooking"}),
            ("bonus", "skill:Fishing", {"source": "category:use-fishing-bait"}),
        ]),
        ("[](skill:Fishing) → [raw fish](category:kind-raw-fish) → [](skill:Cooking) → [food](category:use-food) "
         "→ [](skill:Combat)", [
            ("used_for", "category:kind-raw-fish", "category:use-food", {"by": "skill:Cooking"}),
            ("states", "category:use-food", "Capabilities.MelvorBase:Food.BaseHealing"),
        ]),
        ("[](skill:Fishing) → [](Item:Rope) → [](skill:Crafting) → [nets](category:made-nets) → [](skill:Hunting)", [
            ("used_for", "Item:Rope", "category:made-nets", {"by": "skill:Crafting"}),
            ("states", "category:made-nets", "Capabilities.MelvorBase:HuntingTrap.TrapType"),
        ]),
    ],
    "works": [
        ("Fishing has 8 locations, and each catch at a spot takes between its minimum and maximum interval.", [
            ("count", "type:FishingLocation", 8),
            ("states", "skill:Fishing", "BaseMinInterval"),
            ("states", "skill:Fishing", "BaseMaxInterval"),
        ]),
        ("Each spot states a fish chance and a junk item, such as [](Item:Junk), and "
         "[bait](category:use-fishing-bait) adds to the fish chance.", [
            ("states", "skill:Fishing", "FishChance", {"low": 0.8, "high": 1}),
            ("states", "skill:Fishing", "JunkItem"),
            ("says", "FishingRecipe:ShallowPools", "JunkItem", {"equals": "MelvorBase:Junk"}),
            ("bonus", "skill:Fishing", {"stat": "FlatFishChance", "source": "category:use-fishing-bait"}),
        ]),
        ("Spots also have chances of special items, such as [](Item:BaitBox), which opens for [bait](category:use-fishing-bait).", [
            ("gives", "type:FishingRecipe", "Item:BaitBox", {"count": 3}),
            ("gives", "Item:BaitBox", "Item:BasicBait"),
            ("bonus", "skill:Fishing", {"stat": "IncreasedSpecialProductChance"}),
        ]),
        ("Bait is used up when it is used, unless a bait preservation chance keeps it.", [("told", "owner-play")]),
    ],
}
