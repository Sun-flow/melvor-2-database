// Reads the files written by `python -m m2db.export`. Used at build time only.
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.env.M2_EXPORT || path.resolve(process.cwd(), '..', 'data', 'export');

export interface Summary {
  uid: number; type: string; id: string; name: string;
  entity: string | null; entity_name: string | null;
  registered: number; path?: string;
}
/** A picture copied from the game: its file under /img, its size, and a small copy if there is one. */
export interface Picture { src: string; w: number; h: number; thumb?: string; tw?: number; th?: number }
export interface IndexRow extends Summary {
  description: string | null; name_is_id: number; activity: string | null; path: string; image: Picture | null;
}
/** A piece of a sentence: plain text, or a link to a thing (uid, and optionally a section of its
 *  page: hash), a skill (entity) or another page (path). */
export interface Part { t: string; uid?: number; hash?: string; entity?: string; path?: string; told?: string }
export interface SkillRow { id: string; name: string; is_skill: number; object_count: number; level_cap: number | null; path: string; image: Picture | null }

const cache = new Map<string, unknown>();
export function readJson<T>(rel: string): T {
  if (!cache.has(rel)) {
    const full = path.join(ROOT, rel);
    if (!fs.existsSync(full)) throw new Error(full + ' not found. Run:  python -m m2db.export');
    cache.set(rel, JSON.parse(fs.readFileSync(full, 'utf8')));
  }
  return cache.get(rel) as T;
}
/** One thing's page data. Not cached: there are thousands and each is read once. */
export function readObject(uid: number): any {
  return JSON.parse(fs.readFileSync(path.join(ROOT, 'object', uid + '.json'), 'utf8'));
}

export const index = (): IndexRow[] => readJson<IndexRow[]>('index.json');
export const skills = (): SkillRow[] => readJson<{ entities: SkillRow[] }>('skills.json').entities;
export const labels = (): any => readJson('labels.json');
export const meta = (): any => readJson('meta.json');

let byUid: Map<number, IndexRow> | null = null;
let bySkill: Map<string, SkillRow> | null = null;
export function rowOfUid(uid: number): IndexRow | null {
  if (!byUid) byUid = new Map(index().map((r) => [r.uid, r]));
  return byUid.get(uid) ?? null;
}
export function skillOf(entity: string): SkillRow | null {
  if (!bySkill) bySkill = new Map(skills().map((s) => [s.id, s]));
  return bySkill.get(entity) ?? null;
}

/** A site address for a page path such as "item/coal". The empty path is the home page. */
export function href(pagePath: string): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const clean = pagePath.replace(/^\/|\/$/g, '');
  return clean ? base + '/' + clean + '/' : base + '/';
}
export function hrefUid(uid: number): string | null {
  const row = rowOfUid(uid);
  return row ? href(row.path) : null;
}
/** A skill's or system's picture. A system with none of its own (Combat, Shop, Quests) uses
 *  the picture of the game's bank tag of the same id, as the Found in and Used in tags do. */
let tagPics: Map<string, Picture | null> | null = null;
export function skillImage(entity: string): Picture | null {
  const own = skillOf(entity)?.image;
  if (own) return own;
  if (!tagPics) tagPics = new Map(index().filter((r) => r.type === 'BankTagCategory').map((r) => [r.id, r.image ?? null]));
  return tagPics.get(entity.split(':').pop() || '') ?? null;
}
export function hrefSkill(entity: string): string | null {
  const s = skillOf(entity);
  return s ? href(s.path) : null;
}

export function typeLabel(type: string): string {
  return labels().types[type] || type;
}

/** Limit a build to some types while developing: M2_ONLY=item,enemy */
export function wanted(row: IndexRow): boolean {
  const only = (process.env.M2_ONLY || '').toLowerCase().split(',').filter(Boolean);
  return !only.length || only.includes(row.path.split('/')[0]);
}

/** The short "how to get it" answer for an item, for showing beside an ingredient. */
export interface Headline { unknown: boolean; lines: { label: string; text: string; parts?: Part[]; more?: number }[] }
const headlines = new Map<number, Headline | null>();
export function headlineOf(uid: number): Headline | null {
  if (!headlines.has(uid)) {
    const row = rowOfUid(uid);
    const guide = row && row.type === 'Item' ? readObject(uid).guide : null;
    headlines.set(uid, guide ? { unknown: !!guide.unknown, lines: guide.unknown ? [] : guide.headline } : null);
  }
  return headlines.get(uid) ?? null;
}

/** One kind of bonus (Stealth, Max hit %...) and everything that gives it. */
export interface Bonus {
  key: string; path: string; label: string; stat: string; combat_stat: string | null;
  count: number; item_count: number; applies_to: string[]; example: string | null; rows: any[];
}
export const bonuses = (): Bonus[] => readJson<{ bonuses: Bonus[] }>('bonuses.json').bonuses;
let bonusByModifier: Map<number, Bonus> | null = null;
/** The bonus page that lists a given bonus row, by the row's id. */
export function bonusOfModifier(id: number): Bonus | null {
  if (!bonusByModifier) {
    bonusByModifier = new Map();
    for (const b of bonuses()) for (const r of b.rows) bonusByModifier.set(r.modifier_id, b);
  }
  return bonusByModifier.get(id) ?? null;
}
let bonusByKind: Map<string, Bonus> | null = null;
/** The bonus page of a kind of bonus, by its key ("FlatStealth", "FlatCombatStatValue.Lifesteal"). */
export function bonusOfKey(key: string): Bonus | null {
  if (!bonusByKind) bonusByKind = new Map(bonuses().map((b) => [b.key, b]));
  return bonusByKind.get(key) ?? null;
}

/** The picture of a thing, if the game has one. */
export function imageOf(uid: number): Picture | null {
  return rowOfUid(uid)?.image ?? null;
}
/** An item's picture: every link to an item shows it, so an item reads the same everywhere. */
export function itemImageOf(uid: number): Picture | null {
  const row = rowOfUid(uid);
  return row && row.type === 'Item' ? row.image ?? null : null;
}
/** The address of a picture file. */
export function imgSrc(file: string): string {
  return import.meta.env.BASE_URL.replace(/\/$/, '') + '/img/' + file;
}

/** A group of items (Torso, Wand, Bars, Seeds...) and the items in it. */
export interface ItemCategory {
  key: string; path: string; family: string; family_label: string; label: string; description: string;
  basis: string; thing: Summary | null; skill?: string; skill_name?: string; count: number; items: Summary[];
  parent: { key: string; path: string; label: string } | null;
  children: { key: string; path: string; label: string; count: number; skill?: string | null }[];
  same_as: { key: string; path: string; label: string; family_label: string } | null;
  also: { key: string; path: string; label: string; family_label: string }[];
}
export interface ItemCategories {
  families: { key: string; label: string; blurb: string }[]; categories: ItemCategory[]; note: string;
}
export const itemCategories = (): ItemCategories => readJson<ItemCategories>('categories.json');
/** A category's title. "Smithing" is a Found in, a Used in and a Boosts tag, so those three
 *  families carry their name in it: "Boosts Smithing". */
export const categoryTitle = (c: { family: string; family_label: string; label: string }): string =>
  ['found', 'used', 'boosts'].includes(c.family) ? c.family_label + ' ' + c.label : c.label;
/** A skill's Boosts category: the items with a bonus that names it. */
export const boostsCategoryOf = (entity: string): ItemCategory | null =>
  itemCategories().categories.find((c) => c.family === 'boosts' && c.skill === entity) ?? null;
/** Rows with their subgroups: each top-level row, then its children in its `children` order (and
 *  theirs), marked with their depth. A row whose parent is not among the rows stays at the top. */
export function nestRows<T extends { key: string; parent?: { key: string } | null; children?: { key: string }[] }>(rows: T[]): { row: T; depth: number }[] {
  const byKey = new Map(rows.map((r) => [r.key, r]));
  const out: { row: T; depth: number }[] = [];
  const put = (r: T, depth: number) => {
    out.push({ row: r, depth });
    for (const k of r.children ?? []) { const c = byKey.get(k.key); if (c) put(c, depth + 1); }
  };
  for (const r of rows) if (!(r.parent && byKey.has(r.parent.key))) put(r, 0);
  return out;
}
