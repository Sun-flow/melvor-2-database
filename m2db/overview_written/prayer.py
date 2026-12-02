"""Prayer's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Prayer"

OVERVIEW = {
    "receives": [
        ("[Buriable items](category:use-buriable-items) from [](skill:Combat) and [](skill:Hunting), for "
         "[](Currency:PrayerPoints)", [
            ("currency", "category:use-buriable-items", "Currency:PrayerPoints", {"role": "produce", "count": 8}),
            ("gives", "type:Enemy", "Item:DragonBone"),
            ("gives", "skill:Hunting", "Item:Bone"),
        ]),
        ("[](Currency:PrayerPoints) from the [Prayer recipes](RecipeCategory:Prayer) of [](skill:Firemaking)", [
            ("currency", "RecipeCategory:Prayer", "Currency:PrayerPoints", {"role": "produce", "count": 3}),
            ("currency", "skill:Firemaking", "Currency:PrayerPoints", {"role": "produce", "some": True, "count": 3}),
        ]),
        ("[Prayer](category:made-prayer-potion) and [Super Prayer potions](category:made-super-prayer-potion) "
         "from [](skill:Herblore), lowering Prayer Point cost", [
            ("makes", "skill:Herblore", ["category:made-prayer-potion", "category:made-super-prayer-potion"]),
            ("states", "category:made-prayer-potion", "Capabilities.MelvorBase:Toolbelt.Bonuses",
             {"contains": "FlatPrayerCost"}),
            ("states", "category:made-super-prayer-potion", "Capabilities.MelvorBase:Toolbelt.Bonuses",
             {"contains": "FlatPrayerCost"}),
        ]),
    ],
    "feeds": [
        ("[](Prayer:Guard) and 40 other prayers with bonuses for [](skill:Combat)", [
            ("count", "type:Prayer", 41),
            ("bonus", "skill:Combat", {"source": "type:Prayer", "count": 41}),
        ]),
    ],
    "unlocks": [
        ("[](AstrologyConstellation:Hyden) nodes in [](skill:Astrology)", [
            ("level_gated", "AstrologyConstellation:Hyden", "skill:Prayer", {"some": True, "count": 6}),
        ]),
    ],
    "loops": [
        ("[](skill:Combat) → [buriable items](category:use-buriable-items) → [](Currency:PrayerPoints) → "
         "[](skill:Prayer) → [](skill:Combat)", [
            ("gives", "type:Enemy", "Item:Bone"),
            ("currency", "category:use-buriable-items", "Currency:PrayerPoints", {"role": "produce"}),
            ("currency", "type:Prayer", "Currency:PrayerPoints", {"count": 41}),
            ("bonus", "skill:Combat", {"source": "type:Prayer"}),
        ]),
        ("[](skill:Hunting) → [](Item:Bone) and [](Item:LargeBone) → [](Currency:PrayerPoints) → [](skill:Prayer)", [
            ("gives", "skill:Hunting", "Item:Bone"),
            ("gives", "skill:Hunting", "Item:LargeBone"),
            ("currency", ["Item:Bone", "Item:LargeBone"], "Currency:PrayerPoints", {"role": "produce"}),
            ("currency", "type:Prayer", "Currency:PrayerPoints"),
        ]),
    ],
    "works": [
        ("Each of the 41 prayers costs [](Currency:PrayerPoints) on attack turns.", [
            ("currency", "type:Prayer", "Currency:PrayerPoints", {"count": 41}),
            ("states", "type:Prayer", "ConsumesOn.Type", {"equals": "MelvorBase:AttackTurn"}),
        ]),
        ("Prayer Points come from burying items such as [](Item:Bone) and [](Item:DragonBone), and from Firemaking "
         "recipes such as [](FiremakingRecipe:BlessedLog).", [
            ("states", "category:use-buriable-items", "Capabilities.MelvorBase:Bury.CurrencyGain"),
            ("currency", ["Item:Bone", "Item:DragonBone"], "Currency:PrayerPoints", {"role": "produce"}),
            ("currency", "FiremakingRecipe:BlessedLog", "Currency:PrayerPoints", {"role": "produce"}),
        ]),
        ("Prayer level unlocks prayers from level 1 to 97, and a second prayer slot at level 50.", [
            ("level_gated", "type:Prayer", "skill:Prayer", {"count": 41, "low": 1, "high": 97}),
            ("count", "type:PrayerSlot", 2),
            ("level_gated", "PrayerSlot:CombatSlot2", "skill:Prayer", {"low": 50}),
        ]),
        ("Prayer XP comes from having a prayer active during combat.", [("told", "owner-play")]),
    ],
}
