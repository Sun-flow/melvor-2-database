// A table described as data: its columns say what they hold, and the renderer (RankTable.astro)
// draws whatever it is given. Today the pages write these descriptions. The skill tables already
// get `kind` for each column from m2db/tables.py, and the aim is for the export to supply the rest
// (bar, scale, unit) as the database's metadata grows, so a new table needs no new markup.
import type { Picture } from './data';

/** What a column holds. `thing` is the row's name, linked; `bar` draws another column's number. */
export type ColumnKind = 'thing' | 'text' | 'number' | 'bar';

export interface ColumnSpec {
  key: string;
  label: string;
  kind: ColumnKind;
  /** For a bar: the number column it draws. */
  of?: string;
  /** For a bar: `max` measures against the largest in the table, `unit` against 1 (a chance). */
  scale?: 'max' | 'unit';
}

export interface RowSpec {
  key: string;
  name: string;
  to?: string | null;
  image?: Picture | null;
  /** A short line under the name. */
  note?: string | null;
  values: Record<string, number | string | null | undefined>;
}

const numberOf = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** What a bar column measures against: 1, or the largest value of its number column. */
export function barScale(rows: RowSpec[], column: ColumnSpec): number {
  if (column.scale === 'unit') return 1;
  return Math.max(0, ...rows.map((r) => numberOf(r.values[column.of ?? '']) ?? 0));
}

/** A value's share of the scale, from 0 to 1, or null when there is nothing to draw. */
export function share(value: unknown, scale: number): number | null {
  const v = numberOf(value);
  if (v == null || scale <= 0) return null;
  return Math.min(1, Math.max(0, v / scale));
}

/** Rows in order of one number column, largest first; rows without a value go last. */
export function rankBy(rows: RowSpec[], key: string): RowSpec[] {
  return rows
    .map((r, at) => ({ r, at, v: numberOf(r.values[key]) }))
    .sort((a, b) => (b.v ?? -Infinity) - (a.v ?? -Infinity) || a.at - b.at)
    .map((x) => x.r);
}

/** The note a table with bars carries, saying what the bars measure against (tenet 22). */
export function barNote(columns: ColumnSpec[]): string | null {
  const bar = columns.find((c) => c.kind === 'bar');
  if (!bar) return null;
  const of = columns.find((c) => c.key === bar.of);
  return bar.scale === 'unit'
    ? `Bars run from 0 to 100%.`
    : `Bars measure ${of ? of.label.toLowerCase() : 'each value'} against the largest in this table.`;
}
