// Which things match what was typed, best first. Pure: no page access.

/** One searchable thing: name, kind label, page path, skill or system it is part of, flags, picture file. */
export interface Entry { n: string; k: string; p: string; e?: string; f?: number; i?: string }

// Flags: 1 = an item, 2 = a monster, 4 = the explorer composed the name.
const ITEM = 1, MONSTER = 2, COMPOSED = 4;

function score(entry: Entry, words: string[], whole: string): number | null {
  const name = entry.n.toLowerCase();
  if (!words.every((w) => name.includes(w))) return null;
  let s = 0;
  if (name === whole) s += 1000;
  else if (name.startsWith(whole)) s += 400;
  else if (name.split(/\s+/).some((part) => part.startsWith(words[0]))) s += 150;
  const flags = entry.f || 0;
  if (flags & ITEM) s += 60;
  if (flags & MONSTER) s += 40;
  if (flags & COMPOSED) s -= 200;
  return s - name.length / 100;
}

/** The best matches for a query, and how many matched in all. */
export function search(entries: Entry[], query: string, limit: number): { hits: Entry[]; total: number } {
  const whole = query.trim().toLowerCase();
  const words = whole.split(/\s+/).filter(Boolean);
  if (!words.length) return { hits: [], total: 0 };
  const scored: { entry: Entry; s: number }[] = [];
  for (const entry of entries) {
    const s = score(entry, words, whole);
    if (s != null) scored.push({ entry, s });
  }
  scored.sort((a, b) => b.s - a.s || a.entry.n.localeCompare(b.entry.n));
  return { hits: scored.slice(0, limit).map((x) => x.entry), total: scored.length };
}
