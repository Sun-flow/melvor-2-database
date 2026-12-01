// The list of names the search box looks through: every thing, then every skill and system.
import type { APIRoute } from 'astro';
import { index, skills, typeLabel } from '../lib/data';

export const GET: APIRoute = () => {
  const things = index().map((r) => {
    const flags = (r.type === 'Item' ? 1 : 0) | (r.type === 'Enemy' ? 2 : 0) | (r.name_is_id === 2 ? 4 : 0);
    return { n: r.name, k: typeLabel(r.type), p: r.path, ...(r.entity_name ? { e: r.entity_name } : {}), ...(flags ? { f: flags } : {}) };
  });
  const places = skills().map((s) => ({ n: s.name, k: s.is_skill ? 'Skill' : 'System', p: s.path, f: 1 }));
  return new Response(JSON.stringify([...places, ...things]), { headers: { 'Content-Type': 'application/json' } });
};
