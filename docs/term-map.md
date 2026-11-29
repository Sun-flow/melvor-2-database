# Term map: native view to player view

Every internal term the explorer replaces with plainer wording, in the form
`[ native view -> player view ]`. The native view is what the game's data file or the
database calls a thing, and is what Data view still shows. The player view is the
explorer's own wording.

This file is generated. Regenerate it with `python -m m2db.termmap` after changing
`m2db/labels.py`, the requirement phrases in `m2db/server.py`, or the page wording
list in `m2db/termmap.py`.

## Ways to get an item

The loader's source category (`item_sources.method`) and the group and label players see.

```
[ craft -> Make it: Made with a recipe ]
[ upgrade -> Make it: Upgraded from another item ]
[ skill_action -> Gather it: Gathered with a skill ]
[ monster_drop -> Fight for it: Dropped by a monster ]
[ dungeon_reward -> Fight for it: Dungeon completion reward ]
[ shop -> Buy it: Bought in the shop ]
[ open_container -> Open it from a container: Found inside a container ]
[ quest_reward -> Earn it as a reward: Quest reward ]
[ event -> Earn it as a reward: Given by a random event ]
[ reward_mode -> Earn it as a reward: Given by a skill's reward mode ]
```

The same groups as one-word verbs, used in answer lines and in the `how_to_get` view:

```
[ craft, upgrade -> Make ]
[ skill_action -> Gather ]
[ monster_drop, dungeon_reward -> Fight ]
[ shop -> Buy ]
[ open_container -> Open ]
[ quest_reward, event, reward_mode -> Earn ]
```

## Connections between skills

`skill_links.kind` and its label.

```
[ level_requirement -> Level gates (one: level gate) ]
[ object_requirement -> Other gates (one: other gate) ]
[ modifier -> Bonuses (one: bonus) ]
[ item_flow -> Items supplied (one: item supplied) ]
```

## Requirement sentences

A requirement is stored as a type plus data. `{target}` is the object it names, `{entity}` the skill, `{n}` a count such as "5 times".

```
[ Level -> {entity} level {level} ]
[ QuestComplete -> Complete the quest {target} ]
[ ShopPurchase -> Buy {target} in the shop ]
[ MasteryGuildRank -> Reach the {entity} Mastery Guild rank {target} ]
[ AstrologyMajorNodeUnlocked -> Unlock the Astrology node {target} ]
[ ToolbeltItemEquipped -> Have {target} in the {entity} toolbelt ]
[ EquipmentItemEquipped -> Have {target} equipped ]
[ AgilityTechniqueLevel -> {target} technique level {level} ]
[ HuntingAnimalSpecies -> Find the species {target} ]
[ *Statistic with Statistic = CombatEnemyKilled -> Kill {target} {n} ]
[ *Statistic with Statistic = CombatDungeonCompleted -> Complete {target} {n} ]
[ *Statistic with Statistic = AgilityCourseCompleted -> Complete {target} {n} ]
[ *Statistic with Statistic = SlayerMasterTasksCompleted -> Complete {count} for {target} ]
[ *Statistic with Statistic = AstrologyTimesEventObserved -> Observe {target} {n} ]
[ *Statistic with Statistic = FarmingRecipeHarvested -> Harvest {target} {n} ]
[ any other type (e.g. ItemStatistic, QuestStepActive) -> <type or statistic name split into words>: {target} x {value} ]
```

## Any page

```
[ objects.type (e.g. ArtisanRecipe) -> plain kind (e.g. Smithing recipe) ]
[ objects.ref / id (MelvorBase:RuneSword) -> hidden; the name only (Rune Sword) ]
[ objects.entity ("Owner entity") -> Belongs to ]
[ objects.about_entity -> Is about ]
[ objects.in_game = 0 -> Not listed in the game ]
[ json_path ("src") -> Found at (Data view only) ]
[ entity_basis / in_game_basis -> How that was decided (Data view only) ]
[ graph neighbourhood ("Show in graph") -> Show connections ]
[ refs_out / refs_in, raw JSON, EntityConfig memberships -> hidden behind "Show technical details" ]
[ requirements -> What you need ]
[ item_sources rows of this object ("produces") -> What it gives ]
[ item_uses role = consume + currency_amounts ("consumes") -> What it costs ]
[ modifiers -> Bonuses it gives ]
[ modifiers.target_entity -> Applies to ]
[ modifier with no template sentence (stats_type.stat_name = value) -> <Stat name>: <value> (the game's data has no sentence for this one) ]
[ locations (objects that list this one) -> Where it is found ]
```

## Item page

```
[ item_sources (acquisition tree) -> How to get it ]
[ item_sources.method grouped -> Make it / Gather it / Fight for it / Buy it / Open it from a container / Earn it as a reward ]
[ no rows in item_sources -> Unknown: nothing in the game's data produces this item ]
[ items.sells_for_quantity + sells_for_currency (SellsFor) -> Sells for ]
[ items.capabilities (Equipment, Weapon, Toolbelt ...) -> Item features ]
[ item_uses ("Used in") -> What it is used for ]
[ item_uses.role = consume -> Ingredient or cost for ]
[ item_uses.role = requirement -> Required by ]
[ item_uses.role = reference -> Mentioned by ]
[ inputs of a source (Ingredients.Items) -> Uses ]
[ other_requirements of a source -> Also needs ]
[ qty_min / qty_max -> Amount ("3 at a time", "25-100") ]
[ locations of a monster source -> Where ]
```

## Chances

```
[ item_sources.chance_estimate -> a percentage, plus "about 1 in N" below 10% ]
[ chance_estimate = 1 -> Always ]
[ chance_estimate IS NULL -> No single figure (with the reason from chance_basis) ]
[ chance_basis -> How is this worked out? ]
[ item_sources.chance (entry Chance) -> Chance given for this entry ]
[ item_sources.weight_share -> Share of its drop list ]
[ drop_tables.roll_chance -> Chance the list is rolled ]
[ method = monster_drop -> per kill ]
[ method = dungeon_reward -> per completion ]
[ method = open_container -> per container opened ]
[ method = shop -> per purchase ]
[ any other method -> each time ]
```

## Monster page

```
[ Enemy -> Monster ]
[ monsters.levels -> Levels ]
[ locations (CombatArea, Dungeon, SlayerMaster) -> Where to find it ]
[ item_sources of the monster -> Drops ]
[ Drops.FixedItems (no chance, no weight) -> Dropped without a roll ]
[ currency_amounts role = produce -> Currency dropped ]
[ drop_tables (weighted) -> Drop list ]
[ drop_tables.roll_chance -> This list is rolled N% of the time ]
```

## Skill page

```
[ entity (is_skill = 1) -> Skill ]
[ entity (is_skill = 0) -> Other parts of the game ]
[ requirements on the skill's navigation option -> How to unlock this skill ("You need ...") ]
[ /progression here (objects with a Level requirement in their own skill) -> What you can do here, by level ]
[ /progression elsewhere -> What levels in this skill unlock elsewhere ]
[ elsewhere rows with no owner entity -> Items and other things ]
[ skill_links from this entity ("enables") -> Helps ]
[ skill_links to this entity ("enabled_by") -> Is helped by ]
[ recipes.base_experience -> XP ]
[ recipes.base_interval (milliseconds) -> seconds ]
[ requirements.level -> Lv N ]
[ entity_members / owned types -> Everything in <skill> ]
```

## Data quality page

```
[ items with no item_sources -> Items with no known source ]
[ unresolved_refs -> References that could not be matched ]
[ unclassified_item_paths -> Item mentions that were not classified ]
[ modifiers with description IS NULL -> Bonuses without a sentence ]
```

## Glossary terms

The name a concept has in the data, and the word the glossary page uses.

```
[ entity (is_skill) -> Skill ]
[ Enemy -> Monster ]
[ ArtisanRecipe, CookingRecipe, HerbloreRecipe, MiningRecipe ... -> Recipe ]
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
[ objects.entity, objects.entity_basis -> Belongs to ]
[ json_path -> Found at ]
```

## Kinds of thing (object types)

Renamed by hand because splitting the name into words reads badly:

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
