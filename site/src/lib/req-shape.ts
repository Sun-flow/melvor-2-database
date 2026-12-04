// The shape of a requirement pill (docs/display-methods.md), worked out from a requirement's data
// (req_data from m2db/server.py): its lead and the chips it names. Pure: no markup. Req.astro draws
// a shape; ReqList.astro uses leadKey to put alternatives of one kind in one pill.
import { num } from './format';

export interface Thing { uid: number | null; name: string }
export interface Chip { thing: Thing | null; figure?: string | null }
/** A lead is a symbol (`icon`) or, where an action says it better, a word (`word`: equip, kill...). */
export interface Shape { icon?: string; word?: string; skill?: string | null; chips: Chip[]; label?: string | null }

const STATS = new Set(['ItemStatistic', 'EnemyStatistic', 'DungeonStatistic', 'SlayerMasterStatistic', 'AstrologyEventStatistic',
  'HuntingAnimalStatistic', 'HuntingAnimalSpecies', 'CurrencyStatistic', 'AgilityCourseStatistic', 'FarmingRecipe']);
const times = (v: number | null) => (v != null && v > 1 ? '× ' + num(v) : null);

/** A level drawn as a level pill rather than a shape. */
export const isLevel = (r: any): boolean =>
  (r.type === 'Level' && !!r.entity && r.level != null) || (r.type === 'AgilityTechniqueLevel' && !!r.target && r.level != null);

export function shapeOf(r: any): Shape | null {
  if (r.type === 'AstrologyMajorNodeUnlocked' && r.target) return { icon: 'unlock', chips: [{ thing: r.constellation }, { thing: r.target }] };
  if (r.type === 'QuestComplete' && r.target) return { icon: 'quest', chips: [{ thing: r.target, figure: 'completed' }] };
  if ((r.type === 'QuestStepActive' || r.type === 'QuestTaskGoalActive') && r.target)
    return { icon: 'quest', chips: [{ thing: r.target }], label: r.step ? 'Step ' + r.step : null };
  if (r.type === 'ShopPurchase' && r.target) return { icon: 'shop', chips: [{ thing: r.target, figure: times(r.value) }] };
  if (r.type === 'MasteryGuildRank' && r.target) return { icon: 'guild', skill: r.entity, chips: [{ thing: r.target }] };
  if (r.type === 'EquipmentItemEquipped' && r.target) return { word: 'equip', chips: [{ thing: r.target, figure: times(r.value) }] };
  if (r.type === 'ToolbeltItemEquipped' && r.target) return { word: 'equip', skill: r.entity, chips: [{ thing: r.target, figure: times(r.value) }] };
  if (STATS.has(r.type) && r.target && r.statistic_verb && r.value != null)
    return { word: r.statistic_verb, chips: [{ thing: r.target, figure: times(r.value) }] };
  if ((r.type === 'CharacterUsingStance' || r.type === 'CharacterUsingCombatStyle') && r.target) return { word: 'use', chips: [{ thing: r.target }] };
  if (r.type === 'AgilityNumTechniquesLevel' && r.count != null && r.level != null)
    return { word: 'techniques', skill: r.entity, chips: [], label: num(r.count) + ' at level ' + num(r.level) };
  return null;
}

/** Two requirements with the same lead key can share one pill as alternatives ("equip: A or B"). */
export function leadKey(r: any): string | null {
  if (isLevel(r)) return null;
  const s = shapeOf(r);
  return s ? [r.type, s.word ?? s.icon, s.skill ?? ''].join('|') : null;
}

/** Alternatives' chips for one pill: a leading chip the same as the first alternative's is said once. */
export function alternativeChips(shapes: Shape[]): { chips: Chip[]; label?: string | null }[] {
  const first = shapes[0]?.chips[0]?.thing?.uid ?? null;
  return shapes.map((s, i) => {
    const sameLead = i > 0 && first != null && s.chips[0]?.thing?.uid === first && (s.label || s.chips.length > 1);
    return { chips: sameLead ? s.chips.slice(1) : s.chips, label: s.label };
  });
}
