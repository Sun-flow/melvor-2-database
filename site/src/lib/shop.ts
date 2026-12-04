// The shop catalogue written by m2db/shop.py: every purchase under its subcategory and category,
// in the order the game's own Shop lists give. Used by the Shop page.
import { readJson, rowOfUid, type Part, type Summary } from './data';
import { num } from './format';

export interface ShopPurchase extends Summary {
  needs: { entity: string; name: string; level: number; req: any }[];
  requires: { parts: Part[]; text: string; is_or: number }[];
  requires_more: number;
  cost: { amount: string; uid: number; name: string; type: string }[];
  cost_more: number;
  buy_limit: number | null;
  /** The tool this purchase upgrades, where the subcategory is grouped by tool, and how that is known. */
  group?: number;
  group_basis?: string;
}
export interface ShopGroup { uid: number; type: string; id: string; name: string; registered: number; description: string | null; count: number }
export interface ShopSubcategory extends ShopGroup { purchases: ShopPurchase[]; groups?: (Summary & { count: number })[] }
export interface ShopCategory extends ShopGroup { subcategories: ShopSubcategory[] }
export interface Shop {
  total: number; order: string; categories: ShopCategory[];
  empty: { uid: number; type: string; name: string; registered: number; category?: string }[];
}

export const shop = (): Shop => readJson<Shop>('shop.json');

/** The id a group's fold carries, so the contents list and links can point at it. */
export function groupId(g: { uid: number; type: string; id: string }): string {
  const slug = rowOfUid(g.uid)?.path.split('/')[1] ?? g.id.toLowerCase();
  return (g.type === 'ShopCategory' ? 'cat-' : 'sub-') + slug;
}

export interface ShopTocEntry { id: string; label: string; count: string; sub?: boolean }

/** Contents-list entries: each category, then its subcategories. */
export function shopToc(s: Shop): ShopTocEntry[] {
  return s.categories.flatMap((c) => [
    { id: groupId(c), label: c.name, count: num(c.count) },
    ...c.subcategories.map((sub) => ({ id: groupId(sub), label: sub.name, count: num(sub.count), sub: true })),
  ]);
}
