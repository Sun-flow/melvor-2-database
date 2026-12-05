// How a requirement or goal is drawn, read from its relation's `display` in relations.json
// (m2db/tags.py DISPLAY, m2db/goals.py; docs/tags.md "Drawing a requirement"). Pure: no markup and
// no rule of its own for any kind. Req.astro draws one drawing; ReqList.astro arranges a list.
import { readJson } from './data';
import { num, pct, secs } from './format';

export interface Thing { uid: number | null; name: string }
export interface Cap { value: number; origin: string; basis?: string | null }
/** A thing the pill names (`thing`), with a word before its name and a figure after it, or a plain
 * chip of words (`plain`), with a figure after them. `count` is a number before the name, `pics`
 * pictures before it, each with the words a screen reader hears for it. */
export interface Pictured { thing: Thing; said: string }
export interface Chip { thing?: Thing | null; word?: string | null; figure?: string | null; plain?: string;
  count?: string | null; pics?: Pictured[]; hideName?: boolean }
/** A lead: a symbol with the word said for it, or an action word; then a qualifying picture. */
export interface Lead { icon?: string; said?: string; word?: string; entity?: string | null; entityName?: string | null }
export type Drawing =
  | { shape: 'level'; entity?: string | null; thing?: Thing | null; name: string; level: number; cap: Cap | null }
  | { shape: 'pill'; lead: Lead | null; chips: Chip[] }
  | { shape: 'words'; lead: Lead | null; text: string };

interface Display {
  shape: 'level' | 'pill' | 'words';
  lead?: { icon?: string; word?: string; word_from?: string } | null;
  lead_picture?: 'entity' | 'target' | null;
  chips?: (string | { named?: string; word?: string; of?: string; or_text?: string; or_from?: string; text?: string;
    template?: string; count?: boolean; name?: 'said'; conditions?: string[] | 'rest'; pictures?: { condition: string; whose?: string } })[];
  condition_order?: string[];
  extras?: { flag: string; text: string }[];
  value?: { show: string; above?: number; place?: string; template?: string; text?: string; unit_from?: string; word_from?: string;
    cap?: { fact?: string; rel?: string } } | null;
  needs?: string[];
  mode?: string;
  conditions?: 'inline';
}

const CATALOGUE = readJson<any>('relations.json');
const DISPLAY = new Map<string, Display>(CATALOGUE.relations.filter((r: any) => r.display).map((r: any) => [r.rel, r.display]));
const LABELS = new Map<string, string>(CATALOGUE.relations.map((r: any) => [r.rel, r.label]));
const ICONS = new Map<string, string>(CATALOGUE.icons.map((i: any) => [i.key, i.word]));
const FACTS = new Map<string, any>(CATALOGUE.facts.filter((f: any) => f.subject == null).map((f: any) => [f.key, f]));
const GROUPINGS = new Map<string, { origin: string; basis: string }>(CATALOGUE.groupings.map((g: any) => [g.key, g]));
/** The words a page puts between and around pills ("or", "through", "level", "none"). */
export const WORDS: Record<string, string> = CATALOGUE.words;
/** What a page says about a figure's origin (game, explorer, owner). */
export const ORIGINS: Record<string, string> = CATALOGUE.origins;

export const labelOf = (rel: string): string => LABELS.get(rel) ?? rel;
export const iconWord = (icon: string): string => ICONS.get(icon) ?? icon;
export const groupingBasis = (key: string): string => GROUPINGS.get(key)?.basis ?? key;
export const groupingOrigin = (key: string): string | null => GROUPINGS.get(key)?.origin ?? null;

/** A fact's figure as a cap (the skill level cap, origin owner). */
export function factCap(key: string): Cap | null {
  const f = FACTS.get(key);
  return f && f.value != null ? { value: f.value, origin: f.origin, basis: f.basis } : null;
}
/** The cap every skill level's bar runs to. */
export const skillCap = (): Cap | null => factCap('skill_level_cap');

/** Whether a requirement has a field its drawing needs; "a|b" is either. */
const has = (r: any, field: string): boolean =>
  field.split('|').some((f) => r[f] != null && r[f] !== '' && r[f] !== false);

/** A template's {field} filled from the requirement; {field:percent} as a percentage, {field:secs}
 * milliseconds as seconds. */
const fill = (template: string, r: any): string =>
  template.replace(/\{(\w+)(?::(\w+))?\}/g, (_, k, as) =>
    typeof r[k] !== 'number' ? String(r[k] ?? '') : as === 'percent' ? pct(r[k]) : as === 'secs' ? secs(r[k]) : num(r[k]));

/** A range after its word: "levels 1–9" (the word for many where it has one), or "level 100+" and
 * "armour 50+" where it has no top. */
const range = (word: string, lo: number | null, hi: number | null, many?: string | null): string =>
  lo != null && hi != null ? `${many || word} ${num(lo)}–${num(hi)}` : word + ' ' + (lo != null ? `${num(lo)}+` : `≤ ${num(hi ?? 0)}`);

function leadOf(d: Display, r: any): Lead | null {
  const lead: Lead = {};
  if (d.lead?.icon) { lead.icon = d.lead.icon; lead.said = iconWord(d.lead.icon); }
  const word = d.lead?.word_from ? r[d.lead.word_from] : d.lead?.word;
  if (word) lead.word = word;
  if (d.lead_picture === 'entity' && r.entity) { lead.entity = r.entity; lead.entityName = r.entity_name ?? null; }
  return lead.icon || lead.word || lead.entity ? lead : null;
}

function capOf(d: Display, r: any): Cap | null {
  const c = d.value?.cap;
  if (c?.fact) return factCap(c.fact);
  if (c?.rel && r.level_cap != null) return { value: r.level_cap, origin: 'game' };
  return null;
}

/** One requirement or goal as a drawing, from its relation's display. A relation with no drawing,
 * or a requirement missing a field its drawing needs, is its words. */
export function drawingOf(r: any): Drawing {
  const d = DISPLAY.get(r.rel);
  const words = (lead: Lead | null): Drawing => ({ shape: 'words', lead, text: r.text ?? '' });
  if (!d) return words(null);
  if (d.shape === 'words' || !(d.needs ?? []).every((f) => has(r, f))) return words(d.lead?.icon ? leadOf({ lead: { icon: d.lead.icon } } as Display, r) : null);
  if (d.shape === 'level') {
    const onTarget = d.lead_picture === 'target';
    return { shape: 'level', entity: onTarget ? null : r.entity, thing: onTarget ? r.target : null,
      name: (onTarget ? r.target?.name : r.entity_name) ?? '', level: r.level, cap: capOf(d, r) };
  }
  const chips: Chip[] = [];
  let onTarget: Chip | null = null;
  let counted: Chip | null = null;
  // The goal's conditions not yet drawn, for the chips that place them (inline conditions).
  const order = d.condition_order ?? [];
  const rank = (c: any) => { const i = order.indexOf(c.kind); return i < 0 ? order.length : i; };
  let pool: any[] = d.conditions === 'inline' ? [...(r.conditions ?? [])] : [];
  const take = (test: (c: any) => boolean): any[] => { const got = pool.filter(test); pool = pool.filter((c) => !test(c)); return got; };
  for (const c of d.chips ?? []) {
    if (typeof c === 'object' && c.conditions) {
      const kinds = c.conditions;
      const got = kinds === 'rest' ? take(() => true).sort((a, b) => rank(a) - rank(b))
        : kinds.flatMap((k) => take((x) => x.kind === k));
      for (const x of got) chips.push(...conditionChips(x));
      continue;
    }
    const isTarget = c === 'target' || (typeof c === 'object' && c.of === 'target');
    const thing = typeof c === 'string' ? r[c] : c.named ? r.named?.[c.named] : c.of ? r[c.of] : null;
    let chip: Chip | null = null;
    if (thing) chip = { thing, word: typeof c === 'object' ? c.word ?? null : null,
      figure: isTarget && d.value?.show === 'text' ? d.value.text : null,
      hideName: typeof c === 'object' && c.name === 'said' };
    else if (typeof c === 'object' && (c.or_text || (c.or_from && r[c.or_from]))) chip = { plain: c.or_text ?? r[c.or_from!] };
    else if (typeof c === 'object' && c.text) chip = { plain: c.text };
    else if (typeof c === 'object' && c.template) chip = { plain: fill(c.template, r) };
    if (!chip) continue;
    if (typeof c === 'object' && c.pictures) {
      const p = c.pictures;
      const pics = take((x) => x.kind === p.condition && (!p.whose || x.whose === p.whose) && x.target)
        .map((x) => ({ thing: x.target, said: [x.verb, x.target.name].filter(Boolean).join(' ') }));
      if (pics.length) chip.pics = pics;
    }
    if (isTarget) onTarget = chip;
    if (typeof c === 'object' && c.count) counted = chip;
    chips.push(chip);
  }
  for (const x of d.extras ?? []) if ((r.flags ?? []).includes(x.flag)) chips.push({ plain: x.text });
  const v = d.value;
  const unit = v?.unit_from ? r[v.unit_from] : null;
  const at = counted ?? onTarget ?? [...chips].reverse().find((c) => c.thing);
  if (v?.show === 'times' && r.value != null && (unit || r.value > (v.above ?? 1))) {
    if (at && v.place === 'before' && !unit) at.count = num(r.value);
    else if (at) at.figure = unit ? `${num(r.value)} ${unit}` : '× ' + num(r.value);
  } else if (v?.show === 'amount' && r.value != null) {
    if (at) at.figure = num(r.value);
  } else if (v?.show === 'label' && v.template) chips.push({ plain: fill(v.template, r) });
  else if (v?.show === 'percent' && r.value != null) chips.push({ plain: pct(r.value) });
  else if (v?.show === 'range' && v.word_from && r[v.word_from]) chips.push({ plain: range(r[v.word_from], r.value, r.value_max, r.range_word_many) });
  for (const c of pool.sort((a, b) => rank(a) - rank(b))) chips.push(...conditionChips(c));
  return { shape: 'pill', lead: leadOf(d, r), chips };
}

/** Whether a goal's conditions are drawn inside its pill (its display says "inline" and it has a pill). */
export const conditionsInline = (r: any): boolean =>
  DISPLAY.get(r.rel)?.conditions === 'inline' && drawingOf(r).shape === 'pill';

/** A goal condition as chips of its goal's pill: its own drawing's lead word on its first chip, or its words. */
function conditionChips(c: any): Chip[] {
  const d = drawingOf(c);
  if (d.shape !== 'pill') return [{ plain: d.shape === 'words' ? d.text : '' }];
  const chips = d.chips.map((x) => ({ ...x }));
  const word = d.lead?.word;
  if (word && chips[0]?.thing) chips[0].word = word;
  else if (word && chips[0]) chips[0].plain = word + ' ' + chips[0].plain;
  else if (word) chips.push({ plain: word });
  return chips;
}

/** Alternatives drawn in one pill: the first one's lead, then each one's chips. A chip every
 * alternative starts with (the quest of "Step 1 or Step 2") is said once, by the first. */
export function alternatives(reqs: any[]): { lead: Lead | null; bodies: Chip[][] } {
  const drawings = reqs.map(drawingOf);
  const first = drawings[0];
  if (first.shape !== 'pill') return { lead: null, bodies: [] };
  const lead = first.chips[0]?.thing?.uid ?? null;
  const bodies = drawings.map((x, i) => {
    const chips = x.shape === 'pill' ? x.chips : [];
    const sameLead = i > 0 && lead != null && chips[0]?.thing?.uid === lead && chips.length > 1;
    return sameLead ? chips.slice(1) : chips;
  });
  return { lead: first.lead, bodies };
}

/** One entry of a drawn list: the requirements one pill draws (alternatives of one kind), those
 * worded the same as one of them (`same`: Data view only), whether "or" joins it to the entry
 * before, and where the data flags "or" with no partner. */
export interface Entry { reqs: any[]; same: any[]; or: boolean; flagged: boolean; grouping: string | null }

const runOf = (r: any): number | null => r.or_group?.members?.[0] ?? null;

/** A list of requirements arranged as pills, from the data alone: each "or" run made whole from its
 * or_group's partners where the list does not carry a member, members worded as an earlier one
 * (same_as) put with it, requirements of one group_key in one pill, and "or" written between the
 * pills of one run. A run whose only row is flagged "or" (grouping no_partner) gets no "or". */
export function arrange(items: any[]): Entry[] {
  const present = new Map<number, any>(items.map((r) => [r.tag_id, r]));
  const full: any[] = [];
  const done = new Set<number>();
  for (const r of items) {
    if (done.has(r.tag_id)) continue;
    const g = r.or_group;
    if (g?.members && g.grouping !== 'no_partner') {
      for (const id of g.members) {
        if (done.has(id)) continue;
        const m = present.get(id) ?? (g.partners ?? []).find((p: any) => p.tag_id === id);
        if (m) { full.push({ ...m, or_group: g }); done.add(id); }
      }
    }
    if (!done.has(r.tag_id)) { full.push(r); done.add(r.tag_id); }
  }
  const shown = new Set(full.filter((r) => r.same_as == null).map((r) => r.tag_id));
  const entries: Entry[] = [];
  for (const r of full) {
    if (r.same_as != null && shown.has(r.same_as)) {
      const host = entries.find((e) => e.reqs.some((x) => x.tag_id === r.same_as));
      if (host) { host.same.push(r); continue; }
    }
    const last = entries[entries.length - 1];
    const lastReq = last?.reqs[last.reqs.length - 1];
    if (last && r.group_key && lastReq?.group_key === r.group_key && r.is_or) { last.reqs.push(r); continue; }
    const sameRun = !!last && (runOf(r) == null || runOf(r) === runOf(lastReq));
    const grouping = r.or_group?.grouping ?? null;
    entries.push({ reqs: [r], same: [], or: !!r.is_or && sameRun && grouping !== 'no_partner',
      flagged: !!r.is_or && (!sameRun || grouping === 'no_partner'), grouping });
  }
  return entries;
}

/** A requirement line (a requirements row with `req`, `or_group`) or a bare requirement, as one
 * requirement carrying its run. */
export const asReq = (x: any, group?: any): any => (x?.req ? { ...x.req, or_group: x.or_group ?? group } : { ...x, or_group: x.or_group ?? group });

/** The caps the level bars of these requirements run to, each once. */
export function capsOf(reqs: any[]): Cap[] {
  const out: Cap[] = [];
  for (const r of reqs) {
    const d = drawingOf(r);
    if (d.shape === 'level' && d.cap && !out.some((c) => c.value === d.cap!.value && c.origin === d.cap!.origin)) out.push(d.cap);
  }
  return out;
}
