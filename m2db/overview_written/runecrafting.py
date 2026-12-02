"""Runecrafting's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Runecrafting"

OVERVIEW = {
    "receives": [
        ("[](Item:RuneEssence), [](Item:PureEssence) and [](Item:Stardust) from [](skill:Mining), for "
         "[runes](category:tier-standard-runes)", [
            ("takes_from", "skill:Runecrafting", "skill:Mining",
             {"items": ["Item:RuneEssence", "Item:PureEssence", "Item:Stardust"]}),
            ("used_for", ["Item:RuneEssence", "Item:PureEssence", "Item:Stardust"], "category:tier-standard-runes",
             {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:UnpoweredOrb) from [](skill:Crafting) + [runes](category:tier-standard-runes), for "
         "[staves and wands](category:tier-staves-wands)", [
            ("takes_from", "skill:Runecrafting", "skill:Crafting", {"items": ["Item:UnpoweredOrb"]}),
            ("together", ["Item:UnpoweredOrb", "category:tier-standard-runes"], "category:tier-staves-wands",
             {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:NightreedBraid) from [](skill:Crafting), for [Nightreed gear](category:tier-nightreed-wizard-gear)", [
            ("takes_from", "skill:Runecrafting", "skill:Crafting", {"items": ["Item:NightreedBraid"]}),
            ("used_for", "Item:NightreedBraid", "category:tier-nightreed-wizard-gear", {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:Wool) and [](Item:Silk) from [](skill:Ranching) + [runes](category:tier-standard-runes), for "
         "[basic](category:tier-basic-magic-gear) and [intermediate wizard gear](category:tier-intermediate-wizard-gear)", [
            ("together", ["Item:Wool", "category:tier-standard-runes"], "category:tier-basic-magic-gear",
             {"by": "skill:Runecrafting"}),
            ("together", ["Item:Silk", "category:tier-standard-runes"], "category:tier-intermediate-wizard-gear",
             {"by": "skill:Runecrafting"}),
            ("takes_from", "skill:Runecrafting", "skill:Ranching", {"items": ["Item:Wool", "Item:Silk"]}),
            ("used_for", "Item:Wool", "category:tier-basic-magic-gear", {"by": "skill:Runecrafting"}),
            ("used_for", "Item:Silk", "category:tier-intermediate-wizard-gear", {"by": "skill:Runecrafting"}),
        ]),
        ("[](Item:MeteoriteRod) and [](Item:RefinedMeteoriteRod) from [](skill:Smithing), for "
         "[meteorite sceptres](RecipeSubcategory:RunecraftingMeteoriteWeapons)", [
            ("takes_from", "skill:Runecrafting", "skill:Smithing",
             {"items": ["Item:MeteoriteRod", "Item:RefinedMeteoriteRod"]}),
            ("used_by", ["Item:MeteoriteRod", "Item:RefinedMeteoriteRod"],
             "RecipeSubcategory:RunecraftingMeteoriteWeapons"),
        ]),
    ],
    "feeds": [
        ("[Runes](category:tier-standard-runes) to [](skill:Combat) for [spells](type:MagicSpell) such as [](MagicSpell:StarBlast) / "
         "to [](skill:Beastcrafting) for [beast gear](category:kind-beast-gear) / to [](skill:Herblore) for "
         "[potions](category:potion-potions)", [
            ("used_for", "category:tier-standard-runes", "category:kind-beast-gear",
             {"by": "skill:Beastcrafting", "some": True}),
            ("used_for", "category:tier-standard-runes", "category:potion-potions", {"by": "skill:Herblore", "some": True}),
            ("makes", "skill:Runecrafting", "category:tier-standard-runes"),
            ("used_by", "category:tier-standard-runes", "type:MagicSpell", {"some": True}),
            ("used_by", ["Item:AirRune", "Item:AstralRune"], "MagicSpell:StarBlast"),
        ]),
        ("[Staves and wands](category:tier-staves-wands), [basic](category:tier-basic-magic-gear), "
         "[intermediate](category:tier-intermediate-wizard-gear) and "
         "[advanced wizard gear](category:tier-advanced-wizard-gear) to [](skill:Combat)", [
            ("used_for", "Item:UnpoweredOrb", "category:tier-staves-wands", {"by": "skill:Runecrafting"}),
            ("used_for", "category:tier-standard-runes", "category:tier-advanced-wizard-gear",
             {"by": "skill:Runecrafting", "some": True}),
            ("states", "category:tier-staves-wands", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:tier-basic-magic-gear", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:tier-intermediate-wizard-gear", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:tier-advanced-wizard-gear", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
    ],
    "unlocks": [
        ("Spells such as [](MagicSpell:StarBlast) and [](MagicSpell:Nova) in [](skill:Combat), through meteorite "
         "sceptres such as [](Item:MeteoriteAirSceptre)", [
            ("requires", "MagicSpell:StarBlast", "Item:MeteoriteAirSceptre"),
            ("requires", "MagicSpell:Nova", "Item:MeteoriteFireSceptre"),
            ("makes", "skill:Runecrafting", ["Item:MeteoriteAirSceptre", "Item:MeteoriteFireSceptre"]),
        ]),
        ("[](ThievingLocation:MageTower) in [](skill:Thieving), through the [](Item:FireWizardHat) and "
         "[](Item:FireWizardRobes)", [
            ("requires", "ThievingLocation:MageTower", "Item:FireWizardHat"),
            ("requires", "ThievingLocation:MageTower", "Item:FireWizardRobes"),
            ("makes", "skill:Runecrafting", ["Item:FireWizardHat", "Item:FireWizardRobes"]),
        ]),
    ],
    "loops": [
        ("[](skill:Mining) → [](Item:RuneEssence) → [](skill:Runecrafting) → [runes](category:tier-standard-runes) → "
         "[](skill:Combat)", [
            ("takes_from", "skill:Runecrafting", "skill:Mining", {"items": ["Item:RuneEssence"]}),
            ("used_for", "Item:RuneEssence", "category:tier-standard-runes", {"by": "skill:Runecrafting"}),
            ("used_by", "category:tier-standard-runes", "type:MagicSpell", {"some": True}),
        ]),
        ("[](skill:Ranching) → [](Item:Silk) → [](skill:Runecrafting) → "
         "[intermediate wizard gear](category:tier-intermediate-wizard-gear) → [](skill:Combat)", [
            ("takes_from", "skill:Runecrafting", "skill:Ranching", {"items": ["Item:Silk"]}),
            ("used_for", "Item:Silk", "category:tier-intermediate-wizard-gear", {"by": "skill:Runecrafting"}),
            ("states", "category:tier-intermediate-wizard-gear", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[](skill:Crafting) → [](Item:UnpoweredOrb) → [](skill:Runecrafting) → "
         "[staves and wands](category:tier-staves-wands) → [](skill:Combat)", [
            ("gives_to", "skill:Crafting", "skill:Runecrafting", {"items": ["Item:UnpoweredOrb"]}),
            ("used_for", "Item:UnpoweredOrb", "category:tier-staves-wands", {"by": "skill:Runecrafting"}),
            ("states", "category:tier-staves-wands", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
    ],
    "works": [
        ("Runecrafting turns [](Item:RuneEssence) and [](Item:PureEssence) into [runes](category:tier-standard-runes), "
         "then spends runes on its own [staves and wands](category:tier-staves-wands) and "
         "[wizard gear](category:tier-basic-magic-gear).", [
            ("used_for", ["Item:RuneEssence", "Item:PureEssence"], "category:tier-standard-runes",
             {"by": "skill:Runecrafting"}),
            ("used_by", "Item:AirRune", "RecipeCategory:StavesWands"),
            ("used_by", "Item:AirRune", "RecipeCategory:BasicMagicGear"),
        ]),
        ("Rune packs such as the [](ArtisanRecipe:DustRunePack) spend one [](Item:PureEssence) for a 75% chance at "
         "each of two [elemental runes](category:made-elemental-runes).", [
            ("used_by", "Item:PureEssence", "ArtisanRecipe:DustRunePack"),
            ("gives", "ArtisanRecipe:DustRunePack", "Item:AirRune", {"chance": 0.75}),
            ("gives", "ArtisanRecipe:DustRunePack", "Item:EarthRune", {"chance": 0.75}),
        ]),
        ("Each recipe states a number of steps, from 1 to 16, and the shop's "
         "[Runecrafting upgrades](ShopCategory:RunecraftingUpgrades) give chances to skip a step, keep the inputs or "
         "double the output, and a larger base quantity per action.", [
            ("states", "skill:Runecrafting", "Steps", {"low": 1, "high": 16}),
            ("bonus", "skill:Runecrafting", {"stat": "SkipStepChance", "source": "ShopCategory:RunecraftingUpgrades"}),
            ("bonus", "skill:Runecrafting",
             {"stat": "PreservationChance", "source": "ShopCategory:RunecraftingUpgrades"}),
            ("bonus", "skill:Runecrafting", {"stat": "DoublingChance", "source": "ShopCategory:RunecraftingUpgrades"}),
            ("bonus", "skill:Runecrafting",
             {"stat": "FlatProductQuantity", "source": "ShopCategory:RunecraftingUpgrades"}),
        ]),
    ],
}
