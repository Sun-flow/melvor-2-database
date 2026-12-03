# Term map: native view to player view

Every internal term the explorer replaces with plainer wording, in the form
`[ native view -> player view ]`. The native view is what the game's data file or the
database calls a thing, and is what Data view still shows. The player view is the
explorer's own wording. Trees show how a page section is laid out: each branch is a
sub-section, and `row:` lists the columns of its table.

This file is generated. Regenerate it with `python -m m2db.termmap` after changing
`m2db/labels.py`, the requirement phrases in `m2db/server.py`, or the hand-written
lists in `m2db/termmap.py`.

## Acquisition: where an item comes from

`item_sources.method` is the loader's category; the explorer splits it further by the type of the source.

* **Acquisition** `[ item_sources -> Acquisition ]`
   * **Recipes** `[ method = craft: a *Recipe with Ingredients.Items (except FarmingRecipe) -> Recipes ]`
      * row: Recipe | Skill | Ingredients | Makes | XP | Time
   * **Upgrading** `[ method = upgrade: ItemUpgrade.UpgradedItem -> Upgrading ]`
      * row: Upgrade | Needs | Materials | Makes
   * **Farming** `[ method = craft on a FarmingRecipe -> Farming ]`
      * row: Crop | Skill | Planting cost | Harvest | XP
   * **Ranching** `[ method = skill_action on a RanchingAnimal -> Ranching ]`
      * row: Animal | Skill | Chance per action | Amount
   * **Gathering** `[ method = skill_action: Woodcutting/Mining/Fishing recipes, HuntingAnimal, Agility courses -> Gathering ]`
      * row: Source | Skill | Given as | Chance per action | Amount
   * **Thieving** `[ method = skill_action on a ThievingRecipe -> Thieving ]`
      * row: Target | Skill | Given as | Chance per action | Amount
   * **Combat** `[ method = monster_drop: Enemy.Drops -> Combat ]`
      * row: Monster | Area | Chance per kill | Amount
      * **Dungeon rewards** `[ method = dungeon_reward: Dungeon.Rewards -> Dungeon rewards ]`
         * row: Dungeon | Needs | Chance per completion | Amount
   * **Shop** `[ method = shop: ShopPurchase.Provides.Items -> Shop ]`
      * row: Purchase | Needs | Cost | Amount | Description | Buy limit
   * **Containers** `[ method = open_container: Item with the Openable capability -> Containers ]`
      * row: Container | Chance per open | Amount | Comes from
   * **Quest rewards** `[ method = quest_reward: Quest.Rewards.Items -> Quest rewards ]`
      * row: Quest | Quest category | Amount
   * **Random events** `[ method = event: AstrologyItemEvent, FiremakingEvent -> Random events ]`
      * row: Event | Skill | Needs | Chance per action | Amount
   * **Skill reward modes** `[ method = reward_mode: SacrificialAnvilRewardMode, AstralOfferingsRewardMode -> Skill reward modes ]`
      * row: Mode | Skill | Needs | Chance per action | Amount

Names for the list an item sits in inside its source (first part of `item_sources.detail`), shown in the "Given as" column:

```
[ CommonDropTable -> Common loot ]
[ CompletionDropTable -> Completion loot ]
[ CompletionRewards -> Completion reward ]
[ ExtraProducts -> Species extra ]
[ JunkItem -> Junk catch ]
[ Product -> Main product ]
[ Products -> Product ]
[ RandomObstacleProducts -> Random obstacle reward ]
[ RandomProducts -> Catch ]
[ RandomProductsPerCut -> Bonus per cut ]
[ RandomProductsPerHit -> Bonus per hit ]
[ RareDropTable -> Rare loot ]
[ SpecialProducts -> Special catch ]
[ SurveyingProducts -> Surveying find ]
[ TimedCompletionRewards -> Timed completion reward ]
```

## Uses: what an item is for

`item_uses.role` plus the type of the object using the item.

* **Uses** `[ item_uses -> Uses ]`
   * **Crafting ingredient** `[ role = consume on a *Recipe (Ingredients) -> Crafting ingredient ]`
   * **Farming cost** `[ role = consume on a FarmingRecipe (Ingredients, AutomationCosts) -> Farming cost ]`
   * **Upgrade material** `[ role = consume on an ItemUpgrade (Costs) -> Upgrade material ]`
   * **Shop cost** `[ role = consume on a ShopPurchase (Costs) -> Shop cost ]`
   * **Quest hand-in** `[ role = consume on a Quest (Steps[].TasksInOrder[].Costs) -> Quest hand-in ]`
   * **Spell cost** `[ role = consume under RuneCosts (MagicSpell, Imbuement) -> Spell cost ]`
   * **Animal feed** `[ role = consume under Eats / Treats (RanchingAnimal) -> Animal feed ]`
   * **Building cost** `[ role = consume on a RanchingEnclosure or its upgrade (Costs) -> Building cost ]`
   * **Entry cost** `[ role = consume on an Agility object (EntryCost, ShortcutCosts) -> Entry cost ]`
   * **Other cost** `[ role = consume anywhere else -> Other cost ]`
   * **Skill or page unlock** `[ role = requirement on a *NavigationOption (a skill or page) -> Skill or page unlock ]`
   * **Unlock requirement** `[ role = requirement on anything else (under any *Requirements) -> Unlock requirement ]`
   * **Equipment set** `[ role = reference on an EquipmentSetBonus (Items) -> Equipment set ]`
   * **Task or quest goal** `[ role = reference under a Goal (MasteryGuildTask, Quest) -> Task or quest goal ]`
   * **Upgrade chain** `[ role = reference on an ItemUpgrade (RootItems) -> Upgrade chain ]`
   * **Other mentions** `[ role = reference anywhere else (bonus context, preferred bait …) -> Other mentions ]`

## Requirements: what you need first

`requirements.type`, grouped by what the player has to go and do.

* **Requirements** `[ requirements -> Requirements ]`
   * **Skill levels** `[ Level, AgilityTechniqueLevel, AgilityNumTechniquesLevel -> Skill levels ]`
   * **Quests** `[ QuestComplete, QuestStepActive, QuestTaskGoalActive -> Quests ]`
   * **Shop purchases** `[ ShopPurchase -> Shop purchases ]`
   * **Totals and counts** `[ EnemyStatistic, DungeonStatistic, SlayerMasterStatistic, AgilityCourseStatistic, HuntingAnimalStatistic, HuntingAnimalSpecies, FarmingRecipe, ItemStatistic, CurrencyStatistic -> Totals and counts ]`
   * **Mastery Guild rank** `[ MasteryGuildRank -> Mastery Guild rank ]`
   * **Equipment and toolbelt** `[ EquipmentItemEquipped, ToolbeltItemEquipped -> Equipment and toolbelt ]`
   * **Astrology** `[ AstrologyMajorNodeUnlocked, AstrologyEventStatistic, Astrology* -> Astrology ]`
   * **Other** `[ every other requirement type -> Other ]`

Sentences. `{target}` is the object the requirement names, `{entity}` the skill, `{n}` a count such as "5 times". Every name in a sentence is a link.

```
[ Level -> {entity} level {level} ]
[ QuestComplete -> Complete the quest {target} ]
[ QuestStepActive -> During {target}{step} | else: During the quest {target} ]
[ QuestTaskGoalActive -> During {target}{step} | else: During the quest {target} ]
[ ShopPurchase -> Buy {target} in the shop ]
[ MasteryGuildRank -> Reach the {entity} Mastery Guild rank {target} ]
[ AstrologyMajorNodeUnlocked -> Unlock the Astrology node {target} of {constellation} | else: Unlock the Astrology node {target} ]
[ ToolbeltItemEquipped -> Have {target} in the {entity} toolbelt ]
[ EquipmentItemEquipped -> Have {target} equipped ]
[ AgilityTechniqueLevel -> {entity} technique {target} at level {level} ]
[ AgilityNumTechniquesLevel -> {NumTechniques} {entity} techniques at level {level} ]
[ PrayerActive -> Have the prayer {target} active | else: Have a prayer active ]
[ DemoLocked -> Locked in the demo ]
[ HuntingAnimalSpecies -> Trap the species {target} ]
[ CharacterUsingStance -> Use the stance {target} ]
[ CharacterUsingCombatStyle -> Use the combat style {target} ]
[ ActionIsActive -> {entity} action active ]
[ FightingSlayerTask -> On a Slayer task ]
[ *Statistic with Statistic = CombatEnemyKilled -> Kill {target} {n} ]
[ *Statistic with Statistic = CombatDungeonCompleted -> Complete {target} {n} ]
[ *Statistic with Statistic = AgilityCourseCompleted -> Complete {target} {n} ]
[ *Statistic with Statistic = SlayerMasterTasksCompleted -> Complete {count} for {target} ]
[ *Statistic with Statistic = EnemyTasksCompleted -> Complete {count} of {target} ]
[ *Statistic with Statistic = AstrologyTimesEventObserved -> Observe {target} {n} ]
[ *Statistic with Statistic = FarmingRecipeHarvested -> Harvest {target} {n} ]
[ *Statistic with Statistic = HuntingAnimalSpeciesTrapped -> Trap the species {target} {n} ]
[ *Statistic with Statistic = HuntingAnimalTrapped -> Trap {target} {n} ]
[ *Statistic with Statistic = BankItemFound -> Find {target} {n} ]
[ *Statistic with Statistic = BankCurrencyFromSale -> Get {amount} {target} from bank sales ]
[ any other type or statistic with no phrase -> <type or statistic name split into words>: {target} × {value} ]
```

## Mastery Guild task names

A task has no name in the game's file, only goals. Each goal becomes a short phrase, and a task with more than one goal joins them with " · ". `{Field}` is a field of the goal's data (an object's name or a number), `{A|B|words}` the first field present or else the words, `{n}` the amount, and a `[bracketed part]` is dropped when its field is missing. The native side is the goal's `Type`, or `Type/Statistic` for a statistic threshold.

```
[ CombatKillEnemy -> Kill {Enemy|monsters}[ with {PlayerCombatStyle}] × {n} ]
[ CombatKillEnemyTime -> Kill {Enemy|monsters} within {TimeMS:s} × {n} ]
[ CombatDamageEnemy -> Damage dealt: {n} ]
[ CombatSingleHitDamage -> Hits of {MinDamage}+ damage: {n} ]
[ CombatEvadeAttacks -> Attacks evaded: {n} ]
[ CombatHealFromAutoEat -> Healed by auto eat: {n} ]
[ CombatStealHitpoints -> Hitpoints stolen: {n} ]
[ CombatDamageDealtByEffect -> Damage from {CombatEffect|effects}: {n} ]
[ CombatApplyEffect -> Apply {Effect|effects} × {n} ]
[ CombatDamageNegatedByWard -> Damage negated by ward: {n} ]
[ SpendPrayerCurrency -> {Currency|Currency} spent: {n} ]
[ ArtisanCreateRecipe -> Create {Recipe|Subcategory|Category|recipes} × {n} ]
[ ArtisanCreateRecipeGoalCategory -> Create {GoalCategory} × {n} ]
[ ArtisanCompleteStep -> Complete steps[ in {Subcategory}] × {n} ]
[ ArtisanSkipStep -> Steps skipped: {n} ]
[ ArtisanPreserveItem -> Preserve {Item|items} × {n} ]
[ PreserveHerbloreItem -> Preserve {Item|items} × {n} ]
[ PreserveCookingItem -> Cooking items preserved: {n} ]
[ HerbloreBrewPotionGroup -> Brew {PotionGroup|potions}[ {Potency}] × {n} ]
[ HerbloreBrewPotionCategory -> Brew {Category|potions}[ {Potency}] × {n} ]
[ CookRecipe -> Cook {Recipe|Subcategory|recipes} × {n} ]
[ ActionGainItem -> Gain {Item|items} × {n} ]
[ ActionGainItemValue -> Item value gained: {n}[ {Currency}] ]
[ MiningMineRock -> Mine {Recipe|rocks} × {n} ]
[ MiningEarlyBreak -> Early rock breaks: {n} ]
[ FishingFishRecipe -> Fish {Recipe|spots} × {n} ]
[ WoodcuttingCutTree -> Cut {Recipe|trees} × {n} ]
[ WoodcuttingDamageTree -> Tree damage dealt: {n} ]
[ WoodcuttingInstantCut -> Instant cuts: {n} ]
[ FiremakingBurnRecipe -> Burn {Recipe|logs} × {n} ]
[ FarmingHarvestRecipe -> Harvest {Recipe|crops} × {n} ]
[ ThievingPickpocketTargetType -> Pickpocket {TargetType|targets}[ in {Location}] × {n} ]
[ HuntingTrapAnimal -> Trap {Animal|animals}[{UsingBait?} with bait][{WithoutFail?} without failing] × {n} ]
[ HuntingTrapAnimalLocation -> Trap animals in {Location} × {n} ]
[ RanchingPetAnimal -> Pet animals × {n} ]
[ Level -> {skill} level {Level} ]
[ ItemStatistic -> {Item} gained: {n} ]
[ RanchingAnimalStatistic/RanchingAnimalTimeSpentAliveStatistic -> {Animal} time alive: {n} ]
[ SlayerMasterStatistic/SlayerMasterTasksCompleted -> {Master} tasks completed: {n} ]
[ AgilityCourseStatistic/AgilityCourseCompleted -> Complete {Course} × {n} ]
[ AstrologyEventStatistic/AstrologyTimesEventObserved -> Observe {Event} × {n} ]
[ HuntingAnimalSpecies/HuntingAnimalSpeciesTrapped -> Trap species {Species} × {n} ]
[ ValueStatistic/AstrologyTotalMajorNodesUnlocked -> Major nodes unlocked: {n} ]
[ ValueStatistic/AstrologyTotalMinorNodesUnlocked -> Minor nodes unlocked: {n} ]
[ AstrologyMajorNodeUnlockCount -> {Constellation} major nodes: {n} ]
[ AstrologyMinorNodeUnlockCount -> {Constellation} minor nodes: {n} ]
[ PetUnlocked -> Unlock pet {Pet} ]
[ AgilityTechniqueLevel -> {Technique} technique level {Level} ]
[ AgilityNumTechniquesLevel -> {NumTechniques} techniques at level {Level} ]
[ AgilityShortcutsCreated -> Shortcuts created: {n} ]
[ HuntingMaxLevelAnimals -> Animals at level {Level}: {Count} ]
[ HuntingUniqueRareSpeciesFound -> Rare species found: {n} ]
[ HuntingUniqueCollectablesFound -> Collectables found: {n} ]
[ EquipmentItemEquipped -> {Item} equipped ]
[ ToolbeltItemEquipped -> {Item} in toolbelt ]
[ RanchingSameAnimalCount -> {Animal} × {MinimumCount}[{SameEnclosure?} in one enclosure] ]
```

A goal type with no phrase is shown as its own name split into words.

## Connections between skills

`skill_links.kind` and its label.

```
[ level_requirement -> Level requirements (one: level requirement) ]
[ object_requirement -> Other requirements (one: other requirement) ]
[ modifier -> Bonuses (one: bonus) ]
[ item_flow -> Items supplied (one: item supplied) ]
```

## Any page

```
[ objects.type (e.g. ArtisanRecipe) -> Type, in plain words (e.g. Smithing recipe) ]
[ objects.ref / id (MelvorBase:RuneSword) -> hidden; the name only (Rune Sword) ]
[ objects.name_is_id = 1 (the id stands in for a name) -> no display name in the game data ]
[ objects.name_is_id = 2 (Mastery Guild tasks, item upgrades) -> name written by the explorer ]
[ objects.entity ("Owner entity") on an object page -> Part of ]
[ objects.entity in a Uses table -> Used in ]
[ objects.entity in an Acquisition table -> Skill ]
[ objects.type as a table column or filter -> Type ]
[ objects.type in a Uses table -> dropped; shown as a small note only where one skill or system has sources of different types ]
[ objects.about_entity -> Is about ]
[ objects.in_game = 0 -> Not listed in the game ]
[ json_path -> Found at (Data view only) ]
[ entity_basis / in_game_basis -> How that was decided (Data view only) ]
[ graph neighbourhood of one object -> Connections ("Show connections") ]
[ refs_out / refs_in, raw JSON, EntityConfig memberships -> hidden behind "Show technical details" ]
[ requirements -> Requirements ]
[ requirements.field = Requirements / UnlockRequirements / AccessRequirements -> General / To unlock / To access (headings shown only where several fields exist) ]
[ item_sources rows of this object ("produces") -> Output ]
[ item_uses role = consume + currency_amounts ("consumes") -> Costs ]
[ item_uses role = requirement -> Item costs ]
[ item_uses with any other role -> Item mentions ]
[ modifiers -> Bonuses ]
[ modifiers.target_entity -> Applies to ]
[ modifier with no template sentence (stats_type.stat_name = value) -> <Stat name>: <value> (the game's data has no sentence for this one) ]
[ locations (objects that list this one) -> Locations ]
```

## Item page

```
[ item_sources -> Acquisition ]
[ item_uses -> Uses ]
[ no rows in item_sources -> Unknown: nothing in the game's data produces this item ]
[ items.sells_for_quantity + sells_for_currency (SellsFor) -> Sells for ]
[ items.capabilities (Equipment, Weapon, Toolbelt …) -> Item features ]
[ qty_min / qty_max -> Amount ("3", "25–100") ]
[ item_uses.quantity next to a name -> N × Name ("2 × Runite Bar") ]
```

## Chances

```
[ item_sources.chance_estimate -> a percentage ("15%", "0.75%"), plus "1 in N" below 10% ]
[ chance_estimate >= 0.9995 -> Always ]
[ chance_estimate IS NULL -> No single figure (with the reason in plain words) ]
[ chance_basis -> How is this worked out? (plain words; the chance_basis text itself is Data view only) ]
[ item_sources.chance (entry Chance) -> Chance given in the game's data ]
[ item_sources.weight_share -> Share of its drop list ]
[ drop_tables.roll_chance -> Chance the list is rolled ]
```

## Monster page

```
[ Enemy -> Monster ]
[ monsters.levels -> Levels ]
[ locations (CombatArea, Dungeon, SlayerMaster) -> Locations ]
[ item_sources of the monster -> Drops ]
[ Drops.FixedItems (no chance, no weight) -> Dropped without a roll ]
[ currency_amounts role = produce -> Currency dropped ]
[ drop_tables (weighted) -> Drop list ]
[ drop_tables.roll_chance -> This list is rolled N% of the time ]
```

## Skill page

```
[ entity (is_skill = 1) -> Skill ]
[ entity (is_skill = 0) -> System (listed under "Other systems") ]
[ requirements on the skill's navigation option -> Unlock ("You need …") ]
[ /progression here (objects with a Level requirement in their own skill) -> Skill unlocks ]
[ /progression elsewhere -> Global unlocks ]
[ elsewhere rows with no owner entity -> Items and other things ]
[ skill_links of this entity -> Connections ]
[ skill_links from this entity ("enables") -> Supports ]
[ skill_links to this entity ("enabled_by") -> Relies on ]
[ recipes.base_experience -> XP ]
[ recipes.base_interval (milliseconds) -> seconds ("2 s") ]
[ requirements.level -> Level N ]
[ entity_members / owned types -> Everything in <skill> ]
```

## Data quality page

```
[ items with no item_sources -> Items with no known source ]
[ unresolved_refs -> References that could not be matched ]
[ objects.entity_basis, counted -> How "Part of" was decided ]
[ objects.in_game = 0, counted by type -> Not listed in the game ]
[ unclassified_item_paths -> Item mentions that were not classified ]
[ modifiers with description IS NULL -> Bonuses without a sentence ]
```

## Glossary terms

The name a concept has in the data, and the word the glossary page uses.

```
[ entity (is_skill) -> Skill ]
[ Enemy -> Monster ]
[ ArtisanRecipe, CookingRecipe, HerbloreRecipe, MiningRecipe … -> Recipe ]
[ ShopPurchase -> Shop purchase ]
[ ItemUpgrade -> Item upgrade ]
[ Item with the Openable capability -> Container ]
[ drop_tables -> Drop list ]
[ item_sources.chance_estimate -> Chance per action ]
[ requirements -> Requirement ]
[ modifiers -> Bonus ]
[ Toolbelt capability, ToolbeltSlot -> Toolbelt ]
[ MasteryGuildTask, MasteryGuildRank, MasteryGuildBonus -> Mastery Guild ]
[ Currency -> Currency ]
[ no rows in item_sources -> Unknown ]
[ objects.in_game = 0 -> Not listed in the game ]
[ objects.entity, objects.entity_basis -> Part of ]
[ json_path -> Found at ]
```

## Types

The game's object types. Renamed by hand because splitting the name into words reads badly:

```
[ AgilityCoursePath -> Agility course path ]
[ ArtisanRecipe -> Recipe ]
[ Attack -> Special attack ]
[ CombatPassive -> Monster passive ]
[ CustomNPCIcon -> Character icon ]
[ Enemy -> Monster ]
[ EntityPage -> Game page ]
[ HuntingAnimal -> Huntable animal ]
[ ItemUpgrade -> Item upgrade ]
[ MagicSpell -> Spell ]
[ MasteryGuildBonus -> Mastery Guild bonus ]
[ MasteryGuildCategory -> Mastery Guild difficulty ]
[ MasteryGuildRank -> Mastery Guild rank ]
[ MasteryGuildTask -> Mastery Guild task ]
[ NPC -> Character ]
[ RanchingAnimal -> Ranch animal ]
[ RanchingAnimalVariant -> Ranch animal variant ]
[ RecipeCategory -> Recipe category ]
[ RecipeSubcategory -> Recipe subcategory ]
[ ShopPurchase -> Shop purchase ]
[ SpellBook -> Spellbook ]
[ ToolbeltSlotType -> Toolbelt slot type ]
```

An `ArtisanRecipe` also takes its skill's name, so it shows as "Smithing recipe", "Crafting recipe" and so on.

All other types are split into words:

```
[ AgilityCourse -> Agility course ]
[ AgilityLocation -> Agility location ]
[ AgilityObstacle -> Agility obstacle ]
[ AgilityTechnique -> Agility technique ]
[ AmmoType -> Ammo type ]
[ AstralOfferingsRewardMode -> Astral offerings reward mode ]
[ AstrologyBonusesEvent -> Astrology bonuses event ]
[ AstrologyConstellation -> Astrology constellation ]
[ AstrologyEventType -> Astrology event type ]
[ AstrologyItemEvent -> Astrology item event ]
[ AstrologyNode -> Astrology node ]
[ AstrologyNodeType -> Astrology node type ]
[ AstrologyObservationEvent -> Astrology observation event ]
[ AstrologyStarNode -> Astrology star node ]
[ AstrologyTableEvent -> Astrology table event ]
[ AttackChargingEffect -> Attack charging effect ]
[ AttackCountingEffect -> Attack counting effect ]
[ AttackStance -> Attack stance ]
[ BankNavigationOption -> Bank navigation option ]
[ BankTagCategory -> Bank tag category ]
[ BleedEffect -> Bleed effect ]
[ CombatArea -> Combat area ]
[ CombatAreaBackground -> Combat area background ]
[ CombatAreaCategory -> Combat area category ]
[ CombatAreaDifficulty -> Combat area difficulty ]
[ CombatLevel -> Combat level ]
[ CombatNavigationOption -> Combat navigation option ]
[ CombatStat -> Combat stat ]
[ CombatStatCategory -> Combat stat category ]
[ CombatStyle -> Combat style ]
[ CombatTriangleBonus -> Combat triangle bonus ]
[ CookingRecipe -> Cooking recipe ]
[ Currency -> Currency ]
[ DamageOverTimeEffect -> Damage over time effect ]
[ DamageType -> Damage type ]
[ DaySegment -> Day segment ]
[ Dungeon -> Dungeon ]
[ Element -> Element ]
[ ElementalBonus -> Elemental bonus ]
[ EndOfTurnDamageEffect -> End of turn damage effect ]
[ EndOfTurnHealingEffect -> End of turn healing effect ]
[ EquipmentSetBonus -> Equipment set bonus ]
[ EquipmentSlot -> Equipment slot ]
[ EquipmentType -> Equipment type ]
[ FarmingCategory -> Farming category ]
[ FarmingMillCategory -> Farming mill category ]
[ FarmingPlot -> Farming plot ]
[ FarmingRecipe -> Farming recipe ]
[ FiremakingBonfire -> Firemaking bonfire ]
[ FiremakingEvent -> Firemaking event ]
[ FiremakingRecipe -> Firemaking recipe ]
[ FishingLocation -> Fishing location ]
[ FishingRecipe -> Fishing recipe ]
[ GrainMill -> Grain mill ]
[ GrainMillRecipe -> Grain mill recipe ]
[ HerblorePotionClass -> Herblore potion class ]
[ HerblorePotionGroup -> Herblore potion group ]
[ HerblorePotionPotency -> Herblore potion potency ]
[ HerbloreRecipe -> Herblore recipe ]
[ HuntingAnimalSpecies -> Hunting animal species ]
[ HuntingJournalBonus -> Hunting journal bonus ]
[ HuntingLocation -> Hunting location ]
[ HuntingTool -> Hunting tool ]
[ HuntingTrapType -> Hunting trap type ]
[ Imbuement -> Imbuement ]
[ Item -> Item ]
[ LegacySidebarCategory -> Legacy sidebar category ]
[ LegacySkillNavigationOption -> Legacy skill navigation option ]
[ LoadoutSlot -> Loadout slot ]
[ MiningRecipe -> Mining recipe ]
[ MiningRecipeCategory -> Mining recipe category ]
[ MusicTrack -> Music track ]
[ OvergrowthEffect -> Overgrowth effect ]
[ Pet -> Pet ]
[ Prayer -> Prayer ]
[ PrayerSlot -> Prayer slot ]
[ PrayerSlotType -> Prayer slot type ]
[ Quest -> Quest ]
[ QuestCategory -> Quest category ]
[ QuestsNavigationOption -> Quests navigation option ]
[ RanchingCategory -> Ranching category ]
[ RanchingEnclosure -> Ranching enclosure ]
[ RanchingEnclosureUpgrade -> Ranching enclosure upgrade ]
[ RanchingLand -> Ranching land ]
[ RandomMagnitudeEffect -> Random magnitude effect ]
[ RareBonusesEvent -> Rare bonuses event ]
[ RecipeGoalCategory -> Recipe goal category ]
[ SacrificialAnvilRewardMode -> Sacrificial anvil reward mode ]
[ ShopCategory -> Shop category ]
[ ShopNavigationOption -> Shop navigation option ]
[ ShopSubcategory -> Shop subcategory ]
[ SimpleNavigationOption -> Simple navigation option ]
[ SkillNavigationOption -> Skill navigation option ]
[ SlayerMaster -> Slayer master ]
[ StackingEffect -> Stacking effect ]
[ StunEffect -> Stun effect ]
[ ThievingDistraction -> Thieving distraction ]
[ ThievingHeistBonus -> Thieving heist bonus ]
[ ThievingLocation -> Thieving location ]
[ ThievingRecipe -> Thieving recipe ]
[ ThievingRecipeType -> Thieving recipe type ]
[ ToolbeltSlot -> Toolbelt slot ]
[ ToolbeltSlotCategory -> Toolbelt slot category ]
[ TurnCountingEffect -> Turn counting effect ]
[ WeaponType -> Weapon type ]
[ WeatherType -> Weather type ]
[ WoodcuttingRecipe -> Woodcutting recipe ]
[ WoodcuttingRecipeCategory -> Woodcutting recipe category ]
```
