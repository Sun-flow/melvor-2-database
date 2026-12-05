// Comparison tables, read from compare.json (written by m2db/compare.py). Used at build time only.
import { readJson, type Part } from './data';

export interface CompareThing { uid: number | null; name: string; type?: string; registered?: number }
/** One figure: `v` to sort by, `t` as the stat block shows it, and the things a descriptive cell names.
 *  A list cell (a "lines" column) holds its first lines as parts, how many more there are, and in `t` every line's words. */
export interface CompareCell { v: number | string; t: string; things?: CompareThing[]; lines?: Part[][]; more?: number }
export interface CompareColumn {
  key: string; kind: 'stat' | 'rating' | 'level' | 'text' | 'number' | 'bonus' | 'lines'; ref?: string; label: string; short: string;
  group: string | null; side?: string | null; format?: string | null; thing?: CompareThing | null; count: number; default: boolean;
  /** A bonus column: the key of its kind of bonus, as the Bonuses pages group it. */
  bonus?: string;
}
export interface CompareColumnGroup { key: string; label: string; bonus?: string }
export interface CompareNeed { key: string; entity: string; name: string; level: number; or: boolean; req: any }
export interface CompareRow {
  thing: CompareThing; needs: CompareNeed[]; cells: Record<string, CompareCell>; picks: Record<string, string[]>;
  /** Found in and Used in: the row's section (a family of kinds, "other" or "unsourced") and its kind (an item category key). */
  section?: string; kind?: string | null;
}
/** A section of a Found in or Used in comparison: a family of kinds of item with a group per kind, the
 *  items in none of them ("other"), or the items tagged with no source or use there ("unsourced"). */
export interface CompareSection { key: string; label: string; short: string; count: number; groups: { key: string; label: string; path: string; count: number }[] }
/** The rows of a Found in comparison by where they come from: a section per place (or per source), its sources, their items. */
export interface BySourceRow { thing: CompareThing; parts: Part[]; v: number | null }
export interface BySource {
  places: boolean; sources: number; rows: number;
  sections: { key: string; thing: CompareThing; sources: { thing: CompareThing; level: number | null; rows: BySourceRow[] }[] }[];
}
export interface ComparePick { key: string; label: string; options: { value: string; label: string; count: number }[] }
export interface CompareGroup {
  key: string; path: string; family: string; family_label: string; label: string; description: string; basis: string;
  thing: CompareThing | null; category_key: string | null; count: number; columns: CompareColumn[]; column_groups: CompareColumnGroup[];
  picks: ComparePick[]; needs: { key: string; entity: string; name: string }[]; rows: CompareRow[];
  /** The skill or system a Boosts comparison is about, and the note that replaces the general one. */
  skill?: string; skill_name?: string; note?: string | null;
  /** Boosts: Combat's comparison for a combat skill's, which it holds every row of; the combat skills' for Combat's. */
  parent?: CompareBoostsRef | null; children?: CompareBoostsRef[];
  /** Found in and Used in: how many items have no source (or no use) in the tag's skill or system. */
  unmatched?: number;
  /** Found in and Used in: the sections in page order, and the rule that puts an item in one. */
  sections?: CompareSection[]; kind_note?: string | null;
  /** Found in and Used in: the skill or system the bank tag names. */
  tag_name?: string;
  /** Found in: the same rows by where they come from, where most sources give more than one item. */
  by_source?: BySource | null;
}
export interface CompareBoostsRef { key: string; path: string; label: string; skill: string; skill_name: string; count: number }
export const UNSOURCED = 'unsourced';
/** The address of a Found in comparison grouped by where its items come from. */
export const bySourcePath = (g: CompareGroup): string => g.path + '/by-source';
export interface CompareData { families: { key: string; label: string; blurb: string }[]; groups: CompareGroup[]; note: string }

const EMPTY: CompareData = { families: [], groups: [], note: '' };
let data: CompareData | null = null;
/** Every comparison. Empty when the export predates comparisons, so the pages that link here still build. */
export function compareData(): CompareData {
  if (!data) {
    try { data = readJson<CompareData>('compare.json'); } catch (e) {
      if (e instanceof Error && /not found/.test(e.message)) data = EMPTY; else throw e;
    }
  }
  return data;
}
export const compareGroups = (): CompareGroup[] => compareData().groups;
export const compareGroup = (key: string): CompareGroup | null => compareGroups().find((g) => g.key === key) ?? null;

/** The comparison named after a thing: an equipment slot's or a weapon type's. */
export function compareOfThing(uid: number): CompareGroup | null {
  return compareGroups().find((g) => g.thing?.uid === uid) ?? null;
}
/** The comparison that holds the same things as an item category. */
export function compareOfCategory(key: string): CompareGroup | null {
  return compareGroups().find((g) => g.category_key === key) ?? null;
}
/** Every comparison where a thing (a combat stat) is a column, with that column. */
export function compareByColumnThing(uid: number): { group: CompareGroup; column: CompareColumn }[] {
  const out: { group: CompareGroup; column: CompareColumn }[] = [];
  for (const group of compareGroups()) {
    const column = group.columns.find((c) => c.thing?.uid === uid);
    if (column) out.push({ group, column });
  }
  return out;
}

/** The address query that opens a comparison sorted by a column, highest first. */
export const sortQuery = (column: CompareColumn): string =>
  '?sort=' + encodeURIComponent(column.key + (column.kind === 'text' ? ':asc' : ':desc'));

/** Header cells, left to right: a column on its own, or a game stat category (or a kind of bonus) over its columns. */
export type HeaderCell = { kind: 'single'; column: CompareColumn } | { kind: 'group'; key: string; label: string; bonus?: string; columns: CompareColumn[] };
export function headerCells(group: CompareGroup): HeaderCell[] {
  const groups = new Map(group.column_groups.map((g) => [g.key, g]));
  const out: HeaderCell[] = [];
  for (const column of group.columns) {
    const last = out[out.length - 1];
    const g = column.group ? groups.get(column.group) : undefined;
    if (g) {
      if (last && last.kind === 'group' && last.key === g.key) last.columns.push(column);
      else out.push({ kind: 'group', key: g.key, label: g.label, bonus: g.bonus, columns: [column] });
    } else out.push({ kind: 'single', column });
  }
  return out;
}

/** The comparison of the items that boost a skill or system. */
export const compareOfBoosts = (entity: string): CompareGroup | null =>
  compareGroups().find((g) => g.family === 'boosts' && g.skill === entity) ?? null;

/** Sort choices, in the select's groups: the levels a thing needs, then each column. */
export function sortChoices(group: CompareGroup): { label: string; options: { value: string; label: string }[] }[] {
  const out: { label: string; options: { value: string; label: string }[] }[] = [];
  if (group.needs.length) {
    out.push({
      label: 'Level needed',
      options: group.needs.flatMap((n) => [
        { value: 'need-' + n.key + ':desc', label: n.name + ' level needed, highest first' },
        { value: 'need-' + n.key + ':asc', label: n.name + ' level needed, lowest first' },
      ]),
    });
  }
  for (const cell of headerCells(group)) {
    // A list column counts what its count column already sorts by, so it is not offered twice.
    const columns = (cell.kind === 'group' ? cell.columns : [cell.column]).filter((c) => c.kind !== 'lines');
    if (!columns.length) continue;
    out.push({
      label: cell.kind === 'group' ? cell.label : cell.column.label,
      options: columns.flatMap((c) => c.kind === 'text'
        ? [{ value: c.key + ':asc', label: c.label + ', A to Z' }]
        : [{ value: c.key + ':desc', label: c.label + ', highest first' }, { value: c.key + ':asc', label: c.label + ', lowest first' }]),
    });
  }
  return out;
}
