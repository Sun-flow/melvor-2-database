// Contents-list entries for the reverse lookups on a thing's page (m2db/reverse.py):
// member lists, where a currency is earned and spent, what this unlocks, and goals that name it.
import { num } from './format';

export interface TocEntry { id: string; label: string; count?: string; dataOnly?: boolean }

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
