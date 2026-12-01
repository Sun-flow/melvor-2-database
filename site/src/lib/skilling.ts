// Contents-list entries for the ranching, hunting, agility and astrology sections
// (m2db/skilling.py). Each entry names the part of the page it sits in, so the page can place it.
import type { TocEntry } from './reverse';

export type SkillingPart = 'where' | 'contents' | 'output';

export function skillingToc(d: any, part: SkillingPart): TocEntry[] {
  return (d.skilling?.toc || [])
    .filter((s: any) => s.part === part)
    .map((s: any) => ({ id: s.id, label: s.label, count: s.count }));
}
