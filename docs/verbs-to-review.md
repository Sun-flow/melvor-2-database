# Words to review

Tick a line to accept its word, or replace the bold word to change it.
Then run `python -m m2db.tags --apply-verbs` (it copies changed words into `m2db/vocab_edits.json`) and
`python -m m2db.build`. `python -m m2db.tags --verbs-doc` refreshes this list from the data, keeping
ticks and changed words.

Each line: the word's key, the word, what it is for, an example pill from the data and the page it is
on, and how many tags use it.

## Unsure

- [x] `statistic_verb:MelvorBase:FiremakingItemSpent` → **burn** — counts the statistic `FiremakingItemSpent` (the logs and cores burned, spent rather than gained); `[ burn : Blessed Log × 50 ]` on `thieving-distraction/holy-distraction`; tags: 1
- [ ] `statistic_verb:MelvorBase:FiremakingItemGained` → **burn for** — counts the statistic `FiremakingItemGained`; `[ burn for : Charcoal × 250 ]` on `mastery-guild-task/firemaking-task43`; tags: 20
- [x] `statistic_verb:MelvorBase:CombatDungeonCompleted` → **clear** — counts the statistic `CombatDungeonCompleted`; `[ clear : Hobgolbin Camp × 10 ]` on `shop-purchase/bank-space-combat1`; tags: 20
- [x] `statistic_verb:MelvorBase:RanchingItemGained` → **collect** — counts the statistic `RanchingItemGained`; `[ collect : Egg × 500 ]` on `mastery-guild-task/ranching-task85`; tags: 56
- [x] `statistic_verb:MelvorBase:AgilityCourseCompleted` → **complete** — counts the statistic `AgilityCourseCompleted`; `[ complete : Ashen Lands Trail × 50 ]` on `woodcutting-recipe/ashen-tree`; tags: 27
- [x] `statistic_verb:MelvorBase:WoodcuttingItemGained` → **cut** — counts the statistic `WoodcuttingItemGained` (also counts Bird Nest and other items that are not logs); `[ cut : Normal Log × 3 ]` on `bank-navigation-option/bank`; tags: 55
- [x] `statistic_verb:MelvorBase:AgilityItemGained` → **earn** — counts the statistic `AgilityItemGained`; `[ earn : Agility Mark × 150 ]` on `mastery-guild-task/agility-task42`; tags: 11
- [x] `statistic_verb:MelvorBase:RanchingAnimalTimeSpentAliveStatistic` → **keep alive** — counts the statistic `RanchingAnimalTimeSpentAliveStatistic`; `[ keep alive : Chicken 100 hours ]` on `mastery-guild-task/ranching-task142`; tags: 52
- [x] `statistic_verb:MelvorBase:CombatItemGained` → **loot** — counts the statistic `CombatItemGained`; `[ loot : Bone × 250 ]` on `mastery-guild-task/prayer-task101`; tags: 34
- [x] `statistic_verb:MelvorBase:BankCurrencyFromSale` → **sell for** — counts the statistic `BankCurrencyFromSale`; `[ sell for : Gold Pieces × 250 ]` on `shop-navigation-option/shop`; tags: 3
- [x] `statistic_verb:MelvorBase:ThievingItemGained` → **steal** — counts the statistic `ThievingItemGained` (new with the 4 December game build); `[ steal : Lemon ]` on `mastery-guild-task/thieving-task88`; tags: 80
- [ ] `statistic_verb:MelvorBase:EnemyTasksCompleted` → **task** — counts the statistic `EnemyTasksCompleted`; `[ task : Wolf ]` on `ranching-animal/wolf`; tags: 12
- [x] `statistic_verb:MelvorBase:SlayerMasterTasksCompleted` → **task** — counts the statistic `SlayerMasterTasksCompleted`; `[ task : Galan × 15 ]` on `shop-purchase/basic-food-resupply`; tags: 68
- [x] `statistic_verb:MelvorBase:AstrologyTotalMajorNodesUnlocked` → **unlock** — counts the statistic `AstrologyTotalMajorNodesUnlocked` (a total across every constellation); `[ unlock : major nodes × 4 ]` on `mastery-guild-task/astrology-task7`; tags: 6
- [ ] `statistic_verb:MelvorBase:AstrologyTotalMinorNodesUnlocked` → **unlock** — counts the statistic `AstrologyTotalMinorNodesUnlocked` (a total across every constellation); `[ unlock : minor nodes × 8 ]` on `mastery-guild-task/astrology-task13`; tags: 6
- [x] `lead_word:break early` → **break early** — leads the pill of goal.early_break (rocks that break early in Mining; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveEarlyBreakGoal) says "Break any Rock early (or in 1 hit) N times"); `[ break early : rocks × 500 ]` on `mastery-guild-task/mining-task86`; tags: 6
- [x] `lead_word:create` → **create** — leads the pill of goal_while.shortcuts (Agility shortcuts created); `[ create : shortcuts ]` on `mastery-guild-task/agility-task37`; tags: 5
- [x] `lead_word:cut instantly` → **cut instantly** — leads the pill of goal.instant_cut (instant cuts in Woodcutting; the data does not say whether a cut fells the tree); `[ cut instantly : trees × 250 ]` on `mastery-guild-task/woodcutting-task106`; tags: 6
- [ ] `lead_word:deal` → **deal** — leads the pill of goal.damage_dealt, goal.effect_damage, goal.tree_damage (damage dealt in combat, by an effect, and to trees in Woodcutting; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveDamageEnemyGoal) says "Deal N damage"); `[ deal : 2,500 damage ]` on `mastery-guild-task/woodcutting-task70`; tags: 203
- [x] `lead_word:evade` → **evade** — leads the pill of goal.evade (the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveEvadeAttacksGoal) says "Evade N attacks from Enemies"); `[ evade : attacks × 100 ]` on `mastery-guild-task/defence-task111`; tags: 71
- [x] `lead_word:find` → **find** — leads the pill of goal_while.collectables, goal_while.rare_species (rare species and collectables found in Hunting); `[ find : rare species ]` on `mastery-guild-task/hunting-task13`; tags: 9
- [x] `lead_word:gain` → **gain** — leads the pill of goal.gain_item, goal.gain_item_value (items gained by any means in a skill; also the value of the items gained, in a currency, where the game's own goal text (Melvor2.exe catalog, ActiveGainItemValueGoal) says "Create N Gold Pieces worth of products"); `[ gain : Raw Sardine × 15 ]` on `quest/mq2`; tags: 103
- [x] `lead_word:have` → **have** — leads the pill of goal_trigger.same_animal (a Ranching trigger: animals of one kind); `[ have : Chicken ]` on `mastery-guild-task/ranching-task7`; tags: 108
- [x] `lead_word:heal` → **heal** — leads the pill of goal.auto_eat_healing (healing by auto eat; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveHealFromAutoEatGoal) says "Heal for N Hitpoints from Auto Eat"); `[ heal : 20,000 by auto eat ]` on `mastery-guild-task/hitpoints-task90`; tags: 17
- [x] `lead_word:hit` → **hit** — leads the pill of goal.big_hits (hits of at least a damage; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveSingleHitDamageGoal) says "Deal at least D damage in a single hit N times"); `[ hit : 70+ damage × 50 ]` on `mastery-guild-task/strength-task75`; tags: 34
- [ ] `lead_word:kill` → **kill** — leads the pill of goal.kill, goal.kill_in_time (the game's own goal text (Melvor2.exe catalog, ActiveKillEnemyGoal) says "Slay N Enemies"); `[ kill : Archery Target × 3  with Ranged ]` on `quest/mq1`; tags: 567
- [x] `lead_word:skip` → **skip** — leads the pill of goal.skip_step (recipe steps skipped); `[ skip : steps × 250 ]` on `mastery-guild-task/smithing-task82`; tags: 6
- [x] `lead_word:spend` → **spend** — leads the pill of goal.spend (Prayer Points spent; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveSpendPrayerCurrencyGoal) says "Spend N Prayer Points while fighting"); `[ spend : Prayer Points 3,000 ]` on `mastery-guild-task/prayer-task9`; tags: 51
- [x] `lead_word:steal` → **steal** — leads the pill of goal.hitpoints_stolen (hitpoints stolen in combat; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveStealHitpointsGoal) says "Lifesteal N Hitpoints from Enemies"); `[ steal : 5,000 hitpoints ]` on `mastery-guild-task/hitpoints-task60`; tags: 15
- [ ] `lead_word:techniques` → **techniques** — leads the pill of feature_needs.technique_count, goal_while.technique_count; `[ techniques : … ]` on `hunting-animal/green-butterfly`; tags: 9
- [x] `lead_word:use` → **use** — leads the pill of feature_needs.combat_style, feature_needs.stance, unlocked_by.combat_style (a combat style or stance in use, where the data does not say whose); `[ use : Ranged ]` on `enemy/archery-target`; tags: 11
- [x] `chip_word:at base cost` → **at base cost** — a chip where the goal's `use_base_cost` flag is set (from the goal's UseBaseCost field); `[ spend : Prayer Points 3,000 ]` on `mastery-guild-task/prayer-task9`; tags: 51
- [ ] `chip_word:in one enclosure` → **in one enclosure** — a chip where the goal's `same_enclosure` flag is set (from the goal's SameEnclosure field); `[ have : Chicken × 22 ]` on `mastery-guild-task/ranching-task72`; tags: 43
- [ ] `display_word:with` → **with** — the player's style or stance (also before the goal's own PlayerCombatStyle and PlayerStance chips); tags: 730
- [ ] `display_word:enemy_uses` → **enemy uses** — the enemy's style or stance (screen-reader words and tooltip of the enemy's style picture in a kill goal ([ kill : 100 (Ranged) monsters ]); shown as words in other goals); tags: 375
- [ ] `display_word:attacks` → **attacks** — the chip of attacks evaded; tags: 71
- [ ] `display_word:rocks` → **rocks** — the chip of early breaks of any rock; tags: 6
- [ ] `display_word:trees` → **trees** — the chip of instant cuts of any tree; tags: 6
- [ ] `display_word:steps` → **steps** — the chip of recipe steps completed or skipped; tags: 92
- [ ] `display_word:shortcuts` → **shortcuts** — the chip of Agility shortcuts created; tags: 5
- [ ] `display_word:rare_species` → **rare species** — the chip of rare species found; tags: 5
- [ ] `display_word:collectables` → **collectables** — the chip of collectables found; tags: 4
- [ ] `display_word:by` → **by** — before the effect that deals damage; tags: 15
- [ ] `display_word:in` → **in** — before the location animals are trapped in; tags: 35
- [ ] `display_word:worth` → **worth** — before the currency of the value of items gained; tags: 72
- [ ] `display_word:on_slayer_task` → **on a Slayer task** — the chip of a goal counted on a Slayer task; tags: 54
- [ ] `display_word:prayer_cost` → **base prayer cost** — before the active prayers' base cost (from the condition's MinBaseTotalCost field); tags: 40
- [ ] `display_word:levels` → **levels** — before the enemy's level range with both ends (the owner's "levels 1–9"; an open range keeps "level 100+"); tags: 686

## Settled so far

- [ ] `statistic_verb:MelvorBase:FishingItemGained` → **catch** — counts the statistic `FishingItemGained`; `[ catch : Raw Shrimp × 20 ]` on `skill-navigation-option/cooking`; tags: 36
- [ ] `statistic_verb:MelvorBase:CookingItemGained` → **cook** — counts the statistic `CookingItemGained`; `[ cook : Shrimp × 10 ]` on `combat-navigation-option/combat`; tags: 9
- [ ] `statistic_verb:MelvorBase:BankItemFound` → **find** — counts the statistic `BankItemFound`; `[ find : Map to Ashen Lands ]` on `agility-course/ashen-lands-trail`; tags: 16
- [ ] `statistic_verb:MelvorBase:FarmingItemGained` → **harvest** — counts the statistic `FarmingItemGained`; `[ harvest : Potato × 1,000 ]` on `mastery-guild-task/farming-task7`; tags: 81
- [ ] `statistic_verb:MelvorBase:FarmingRecipeHarvested` → **harvest** — counts the statistic `FarmingRecipeHarvested`; `[ harvest : Penril Herb ]` on `skill-navigation-option/herblore`; tags: 2
- [ ] `statistic_verb:MelvorBase:CombatEnemyKilled` → **kill** — counts the statistic `CombatEnemyKilled`; `[ kill : Hobgolbin × 15 ]` on `dungeon/hobgolbin-camp`; tags: 15
- [ ] `statistic_verb:MelvorBase:BeastcraftingItemGained` → **make** — counts the statistic `BeastcraftingItemGained`; `[ make : Gar Belra Ring ]` on `mastery-guild-task/beastcrafting-task13`; tags: 12
- [ ] `statistic_verb:MelvorBase:CraftingItemGained` → **make** — counts the statistic `CraftingItemGained`; `[ make : Basic Snare × 5 ]` on `skill-navigation-option/hunting`; tags: 73
- [ ] `statistic_verb:MelvorBase:FletchingItemGained` → **make** — counts the statistic `FletchingItemGained`; `[ make : Normal Bow × 100 ]` on `mastery-guild-task/fletching-task1`; tags: 115
- [ ] `statistic_verb:MelvorBase:HerbloreItemGained` → **make** — counts the statistic `HerbloreItemGained`; `[ make : Woodcutting Potion P1-A × 1,000 ]` on `herblore-recipe/woodcutting-potion-p2-a`; tags: 100
- [ ] `statistic_verb:MelvorBase:RunecraftingItemGained` → **make** — counts the statistic `RunecraftingItemGained`; `[ make : Air Rune × 2,500 ]` on `mastery-guild-task/runecrafting-task1`; tags: 20
- [ ] `statistic_verb:MelvorBase:SmithingItemGained` → **make** — counts the statistic `SmithingItemGained`; `[ make : Stone Sword ]` on `combat-navigation-option/combat`; tags: 9
- [ ] `statistic_verb:MelvorBase:MiningItemGained` → **mine** — counts the statistic `MiningItemGained`; `[ mine : Coal × 20,000 ]` on `thieving-distraction/coal-miner`; tags: 7
- [ ] `statistic_verb:MelvorBase:AstrologyTimesEventObserved` → **observe** — counts the statistic `AstrologyTimesEventObserved`; `[ observe : Ameria Observation ]` on `fishing-recipe/moonlit-stream`; tags: 32
- [ ] `statistic_verb:MelvorBase:HuntingAnimalSpeciesTrapped` → **trap** — counts the statistic `HuntingAnimalSpeciesTrapped`; `[ trap : Tame Elk ]` on `ranching-animal/elk`; tags: 9
- [ ] `statistic_verb:MelvorBase:HuntingAnimalTrapped` → **trap** — counts the statistic `HuntingAnimalTrapped`; `[ trap : Gar Torag × 25 ]` on `thieving-distraction/veteran-hunter`; tags: 3
- [ ] `statistic_noun:MelvorBase:AstrologyTotalMajorNodesUnlocked` → **major nodes** — the chip in place of a thing, for `AstrologyTotalMajorNodesUnlocked`; `[ unlock : major nodes × 4 ]` on `mastery-guild-task/astrology-task7`; tags: 6
- [ ] `statistic_noun:MelvorBase:AstrologyTotalMinorNodesUnlocked` → **minor nodes** — the chip in place of a thing, for `AstrologyTotalMinorNodesUnlocked`; `[ unlock : minor nodes × 8 ]` on `mastery-guild-task/astrology-task13`; tags: 6
- [ ] `lead_word:after` → **after** — leads the pill of follows_task; `[ after : Cut Normal Tree × 200 (Novice) ]` on `mastery-guild-task/woodcutting-task2`; tags: 1,520
- [ ] `lead_word:apply` → **apply** — leads the pill of goal.apply_effect; `[ apply : Stun × 80 ]` on `mastery-guild-task/strength-task109`; tags: 10
- [ ] `lead_word:brew` → **brew** — leads the pill of goal.brew; `[ brew : Skilling Potions × 15,000  Potency 1 (P1) ]` on `mastery-guild-task/herblore-task14`; tags: 168
- [ ] `lead_word:burn` → **burn** — leads the pill of goal.burn; `[ burn : Treant Remains × 25 ]` on `quest/mq7`; tags: 45
- [ ] `lead_word:clear` → **clear** — leads the pill of goal.clear; `[ clear : Abyssal Vault ]` on `quest/mq12`; tags: 1
- [ ] `lead_word:complete` → **complete** — leads the pill of goal.complete_course, goal.complete_step; `[ complete : Abyssal Vault Escape ]` on `quest/mq12`; tags: 89
- [ ] `lead_word:cook` → **cook** — leads the pill of goal.cook; `[ cook : Shrimp × 250 ]` on `mastery-guild-task/cooking-task7`; tags: 125
- [ ] `lead_word:cut` → **cut** — leads the pill of goal.cut; `[ cut : Wood Debris ]` on `quest/mq3`; tags: 50
- [ ] `lead_word:equip` → **equip** — leads the pill of goal_trigger.equipped, goal_trigger.toolbelt, unlocked_by.equipped, unlocked_by.toolbelt; `[ equip : Abyssal Vault Key Mould ]` on `artisan-recipe/abyssal-vault-key`; tags: 201
- [ ] `lead_word:fish` → **fish** — leads the pill of goal.fish; `[ fish : Shallow Pools × 200 ]` on `mastery-guild-task/fishing-task7`; tags: 69
- [ ] `lead_word:harvest` → **harvest** — leads the pill of goal.harvest; `[ harvest : Oak Tree ]` on `mastery-guild-task/farming-task88`; tags: 51
- [ ] `lead_word:make` → **make** — leads the pill of goal.make; `[ make : Climbing Hook × 6 ]` on `quest/mq4`; tags: 175
- [ ] `lead_word:mine` → **mine** — leads the pill of goal.mine; `[ mine : Stone Debris ]` on `quest/mq3`; tags: 77
- [ ] `lead_word:observe` → **observe** — leads the pill of goal.observe; `[ observe : Ceedyr's Pathway ]` on `quest/mq14`; tags: 3
- [ ] `lead_word:pet` → **pet** — leads the pill of goal.pet_animal; `[ pet : animals × 10 ]` on `mastery-guild-task/ranching-task135`; tags: 6
- [ ] `lead_word:pickpocket` → **pickpocket** — leads the pill of goal.pickpocket, goal.pickpocket_type; `[ pickpocket : Capital Guard ]` on `quest/mq10`; tags: 78
- [ ] `lead_word:plant` → **plant** — leads the pill of goal.plant; `[ plant : Corn ]` on `quest/mq16`; tags: 3
- [ ] `lead_word:preserve` → **preserve** — leads the pill of goal.preserve; `[ preserve : Adamantite Bar × 80 ]` on `mastery-guild-task/smithing-task37`; tags: 51
- [ ] `lead_word:trap` → **trap** — leads the pill of goal.trap, goal.trap_in; `[ trap : Prisoner Wagon ]` on `quest/mq9`; tags: 102
- [ ] `lead_word:unlock` → **unlock** — leads the pill of goal_while.major_nodes, goal_while.minor_nodes, goal_while.pet_unlocked; `[ unlock : Syllia × 2 ]` on `quest/mq17`; tags: 124
- [ ] `chip_word:with bait` → **with bait** — a chip where the goal's `using_bait` flag is set; `[ trap : Wild Chicken × 10 ]` on `mastery-guild-task/hunting-task60`; tags: 32
- [ ] `chip_word:without failing` → **without failing** — a chip where the goal's `without_fail` flag is set; `[ trap : Bushland Rabbit × 5 ]` on `mastery-guild-task/hunting-task92`; tags: 32
- [ ] `icon_word:unlock` → **unlock** — said for the `unlock` symbol; tags: 16
- [ ] `icon_word:quest` → **quest** — said for the `quest` symbol; tags: 66
- [ ] `icon_word:shop` → **buy** — said for the `shop` symbol; tags: 376
- [ ] `icon_word:guild` → **Mastery Guild** — said for the `guild` symbol; tags: 3,969
- [ ] `icon_word:shown` → **shown when** — said for the `shown` symbol; tags: 171
- [ ] `icon_word:pay` → **pay once** — said for the `pay` symbol; tags: 0
- [ ] `display_word:or` → **or** — between alternatives; tags: 91
- [ ] `display_word:through` → **through** — before the parent a condition comes through; tags: not counted per tag
- [ ] `display_word:level` → **level** — before a level range, and between a skill and its level for screen readers; tags: 811
- [ ] `display_word:of` → **of** — between a level and its cap, for screen readers; tags: not counted per tag
- [ ] `display_word:none` → **No requirement** — a thing with no requirement, for screen readers; tags: not counted per tag
- [ ] `display_word:none_mark` → **—** — what shows for a thing with no requirement; tags: not counted per tag
- [ ] `display_word:monsters` → **monsters** — the chip of a kill of any monster; tags: 442
- [ ] `display_word:items` → **items** — the chip of a goal on any item; tags: 6
- [ ] `display_word:animals` → **animals** — the chip of a goal on any animal; tags: 6
- [ ] `display_word:armour` → **armour** — before the enemy's armour range; tags: 16
- [ ] `display_word:ward` → **ward** — before the enemy's ward range; tags: 9
- [ ] `display_word:points` → **points** — after a guild rank's points; tags: 175
- [ ] `display_word:do` → **Do** — labels a quest's goal line; tags: not counted per tag
- [ ] `display_word:while` → **While** — labels a quest's held condition; tags: not counted per tag
- [ ] `display_word:cap_note` → **Each level's bar runs from 0 to the level cap, {cap}: {origin}.** — the note under a table of level bars; tags: not counted per tag
