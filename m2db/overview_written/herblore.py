"""Herblore's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Herblore"

OVERVIEW = {
    "receives": [
        ("[](Item:EmptyVial) from [](skill:Crafting) and the [](skill:Shop) + [herbs](category:tier-herbs) from "
         "[](skill:Farming), for every [potion](category:potion-potions)", [
            ("takes_from", "skill:Herblore", "skill:Crafting", {"items": ["Item:EmptyVial"]}),
            ("takes_from", "skill:Herblore", "skill:Shop", {"items": ["Item:EmptyVial"]}),
            ("takes_from", "skill:Herblore", "skill:Farming", {"items": ["category:tier-herbs"]}),
            ("count", "skill:Herblore", 155),
            ("used_by", "Item:EmptyVial", "skill:Herblore", {"count": 155}),
            ("used_by", "category:tier-herbs", "skill:Herblore", {"count": 155}),
            ("together", ["Item:EmptyVial", "category:tier-herbs"], "category:potion-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:AttunedEssence) from [](skill:Mining), for P2 [skilling potions](category:tier-skilling-potions)", [
            ("takes_from", "skill:Herblore", "skill:Mining", {"items": ["Item:AttunedEssence"]}),
            ("used_for", "Item:AttunedEssence", "category:tier-skilling-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:GlowSpore) from [](skill:Fishing), for P2 "
         "[super skilling potions](category:tier-super-skilling-potions)", [
            ("takes_from", "skill:Herblore", "skill:Fishing", {"items": ["Item:GlowSpore"]}),
            ("used_for", "Item:GlowSpore", "category:tier-super-skilling-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:CrushedBone) from [](skill:Beastcrafting), for P2 [combat potions](category:tier-combat-potions)", [
            ("takes_from", "skill:Herblore", "skill:Beastcrafting", {"items": ["Item:CrushedBone"]}),
            ("used_for", "Item:CrushedBone", "category:tier-combat-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:BloodEssence) from the [](skill:Shop), for P2 "
         "[super combat potions](category:tier-super-combat-potions)", [
            ("takes_from", "skill:Herblore", "skill:Shop", {"items": ["Item:BloodEssence"]}),
            ("used_for", "Item:BloodEssence", "category:tier-super-combat-potions", {"by": "skill:Herblore"}),
        ]),
    ],
    "feeds": [
        ("[Skilling](category:tier-skilling-potions) and [super skilling potions](category:tier-super-skilling-potions) "
         "to the toolbelts of skills such as [](skill:Woodcutting) and [](skill:Farming)", [
            ("makes", "skill:Herblore", ["category:tier-skilling-potions", "category:tier-super-skilling-potions"]),
            ("states", "category:tier-skilling-potions", "Capabilities.MelvorBase:Toolbelt.FitsInSlot"),
            ("states", "category:tier-super-skilling-potions", "Capabilities.MelvorBase:Toolbelt.FitsInSlot"),
            ("bonus", "skill:Woodcutting", {"source": "category:tier-skilling-potions"}),
            ("bonus", "skill:Farming", {"source": "category:tier-skilling-potions"}),
        ]),
        ("[Combat](category:tier-combat-potions) and [super combat potions](category:tier-super-combat-potions) to "
         "[](skill:Combat)", [
            ("makes", "skill:Herblore", ["category:tier-combat-potions", "category:tier-super-combat-potions"]),
            ("bonus", "skill:Combat", {"source": "category:tier-combat-potions"}),
            ("bonus", "skill:Combat", {"source": "category:tier-super-combat-potions"}),
        ]),
    ],
    "loops": [
        ("[](skill:Farming) → [herbs](category:tier-herbs) → [](skill:Herblore) → "
         "[skilling potions](category:tier-skilling-potions) → [](skill:Farming) bonuses", [
            ("takes_from", "skill:Herblore", "skill:Farming", {"items": ["category:tier-herbs"]}),
            ("used_for", "category:tier-herbs", "category:tier-skilling-potions", {"by": "skill:Herblore", "some": True}),
            ("bonus", "skill:Farming", {"source": "category:tier-skilling-potions"}),
        ]),
        ("[](skill:Smithing) → [](Item:MoltenGlass) → [](skill:Crafting) → [](Item:EmptyVial) → [](skill:Herblore)", [
            ("gives_to", "skill:Smithing", "skill:Crafting", {"items": ["Item:MoltenGlass"]}),
            ("used_for", "Item:MoltenGlass", "Item:EmptyVial", {"by": "skill:Crafting"}),
            ("takes_from", "skill:Herblore", "skill:Crafting", {"items": ["Item:EmptyVial"]}),
        ]),
        ("[](skill:Beastcrafting) → [](Item:CrushedBone) → [](skill:Herblore) → "
         "[combat potions](category:tier-combat-potions) → [](skill:Combat)", [
            ("takes_from", "skill:Herblore", "skill:Beastcrafting", {"items": ["Item:CrushedBone"]}),
            ("used_for", "Item:CrushedBone", "category:tier-combat-potions", {"by": "skill:Herblore"}),
            ("bonus", "skill:Combat", {"source": "category:tier-combat-potions"}),
        ]),
    ],
    "works": [
        ("Every potion takes a [](Item:EmptyVial) and a [herb](category:tier-herbs), plus items such as a "
         "[](Item:Stick) for a [](Item:WoodcuttingPotionP1A).", [
            ("used_by", "Item:EmptyVial", "skill:Herblore", {"count": 155}),
            ("used_by", "category:tier-herbs", "skill:Herblore", {"count": 155}),
            ("used_by", "Item:Stick", "HerbloreRecipe:WoodcuttingPotionP1A"),
        ]),
        ("P2 potions such as [](Item:WoodcuttingPotionP2A) open after 1,000 of the P1 potion are made, and add one "
         "more ingredient by kind of potion: [](Item:AttunedEssence), [](Item:GlowSpore), [](Item:CrushedBone) or "
         "[](Item:BloodEssence).", [
            ("requires", "HerbloreRecipe:WoodcuttingPotionP2A", "Item:WoodcuttingPotionP1A"),
            ("says", "HerbloreRecipe:WoodcuttingPotionP2A", "Requirements", {"contains": '"Value": 1000'}),
            ("used_for", "Item:AttunedEssence", "category:tier-skilling-potions", {"by": "skill:Herblore"}),
            ("used_for", "Item:GlowSpore", "category:tier-super-skilling-potions", {"by": "skill:Herblore"}),
            ("used_for", "Item:CrushedBone", "category:tier-combat-potions", {"by": "skill:Herblore"}),
            ("used_for", "Item:BloodEssence", "category:tier-super-combat-potions", {"by": "skill:Herblore"}),
        ]),
        ("Each recipe states four intervals, for preparing, heating, stirring and bottling, and the shop's "
         "[Herblore upgrades](ShopCategory:HerbloreUpgrades) give bonuses such as a shorter heating interval.", [
            ("states", "skill:Herblore", "BasePreparingInterval"),
            ("states", "skill:Herblore", "BaseHeatingInterval"),
            ("states", "skill:Herblore", "BaseStirringInterval"),
            ("states", "skill:Herblore", "BaseBottlingInterval"),
            ("bonus", "skill:Herblore", {"stat": "PercentHeatingInterval", "source": "ShopCategory:HerbloreUpgrades"}),
        ]),
        ("A potion goes in a skill's toolbelt, gives that skill a bonus and is used up as the skill works; "
         "[super potions](category:tier-super-skilling-potions) need the [](ShopPurchase:SuperPotionResearch) "
         "first.", [
            ("states", "category:tier-skilling-potions", "Capabilities.MelvorBase:Toolbelt.FitsInSlot"),
            ("states", "category:tier-skilling-potions", "Capabilities.MelvorBase:Toolbelt.ConsumesOn"),
            ("bonus", "skill:Woodcutting", {"source": "category:tier-skilling-potions"}),
            ("requires", "HerbloreRecipe:SuperWoodcuttingPotionP1A", "ShopPurchase:SuperPotionResearch"),
        ]),
        ("One potion is used up for each action of its skill.", [("told", "owner-play")]),
    ],
}
