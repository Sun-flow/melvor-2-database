// The list of names the search box looks through: skills and systems, kinds of bonus, then every thing.
import type { APIRoute } from 'astro';
import { bonuses, index, itemCategories, skills, typeLabel } from '../lib/data';

export const GET: APIRoute = () => {
  const things = index().map((r) => {
    const flags = (r.type === 'Item' ? 1 : 0) | (r.type === 'Enemy' ? 2 : 0) | (r.name_is_id === 2 ? 4 : 0);
    const pic = r.image ? r.image.thumb || r.image.src : null;
    return { n: r.name, k: typeLabel(r.type), p: r.path, ...(r.entity_name ? { e: r.entity_name } : {}), ...(flags ? { f: flags } : {}), ...(pic ? { i: pic } : {}) };
  });
  const places = skills().map((s) => ({ n: s.name, k: s.is_skill ? 'Skill' : 'System', p: s.path, f: 1 }));
  const boosts = bonuses().map((b) => ({ n: b.label, k: 'Bonus', p: b.path, f: 1 }));
  const groups = itemCategories().categories.map((c) => ({ n: c.family === 'found' || c.family === 'used' ? c.family_label + ' ' + c.label : c.label, k: 'Item category', p: c.path, ...(c.skill_name ? { e: c.skill_name } : {}), f: 1 }));
  return new Response(JSON.stringify([...places, ...boosts, ...groups, ...things]), { headers: { 'Content-Type': 'application/json' } });
};
