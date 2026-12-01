// Contents entries for the combat sections only some pages have (see CombatSections.astro),
// in the order that component shows them, between the attacks and the set bonus.
const count = (groups: { rows: unknown[] }[]): string => groups.reduce((a, g) => a + g.rows.length, 0).toLocaleString('en-US');

export function combatMoreToc(combat: any): { id: string; label: string; count?: string }[] {
  if (!combat) return [];
  const effects = (combat.effects || []).length + (combat.set_effects || []).reduce((a: number, t: any) => a + t.effects.length, 0);
  return [
    combat.attack ? { id: 'attack', label: 'Attack' } : null,
    effects ? { id: 'effects', label: 'Effects it applies', count: effects.toLocaleString('en-US') } : null,
    (combat.attack_users || []).length ? { id: 'attack-users', label: 'Used by', count: count(combat.attack_users) } : null,
    (combat.applied_by || []).length ? { id: 'applied-by', label: 'Applied by', count: count(combat.applied_by) } : null,
  ].filter(Boolean) as { id: string; label: string; count?: string }[];
}
