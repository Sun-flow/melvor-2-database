// Wires a comparison table: sort, filter, pick lists, which columns show, and "show all".
// The table is complete in the page, so it reads fine with scripts off. The rules are in
// compare-rules.ts.
// A comparison in sections (Found in, Used in) has a table per section and a row group per
// kind: the sort orders the rows within their group, the filter and pick lists work across the
// whole page, and a section or group with nothing left to show is hidden. Every row shows.
import { groupSpans, orderBy, parseSort, rowMatches, statusText } from './compare-rules';

function wire(box: HTMLElement): void {
  const rows = Array.from(box.querySelectorAll<HTMLTableRowElement>('tbody tr[data-text]'));
  const items = Array.from(box.querySelectorAll<HTMLElement>('li[data-text]'));   // a section's list of names
  const bodies = Array.from(box.querySelectorAll<HTMLTableSectionElement>('tbody[data-body]'));
  const sections = Array.from(box.querySelectorAll<HTMLElement>('[data-section]'));
  const sectioned = box.dataset.sectioned === '1';
  const sort = box.querySelector<HTMLSelectElement>('select[data-sort]');
  const filter = box.querySelector<HTMLInputElement>('input[data-filter]');
  const picks = Array.from(box.querySelectorAll<HTMLSelectElement>('select[data-pick]'));
  const more = box.querySelector<HTMLButtonElement>('button[data-more]');
  const status = box.querySelector<HTMLElement>('[data-status]');
  const boxes = Array.from(box.querySelectorAll<HTMLInputElement>('input[data-col]'));
  const count = box.querySelector<HTMLElement>('[data-col-count]');
  const hint = box.querySelector<HTMLElement>('[data-scroll-hint]');
  const regions = Array.from(box.querySelectorAll<HTMLElement>('[data-scroll]'));
  const jumps = Array.from(document.querySelectorAll<HTMLAnchorElement>('a[data-jump]'));
  const cap = Number(box.dataset.cap) || 50;
  const index = new Map(boxes.map((b) => [b.dataset.col!, Number(b.dataset.i)]));
  const groups: Record<string, string[]> = {};
  box.querySelectorAll<HTMLElement>('th[data-group]').forEach((th) => { groups[th.dataset.group!] = (th.dataset.groupCols || '').split(' '); });
  let showAll = false;
  // The hint shows only where a table box scrolls (from 768px) and its table is wider than it.
  const showHint = () => {
    if (hint) hint.hidden = !regions.some((r) => !r.closest('[hidden]') && getComputedStyle(r).overflowX === 'auto' && r.scrollWidth > r.clientWidth + 1);
  };

  const valueOf = (key: string) => (row: HTMLTableRowElement): string | null => {
    if (key.startsWith('need-')) return row.getAttribute('data-n-' + key.slice(5));
    const at = index.get(key);
    return at == null ? null : row.cells[at]?.dataset.v ?? null;
  };

  function showColumns(): void {
    const shown = new Set(boxes.filter((b) => b.checked).map((b) => b.dataset.col!));
    for (const b of boxes) {
      const on = b.checked;
      box.querySelectorAll<HTMLElement>(`th[data-col="${b.dataset.col}"]`).forEach((th) => { th.hidden = !on; });
      const at = Number(b.dataset.i);
      for (const row of rows) { const cell = row.cells[at]; if (cell) cell.hidden = !on; }
    }
    const spans = groupSpans(groups, shown);
    box.querySelectorAll<HTMLTableCellElement>('th[data-group]').forEach((th) => {
      const n = spans[th.dataset.group!] || 0;
      th.hidden = n === 0;
      if (n) th.colSpan = n;
    });
    // A kind's heading spans the columns that show.
    box.querySelectorAll<HTMLTableCellElement>('th[data-span]').forEach((th) => { th.colSpan = Number(th.dataset.span) + shown.size; });
    if (count) count.textContent = shown.size + ' of ' + boxes.length + ' shown';
  }

  /** "12" or, while the list is narrowed, "3 of 12". */
  function setCount(el: HTMLElement | null, hits: number, narrowed: boolean): void {
    if (!el) return;
    const total = Number(el.dataset.total).toLocaleString('en-US');
    el.textContent = narrowed ? hits.toLocaleString('en-US') + ' of ' + total : total;
  }

  function render(): void {
    const choice = parseSort(sort?.value);
    const ordered = choice ? orderBy(rows, valueOf(choice.key), choice.desc) : rows.slice();
    const words = filter ? filter.value.trim().toLowerCase() : '';
    const chosen: Record<string, string> = {};
    for (const p of picks) chosen[p.dataset.pick!] = p.value;
    const pickOf = (el: HTMLElement): Record<string, string[]> => {
      const out: Record<string, string[]> = {};
      for (const key of Object.keys(chosen)) out[key] = (el.getAttribute('data-p-' + key) || '').split(' ').filter(Boolean);
      return out;
    };
    const matches = (el: HTMLElement) => rowMatches(el.dataset.text || '', pickOf(el), words, chosen);
    const matching = ordered.filter(matches);
    const narrowed = !!words || Object.values(chosen).some(Boolean);
    const visible = new Set(sectioned || showAll || narrowed ? matching : matching.slice(0, cap));
    // Each row goes back into its own row group, in the new order.
    for (const row of ordered) { row.hidden = !visible.has(row); row.parentElement!.appendChild(row); }
    let listed = 0;
    for (const item of items) { const hit = matches(item); item.hidden = !hit; if (hit) listed++; }
    for (const body of bodies) {
      const hits = body.querySelectorAll('tr[data-text]:not([hidden])').length;
      body.hidden = hits === 0;
      setCount(body.querySelector<HTMLElement>('[data-count]'), hits, narrowed);
    }
    for (const section of sections) {
      const hits = section.querySelectorAll('tr[data-text]:not([hidden]), li[data-text]:not([hidden])').length;
      section.hidden = hits === 0;
      setCount(section.querySelector<HTMLElement>(':scope > h2 [data-count]'), hits, narrowed);
      for (const a of jumps) if (a.dataset.jump === section.firstElementChild?.id) a.closest('li')!.hidden = hits === 0;
    }
    box.querySelectorAll<HTMLElement>('th[data-col]').forEach((th) => {
      const key = th.dataset.col === 'needs' && choice?.key.startsWith('need-') ? choice.key : th.dataset.col;
      if (choice && key === choice.key) th.setAttribute('aria-sort', choice.desc ? 'descending' : 'ascending');
      else th.removeAttribute('aria-sort');
    });
    if (more) {
      more.hidden = narrowed || rows.length <= cap;
      more.textContent = showAll ? 'Show the first ' + cap + ' only' : 'Show all ' + rows.length.toLocaleString('en-US');
      more.setAttribute('aria-expanded', String(showAll));
    }
    if (status) status.textContent = statusText(matching.length + listed, words, narrowed);
    showHint();
  }

  /** Sorting by a column that is switched off switches it on. */
  function revealSorted(): void {
    const choice = parseSort(sort?.value);
    const b = choice ? boxes.find((x) => x.dataset.col === choice.key) : null;
    if (b && !b.checked) { b.checked = true; showColumns(); }
  }

  const wanted = new URLSearchParams(location.search).get('sort');
  if (sort && wanted && Array.from(sort.options).some((o) => o.value === wanted)) sort.value = wanted;
  for (const b of boxes) b.checked = b.dataset.default === '1';
  box.querySelectorAll<HTMLElement>('[data-controls]').forEach((el) => { el.hidden = false; });
  box.querySelectorAll<HTMLButtonElement>('button[data-cols]').forEach((button) => button.addEventListener('click', () => {
    const all = button.dataset.cols === 'all';
    for (const b of boxes) b.checked = all || b.dataset.default === '1';
    revealSorted();
    showColumns();
    render();
  }));
  boxes.forEach((b) => b.addEventListener('change', () => { showColumns(); render(); }));
  sort?.addEventListener('change', () => { revealSorted(); render(); });
  filter?.addEventListener('input', render);
  picks.forEach((p) => p.addEventListener('change', render));
  more?.addEventListener('click', () => { showAll = !showAll; render(); });
  window.addEventListener('resize', showHint);
  revealSorted();
  showColumns();
  render();
}

document.querySelectorAll<HTMLElement>('[data-compare]').forEach(wire);
