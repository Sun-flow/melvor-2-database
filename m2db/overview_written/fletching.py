"""Fletching's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Fletching"

OVERVIEW = {
    "receives": [
        ("[Logs](category:kind-logs) from [](skill:Woodcutting) + [](Item:Bowstring) from [](skill:Crafting), for "
         "[bows](category:tier-bows)", [
            ("takes_from", "skill:Fletching", "skill:Woodcutting", {"items": ["Item:NormalLog", "Item:MagicLog"]}),
            ("takes_from", "skill:Fletching", "skill:Crafting", {"items": ["Item:Bowstring"]}),
            ("together", ["category:kind-logs", "Item:Bowstring"], "category:tier-bows", {"by": "skill:Fletching"}),
        ]),
        ("[Logs](category:kind-logs) from [](skill:Woodcutting) + [](Item:Bowstring) from [](skill:Crafting) + "
         "[crossbow heads](category:kind-crossbow-heads) from [](skill:Smithing), for "
         "[crossbows](category:tier-crossbows)", [
            ("takes_from", "skill:Fletching", "skill:Smithing", {"items": ["category:kind-crossbow-heads"]}),
            ("together", ["category:kind-logs", "Item:Bowstring", "category:kind-crossbow-heads"],
             "category:tier-crossbows", {"by": "skill:Fletching"}),
        ]),
        ("[Logs](category:kind-logs) from [](skill:Woodcutting) + [spear heads](category:kind-spear-heads) and "
         "[javelin heads](category:kind-javelin-heads) from [](skill:Smithing), for [spears](category:tier-spears) and "
         "[javelins](category:tier-javelins)", [
            ("takes_from", "skill:Fletching", "skill:Smithing",
             {"items": ["category:kind-spear-heads", "category:kind-javelin-heads"]}),
            ("together", ["category:kind-logs", "category:kind-spear-heads"], "category:tier-spears",
             {"by": "skill:Fletching"}),
            ("together", ["category:kind-logs", "category:kind-javelin-heads"], "category:tier-javelins",
             {"by": "skill:Fletching"}),
        ]),
        ("[](Item:ArrowShaft) + [](Item:Feathers) from [](skill:Hunting) and [](skill:Ranching) + "
         "[arrowtips](category:kind-arrowtips) from [](skill:Smithing), for [arrows](category:ammo-arrows)", [
            ("takes_from", "skill:Fletching", "skill:Hunting", {"items": ["Item:Feathers"]}),
            ("takes_from", "skill:Fletching", "skill:Ranching", {"items": ["Item:Feathers"]}),
            ("takes_from", "skill:Fletching", "skill:Smithing", {"items": ["category:kind-arrowtips"]}),
            ("together", ["Item:ArrowShaft", "Item:Feathers"], "Item:HeadlessArrows", {"by": "skill:Fletching"}),
            ("together", ["Item:HeadlessArrows", "category:kind-arrowtips"], "category:ammo-arrows",
             {"by": "skill:Fletching"}),
        ]),
        ("[Cut gems](category:made-gems) from [](skill:Crafting) + [](Item:HeadlessBolts) from [](skill:Smithing), "
         "for [bolts](category:ammo-bolts)", [
            ("takes_from", "skill:Fletching", "skill:Crafting", {"items": ["category:made-gems"]}),
            ("takes_from", "skill:Fletching", "skill:Smithing", {"items": ["Item:HeadlessBolts"]}),
            ("together", ["category:made-gems", "Item:HeadlessBolts"], "category:ammo-bolts", {"by": "skill:Fletching"}),
        ]),
    ],
    "feeds": [
        ("[Bows](category:tier-bows), [crossbows](category:tier-crossbows) and [spears](category:tier-spears) to "
         "[](skill:Combat)", [
            ("makes", "skill:Fletching", ["category:tier-bows", "category:tier-crossbows", "category:tier-spears"]),
            ("states", "category:tier-bows", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:tier-crossbows", "Capabilities.MelvorBase:Equipment.Stats"),
            ("states", "category:tier-spears", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[Arrows](category:ammo-arrows), [bolts](category:ammo-bolts), [javelins](category:ammo-javelins) and "
         "[boomerangs](category:ammo-boomerangs) to [](skill:Combat) as ammunition", [
            ("makes", "skill:Fletching",
             ["Item:IronArrows", "Item:TopazBolts", "Item:IronJavelin", "Item:OakBoomerang"]),
            ("makes", "skill:Fletching", "category:ammo-boomerangs"),
            ("states", "category:ammo-arrows", "Capabilities.MelvorBase:Equipment.AmmoType"),
            ("states", "category:ammo-bolts", "Capabilities.MelvorBase:Equipment.AmmoType"),
            ("states", "category:ammo-javelins", "Capabilities.MelvorBase:Equipment.AmmoType"),
            ("states", "category:ammo-boomerangs", "Capabilities.MelvorBase:Equipment.AmmoType"),
        ]),
    ],
    "loops": [
        ("[](skill:Woodcutting) → [logs](category:kind-logs) → [](skill:Fletching) → [bows](category:tier-bows) → "
         "[](skill:Combat)", [
            ("takes_from", "skill:Fletching", "skill:Woodcutting", {"items": ["Item:OakLog"]}),
            ("used_for", "Item:OakLog", "category:tier-bows", {"by": "skill:Fletching"}),
            ("states", "category:tier-bows", "Capabilities.MelvorBase:Equipment.Stats"),
        ]),
        ("[](skill:Smithing) → [arrowtips](category:kind-arrowtips) → [](skill:Fletching) → "
         "[arrows](category:ammo-arrows) → [](skill:Combat)", [
            ("takes_from", "skill:Fletching", "skill:Smithing", {"items": ["category:kind-arrowtips"]}),
            ("used_for", "category:kind-arrowtips", "category:ammo-arrows", {"by": "skill:Fletching"}),
            ("states", "category:ammo-arrows", "Capabilities.MelvorBase:Equipment.AmmoType"),
        ]),
        ("[](skill:Mining) → [uncut gems](category:kind-uncut-gems) → [](skill:Crafting) → "
         "[cut gems](category:made-gems) → [](skill:Fletching) → [bolts](category:ammo-bolts)", [
            ("gives_to", "skill:Mining", "skill:Crafting", {"items": ["category:kind-uncut-gems"]}),
            ("used_for", "category:kind-uncut-gems", "category:made-gems", {"by": "skill:Crafting"}),
            ("used_for", "category:made-gems", "category:ammo-bolts", {"by": "skill:Fletching"}),
        ]),
    ],
    "works": [
        ("[Bows](category:tier-bows), [crossbows](category:tier-crossbows), [javelins](category:tier-javelins) and "
         "[spears](category:tier-spears) pair [logs](category:kind-logs) with a part from another skill: a "
         "[](Item:Bowstring) from [](skill:Crafting), or a head from [](skill:Smithing).", [
            ("used_by", "Item:OakLog", "RecipeCategory:Bows"),
            ("used_by", "Item:Bowstring", "RecipeCategory:Bows"),
            ("used_by", ["Item:OakLog", "Item:IronCrossbowHead"], "RecipeCategory:Crossbows"),
            ("used_by", ["Item:NormalLog", "Item:CopperJavelinHeads"], "RecipeCategory:Javelins"),
            ("used_by", ["Item:WillowLog", "Item:SteelSpearHead"], "RecipeCategory:Spears"),
        ]),
        ("[Arrows](category:ammo-arrows) are built in stages: a [](Item:NormalLog) makes [Arrow Shafts](Item:ArrowShaft), "
         "shafts and [](Item:Feathers) make "
         "[](Item:HeadlessArrows), and those take [arrowtips](category:kind-arrowtips).", [
            ("used_for", "Item:NormalLog", "Item:ArrowShaft", {"by": "skill:Fletching"}),
            ("used_for", ["Item:ArrowShaft", "Item:Feathers"], "Item:HeadlessArrows", {"by": "skill:Fletching"}),
            ("used_for", ["Item:HeadlessArrows", "category:kind-arrowtips"], "category:ammo-arrows",
             {"by": "skill:Fletching"}),
        ]),
        ("Each recipe states a number of steps, from 1 to 14, and the shop's "
         "[Fletching upgrades](ShopCategory:FletchingUpgrades) give chances to skip a step, keep the inputs or "
         "double the output.", [
            ("states", "skill:Fletching", "Steps", {"low": 1, "high": 14}),
            ("bonus", "skill:Fletching", {"stat": "SkipStepChance", "source": "ShopCategory:FletchingUpgrades"}),
            ("bonus", "skill:Fletching", {"stat": "PreservationChance", "source": "ShopCategory:FletchingUpgrades"}),
            ("bonus", "skill:Fletching", {"stat": "DoublingChance", "source": "ShopCategory:FletchingUpgrades"}),
        ]),
    ],
}
