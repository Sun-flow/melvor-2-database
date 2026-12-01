// Wires a comparison table: sort, filter, pick lists, which columns show, and "show all".
// The table is complete in the page, so it reads fine with scripts off. The rules are in
// compare-rules.ts.
import { groupSpans, orderBy, parseSort, rowMatches, statusText } from './compare-rules';

function wire(box: HTMLElement): void {
  const table = box.querySelector('table');
  const body = table?.tBodies[0];
  if (!table || !body) return;
  const rows = Array.from(body.rows);
  const sort = box.querySelector<HTMLSelectElement>('select[data-sort]');
  const filter = box.querySelector<HTMLInputElement>('input[data-filter]');
  const picks = Array.from(box.querySelectorAll<HTMLSelectElement>('select[data-pick]'));
  const more = box.querySelector<HTMLButtonElement>('button[data-more]');
  const status = box.querySelector<HTMLElement>('[data-status]');
  const boxes = Array.from(box.querySelectorAll<HTMLInputElement>('input[data-col]'));
  const count = box.querySelector<HTMLElement>('[data-col-count]');
  const hint = box.querySelector<HTMLElement>('[data-scroll-hint]');
  const region = box.querySelector<HTMLElement>('[data-scroll]');
  const cap = Number(box.dataset.cap) || 50;
  const index = new Map(boxes.map((b) => [b.dataset.col!, Number(b.dataset.i)]));
  const groups: Record<string, string[]> = {};
  table.querySelectorAll<HTMLElement>('th[data-group]').forEach((th) => { groups[th.dataset.group!] = (th.dataset.groupCols || '').split(' '); });
  let showAll = false;
  // The hint shows only where the table box scrolls (from 768px) and the table is wider than it.
  const showHint = () => {
    if (hint && region) hint.hidden = getComputedStyle(region).overflowX !== 'auto' || region.scrollWidth <= region.clientWidth + 1;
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
      table!.querySelectorAll<HTMLElement>(`th[data-col="${b.dataset.col}"]`).forEach((th) => { th.hidden = !on; });
      const at = Number(b.dataset.i);
      for (const row of rows) { const cell = row.cells[at]; if (cell) cell.hidden = !on; }
    }
    const spans = groupSpans(groups, shown);
    table!.querySelectorAll<HTMLTableCellElement>('th[data-group]').forEach((th) => {
      const n = spans[th.dataset.group!] || 0;
      th.hidden = n === 0;
      if (n) th.colSpan = n;
    });
    if (count) count.textContent = shown.size + ' of ' + boxes.length + ' shown';
  }

  function render(): void {
    const choice = parseSort(sort?.value);
    const ordered = choice ? orderBy(rows, valueOf(choice.key), choice.desc) : rows.slice();
    const words = filter ? filter.value.trim().toLowerCase() : '';
    const chosen: Record<string, string> = {};
    for (const p of picks) chosen[p.dataset.pick!] = p.value;
    const pickOf = (row: HTMLTableRowElement): Record<string, string[]> => {
      const out: Record<string, string[]> = {};
      for (const key of Object.keys(chosen)) out[key] = (row.getAttribute('data-p-' + key) || '').split(' ').filter(Boolean);
      return out;
    };
    const matching = ordered.filter((r) => rowMatches(r.dataset.text || '', pickOf(r), words, chosen));
    const narrowed = !!words || Object.values(chosen).some(Boolean);
    const visible = new Set(showAll || narrowed ? matching : matching.slice(0, cap));
    for (const row of ordered) { row.hidden = !visible.has(row); body!.appendChild(row); }
    table!.querySelectorAll<HTMLElement>('th[data-col]').forEach((th) => {
      const key = th.dataset.col === 'needs' && choice?.key.startsWith('need-') ? choice.key : th.dataset.col;
      if (choice && key === choice.key) th.setAttribute('aria-sort', choice.desc ? 'descending' : 'ascending');
      else th.removeAttribute('aria-sort');
    });
    if (more) {
      more.hidden = narrowed || rows.length <= cap;
      more.textContent = showAll ? 'Show the first ' + cap + ' only' : 'Show all ' + rows.length.toLocaleString('en-US');
      more.setAttribute('aria-expanded', String(showAll));
    }
    if (status) status.textContent = statusText(matching.length, words, narrowed);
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
