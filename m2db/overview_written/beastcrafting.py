"""Beastcrafting's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Beastcrafting"

OVERVIEW = {
    "receives": [
        ("[Hunting products](category:kind-hunting-products) from [](skill:Hunting) + "
         "[string](category:made-string-fibres) from [](skill:Crafting), for [beast gear](category:kind-beast-gear)", [
            ("together", ["category:kind-hunting-products", "category:made-string-fibres"], "category:kind-beast-gear",
             {"by": "skill:Beastcrafting"}),
            ("takes_from", "skill:Beastcrafting", "skill:Hunting",
             {"items": ["Item:BlackFang", "Item:WildebeastHorn", "Item:SpectreEctoplasm"]}),
            ("used_by", "category:kind-hunting-products", "skill:Beastcrafting", {"some": True}),
            ("used_for", "category:kind-hunting-products", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
        ]),
        ("[Leather](category:tier-leather-tanning) from [](skill:Crafting)", [
            ("takes_from", "skill:Beastcrafting", "skill:Crafting",
             {"items": ["Item:ReinforcedString", "Item:FortifiedString", "Item:Leather"]}),
            ("used_by", "category:made-string-fibres", "skill:Beastcrafting", {"some": True}),
            ("used_by", "category:tier-leather-tanning", "skill:Beastcrafting", {"some": True}),
        ]),
        ("[Hunting products](category:kind-hunting-products) from [](skill:Hunting) + [bars](category:made-bars) from "
         "[](skill:Smithing), for [beast weapons](RecipeCategory:BeastWeapons)", [
            ("together", ["category:kind-hunting-products", "category:made-bars"], None,
             {"by": "RecipeCategory:BeastWeapons"}),
            ("takes_from", "skill:Beastcrafting", "skill:Smithing", {"items": ["Item:SilverBar", "Item:DragoniteBar"]}),
            ("used_by", "category:made-bars", "skill:Beastcrafting", {"some": True}),
        ]),
        ("[Hunting products](category:kind-hunting-products) from [](skill:Hunting) + "
         "[runes](category:tier-standard-runes) from [](skill:Runecrafting), for [beast gear](category:kind-beast-gear) "
         "such as the [](Item:BlackDragonStaff)", [
            ("together", ["category:kind-hunting-products", "category:tier-standard-runes"], "category:kind-beast-gear",
             {"by": "skill:Beastcrafting"}),
            ("takes_from", "skill:Beastcrafting", "skill:Runecrafting", {"items": ["Item:EarthRune", "Item:BloodRune"]}),
            ("used_for", "category:tier-standard-runes", "Item:BlackDragonStaff", {"by": "skill:Beastcrafting", "some": True}),
        ]),
    ],
    "feeds": [
        ("[Beast gear](category:kind-beast-gear) to [](skill:Combat)", [
            ("makes", "skill:Beastcrafting", "category:kind-beast-gear"),
            ("states", "category:kind-beast-gear", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[Hunting gear](category:tier-hunting-gear) and [accessories](category:tier-hunting-accessory) to "
         "[](skill:Hunting)", [
            ("makes", "skill:Beastcrafting", ["category:tier-hunting-gear", "category:tier-hunting-accessory"]),
            ("bonus", "skill:Hunting", {"source": "category:tier-hunting-gear"}),
            ("bonus", "skill:Hunting", {"source": "category:tier-hunting-accessory"}),
        ]),
        ("[Beast consumables](category:tier-beast-consumables) to the toolbelts of skills such as [](skill:Crafting), "
         "[](skill:Mining) and [](skill:Cooking)", [
            ("makes", "skill:Beastcrafting", ["Item:ElkAntlerChisel", "Item:ThornbackSpikedNails", "Item:RabbitOvenMitts"]),
            ("states", "category:tier-beast-consumables", "Capabilities.MelvorBase:Toolbelt.FitsInSlot"),
            ("bonus", "skill:Crafting", {"source": "category:tier-beast-consumables"}),
            ("bonus", "skill:Mining", {"source": "category:tier-beast-consumables"}),
            ("bonus", "skill:Cooking", {"source": "category:tier-beast-consumables"}),
        ]),
        ("[](Item:CrushedBone) to [](skill:Herblore) for [combat potions](category:tier-combat-potions)", [
            ("gives_to", "skill:Beastcrafting", "skill:Herblore", {"items": ["Item:CrushedBone"]}),
            ("used_for", "Item:CrushedBone", "category:tier-combat-potions", {"by": "skill:Herblore"}),
        ]),
    ],
    "unlocks": [
        ("[](MagicSpell:BlackFlameblast) and [](MagicSpell:LightningShock) in [](skill:Combat), through the "
         "[](Item:BlackDragonStaff) and [](Item:StormElementalStaff)", [
            ("requires", "MagicSpell:BlackFlameblast", "Item:BlackDragonStaff"),
            ("requires", "MagicSpell:LightningShock", "Item:StormElementalStaff"),
            ("makes", "skill:Beastcrafting", ["Item:BlackDragonStaff", "Item:StormElementalStaff"]),
        ]),
        ("[](HuntingAnimal:StonehopperWhelp) in [](skill:Hunting), through the [](Item:StonehopperGloves)", [
            ("requires", "HuntingAnimal:StonehopperWhelp", "Item:StonehopperGloves"),
            ("makes", "skill:Beastcrafting", "Item:StonehopperGloves"),
        ]),
    ],
    "loops": [
        ("[](skill:Crafting) → [traps](category:tier-hunting-traps) → [](skill:Hunting) → "
         "[hunting products](category:kind-hunting-products) → [](skill:Beastcrafting) → "
         "[beast gear](category:kind-beast-gear) → [](skill:Combat)", [
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("states", "type:HuntingAnimal", "TrapType"),
            ("takes_from", "skill:Beastcrafting", "skill:Hunting", {"items": ["Item:BlackFang"]}),
            ("used_for", "Item:BlackFang", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
            ("states", "category:kind-beast-gear", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[](skill:Beastcrafting) → [hunting gear](category:tier-hunting-gear) → [](skill:Hunting) → "
         "[hunting products](category:kind-hunting-products) → [](skill:Beastcrafting)", [
            ("bonus", "skill:Hunting", {"source": "category:tier-hunting-gear"}),
            ("used_for", "Item:RabbitFur", "category:tier-hunting-gear", {"by": "skill:Beastcrafting"}),
            ("takes_from", "skill:Beastcrafting", "skill:Hunting", {"items": ["Item:RabbitFur"]}),
        ]),
        ("[](skill:Beastcrafting) → [](Item:CrushedBone) → [](skill:Herblore) → "
         "[combat potions](category:tier-combat-potions) → [](skill:Combat)", [
            ("gives_to", "skill:Beastcrafting", "skill:Herblore", {"items": ["Item:CrushedBone"]}),
            ("used_for", "Item:CrushedBone", "category:tier-combat-potions", {"by": "skill:Herblore"}),
            ("bonus", "skill:Combat", {"source": "category:tier-combat-potions"}),
        ]),
    ],
    "works": [
        ("Beastcrafting works [hunting products](category:kind-hunting-products), with [string](category:made-string-fibres) "
         "and [leather](category:tier-leather-tanning) from [](skill:Crafting) and [bars](category:made-bars) from "
         "[](skill:Smithing), into [beast gear](category:kind-beast-gear), [hunting gear](category:tier-hunting-gear) "
         "and toolbelt items for other skills.", [
            ("used_for", "Item:BlackFang", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
            ("used_for", "Item:ReinforcedString", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
            ("used_for", "Item:DragoniteBar", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
            ("makes", "skill:Beastcrafting", ["category:tier-hunting-gear", "Item:ElkAntlerChisel"]),
        ]),
        ("[Crushed Bones](RecipeCategory:CrushedBones) recipes grind [](Item:Bone), [](Item:BigBone), "
         "[](Item:LargeBone) and [](Item:DragonBone) into [](Item:CrushedBone) for [](skill:Herblore).", [
            ("used_by", ["Item:Bone", "Item:BigBone", "Item:LargeBone", "Item:DragonBone"],
             "RecipeCategory:CrushedBones"),
            ("gives", "RecipeCategory:CrushedBones", "Item:CrushedBone", {"count": 4}),
            ("used_by", "Item:CrushedBone", "skill:Herblore"),
        ]),
        ("[](AstralOfferingsRewardMode:AstralOfferings), opened by a major node of "
         "[](AstrologyConstellation:Ceedyr), works on items from the [Beast Weapons](RecipeCategory:BeastWeapons) and "
         "[Beast Armour](RecipeCategory:BeastArmour) categories and gives gifts such as the "
         "[](Item:SimpleGiftOfCeedyr), which hold [beast consumables](category:tier-beast-consumables).", [
            ("requires", "AstralOfferingsRewardMode:AstralOfferings", "AstrologyNode:CeedyrMajor4"),
            ("says", "AstralOfferingsRewardMode:AstralOfferings", "AllowedCategories",
             {"equals": ["MelvorBase:BeastWeapons", "MelvorBase:BeastArmour"]}),
            ("gives", "AstralOfferingsRewardMode:AstralOfferings", "Item:SimpleGiftOfCeedyr"),
            ("gives", "Item:SimpleGiftOfCeedyr", "Item:BoneCasing"),
        ]),
        ("Each recipe states a number of steps, from 1 to 50, and the shop's "
         "[Beastcrafting upgrades](ShopCategory:BeastcraftingUpgrades) give chances to skip a step, keep the inputs or "
         "double the output.", [
            ("states", "skill:Beastcrafting", "Steps", {"low": 1, "high": 50}),
            ("bonus", "skill:Beastcrafting", {"stat": "SkipStepChance", "source": "ShopCategory:BeastcraftingUpgrades"}),
            ("bonus", "skill:Beastcrafting",
             {"stat": "PreservationChance", "source": "ShopCategory:BeastcraftingUpgrades"}),
            ("bonus", "skill:Beastcrafting", {"stat": "DoublingChance", "source": "ShopCategory:BeastcraftingUpgrades"}),
        ]),
    ],
}
