// The list of names the search box looks through: skills and systems, the menu and list pages,
// comparisons, kinds of bonus, item categories, then every thing. Every page must be in it:
// the build stops when one is not (astro.config.mjs).
import type { APIRoute } from 'astro';
import { bonuses, categoryTitle, index, itemCategories, readJson, skills, typeLabel } from '../lib/data';
import { bySourcePath, compareGroups } from '../lib/compare';

// The pages that are not a thing, a skill, a bonus or a category: path and title.
const PAGES = [
  ['skills', 'Skills'], ['categories', 'Item categories'], ['compare', 'Compare'], ['shop', 'Shop'],
  ['bonuses', 'Bonuses'], ['graph', 'Skill graph'], ['glossary', 'Glossary'], ['data-quality', 'Data quality'],
];

export const GET: APIRoute = () => {
  const things = index().map((r) => {
    const flags = (r.type === 'Item' ? 1 : 0) | (r.type === 'Enemy' ? 2 : 0) | (r.name_is_id === 2 ? 4 : 0);
    const pic = r.image ? r.image.thumb || r.image.src : null;
    return { n: r.name, k: typeLabel(r.type), p: r.path, ...(r.entity_name ? { e: r.entity_name } : {}), ...(flags ? { f: flags } : {}), ...(pic ? { i: pic } : {}) };
  });
  const places = skills().map((s) => ({ n: s.name, k: s.is_skill ? 'Skill' : 'System', p: s.path, f: 1 }));
  const boosts = bonuses().map((b) => ({ n: b.label, k: 'Bonus', p: b.path, f: 1 }));
  // A combat skill's Boosts category names its skill already, so its context is Combat, whose boosts hold it.
  const groups = itemCategories().categories.map((c) => {
    const e = c.family === 'boosts' && c.parent ? c.parent.label : c.skill_name;
    return { n: categoryTitle(c), k: 'Item category', p: c.path, ...(e ? { e } : {}), f: 1 };
  });
  const pages = PAGES.map(([p, n]) => ({ n, k: 'Page', p, f: 1 }));
  // The list pages, so that "prayers", "spells" or "techniques" finds the whole list.
  const lists = [
    { key: 'items', title: 'Items' }, { key: 'monsters', title: 'Monsters' },
    ...readJson<{ key: string; title: string }[]>('lists.json'),
  ].map((l) => ({ n: l.title, k: 'List', p: l.key, f: 1 }));
  const compares = compareGroups().flatMap((g) => [
    { n: g.label + ' comparison', k: 'Comparison', p: g.path, e: g.family_label },
    ...(g.by_source ? [{ n: g.label + ' by where they come from', k: 'Comparison', p: bySourcePath(g), e: g.family_label }] : []),
  ]);
  return new Response(JSON.stringify([...places, ...pages, ...lists, ...compares, ...boosts, ...groups, ...things]), { headers: { 'Content-Type': 'application/json' } });
};
