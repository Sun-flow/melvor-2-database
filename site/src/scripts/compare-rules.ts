// Rules for comparison tables, with no page access (design tenet 63). compare-view.ts wires them up.

export interface SortChoice { key: string; desc: boolean }

/** "stab-defence-bonus:desc" as a key and a direction. Null for the default (name) order. */
export function parseSort(choice: string | null | undefined): SortChoice | null {
  if (!choice) return null;
  const at = choice.lastIndexOf(':');
  if (at <= 0) return null;
  const dir = choice.slice(at + 1);
  return dir === 'asc' || dir === 'desc' ? { key: choice.slice(0, at), desc: dir === 'desc' } : null;
}

/** Items ordered by a value each gives. Items with no value stay last; ties keep their order. */
export function orderBy<T>(items: T[], valueOf: (item: T) => string | null | undefined, desc: boolean): T[] {
  const sign = desc ? -1 : 1;
  return items
    .map((item, at) => ({ item, at, v: valueOf(item) }))
    .sort((a, b) => {
      const aEmpty = a.v == null || a.v === '', bEmpty = b.v == null || b.v === '';
      if (aEmpty || bEmpty) return aEmpty === bEmpty ? a.at - b.at : aEmpty ? 1 : -1;
      const x = Number(a.v), y = Number(b.v);
      const d = Number.isNaN(x) || Number.isNaN(y) ? a.v!.localeCompare(b.v!) : x - y;
      return d * sign || a.at - b.at;
    })
    .map((entry) => entry.item);
}

/** Whether a row passes the filter words and every pick list's choice. */
export function rowMatches(text: string, picks: Record<string, string[]>, words: string, chosen: Record<string, string>): boolean {
  if (words && !text.includes(words)) return false;
  return Object.entries(chosen).every(([key, value]) => !value || (picks[key] || []).includes(value));
}

/** The width of each header group over the columns that are shown; 0 hides the group. */
export function groupSpans(groups: Record<string, string[]>, shown: Set<string>): Record<string, number> {
  const out: Record<string, number> = {};
  for (const [group, keys] of Object.entries(groups)) out[group] = keys.filter((k) => shown.has(k)).length;
  return out;
}

/** "N matches", or why nothing is left. Empty when nothing narrows the list. */
export function statusText(matching: number, words: string, narrowed: boolean): string {
  if (!narrowed) return '';
  if (matching) return matching + ' match' + (matching === 1 ? '' : 'es');
  return words ? 'Nothing here matches "' + words + '".' : 'Nothing here matches.';
}
