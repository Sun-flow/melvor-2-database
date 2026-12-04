"""Ranged's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Ranged"

OVERVIEW = {
    "receives": [
        ("[Arrows](category:ammo-arrows), [bolts](category:ammo-bolts) and [javelins](category:ammo-javelins) "
         "from [](skill:Fletching)", [
            ("makes", "skill:Fletching", ["Item:AdamantArrows", "Item:RubyBolts", "Item:AdamantJavelin"]),
            ("level_gated", ["category:ammo-arrows", "category:ammo-bolts", "category:ammo-javelins"],
             "skill:Ranged", {"count": 39}),
        ]),
        ("[Bows](category:tier-bows) and [crossbows](category:tier-crossbows) from [](skill:Fletching)", [
            ("makes", "skill:Fletching", ["category:tier-bows", "category:tier-crossbows"]),
            ("level_gated", ["category:tier-bows", "category:tier-crossbows"], "skill:Ranged", {"count": 24}),
        ]),
        ("[Leather](category:tier-leather-armour) and [elk leather armour](category:tier-elk-leather-armour) "
         "from [](skill:Crafting)", [
            ("used_for", "Item:Leather", "category:tier-leather-armour", {"by": "skill:Crafting"}),
            ("used_for", "Item:ElkLeather", "category:tier-elk-leather-armour", {"by": "skill:Crafting"}),
            ("level_gated", ["category:tier-leather-armour", "category:tier-elk-leather-armour"], "skill:Ranged",
             {"count": 58}),
        ]),
    ],
    "feeds": [
        ("Accuracy and max hit to [](skill:Combat) for [](CombatStyle:Ranged)", [
            ("says", "CombatStyle:Ranged", "AccuracyRatingLevels", {"contains": "MelvorBase:Ranged"}),
            ("says", "CombatStyle:Ranged", "MaxHitFormula", {"contains": "MelvorBase:Ranged"}),
        ]),
        ("Combat level with [](skill:Defence) to [](skill:Combat) for [](CombatStyle:Ranged)", [
            ("says", "CombatStyle:Ranged", "CombatLevelRatios", {"contains": "MelvorBase:Ranged"}),
            ("says", "CombatStyle:Ranged", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
        ]),
    ],
    "unlocks": [
        ("[](AstrologyConstellation:Syllia) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Syllia", "skill:Ranged", {"some": True, "count": 6}),
        ]),
    ],
    "loops": [
        ("[](skill:Smithing) → [arrowtips](category:kind-arrowtips) → [](skill:Fletching) → "
         "[arrows](category:ammo-arrows) → [](skill:Ranged) → [](skill:Combat)", [
            ("makes", "skill:Smithing", "category:kind-arrowtips"),
            ("used_for", "category:kind-arrowtips", "category:ammo-arrows", {"by": "skill:Fletching"}),
            ("level_gated", "category:ammo-arrows", "skill:Ranged"),
            ("says", "CombatStyle:Ranged", "AccuracyRatingLevels", {"contains": "MelvorBase:Ranged"}),
        ]),
        ("[](skill:Hunting) → [](Item:Cowhide) → [](skill:Crafting) → [leather armour](category:tier-leather-armour) "
         "→ [](skill:Ranged)", [
            ("gives", "skill:Hunting", "Item:Cowhide"),
            ("used_for", "Item:Cowhide", "Item:Leather", {"by": "skill:Crafting"}),
            ("used_for", "Item:Leather", "category:tier-leather-armour", {"by": "skill:Crafting"}),
            ("level_gated", "category:tier-leather-armour", "skill:Ranged"),
        ]),
    ],
    "works": [
        ("Ranged XP comes from damage dealt with the [](AttackStance:Accurate), [](AttackStance:Powerful) and "
         "[](AttackStance:LongRange) [stances](type:AttackStance); Powerful also gives Strength XP and Long-Range Defence XP.", [
            ("says", "AttackStance:Accurate", "ExperienceGain", {"contains": "MelvorBase:Ranged"}),
            ("says", "AttackStance:Powerful", "ExperienceGain", {"contains": "MelvorBase:Ranged"}),
            ("says", "AttackStance:LongRange", "ExperienceGain", {"contains": "MelvorBase:Ranged"}),
            ("says", "AttackStance:Powerful", "ExperienceGain", {"contains": "MelvorBase:Strength"}),
            ("says", "AttackStance:LongRange", "ExperienceGain", {"contains": "MelvorBase:Defence"}),
        ]),
        ("Ranged level sets both accuracy and max hit for Ranged attacks.", [
            ("says", "CombatStyle:Ranged", "AccuracyRatingLevels", {"contains": "MelvorBase:Ranged"}),
            ("says", "CombatStyle:Ranged", "MaxHitFormula", {"contains": "MelvorBase:Ranged"}),
        ]),
        ("Every [bow](category:weapon-bow) needs [arrows](category:ammo-arrows), and every "
         "[crossbow](category:weapon-crossbow) or [2H crossbow](category:weapon-2-h-crossbow) needs "
         "[bolts](category:ammo-bolts).", [
            ("states", "category:weapon-bow", "Capabilities.MelvorBase:Weapon.RequiredAmmoType",
             {"equals": "MelvorBase:Arrows"}),
            ("states", "category:weapon-crossbow", "Capabilities.MelvorBase:Weapon.RequiredAmmoType",
             {"equals": "MelvorBase:Bolts"}),
            ("states", "category:weapon-2-h-crossbow", "Capabilities.MelvorBase:Weapon.RequiredAmmoType",
             {"equals": "MelvorBase:Bolts"}),
        ]),
        ("195 items need a Ranged level, from 1 to 95, among them all 27 [ammunition](category:slot-ammo) items.", [
            ("level_gated", "type:Item", "skill:Ranged", {"some": True, "count": 195, "low": 1, "high": 95}),
            ("level_gated", "category:slot-ammo", "skill:Ranged", {"count": 27}),
        ]),
        ("Ammunition is used up when it is used, unless a preservation chance keeps it.", [("told", "owner-play")]),
    ],
}
