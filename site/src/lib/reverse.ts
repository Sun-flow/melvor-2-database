// Contents-list entries for the reverse lookups on a thing's page (m2db/reverse.py):
// member lists, where a currency is earned and spent, what this unlocks, and goals that name it.
import { num } from './format';
import { readJson } from './data';

export interface TocEntry { id: string; label: string; count?: string; dataOnly?: boolean }

/** A quest page's lists of what the quest gates (m2db/quests.py), drawn after its rewards. */
export function questGatesToc(d: any): TocEntry[] {
  return (d.quest_gates || []).map((c: any) => ({ id: 'gates-' + c.key, label: c.heading, count: num(c.total) }));
}

export function reverseToc(d: any): TocEntry[] {
  const out: TocEntry[] = [];
  for (const c of d.contains || []) out.push({ id: 'contains-' + c.key, label: c.heading, count: num(c.total) });
  const flows = d.currency_flows;
  if (flows?.earned?.length) out.push({ id: 'earned', label: 'Earned from', count: num(flows.earned_total) });
  if (flows?.spent?.length) out.push({ id: 'spent', label: 'Spent on', count: num(flows.spent_total) });
  if (d.unlocks?.total) out.push({ id: 'unlocks', label: 'Unlocks', count: num(d.unlocks.total) });
  for (const c of d.named_in || []) out.push({ id: 'named-' + c.key, label: c.heading, count: num(c.total) });
  return out;
}

/** Lists for the rows of a skill table (m2db/tables.py) that name this thing in one of their
 *  columns: an element's spells and imbuements. Left out where the page already has a list of
 *  that kind (a spell book's spells). The Contains component draws each as its table. */
export function tableLists(d: any): any[] {
  const uid = d.object.uid;
  const have = new Set((d.contains || []).flatMap((l: any) => l.member_types || l.rows.map((r: any) => r.type)));
  const out: any[] = [];
  for (const t of readJson<any[]>('tables.json')) {
    if (have.has(t.type) || t.standalone) continue;
    const rows = t.rows.filter((r: any) => Object.values(r.cells).some((c: any) => c.thing && c.thing.uid === uid));
    if (rows.length) out.push({ key: t.key, heading: t.title, total: rows.length, rows: rows.map((r: any) => r.thing), member_types: [t.type], paths: [], direction: 'in' });
  }
  return out;
}
