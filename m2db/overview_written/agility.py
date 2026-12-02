"""Agility's overview. How to edit: m2db/overview_text.py."""

SKILL = "MelvorBase:Agility"

OVERVIEW = {
    "receives": [
        ("[Arena Entry Tickets](Item:ArenaEntryTicket) from the [](skill:Shop) and reward boxes such as the "
         "[](Item:NightClimbRewardBox), for [arena](AgilityLocation:Arenas) courses", [
            ("gives", "skill:Shop", "Item:ArenaEntryTicket"),
            ("gives", "Item:NightClimbRewardBox", "Item:ArenaEntryTicket"),
            ("used_by", "Item:ArenaEntryTicket", "AgilityCourse:Arena1"),
            ("used_by", "Item:ArenaEntryTicket", "skill:Agility", {"count": 4}),
        ]),
        ("[](Item:MapToAshenLands) and [](Item:MapToDenseCave) from [](skill:Combat), to open "
         "[](AgilityCourse:AshenLandsTrail) and [](AgilityCourse:DenseCaveTrail)", [
            ("gives", "Enemy:WillowTreant", "Item:MapToAshenLands"),
            ("gives", "Enemy:BlackstoneGolem", "Item:MapToDenseCave"),
            ("requires", "AgilityCourse:AshenLandsTrail", "Item:MapToAshenLands"),
            ("requires", "AgilityCourse:DenseCaveTrail", "Item:MapToDenseCave"),
        ]),
        ("[](Item:MapToToragGrounds) from [](skill:Thieving), to open [](AgilityCourse:ToragGroundsTrail) in the "
         "[](AgilityLocation:UniqueTrails)", [
            ("gives", "skill:Thieving", "Item:MapToToragGrounds"),
            ("requires", "AgilityCourse:ToragGroundsTrail", "Item:MapToToragGrounds"),
            ("says", "AgilityCourse:AshenLandsTrail", "Location", {"equals": "MelvorBase:UniqueTrails"}),
        ]),
        ("A [](AstrologyConstellation:Ko) major node from [](skill:Astrology), to open "
         "[](AgilityLocation:NightSprints) courses", [
            ("requires", "AgilityLocation:NightSprints", "AstrologyNode:KoMajor4"),
        ]),
    ],
    "feeds": [
        ("[Agility Marks](Item:AgilityMark) to the [](skill:Shop) for skill gear such as "
         "[Woodcutting gear](ShopSubcategory:AgilityMarkWoodcutting) and [Combat charms](ShopSubcategory:AgilityMarkCombat)", [
            ("gives", "type:AgilityCoursePath", "Item:AgilityMark", {"count": 50}),
            ("used_by", "Item:AgilityMark", "ShopSubcategory:AgilityMarkWoodcutting"),
            ("used_by", "Item:AgilityMark", "ShopSubcategory:AgilityMarkCombat"),
            ("bonus", "skill:Woodcutting", {"source": "Item:NoviceWoodcuttingHat"}),
            ("bonus", "skill:Combat", {"source": "Item:MeleeEvasionCharm"}),
        ]),
        ("[Arena Reward Tokens](Item:ArenaRewardToken) to the [](ShopSubcategory:AgilityArenaRewardShop), for items such as "
         "[](ShopPurchase:GracefulBody) and [](ShopPurchase:ElementalRunePackI)", [
            ("gives", "type:AgilityCourse", "Item:ArenaRewardToken", {"count": 4}),
            ("used_by", "Item:ArenaRewardToken", "ShopSubcategory:AgilityArenaRewardShop"),
            ("used_by", "Item:ArenaRewardToken", "ShopPurchase:GracefulBody"),
            ("used_by", "Item:ArenaRewardToken", "ShopPurchase:ElementalRunePackI"),
        ]),
    ],
    "unlocks": [
        ("Combat areas such as [](CombatArea:SeaOfSand) and dungeons such as [](Dungeon:WurmHunt) in "
         "[](skill:Combat), through technique levels", [
            ("requires", "CombatArea:SeaOfSand", "AgilityTechnique:Balancing"),
            ("requires", "Dungeon:WurmHunt", "AgilityTechnique:Balancing"),
            ("requires", "Dungeon:BlackDragonsLair", "AgilityTechnique:Rappelling"),
        ]),
        ("Heist bonuses such as [](ThievingHeistBonus:PalaceVault2) and the [](ThievingDistraction:RappelGetaway) "
         "distraction in [](skill:Thieving), through technique levels", [
            ("requires", "ThievingHeistBonus:PalaceVault2", "AgilityTechnique:Balancing"),
            ("requires", "ThievingDistraction:RappelGetaway", "AgilityTechnique:Rappelling"),
        ]),
        ("[](WoodcuttingRecipe:AshenTree) in [](skill:Woodcutting), [](MiningRecipe:DenseCoal) in [](skill:Mining) and "
         "[](HuntingLocation:ToragGrounds) in [](skill:Hunting), after 50 runs of a [unique trail](AgilityLocation:UniqueTrails)", [
            ("requires", "WoodcuttingRecipe:AshenTree", "AgilityCourse:AshenLandsTrail"),
            ("requires", "MiningRecipe:DenseCoal", "AgilityCourse:DenseCaveTrail"),
            ("requires", "HuntingLocation:ToragGrounds", "AgilityCourse:ToragGroundsTrail"),
            ("says", "WoodcuttingRecipe:AshenTree", "Requirements", {"contains": '"Value": 50'}),
        ]),
        ("Trapless hunting of butterflies such as [](HuntingAnimal:GreenButterfly) in [](skill:Hunting), which need a "
         "number of techniques at a set level", [
            ("says", "HuntingAnimal:GreenButterfly", "TraplessRequirements", {"contains": "AgilityNumTechniquesLevel"}),
            ("says", "HuntingAnimal:CrescentButterfly", "TraplessRequirements",
             {"contains": "AgilityNumTechniquesLevel"}),
        ]),
    ],
    "loops": [
        ("[](skill:Agility) → [](Item:AgilityMark) → [](skill:Shop) → "
         "[Woodcutting gear](ShopSubcategory:AgilityMarkWoodcutting) → [](skill:Woodcutting) bonuses", [
            ("gives", "type:AgilityCoursePath", "Item:AgilityMark"),
            ("used_by", "Item:AgilityMark", "ShopSubcategory:AgilityMarkWoodcutting"),
            ("gives", "ShopSubcategory:AgilityMarkWoodcutting", "Item:NoviceWoodcuttingHat"),
            ("bonus", "skill:Woodcutting", {"source": "Item:NoviceWoodcuttingHat"}),
        ]),
        ("[](skill:Shop) → [](Item:ArenaEntryTicket) → [](AgilityLocation:Arenas) → [](Item:ArenaRewardToken) → "
         "[](ShopSubcategory:AgilityArenaRewardShop)", [
            ("gives", "skill:Shop", "Item:ArenaEntryTicket"),
            ("used_by", "Item:ArenaEntryTicket", "AgilityCourse:Arena1"),
            ("gives", "AgilityCourse:Arena1", "Item:ArenaRewardToken"),
            ("used_by", "Item:ArenaRewardToken", "ShopSubcategory:AgilityArenaRewardShop"),
        ]),
        ("[](skill:Astrology) → [](AgilityLocation:NightSprints) → [](Item:NightClimbRewardBox) → "
         "[](Item:ArenaEntryTicket) and [](Item:ClimbingCheatSheet)", [
            ("requires", "AgilityLocation:NightSprints", "AstrologyNode:KoMajor4"),
            ("gives", "AgilityCourse:NightClimb", "Item:NightClimbRewardBox"),
            ("gives", "Item:NightClimbRewardBox", "Item:ArenaEntryTicket"),
            ("gives", "Item:NightClimbRewardBox", "Item:ClimbingCheatSheet"),
        ]),
    ],
    "works": [
        ("Agility has no recipes: its 38 courses sit in 10 locations, each course is one or more paths, and each "
         "path is a run of obstacles.", [
            ("count", "type:AgilityCourse", 38),
            ("count", "type:AgilityLocation", 10),
            ("states", "type:AgilityCourse", "Paths"),
            ("states", "type:AgilityCoursePath", "Obstacles"),
            ("count", "skill:Agility", 0),
        ]),
        ("Obstacles state a difficulty and damage, and each one that is not a trap trains one of 5 [techniques](type:AgilityTechnique), such "
         "as [](AgilityTechnique:Climbing).", [
            ("states", "type:AgilityObstacle", "Difficulty"),
            ("states", "type:AgilityObstacle", "Damage"),
            ("count", "type:AgilityTechnique", 5),
            ("says", "AgilityObstacle:Climb1SimpleObstacle1", "Technique", {"equals": "MelvorBase:Climbing"}),
        ]),
        ("Each technique levels to a cap of 40 and has a bonus for when an obstacle's difficulty is met, such as a "
         "chance to repeat a failed obstacle for [Climbing](AgilityTechnique:Climbing).", [
            ("states", "type:AgilityTechnique", "LevelCap", {"low": 40, "high": 40}),
            ("states", "type:AgilityTechnique", "DifficultyMetBonuses"),
            ("says", "AgilityTechnique:Climbing", "DifficultyMetBonuses", {"contains": "RepeatFailedObstacleChance"}),
        ]),
        ("Paths give Agility XP, technique XP and a chance at an [](Item:AgilityMark) per obstacle; arena courses "
         "trade [Arena Entry Tickets](Item:ArenaEntryTicket) for [Arena Reward Tokens](Item:ArenaRewardToken).", [
            ("states", "type:AgilityCoursePath", "BaseExperience"),
            ("states", "type:AgilityCoursePath", "BaseTechniqueExperience"),
            ("states", "type:AgilityCoursePath", "RandomObstacleProducts"),
            ("gives", "type:AgilityCoursePath", "Item:AgilityMark", {"count": 50}),
            ("used_by", "Item:ArenaEntryTicket", "AgilityCourse:Arena1"),
            ("gives", "AgilityCourse:Arena1", "Item:ArenaRewardToken"),
        ]),
        ("The number shown on an obstacle is the level its technique must be above for a 100% chance of success. It is circled green when the technique is above it, blue when the technique is close to it, and red when it is further below.", [("told", "owner-play")]),
        ("Failing an obstacle deals its damage to [hitpoints](skill:Hitpoints), which heal like any other damage.", [("told", "owner-play")]),
    ],
}
