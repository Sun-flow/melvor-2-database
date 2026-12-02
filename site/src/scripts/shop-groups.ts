// The Shop page's folds. Each group is a <details>, so it opens and closes with scripts off.
// This adds: "Open all" and "Close all", a filter across every group, and opening the group
// an address points to (#sub-bank-capacity) when the page loads or the address changes.

const root = document.querySelector<HTMLElement>('[data-shop]');

if (root) {
  const folds = Array.from(root.querySelectorAll<HTMLDetailsElement>('details[data-group]'));
  const rows = Array.from(root.querySelectorAll<HTMLTableRowElement>('tr[data-text]'));
  const filter = root.querySelector<HTMLInputElement>('input[data-shop-filter]');
  const status = root.querySelector<HTMLElement>('[data-shop-status]');
  // Which folds were open before the filter was used, to put back when it is cleared.
  let before: boolean[] | null = null;

  const applyFilter = (): void => {
    const words = filter ? filter.value.trim().toLowerCase() : '';
    if (words && !before) before = folds.map((f) => f.open);
    let matches = 0;
    for (const row of rows) {
      const hit = !words || (row.dataset.text || '').includes(words);
      row.hidden = !hit;
      if (hit) matches++;
    }
    for (const fold of folds) {
      const hits = fold.querySelectorAll('tr[data-text]:not([hidden])').length;
      fold.hidden = !!words && !hits;
      if (words) fold.open = hits > 0;
      const count = fold.querySelector<HTMLElement>(':scope > summary [data-count]');
      if (count) {
        const total = Number(count.dataset.total).toLocaleString('en-US');
        count.textContent = words ? hits.toLocaleString('en-US') + ' of ' + total : total;
      }
    }
    if (!words && before) {
      folds.forEach((f, i) => { f.open = before![i]; });
      before = null;
    }
    if (status) {
      status.textContent = !words ? '' : matches ? matches + ' match' + (matches === 1 ? '' : 'es') : 'Nothing here matches "' + words + '".';
    }
  };

  /** Open the group the address names, and every group it sits in, then bring it into view. */
  const reveal = (): void => {
    let id = '';
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { /* not an id on this page */ }
    const target = id ? document.getElementById(id) : null;
    if (!target || !root.contains(target)) return;
    if (target.closest('[hidden]') && filter) { filter.value = ''; applyFilter(); }
    for (let d = target.closest('details'); d; d = d.parentElement ? d.parentElement.closest('details') : null) d.open = true;
    target.scrollIntoView();
  };

  root.querySelectorAll<HTMLElement>('[data-controls]').forEach((el) => { el.hidden = false; });
  root.querySelectorAll<HTMLButtonElement>('button[data-shop-open]').forEach((button) => {
    button.addEventListener('click', () => {
      const open = button.dataset.shopOpen === '1';
      folds.forEach((f) => { if (!f.hidden) f.open = open; });
    });
  });
  filter?.addEventListener('input', applyFilter);
  window.addEventListener('hashchange', reveal);
  // A link to the address already shown changes nothing, so the click itself is handled too.
  document.addEventListener('click', (ev) => {
    const link = (ev.target as HTMLElement).closest('a[href^="#"]');
    if (link) setTimeout(reveal, 0);
  });
  if (filter && filter.value) applyFilter();
  reveal();
}
