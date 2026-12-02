"""Attack's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Attack"

OVERVIEW = {
    "receives": [
        ("[Melee weapons](category:made-melee-weapons) from [](skill:Smithing)", [
            ("makes", "skill:Smithing", "category:made-melee-weapons"),
            ("level_gated", "category:made-melee-weapons", "skill:Attack", {"count": 48}),
        ]),
        ("[Spears](category:tier-spears) from [](skill:Fletching)", [
            ("makes", "skill:Fletching", "category:tier-spears"),
            ("level_gated", "category:tier-spears", "skill:Attack", {"count": 6}),
        ]),
        ("[Black Fang](category:made-black-fang-weapons) and [Wildebeast weapons](category:made-wildebeast-weapons) "
         "from [](skill:Beastcrafting)", [
            ("makes", "skill:Beastcrafting", ["category:made-black-fang-weapons", "category:made-wildebeast-weapons"]),
            ("level_gated", ["category:made-black-fang-weapons", "category:made-wildebeast-weapons"],
             "skill:Attack", {"count": 6}),
        ]),
        ("Drops such as [](Item:CopperDagger) from [](skill:Combat)", [
            ("gives", "type:Enemy", "Item:CopperDagger"),
            ("level_gated", "Item:CopperDagger", "skill:Attack"),
        ]),
    ],
    "feeds": [
        ("Accuracy to [](skill:Combat) for [](CombatStyle:Melee)", [
            ("says", "CombatStyle:Melee", "AccuracyRatingLevels", {"contains": "MelvorBase:Attack"}),
        ]),
        ("Combat level with [](skill:Strength) and [](skill:Defence) to [](skill:Combat) for [](CombatStyle:Melee)", [
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Attack"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Strength"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
        ]),
    ],
    "unlocks": [
        ("[](AstrologyConstellation:Iridan) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Iridan", "skill:Attack", {"some": True, "count": 6}),
        ]),
    ],
    "loops": [
        ("[](skill:Combat) → [ores](category:kind-ores) and [bars](category:made-bars) → [](skill:Smithing) → "
         "[melee weapons](category:made-melee-weapons) → [](skill:Attack) → [](skill:Combat)", [
            ("gives", "type:Enemy", "Item:RuniteOre"),
            ("gives", "type:Enemy", "Item:RuniteBar"),
            ("used_for", "Item:RuniteBar", "category:made-melee-weapons", {"by": "skill:Smithing"}),
            ("level_gated", "category:made-melee-weapons", "skill:Attack"),
            ("says", "CombatStyle:Melee", "AccuracyRatingLevels", {"contains": "MelvorBase:Attack"}),
        ]),
    ],
    "works": [
        ("Attack XP comes from damage dealt with the [](AttackStance:Stab) and [](AttackStance:Slash) [stances](type:AttackStance); "
         "Slash also gives Strength XP.", [
            ("says", "AttackStance:Stab", "ExperienceGain", {"contains": "MelvorBase:Attack"}),
            ("says", "AttackStance:Slash", "ExperienceGain", {"contains": "MelvorBase:Attack"}),
            ("says", "AttackStance:Slash", "ExperienceGain", {"contains": "MelvorBase:Strength"}),
        ]),
        ("Attack level sets Melee accuracy and counts towards Melee combat level.", [
            ("says", "CombatStyle:Melee", "AccuracyRatingLevels", {"contains": "MelvorBase:Attack"}),
            ("says", "CombatStyle:Melee", "CombatLevelRatios", {"contains": "MelvorBase:Attack"}),
        ]),
        ("86 items need an Attack level, from 1 to 95, and 82 of them are [weapons](category:slot-weapon).", [
            ("level_gated", "type:Item", "skill:Attack", {"some": True, "count": 86, "low": 1, "high": 95}),
            ("level_gated", "category:slot-weapon", "skill:Attack", {"some": True, "count": 82}),
        ]),
    ],
}
