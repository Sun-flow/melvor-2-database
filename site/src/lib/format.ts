// Number and chance wording. Pure functions with no page access (design tenet 63).
// pct follows the same rule as fmt_pct in m2db/server.py, so a sentence and a cell never disagree.

export const ALWAYS = 0.9995;

export function num(v: number | string | null | undefined): string {
  if (v == null) return '';
  if (typeof v !== 'number') return String(v);
  if (Number.isInteger(v)) return v.toLocaleString('en-US');
  return String(parseFloat(v.toFixed(4)));
}

export function pct(x: number): string {
  const p = x * 100;
  if (x >= ALWAYS) return '100%';
  if (p >= 99.5) return '99%';
  if (p >= 10) {
    const f = Math.floor(p);
    return String(p - f === 0.5 ? f + (f % 2) : Math.round(p)) + '%';
  }
  if (p === 0) return '0%';
  const t = String(parseFloat(p.toPrecision(2)));
  return (t.includes('e') ? p.toFixed(10).replace(/0+$/, '').replace(/\.$/, '') : t) + '%';
}

export const chanceText = (x: number): string => (x >= ALWAYS ? 'Always' : pct(x));

export function oneIn(p: number): string | null {
  if (!(p > 0) || p >= 0.1) return null;
  const n = 1 / p;
  return 'about 1 in ' + (n >= 10 ? num(Math.round(n)) : String(parseFloat(n.toFixed(1))));
}

export const secs = (ms: number): string => String(parseFloat((ms / 1000).toFixed(2))) + ' s';

export function qtyRange(a: number | null, b: number | null): string {
  if (a == null && b == null) return '';
  if (a == null || b == null || a === b) return num(a == null ? b : a);
  return num(a) + '–' + num(b);
}

export const plural = (n: number, one: string, many?: string): string =>
  num(n) + ' ' + (n === 1 ? one : many || one + 's');

export function splitWords(name: string): string {
  const w = String(name).replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/([A-Z])([A-Z][a-z])/g, '$1 $2').split(' ');
  return [w[0]].concat(w.slice(1).map((x) => (x === x.toUpperCase() ? x : x.toLowerCase()))).join(' ');
}

const capFirst = (t: string): string => (t ? t.charAt(0).toUpperCase() + t.slice(1) : t);

export interface ChanceRow {
  chance_estimate: number | null;
  chance: number | null;
  weight: number | null;
  weight_share: number | null;
  roll_chance: number | null;
  roll_chance_field: string | null;
  chance_basis: string | null;
  detail: string | null;
}

/** How a chance was worked out, in plain words. */
export function chancePlain(o: ChanceRow): string {
  const e = o.chance_estimate;
  const share = o.weight_share != null ? pct(o.weight_share) : null;
  if (e == null) {
    if (o.chance != null) return "The game's data gives " + num(o.chance) + ' as the chance here, which is not a probability';
    if (share && o.roll_chance == null) return 'Its share of the list is ' + share + ", but the game's data does not say how often the list is rolled";
    return "The game's data gives no chance for this";
  }
  const parts: string[] = [];
  if (o.chance != null) parts.push("chance given in the game's data (" + pct(o.chance) + ')');
  if (share) parts.push('its share of the list (' + share + ')');
  if (o.roll_chance != null) parts.push('how often the list is rolled (' + pct(o.roll_chance) + ')');
  if (e >= ALWAYS) return 'Always given';
  if (!parts.length) {
    if (/^JunkItem/.test(o.detail || '')) {
      return 'Caught when the fish roll fails (' + pct(e) + "). The explorer assumes this; the game's data does not say it";
    }
    return "Worked out by the explorer from figures in the game's data (" + pct(e) + ')';
  }
  let text = capFirst(parts.join(' × '));
  if (share && o.roll_chance == null && o.chance == null) {
    text += ", taking one roll per open (the explorer assumes this; the game's data does not say how often the list is rolled)";
  }
  return text;
}

/** Whether there is anything to explain about a chance. */
export const hasChanceDetail = (o: ChanceRow): boolean =>
  !!o.chance_basis || o.chance != null || o.weight_share != null || o.roll_chance != null;

/** A term as an address fragment: "Part of" becomes "part-of". */
export const slug = (text: string): string => String(text).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
