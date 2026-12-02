"""Hitpoints' overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Hitpoints"

OVERVIEW = {
    "receives": [
        ("[Food](category:use-food) from [](skill:Cooking), for healing", [
            ("makes", "skill:Cooking", "category:use-food"),
            ("states", "category:use-food", "Capabilities.MelvorBase:Food.BaseHealing"),
        ]),
        ("[Rings](category:slot-ring) and [amulets](category:slot-amulet) from [](skill:Crafting), such as "
         "[](Item:GoldRubyRing)", [
            ("makes", "skill:Crafting", ["Item:GoldRubyRing", "Item:GoldTopazAmulet"]),
            ("level_gated", ["Item:GoldRubyRing", "Item:GoldTopazAmulet"], "skill:Hitpoints"),
        ]),
        ("[Capes](category:slot-cape) from [](skill:Beastcrafting) and from monster drops in [](skill:Combat)", [
            ("level_gated", "category:slot-cape", "skill:Hitpoints", {"some": True, "count": 8}),
            ("makes", "skill:Beastcrafting", "Item:SnakeskinCape"),
            ("level_gated", "Item:SnakeskinCape", "skill:Hitpoints"),
            ("gives", "type:Enemy", "Item:DireWolfCloak"),
            ("level_gated", "Item:DireWolfCloak", "skill:Hitpoints"),
        ]),
    ],
    "feeds": [
        ("Maximum hitpoints for [](CombatStyle:Melee), [](CombatStyle:Ranged) and [](CombatStyle:Magic) in "
         "[](skill:Combat)", [
            ("count", "type:CombatStyle", 3),
            ("states", "type:CombatStyle", "MaxHitpointsLevel", {"equals": "MelvorBase:Hitpoints"}),
        ]),
    ],
    "unlocks": [
        ("[](ShopPurchase:AutoEat2) and [](ShopPurchase:AutoEat3) in the [](skill:Shop)", [
            ("level_gated", ["ShopPurchase:AutoEat2", "ShopPurchase:AutoEat3"], "skill:Hitpoints",
             {"low": 40, "high": 80}),
        ]),
        ("[](AstrologyConstellation:Vale) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Vale", "skill:Hitpoints", {"some": True, "count": 6}),
        ]),
    ],
    "loops": [
        ("Damage in [](skill:Combat) → [](skill:Hitpoints) XP → maximum hitpoints in [](skill:Combat)", [
            ("states", "type:AttackStance", "ExperienceGain", {"contains": "MelvorBase:Hitpoints"}),
            ("states", "type:CombatStyle", "MaxHitpointsLevel", {"equals": "MelvorBase:Hitpoints"}),
        ]),
    ],
    "works": [
        ("Every attack stance gives Hitpoints XP for damage dealt, 0.133 XP per point of damage.", [
            ("count", "type:AttackStance", 9),
            ("states", "type:AttackStance", "ExperienceGain",
             {"contains": '"MelvorBase:Hitpoints", "Component": "Experience"}, "ExperiencePerDamage": 0.133'}),
        ]),
        ("Hitpoints level sets maximum hitpoints in all three combat styles.", [
            ("count", "type:CombatStyle", 3),
            ("states", "type:CombatStyle", "MaxHitpointsLevel", {"equals": "MelvorBase:Hitpoints"}),
        ]),
        ("15 items need a Hitpoints level, from 15 to 85, all of them [rings](category:slot-ring), "
         "[amulets](category:slot-amulet) or [capes](category:slot-cape).", [
            ("level_gated", "type:Item", "skill:Hitpoints", {"some": True, "count": 15, "low": 15, "high": 85}),
            ("level_gated", ["category:slot-ring", "category:slot-amulet", "category:slot-cape"], "skill:Hitpoints",
             {"some": True, "count": 15}),
        ]),
        ("Food heals hitpoints.", [("told", "owner-play")]),
        ("Damage from [](skill:Combat), [](skill:Thieving) and [](skill:Agility) lowers current hitpoints, and Hitpoints level sets the maximum.", [("told", "owner-play")]),
    ],
}
