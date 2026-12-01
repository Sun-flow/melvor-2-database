// Contents-list entries and small helpers for the Mastery Guild and pets (m2db/guild.py):
// the guild sections of a skill's page, and the guild part of a task's, pet's or bonus's page.
import { num, plural } from './format';
import type { TocEntry } from './reverse';

/** Contents entries for a skill page's guild tasks, guild ranks and pets. */
export function skillGuildToc(g: any): TocEntry[] {
  if (!g) return [];
  return [
    g.tasks?.length ? { id: 'guild-tasks', label: 'Mastery Guild tasks', count: num(g.tasks.length) } : null,
    g.ranks?.length ? { id: 'guild-ranks', label: 'Mastery Guild ranks', count: num(g.ranks.length) } : null,
    g.pets?.length ? { id: 'pets', label: 'Pets', count: num(g.pets.length) } : null,
  ].filter(Boolean) as TocEntry[];
}

/** Whether a guild bonus's page has anything to add to its Bonuses section. */
export function rewardHasMore(g: any): boolean {
  return !!(g && (g.game_text?.length || g.coming_soon?.length || g.note));
}

/** The contents entry for the guild part of one thing's page. */
export function guildToc(d: any): TocEntry[] {
  const g = d.guild;
  if (!g) return [];
  if (g.kind === 'task') return [{ id: 'guild', label: 'Mastery Guild', count: g.chain.length ? plural(g.chain.length, 'task') : undefined }];
  if (g.kind === 'pet' && g.trigger?.skill) return [{ id: 'pet-skill', label: 'Skill' }];
  if (g.kind === 'bonus' && rewardHasMore(g)) return [{ id: 'reward', label: 'Reward' }];
  return [];
}

/** "step 2 of 5", or empty for a task that is a chain of one. */
export function chainStep(step: number, steps: number): string {
  return steps > 1 ? 'step ' + num(step) + ' of ' + num(steps) : '';
}
