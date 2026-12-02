"""Strength's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Strength"

OVERVIEW = {
    "receives": [
        ("[](Item:Iron2HCrossbow) and the other [2H crossbows](category:weapon-2-h-crossbow) from "
         "[](skill:Fletching) and [](skill:Beastcrafting)", [
            ("makes", "skill:Fletching", "Item:Iron2HCrossbow"),
            ("makes", "skill:Beastcrafting", "Item:Harpy2HCrossbow"),
            ("level_gated", "category:weapon-2-h-crossbow", "skill:Strength", {"count": 13}),
        ]),
        ("[Thrown hammers](category:weapon-thrown-hammer) from [](skill:Smithing)", [
            ("makes", "skill:Smithing", "category:weapon-thrown-hammer"),
            ("level_gated", "category:weapon-thrown-hammer", "skill:Strength", {"count": 5}),
        ]),
    ],
    "feeds": [
        ("Max hit to [](skill:Combat) for [](CombatStyle:Melee)", [
            ("says", "CombatStyle:Melee", "MaxHitFormula", {"contains": "MelvorBase:Strength"}),
        ]),
        ("Combat level with [](skill:Attack) and [](skill:Defence) to [](skill:Combat) for [](CombatStyle:Melee)", [
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Strength"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Attack"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
        ]),
    ],
    "unlocks": [
        ("Trapless hunting of 12 animals in [](skill:Hunting), such as [](HuntingAnimal:WildCow)", [
            ("level_gated", "type:HuntingAnimal", "skill:Strength", {"some": True, "count": 12, "low": 30, "high": 92}),
            ("says", "HuntingAnimal:WildCow", "TraplessRequirements", {"contains": "MelvorBase:Strength"}),
        ]),
        ("[](AstrologyConstellation:Terra) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Terra", "skill:Strength", {"some": True, "count": 3}),
        ]),
    ],
    "loops": [
        ("[](skill:Combat) → [ores](category:kind-ores) and [bars](category:made-bars) → [](skill:Smithing) → "
         "[thrown hammers](category:weapon-thrown-hammer) → [](skill:Strength)", [
            ("gives", "type:Enemy", "Item:RuniteOre"),
            ("gives", "type:Enemy", "Item:RuniteBar"),
            ("used_for", "Item:RuniteBar", "category:weapon-thrown-hammer", {"by": "skill:Smithing"}),
            ("level_gated", "category:weapon-thrown-hammer", "skill:Strength"),
        ]),
    ],
    "works": [
        ("Strength XP comes from damage dealt with the [](AttackStance:Crush) and [](AttackStance:Slash) [stances](type:AttackStance), "
         "and with the Ranged stance [](AttackStance:Powerful).", [
            ("says", "AttackStance:Crush", "ExperienceGain", {"contains": "MelvorBase:Strength"}),
            ("says", "AttackStance:Slash", "ExperienceGain", {"contains": "MelvorBase:Strength"}),
            ("says", "AttackStance:Powerful", "ExperienceGain", {"contains": "MelvorBase:Strength"}),
            ("says", "AttackStance:Powerful", "CombatStyle", {"equals": "MelvorBase:Ranged"}),
        ]),
        ("Strength level sets Melee max hit and counts towards Melee combat level.", [
            ("says", "CombatStyle:Melee", "MaxHitFormula", {"contains": "MelvorBase:Strength"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Strength"}),
        ]),
        ("22 items need a Strength level, from 10 to 82, among them every "
         "[2H crossbow](category:weapon-2-h-crossbow) and [thrown hammer](category:weapon-thrown-hammer), "
         "which need a Ranged level too.", [
            ("level_gated", "type:Item", "skill:Strength", {"some": True, "count": 22, "low": 10, "high": 82}),
            ("level_gated", ["category:weapon-2-h-crossbow", "category:weapon-thrown-hammer"], "skill:Strength"),
            ("level_gated", ["category:weapon-2-h-crossbow", "category:weapon-thrown-hammer"], "skill:Ranged"),
        ]),
    ],
}
