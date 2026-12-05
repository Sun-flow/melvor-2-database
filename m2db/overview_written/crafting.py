"""Crafting's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Crafting"

OVERVIEW = {
    "receives": [
        ("[Hides](category:kind-hides) from [](skill:Ranching), [](skill:Hunting) and [](skill:Combat), for "
         "[leather](category:tier-leather-tanning)", [
            ("takes_from", "skill:Crafting", "skill:Ranching", {"items": ["Item:Cowhide", "Item:GreenDragonhide"]}),
            ("takes_from", "skill:Crafting", "skill:Hunting", {"items": ["Item:Cowhide", "Item:ToragHide"]}),
            ("takes_from", "skill:Crafting", "skill:Combat", {"items": ["Item:SandWurmHide"]}),
            ("used_for", "category:kind-hides", "category:tier-leather-tanning", {"by": "skill:Crafting"}),
        ]),
        ("[Uncut gems](category:kind-uncut-gems) from [](skill:Mining), for [cut gems](category:made-gems)", [
            ("takes_from", "skill:Crafting", "skill:Mining", {"items": ["category:kind-uncut-gems"]}),
            ("used_for", "category:kind-uncut-gems", "category:made-gems", {"by": "skill:Crafting"}),
        ]),
        ("[](Item:SilverBar) and [](Item:GoldBar) from [](skill:Smithing) + [cut gems](category:made-gems), for "
         "[rings](category:tier-rings) and [amulets](category:tier-amulets)", [
            ("takes_from", "skill:Crafting", "skill:Smithing", {"items": ["Item:SilverBar", "Item:GoldBar"]}),
            ("together", [["Item:SilverBar", "Item:GoldBar"], "category:made-gems"], "category:tier-rings",
             {"by": "skill:Crafting"}),
            ("together", [["Item:SilverBar", "Item:GoldBar"], "category:made-gems"], "category:tier-amulets",
             {"by": "skill:Crafting"}),
        ]),
        ("[](Item:Stardust) from [](skill:Mining) + [](Item:SilverBar) and [](Item:GoldBar) + "
         "[cut gems](category:made-gems), for [astral jewellery](category:tier-astral-jewellery)", [
            ("takes_from", "skill:Crafting", "skill:Mining", {"items": ["Item:Stardust"]}),
            ("together", ["Item:Stardust", ["Item:SilverBar", "Item:GoldBar"], "category:made-gems"],
             "category:tier-astral-jewellery", {"by": "skill:Crafting"}),
        ]),
        ("[](Item:MoltenGlass) from [](skill:Smithing), also [](skill:Firemaking), for "
         "[glass items](category:made-glass-items)", [
            ("takes_from", "skill:Crafting", "skill:Smithing", {"items": ["Item:MoltenGlass"]}),
            ("takes_from", "skill:Crafting", "skill:Firemaking", {"items": ["Item:MoltenGlass"]}),
            ("used_for", "Item:MoltenGlass", "category:made-glass-items", {"by": "skill:Crafting"}),
        ]),
        ("[](Item:Stick) and [](Item:Flax) from [](skill:Woodcutting), for [traps](category:tier-hunting-traps) and "
         "[string](category:made-string-fibres)", [
            ("takes_from", "skill:Crafting", "skill:Woodcutting", {"items": ["Item:Stick", "Item:Flax"]}),
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("used_for", "Item:Flax", "category:made-string-fibres", {"by": "skill:Crafting"}),
        ]),
    ],
    "feeds": [
        ("[Leather armour](category:tier-leather-armour), [rings](category:tier-rings) and "
         "[amulets](category:tier-amulets) to [](skill:Combat)", [
            ("used_for", "Item:Leather", "category:tier-leather-armour", {"by": "skill:Crafting"}),
            ("used_for", "Item:GoldBar", ["category:tier-rings", "category:tier-amulets"], {"by": "skill:Crafting"}),
            ("states", "category:tier-leather-armour", "Capabilities.MelvorBase:Equipment"),
            ("states", "category:tier-rings", "Capabilities.MelvorBase:Equipment"),
            ("states", "category:tier-amulets", "Capabilities.MelvorBase:Equipment"),
        ]),
        ("[Hunting traps](category:tier-hunting-traps) to [](skill:Hunting)", [
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("states", "category:tier-hunting-traps", "Capabilities.MelvorBase:HuntingTrap.TrapType"),
            ("states", "type:HuntingAnimal", "TrapType"),
        ]),
        ("[String](category:made-string-fibres) and [leather](category:tier-leather-tanning) to "
         "[](skill:Beastcrafting) for [beast gear](category:kind-beast-gear)", [
            ("gives_to", "skill:Crafting", "skill:Beastcrafting", {"items": ["Item:ReinforcedString", "Item:Leather"]}),
            ("used_for", "category:made-string-fibres", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
            ("used_for", "category:tier-leather-tanning", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
        ]),
        ("[](Item:Bowstring) to [](skill:Fletching) for [bows](category:tier-bows) and "
         "[crossbows](category:tier-crossbows)", [
            ("gives_to", "skill:Crafting", "skill:Fletching", {"items": ["Item:Bowstring"]}),
            ("used_for", "Item:Bowstring", "category:tier-bows", {"by": "skill:Fletching"}),
            ("used_for", "Item:Bowstring", "category:tier-crossbows", {"by": "skill:Fletching"}),
        ]),
        ("[](Item:EmptyVial) to [](skill:Herblore) for [potions](category:potion-potions)", [
            ("gives_to", "skill:Crafting", "skill:Herblore", {"items": ["Item:EmptyVial"]}),
            ("used_for", "Item:EmptyVial", "category:potion-potions", {"by": "skill:Herblore"}),
        ]),
        ("[](Item:UnpoweredOrb) to [](skill:Runecrafting) for [staves and wands](category:tier-staves-wands)", [
            ("gives_to", "skill:Crafting", "skill:Runecrafting", {"items": ["Item:UnpoweredOrb"]}),
            ("used_for", "Item:UnpoweredOrb", "category:tier-staves-wands", {"by": "skill:Runecrafting"}),
        ]),
    ],
    "unlocks": [
        ("[](skill:Hunting) itself, which opens once 5 [Basic Snares](Item:BasicSnare) have been crafted", [
            ("requires", "SkillNavigationOption:Hunting", "Item:BasicSnare"),
            ("says", "SkillNavigationOption:Hunting", "Requirements", {"contains": '"Value": 5'}),
            ("makes", "skill:Crafting", "Item:BasicSnare"),
        ]),
        ("[](MiningRecipe:Sulfur) and [](MiningRecipe:IcyDoorway) in [](skill:Mining), through quest gear such as "
         "[](Item:SulfurProtectionGloves) and [](Item:WarmHat)", [
            ("requires", "MiningRecipe:Sulfur", "Item:SulfurProtectionGloves"),
            ("requires", "MiningRecipe:IcyDoorway", "Item:WarmHat"),
            ("makes", "skill:Crafting", ["Item:SulfurProtectionGloves", "Item:WarmHat"]),
            ("says", "ArtisanRecipe:SulfurProtectionGloves", "Category", {"equals": "MelvorBase:Quests"}),
        ]),
        ("[](WoodcuttingRecipe:WarpedCacti) in [](skill:Woodcutting), through the [](Item:FilteredVial)", [
            ("requires", "WoodcuttingRecipe:WarpedCacti", "Item:FilteredVial"),
            ("makes", "skill:Crafting", "Item:FilteredVial"),
        ]),
        ("[](Dungeon:StonehopperCave) in [](skill:Combat), through the [](Item:GasMask)", [
            ("requires", "Dungeon:StonehopperCave", "Item:GasMask"),
            ("makes", "skill:Crafting", "Item:GasMask"),
        ]),
    ],
    "loops": [
        ("[](skill:Crafting) → [traps](category:tier-hunting-traps) → [](skill:Hunting) → [hides](category:kind-hides) → "
         "[](skill:Crafting)", [
            ("used_for", "Item:Stick", "category:tier-hunting-traps", {"by": "skill:Crafting"}),
            ("states", "type:HuntingAnimal", "TrapType"),
            ("takes_from", "skill:Crafting", "skill:Hunting", {"items": ["Item:ToragHide"]}),
            ("used_by", "category:kind-hides", "skill:Crafting"),
        ]),
        ("[](skill:Ranching) → [hides](category:kind-hides) → [](skill:Crafting) → [leather](category:tier-leather-tanning) → "
         "[leather armour](category:tier-leather-armour) and [beast gear](category:kind-beast-gear)", [
            ("takes_from", "skill:Crafting", "skill:Ranching", {"items": ["Item:Cowhide"]}),
            ("used_for", "category:kind-hides", "category:tier-leather-tanning", {"by": "skill:Crafting"}),
            ("used_for", "Item:Leather", "category:tier-leather-armour", {"by": "skill:Crafting"}),
            ("used_for", "Item:Leather", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
        ]),
        ("[](skill:Mining) → [uncut gems](category:kind-uncut-gems) → [](skill:Crafting) → [cut gems](category:made-gems) → "
         "[rings](category:tier-rings) and [amulets](category:tier-amulets)", [
            ("takes_from", "skill:Crafting", "skill:Mining", {"items": ["category:kind-uncut-gems"]}),
            ("used_for", "category:kind-uncut-gems", "category:made-gems", {"by": "skill:Crafting"}),
            ("used_for", "category:made-gems", "category:tier-rings", {"by": "skill:Crafting"}),
            ("used_for", "category:made-gems", "category:tier-amulets", {"by": "skill:Crafting"}),
        ]),
        ("[](skill:Smithing) → [](Item:MoltenGlass) → [](skill:Crafting) → [](Item:EmptyVial) → [](skill:Herblore)", [
            ("takes_from", "skill:Crafting", "skill:Smithing", {"items": ["Item:MoltenGlass"]}),
            ("used_for", "Item:MoltenGlass", "Item:EmptyVial", {"by": "skill:Crafting"}),
            ("used_by", "Item:EmptyVial", "skill:Herblore"),
        ]),
    ],
    "works": [
        ("Crafting tans [hides](category:kind-hides) into [leather](category:tier-leather-tanning) and works leather "
         "into [armour](category:tier-leather-armour).", [
            ("used_for", "category:kind-hides", "category:tier-leather-tanning", {"by": "skill:Crafting"}),
            ("used_by", ["Item:Leather", "Item:ElkLeather", "Item:CaribouLeather"], "skill:Crafting"),
            ("used_for", "Item:Leather", "category:tier-leather-armour", {"by": "skill:Crafting"}),
        ]),
        ("Its resource recipes make parts that other skills build with: [cut gems](category:made-gems), "
         "[glass items](category:made-glass-items) and [string](category:made-string-fibres).", [
            ("makes", "skill:Crafting", ["category:made-gems", "category:made-glass-items", "category:made-string-fibres"]),
            ("used_by", ["category:kind-uncut-gems", "Item:MoltenGlass", "Item:Flax"], "RecipeCategory:Resources"),
            ("gives_to", "skill:Crafting", "skill:Fletching", {"items": ["Item:Bowstring", "Item:Topaz"]}),
            ("gives_to", "skill:Crafting", "skill:Herblore", {"items": ["Item:EmptyVial"]}),
        ]),
        ("[Rings](category:tier-rings) and [amulets](category:tier-amulets) set a [cut gem](category:made-gems) in a "
         "[](Item:SilverBar) or [](Item:GoldBar), and [astral jewellery](category:tier-astral-jewellery) "
         "adds [](Item:Stardust) once a major node of [](AstrologyConstellation:Hyden) is unlocked; astral pieces go "
         "in a skill's toolbelt and give that skill a bonus.", [
            ("used_by", ["Item:SilverBar", "Item:GoldBar", "category:made-gems"], "RecipeCategory:Rings"),
            ("used_by", "Item:Stardust", "RecipeCategory:AstralJewellery"),
            ("requires", "RecipeCategory:AstralJewellery", "AstrologyNode:HydenMajor2"),
            ("states", "category:tier-astral-jewellery", "Capabilities.MelvorBase:Toolbelt.FitsInSlot"),
            ("bonus", "skill:Fletching", {"source": "Item:AstralGoldRubyRing"}),
        ]),
        ("Each recipe states a number of steps, from 1 to 50, and the shop's "
         "[Crafting upgrades](ShopCategory:CraftingUpgrades) give chances to skip a step, keep the inputs or double "
         "the output.", [
            ("states", "skill:Crafting", "Steps", {"low": 1, "high": 50}),
            ("bonus", "skill:Crafting", {"stat": "SkipStepChance", "source": "ShopCategory:CraftingUpgrades"}),
            ("bonus", "skill:Crafting", {"stat": "PreservationChance", "source": "ShopCategory:CraftingUpgrades"}),
            ("bonus", "skill:Crafting", {"stat": "DoublingChance", "source": "ShopCategory:CraftingUpgrades"}),
        ]),
    ],
}
