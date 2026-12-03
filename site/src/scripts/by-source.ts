// The filter on a Found in comparison grouped by where its items come from: it narrows every
// source's list to the items whose name, source or place holds the words, and hides a source
// or a place with nothing left.
const root = document.querySelector<HTMLElement>('[data-from]');

if (root) {
  const items = Array.from(root.querySelectorAll<HTMLElement>('li[data-text]'));
  const blocks = Array.from(root.querySelectorAll<HTMLElement>('[data-from-block]'));
  const sections = Array.from(root.querySelectorAll<HTMLElement>('[data-from-section]'));
  const filter = root.querySelector<HTMLInputElement>('input[data-from-filter]');
  const status = root.querySelector<HTMLElement>('[data-from-status]');

  const apply = (): void => {
    const words = filter ? filter.value.trim().toLowerCase() : '';
    let hits = 0;
    for (const li of items) {
      const hit = !words || (li.dataset.text || '').includes(words);
      li.hidden = !hit;
      if (hit) hits++;
    }
    for (const b of blocks) b.hidden = !b.querySelector('li[data-text]:not([hidden])');
    for (const s of sections) s.hidden = !s.querySelector('li[data-text]:not([hidden])');
    if (status) status.textContent = !words ? '' : hits ? hits + ' match' + (hits === 1 ? '' : 'es') : 'Nothing here matches "' + words + '".';
  };

  root.querySelectorAll<HTMLElement>('[data-controls]').forEach((el) => { el.hidden = false; });
  filter?.addEventListener('input', apply);
  if (filter && filter.value) apply();
}
