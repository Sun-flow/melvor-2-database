"""Defence's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Defence"

OVERVIEW = {
    "receives": [
        ("[Armour](category:made-armour) from [](skill:Smithing)", [
            ("makes", "skill:Smithing", "category:made-armour"),
            ("level_gated", "category:made-armour", "skill:Defence", {"count": 82}),
        ]),
        ("[Elk leather armour](category:tier-elk-leather-armour) from [](skill:Crafting)", [
            ("used_for", "Item:ElkLeather", "category:tier-elk-leather-armour", {"by": "skill:Crafting"}),
            ("level_gated", "category:tier-elk-leather-armour", "skill:Defence", {"count": 30}),
        ]),
        ("[Intermediate wizard gear](category:tier-intermediate-wizard-gear) from [](skill:Runecrafting)", [
            ("makes", "skill:Runecrafting", "Item:DustWizardBoots"),
            ("level_gated", "category:tier-intermediate-wizard-gear", "skill:Defence", {"count": 48}),
        ]),
        ("[Beast armour](category:tier-beast-armour) from [](skill:Beastcrafting)", [
            ("makes", "skill:Beastcrafting", "Item:BeastslayerBodyI"),
            ("level_gated", "category:tier-beast-armour", "skill:Defence", {"some": True, "count": 38}),
        ]),
    ],
    "feeds": [
        ("Evasion to [](skill:Combat) for [](CombatStyle:Melee), [](CombatStyle:Ranged) and [](CombatStyle:Magic)", [
            ("count", "type:CombatStyle", 3),
            ("states", "type:CombatStyle", "EvasionLevels", {"contains": "MelvorBase:Defence"}),
        ]),
        ("Combat level to [](skill:Combat) for [](CombatStyle:Melee), [](CombatStyle:Ranged) and [](CombatStyle:Magic)", [
            ("count", "type:CombatStyle", 3),
            ("states", "type:CombatStyle", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
        ]),
    ],
    "unlocks": [
        ("[](AstrologyConstellation:Tellus) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Tellus", "skill:Defence", {"some": True, "count": 9}),
        ]),
    ],
    "loops": [
        ("[](skill:Combat) → [ores](category:kind-ores) and [bars](category:made-bars) → [](skill:Smithing) → "
         "[armour](category:made-armour) → [](skill:Defence)", [
            ("gives", "type:Enemy", "Item:RuniteOre"),
            ("gives", "type:Enemy", "Item:RuniteBar"),
            ("used_for", "Item:RuniteBar", "category:made-armour", {"by": "skill:Smithing"}),
            ("level_gated", "category:made-armour", "skill:Defence"),
        ]),
        ("[](skill:Hunting) → [](Item:ElkHide) → [](skill:Crafting) → "
         "[elk leather armour](category:tier-elk-leather-armour) → [](skill:Defence) and [](skill:Ranged)", [
            ("gives", "skill:Hunting", "Item:ElkHide"),
            ("used_for", "Item:ElkHide", "Item:ElkLeather", {"by": "skill:Crafting"}),
            ("used_for", "Item:ElkLeather", "category:tier-elk-leather-armour", {"by": "skill:Crafting"}),
            ("level_gated", "category:tier-elk-leather-armour", "skill:Defence"),
            ("level_gated", "category:tier-elk-leather-armour", "skill:Ranged"),
        ]),
    ],
    "works": [
        ("Defence XP comes from damage dealt with the [](AttackStance:Block) stance, and with the Ranged stance "
         "[](AttackStance:LongRange) and the Magic stance [](AttackStance:Defensive).", [
            ("says", "AttackStance:Block", "ExperienceGain", {"contains": "MelvorBase:Defence"}),
            ("says", "AttackStance:LongRange", "ExperienceGain", {"contains": "MelvorBase:Defence"}),
            ("says", "AttackStance:LongRange", "CombatStyle", {"equals": "MelvorBase:Ranged"}),
            ("says", "AttackStance:Defensive", "ExperienceGain", {"contains": "MelvorBase:Defence"}),
            ("says", "AttackStance:Defensive", "CombatStyle", {"equals": "MelvorBase:Magic"}),
        ]),
        ("Defence level adds to evasion and combat level in all three combat styles, and Magic evasion counts it "
         "at 0.3.", [
            ("states", "type:CombatStyle", "EvasionLevels", {"contains": "MelvorBase:Defence"}),
            ("states", "type:CombatStyle", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
            ("says", "CombatStyle:Magic", "EvasionLevels", {"contains": '{"Level": "MelvorBase:Defence", "Ratio": 0.3}'}),
        ]),
        ("376 items need a Defence level, from 1 to 95, among them every piece of [armour](category:made-armour) "
         "Smithing makes.", [
            ("level_gated", "type:Item", "skill:Defence", {"some": True, "count": 376, "low": 1, "high": 95}),
            ("level_gated", "category:made-armour", "skill:Defence"),
            ("makes", "skill:Smithing", "category:made-armour"),
        ]),
    ],
}
