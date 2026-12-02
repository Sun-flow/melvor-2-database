"""Magic's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Magic"

OVERVIEW = {
    "receives": [
        ("[Runes](category:tier-standard-runes) from [](skill:Runecrafting), for [spells](type:MagicSpell) such as "
         "[](MagicSpell:AirStrike)", [
            ("makes", "skill:Runecrafting", "category:tier-standard-runes"),
            ("used_by", "category:tier-standard-runes", "type:MagicSpell", {"some": True}),
            ("used_by", "Item:AirRune", "MagicSpell:AirStrike"),
        ]),
        ("[Staves and wands](category:tier-staves-wands) from [](skill:Runecrafting)", [
            ("makes", "skill:Runecrafting", "Item:AirStaff"),
            ("level_gated", "category:tier-staves-wands", "skill:Magic", {"count": 41}),
        ]),
        ("[Basic](category:tier-basic-magic-gear) and [intermediate wizard gear](category:tier-intermediate-wizard-gear) "
         "from [](skill:Runecrafting)", [
            ("makes", "skill:Runecrafting", ["Item:BasicWizardHat", "Item:DustWizardBoots"]),
            ("level_gated", ["category:tier-basic-magic-gear", "category:tier-intermediate-wizard-gear"],
             "skill:Magic", {"count": 88}),
        ]),
    ],
    "feeds": [
        ("Accuracy, max hit and evasion to [](skill:Combat) for [](CombatStyle:Magic)", [
            ("says", "CombatStyle:Magic", "AccuracyRatingLevels", {"contains": "MelvorBase:Magic"}),
            ("says", "CombatStyle:Magic", "MaxHitFormula", {"contains": "MelvorBase:Magic"}),
            ("says", "CombatStyle:Magic", "EvasionLevels", {"contains": "MelvorBase:Magic"}),
        ]),
        ("Combat level with [](skill:Defence) to [](skill:Combat) for [](CombatStyle:Magic)", [
            ("says", "CombatStyle:Magic", "CombatLevelRatios", {"contains": "MelvorBase:Magic"}),
            ("says", "CombatStyle:Magic", "CombatLevelRatios", {"contains": "MelvorBase:Defence"}),
        ]),
    ],
    "unlocks": [
        ("[](AstrologyConstellation:Arachi) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Arachi", "skill:Magic", {"some": True, "count": 6}),
        ]),
    ],
    "loops": [
        ("[](skill:Mining) → [](Item:RuneEssence) → [](skill:Runecrafting) → [runes](category:tier-standard-runes) "
         "→ [](skill:Magic) → [](skill:Combat)", [
            ("gives_to", "skill:Mining", "skill:Runecrafting", {"items": ["Item:RuneEssence"]}),
            ("used_for", "Item:RuneEssence", "category:tier-standard-runes", {"by": "skill:Runecrafting"}),
            ("used_by", "category:tier-standard-runes", "type:MagicSpell", {"some": True}),
            ("says", "CombatStyle:Magic", "UsesSpells", {"equals": True}),
        ]),
        ("[](skill:Combat) → [runes](category:tier-standard-runes) and [staves](category:weapon-staff) → "
         "[](skill:Magic) → [](skill:Combat)", [
            ("gives", "type:Enemy", "Item:DeathRune"),
            ("gives", "type:Enemy", "Item:WaterStaff"),
            ("level_gated", "Item:WaterStaff", "skill:Magic"),
            ("used_by", "Item:DeathRune", "type:MagicSpell"),
        ]),
    ],
    "works": [
        ("Magic XP comes from damage dealt with the [](AttackStance:Offensive) and [](AttackStance:Defensive) "
         "stances; Focused also gives Defence XP.", [
            ("says", "AttackStance:Offensive", "ExperienceGain", {"contains": "MelvorBase:Magic"}),
            ("says", "AttackStance:Defensive", "ExperienceGain", {"contains": "MelvorBase:Magic"}),
            ("says", "AttackStance:Defensive", "ExperienceGain", {"contains": "MelvorBase:Defence"}),
            ("says", "AttackStance:Defensive", "DisplayName", {"equals": "Focused"}),
        ]),
        ("Magic attacks cast spells: 48 [spells](type:MagicSpell) in 3 [spell books](type:SpellBook), such as [](SpellBook:StandardSpells), each using "
         "up runes.", [
            ("says", "CombatStyle:Magic", "UsesSpells", {"equals": True}),
            ("count", "type:MagicSpell", 48),
            ("count", "type:SpellBook", 3),
            ("states", "type:MagicSpell", "RuneCosts"),
            ("used_by", "category:tier-standard-runes", "type:MagicSpell", {"some": True}),
        ]),
        ("Spells unlock from Magic level 1 to 97.", [
            ("level_gated", "type:MagicSpell", "skill:Magic", {"count": 48, "low": 1, "high": 97}),
        ]),
        ("Magic level sets Magic accuracy and max hit, and Magic evasion counts it at 0.7 and Defence at 0.3.", [
            ("says", "CombatStyle:Magic", "AccuracyRatingLevels", {"contains": "MelvorBase:Magic"}),
            ("says", "CombatStyle:Magic", "MaxHitFormula", {"contains": "MelvorBase:Magic"}),
            ("says", "CombatStyle:Magic", "EvasionLevels", {"contains": '{"Level": "MelvorBase:Magic", "Ratio": 0.7}'}),
            ("says", "CombatStyle:Magic", "EvasionLevels", {"contains": '{"Level": "MelvorBase:Defence", "Ratio": 0.3}'}),
        ]),
    ],
}
