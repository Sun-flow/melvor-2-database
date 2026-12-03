// Sort, filter and "show all" for data tables. Works on the rows already in the page, so a
// table reads fine with scripts off. A table opts in with data-tools and each row carries its
// sort values as data-sort-<key>, its searchable text as data-text and, where a table has a
// "show only" choice, its kind as data-kind (kinds separated by "|" where it has more than one).

const CAP = 8;

interface Tools {
  table: HTMLTableElement;
  rows: HTMLTableRowElement[];
  sort: HTMLSelectElement | null;
  filter: HTMLInputElement | null;
  pick: HTMLSelectElement | null;
  more: HTMLButtonElement | null;
  status: HTMLElement | null;
  showAll: boolean;
  cap: number;
}

/** Order rows by a "key:direction" choice. Rows without a value stay last; ties keep page order. */
export function sortedRows(rows: HTMLTableRowElement[], choice: string): HTMLTableRowElement[] {
  if (!choice) return rows.slice();
  const [key, direction] = choice.split(':');
  const sign = direction === 'desc' ? -1 : 1;
  const value = (row: HTMLTableRowElement) => row.getAttribute('data-sort-' + key);
  return rows
    .map((row, at) => ({ row, at, v: value(row) }))
    .sort((a, b) => {
      if (a.v == null || a.v === '' || b.v == null || b.v === '') {
        const aEmpty = a.v == null || a.v === '', bEmpty = b.v == null || b.v === '';
        return aEmpty === bEmpty ? a.at - b.at : aEmpty ? 1 : -1;
      }
      const x = Number(a.v), y = Number(b.v);
      const d = Number.isNaN(x) || Number.isNaN(y) ? a.v.localeCompare(b.v) : x - y;
      return d * sign || a.at - b.at;
    })
    .map((entry) => entry.row);
}

function render(t: Tools): void {
  const words = t.filter ? t.filter.value.trim().toLowerCase() : '';
  const ordered = sortedRows(t.rows, t.sort ? t.sort.value : '');
  const kind = t.pick ? t.pick.value : '';
  const matching = ordered.filter((r) => (!words || (r.dataset.text || '').includes(words)) && (!kind || (r.dataset.kind || '').split('|').includes(kind)));
  const narrowed = !!words || !!kind;
  const visible = t.showAll || narrowed ? matching : matching.slice(0, t.cap);
  const body = t.table.tBodies[0];
  for (const row of ordered) { row.hidden = !visible.includes(row); body.appendChild(row); }
  if (t.more) {
    t.more.hidden = narrowed || t.rows.length <= t.cap;
    t.more.textContent = t.showAll ? 'Show the first ' + t.cap + ' only' : 'Show all ' + t.rows.length.toLocaleString('en-US');
    t.more.setAttribute('aria-expanded', String(t.showAll));
  }
  if (t.status) {
    t.status.textContent = narrowed ? (matching.length ? matching.length + ' match' + (matching.length === 1 ? '' : 'es') : words ? 'Nothing here matches "' + words + '".' : 'Nothing here matches.') : '';
  }
}

export function enhanceTables(root: ParentNode): void {
  root.querySelectorAll<HTMLElement>('[data-tools]').forEach((box) => {
    const table = box.querySelector('table');
    if (!table || !table.tBodies[0]) return;
    const t: Tools = {
      table,
      rows: Array.from(table.tBodies[0].rows),
      sort: box.querySelector('select[data-sort]'),
      filter: box.querySelector('input[data-filter]'),
      pick: box.querySelector('select[data-pick]'),
      more: box.querySelector('button[data-more]'),
      status: box.querySelector('[data-status]'),
      showAll: false,
      cap: Number(box.dataset.tools) || CAP,
    };
    box.querySelectorAll<HTMLElement>('[data-controls]').forEach((el) => { el.hidden = false; });
    t.sort?.addEventListener('change', () => render(t));
    t.filter?.addEventListener('input', () => render(t));
    t.pick?.addEventListener('change', () => render(t));
    t.more?.addEventListener('click', () => { t.showAll = !t.showAll; render(t); });
    render(t);
  });
}
