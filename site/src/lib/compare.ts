// Comparison tables, read from compare.json (written by m2db/compare.py). Used at build time only.
import { readJson } from './data';

export interface CompareThing { uid: number | null; name: string; type?: string; registered?: number }
/** One figure: `v` to sort by, `t` as the stat block shows it, and the things a descriptive cell names. */
export interface CompareCell { v: number | string; t: string; things?: CompareThing[] }
export interface CompareColumn {
  key: string; kind: 'stat' | 'rating' | 'level' | 'text' | 'number'; ref?: string; label: string; short: string;
  group: string | null; side?: string | null; format?: string | null; thing?: CompareThing | null; count: number; default: boolean;
}
export interface CompareNeed { key: string; entity: string; name: string; level: number; or: boolean }
export interface CompareRow { thing: CompareThing; needs: CompareNeed[]; cells: Record<string, CompareCell>; picks: Record<string, string[]> }
export interface ComparePick { key: string; label: string; options: { value: string; label: string; count: number }[] }
export interface CompareGroup {
  key: string; path: string; family: string; family_label: string; label: string; description: string; basis: string;
  thing: CompareThing | null; category_key: string | null; count: number; columns: CompareColumn[]; column_groups: { key: string; label: string }[];
  picks: ComparePick[]; needs: { key: string; entity: string; name: string }[]; rows: CompareRow[];
}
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

/** Header cells, left to right: a column on its own, or a game stat category over its columns. */
export type HeaderCell = { kind: 'single'; column: CompareColumn } | { kind: 'group'; key: string; label: string; columns: CompareColumn[] };
export function headerCells(group: CompareGroup): HeaderCell[] {
  const labels = new Map(group.column_groups.map((g) => [g.key, g.label]));
  const out: HeaderCell[] = [];
  for (const column of group.columns) {
    const last = out[out.length - 1];
    if (column.group && labels.has(column.group)) {
      if (last && last.kind === 'group' && last.key === column.group) last.columns.push(column);
      else out.push({ kind: 'group', key: column.group, label: labels.get(column.group)!, columns: [column] });
    } else out.push({ kind: 'single', column });
  }
  return out;
}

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
    const columns = cell.kind === 'group' ? cell.columns : [cell.column];
    out.push({
      label: cell.kind === 'group' ? cell.label : cell.column.label,
      options: columns.flatMap((c) => c.kind === 'text'
        ? [{ value: c.key + ':asc', label: c.label + ', A to Z' }]
        : [{ value: c.key + ':desc', label: c.label + ', highest first' }, { value: c.key + ':asc', label: c.label + ', lowest first' }]),
    });
  }
  return out;
}
