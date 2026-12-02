"""Hunting's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Hunting"

OVERVIEW = {
    "receives": [
        ("[Hunting traps](category:tier-hunting-traps) from [](skill:Crafting), one trap type per animal", [
            ("makes", "skill:Crafting", ["Item:BasicSnare", "Item:FortifiedNet", "Item:BasicSpiritBox"]),
            ("states", "category:tier-hunting-traps", "Capabilities.MelvorBase:HuntingTrap.TrapType"),
            ("states", "type:HuntingAnimal", "TrapType"),
        ]),
        ("[Hunting bait](category:made-hunting-bait) from [](skill:Cooking), as animals' preferred bait", [
            ("makes", "skill:Cooking", "category:made-hunting-bait"),
            ("says", "HuntingAnimal:WildChicken", "PreferredBait", {"equals": "MelvorBase:SeedBait"}),
            ("used_by", "category:made-hunting-bait", "type:HuntingAnimal", {"role": "reference"}),
        ]),
        ("[Hunting tools](ShopSubcategory:HuntingTools) in the [](skill:Shop) cost [logs](category:kind-logs), "
         "[](Item:Bone) and [bars](category:made-bars)", [
            ("used_by", ["Item:YewLog", "Item:Bone", "Item:MithrilBar"], "ShopSubcategory:HuntingTools"),
            ("bonus", "skill:Hunting", {"source": "ShopSubcategory:HuntingTools"}),
        ]),
    ],
    "feeds": [
        ("[Hunting products](category:kind-hunting-products) to [](skill:Beastcrafting) for "
         "[beast gear](category:kind-beast-gear)", [
            ("gives", "type:HuntingAnimal", "Item:BlackFang"),
            ("used_for", "category:kind-hunting-products", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
            ("used_for", "Item:BlackFang", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
        ]),
        ("[Meat](category:kind-meat) to [](skill:Cooking)", [
            ("gives", "type:HuntingAnimal", "Item:RawChicken"),
            ("gives", "type:HuntingAnimal", "Item:RawGriffinSteak"),
            ("used_by", "category:kind-meat", "skill:Cooking"),
        ]),
        ("[Hides](category:kind-hides) such as [](Item:ToragHide) to [](skill:Crafting) for "
         "[leather](category:tier-leather-tanning)", [
            ("gives", "type:HuntingAnimal", "Item:ToragHide"),
            ("gives", "type:HuntingAnimal", "Item:StripedHyenaHide"),
            ("used_for", ["Item:ToragHide", "Item:StripedHyenaHide"], "category:tier-leather-tanning",
             {"by": "skill:Crafting"}),
        ]),
        ("[Herb seeds](category:use-seeds-herbs) from [survey findings](Item:SmallSurveyFindings) to [](skill:Farming)", [
            ("gives", "type:HuntingAnimal", "Item:SmallSurveyFindings"),
            ("gives", "Item:SmallSurveyFindings", "Item:PenrilHerbSeed"),
            ("used_by", "category:use-seeds-herbs", "skill:Farming"),
        ]),
        ("[](Item:Bone) and parts such as [](Item:SnakeFang) to [](skill:Herblore) for [potions](category:potion-potions)", [
            ("gives", "type:HuntingAnimal", "Item:Bone"),
            ("gives", "type:HuntingAnimal", "Item:SnakeFang"),
            ("used_for", ["Item:Bone", "Item:SnakeFang"], "category:potion-potions", {"by": "skill:Herblore"}),
        ]),
    ],
    "unlocks": [
        ("[](skill:Beastcrafting) itself, after trapping a [](HuntingAnimal:BushlandRabbit)", [
            ("requires", "SkillNavigationOption:Beastcrafting", "HuntingAnimal:BushlandRabbit"),
            ("says", "SkillNavigationOption:Beastcrafting", "Requirements",
             {"contains": '"Statistic": "MelvorBase:HuntingAnimalTrapped", "Animal": "MelvorBase:BushlandRabbit"'}),
        ]),
        ("[](RanchingAnimal:Elk) and [](RanchingAnimal:Caribou) in [](skill:Ranching), after trapping a "
         "[](HuntingAnimalSpecies:TameElk) and a [](HuntingAnimalSpecies:TameCaribou)", [
            ("requires", "RanchingAnimal:Elk", "HuntingAnimalSpecies:TameElk"),
            ("requires", "RanchingAnimal:Caribou", "HuntingAnimalSpecies:TameCaribou"),
            ("says", "RanchingAnimal:Elk", "Requirements", {"contains": "MelvorBase:HuntingAnimalSpeciesTrapped"}),
        ]),
        ("[](ThievingDistraction:VeteranHunter) in [](skill:Thieving), after trapping 25 [](HuntingAnimal:GarTorag)", [
            ("requires", "ThievingDistraction:VeteranHunter", "HuntingAnimal:GarTorag"),
            ("says", "ThievingDistraction:VeteranHunter", "Requirements",
             {"contains": '"Value": 25, "Statistic": "MelvorBase:HuntingAnimalTrapped"'}),
        ]),
    ],
    "loops": [
        ("[](skill:Woodcutting) → [](Item:Stick) → [](skill:Crafting) → [traps](category:tier-hunting-traps) → "
         "[](skill:Hunting) → [hunting products](category:kind-hunting-products) → [](skill:Beastcrafting)", [
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("states", "type:HuntingAnimal", "TrapType"),
            ("used_for", "category:kind-hunting-products", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
        ]),
        ("[](skill:Hunting) → [](Item:RawMeat) and [](Item:Bone) → [](skill:Cooking) → "
         "[hunting bait](category:made-hunting-bait) → [](skill:Hunting)", [
            ("gives", "type:HuntingAnimal", "Item:RawMeat"),
            ("gives", "type:HuntingAnimal", "Item:Bone"),
            ("used_for", ["Item:RawMeat", "Item:Bone"], "category:made-hunting-bait", {"by": "skill:Cooking"}),
            ("used_by", "category:made-hunting-bait", "type:HuntingAnimal", {"role": "reference"}),
        ]),
        ("[](skill:Hunting) → [](HuntingAnimalSpecies:TameElk) → [](RanchingAnimal:Elk) → [](Item:ElkHide) → "
         "[](skill:Crafting)", [
            ("requires", "RanchingAnimal:Elk", "HuntingAnimalSpecies:TameElk"),
            ("gives", "RanchingAnimal:Elk", "Item:ElkHide"),
            ("used_by", "Item:ElkHide", "skill:Crafting"),
        ]),
    ],
    "works": [
        ("Each animal is tracked over a number of steps and then trapped, and each stage has its own interval and "
         "success chance.", [
            ("states", "type:HuntingAnimal", "BaseMinTrackingSteps"),
            ("states", "type:HuntingAnimal", "BaseMaxTrackingSteps"),
            ("states", "type:HuntingAnimal", "BaseMinTrackInterval"),
            ("states", "type:HuntingAnimal", "BaseTrackSuccessChance"),
            ("states", "type:HuntingAnimal", "BaseMinTrapInterval"),
            ("states", "type:HuntingAnimal", "BaseTrapSuccessChance"),
        ]),
        ("Most animals also name a tool and a preferred bait that adds a bonus, and each has a chance of a rare "
         "species.", [
            ("says", "HuntingAnimal:WildChicken", "Tool", {"equals": "MelvorBase:TrackingStick"}),
            ("says", "HuntingAnimal:WildChicken", "PreferredBait", {"equals": "MelvorBase:SeedBait"}),
            ("says", "HuntingAnimal:WildChicken", "BaitModifierTemplate", {"contains": "PercentTrappingInterval"}),
            ("states", "type:HuntingAnimal", "BaseRareSpeciesChance"),
            ("says", "HuntingAnimal:WildChicken", "RareSpecies", {"contains": "MelvorBase:GoldenChicken"}),
        ]),
        ("Surveying gives a chance of [survey findings](Item:SmallSurveyFindings), which open for [](Item:RawMeat), "
         "[](Item:Bone) and [herb seeds](category:use-seeds-herbs).", [
            ("states", "type:HuntingAnimal", "SurveyingProducts"),
            ("gives", "Item:SmallSurveyFindings", "Item:RawMeat"),
            ("gives", "Item:SmallSurveyFindings", "Item:Bone"),
            ("gives", "Item:SmallSurveyFindings", "Item:PenrilHerbSeed"),
        ]),
        ("Animals logged to the journal give journal XP, and 24 journal levels give bonuses such as more trapping "
         "success.", [
            ("states", "type:HuntingAnimal", "BaseJournalTrappingExperience"),
            ("count", "type:HuntingJournalBonus", 24),
            ("states", "type:HuntingJournalBonus", "UnlockLevel"),
            ("bonus", "skill:Hunting", {"stat": "FlatTrappingSuccessChance", "source": "type:HuntingJournalBonus"}),
        ]),
        ("Traps and bait are used up when they are used, unless a preservation chance keeps them.", [("told", "owner-play")]),
    ],
}
