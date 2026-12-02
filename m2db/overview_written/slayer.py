"""Slayer's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Slayer"

OVERVIEW = {
    "receives": [
        ("[Beast gear](category:kind-beast-gear) from [](skill:Beastcrafting)", [
            ("makes", "skill:Beastcrafting", "category:kind-beast-gear"),
            ("level_gated", "category:kind-beast-gear", "skill:Slayer", {"some": True, "count": 65}),
        ]),
        ("[Slayer ammo](category:tier-slayer-ammo) from the [](skill:Shop), such as [](Item:BoneArrow)", [
            ("level_gated", "category:tier-slayer-ammo", "skill:Slayer", {"count": 7}),
            ("gives", "ShopPurchase:BoneAmmoSupply", "Item:BoneArrow"),
            ("gives", "ShopPurchase:DragonBoneAmmoSupply", "Item:DragonBoneArrow"),
        ]),
    ],
    "feeds": [
        ("[](Currency:SlayerCoins) from the tasks of 10 [Slayer masters](type:SlayerMaster), such as [](SlayerMaster:Kuren)", [
            ("count", "type:SlayerMaster", 10),
            ("states", "type:SlayerMaster", "RewardCurrency", {"equals": "MelvorBase:SlayerCoins"}),
        ]),
        ("[Slayer zone](CombatAreaCategory:SlayerZones) drops to [](skill:Beastcrafting), such as "
         "[](Item:SmallRedDragonscale)", [
            ("says", "CombatArea:DragonsPass", "Category", {"equals": "MelvorBase:SlayerZones"}),
            ("says", "CombatArea:DragonsPass", "Enemies", {"contains": "MelvorBase:RedDragon"}),
            ("gives", "Enemy:RedDragon", "Item:SmallRedDragonscale"),
            ("used_by", "Item:SmallRedDragonscale", "skill:Beastcrafting"),
        ]),
    ],
    "unlocks": [
        ("[Slayer zones](CombatAreaCategory:SlayerZones) in [](skill:Combat), 13 of the 14 from Slayer level 15 to 95", [
            ("count", "CombatAreaCategory:SlayerZones", 14),
            ("level_gated", "CombatAreaCategory:SlayerZones", "skill:Slayer",
             {"some": True, "count": 13, "low": 15, "high": 95}),
        ]),
        ("[Slayer](ShopCategory:Slayer) purchases in the [](skill:Shop), from Slayer level 15 to 75", [
            ("level_gated", "ShopCategory:Slayer", "skill:Slayer", {"some": True, "count": 9, "low": 15, "high": 75}),
        ]),
        ("[](AstrologyConstellation:Tellus) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Tellus", "skill:Slayer", {"some": True, "count": 3}),
        ]),
    ],
    "loops": [
        ("[](skill:Slayer) tasks → [](Currency:SlayerCoins) → [Slayer permits](ShopSubcategory:SlayerPermits) → "
         "[Slayer zones](CombatAreaCategory:SlayerZones)", [
            ("states", "type:SlayerMaster", "RewardCurrency", {"equals": "MelvorBase:SlayerCoins"}),
            ("currency", "ShopSubcategory:SlayerPermits", "Currency:SlayerCoins", {"count": 3}),
            ("requires", "CombatArea:ToxicBog", "ShopPurchase:CopperSlayerPermit"),
            ("requires", "CombatArea:DesertPlains", "ShopPurchase:SilverSlayerPermit"),
            ("requires", "CombatArea:Bloodlands", "ShopPurchase:GoldSlayerPermit"),
        ]),
        ("[Slayer zones](CombatAreaCategory:SlayerZones) → [](Item:SmallRedDragonscale) → [](skill:Beastcrafting) → "
         "[beast gear](category:kind-beast-gear) → [](skill:Slayer)", [
            ("says", "CombatArea:DragonsPass", "Category", {"equals": "MelvorBase:SlayerZones"}),
            ("gives", "Enemy:RedDragon", "Item:SmallRedDragonscale"),
            ("used_for", "Item:SmallRedDragonscale", "category:kind-beast-gear", {"by": "skill:Beastcrafting"}),
            ("level_gated", "category:kind-beast-gear", "skill:Slayer", {"some": True}),
        ]),
    ],
    "works": [
        ("Each of the 10 [Slayer masters](type:SlayerMaster) sets tasks in its own combat areas and pays [](Currency:SlayerCoins) as "
         "the reward.", [
            ("count", "type:SlayerMaster", 10),
            ("states", "type:SlayerMaster", "Areas"),
            ("states", "type:SlayerMaster", "BaseTaskLength"),
            ("states", "type:SlayerMaster", "RewardCurrency", {"equals": "MelvorBase:SlayerCoins"}),
        ]),
        ("Masters unlock from Slayer level 10 to 95, and rerolling or blocking a task costs Slayer Coins.", [
            ("level_gated", "type:SlayerMaster", "skill:Slayer", {"some": True, "count": 9, "low": 10, "high": 95}),
            ("states", "type:SlayerMaster", "RerollCost.Currency", {"equals": "MelvorBase:SlayerCoins"}),
            ("states", "type:SlayerMaster", "BlockCost.Currency", {"equals": "MelvorBase:SlayerCoins"}),
        ]),
        ("Every Slayer zone has an area effect, and Shop purchases paid in Slayer Coins turn it off in 13 of the "
         "14 zones.", [
            ("count", "CombatAreaCategory:SlayerZones", 14),
            ("states", "CombatAreaCategory:SlayerZones", "Effect"),
            ("count", "ShopSubcategory:SlayerAreaRemoval", 13),
            ("states", "ShopSubcategory:SlayerAreaRemoval", "Provides.Bonuses.Component",
             {"contains": "DisableAreaEffect"}),
            ("currency", "ShopSubcategory:SlayerAreaRemoval", "Currency:SlayerCoins", {"count": 13}),
        ]),
        ("Slayer XP comes from fighting the monsters of a Slayer master's task.", [("told", "owner-play")]),
    ],
}
