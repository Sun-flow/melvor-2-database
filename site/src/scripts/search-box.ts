// Wires the header's search box to the ranking in search-rank.ts. The list of names is
// fetched once, the first time the box is used.
import { search, type Entry } from './search-rank';

const LIMIT = 12;

export function wireSearch(): void {
  const input = document.getElementById('q') as HTMLInputElement | null;
  const box = document.getElementById('q-results');
  if (!input || !box) return;
  const indexUrl = input.dataset.index!;
  const base = indexUrl.replace(/search\.json$/, '');
  let entries: Entry[] | null = null;
  let loading: Promise<void> | null = null;
  let selected = -1;

  const links = () => Array.from(box.querySelectorAll<HTMLAnchorElement>('a'));
  const close = () => { box.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); selected = -1; };
  const open = () => { box.hidden = false; input.setAttribute('aria-expanded', 'true'); };
  const note = (text: string) => { const p = document.createElement('p'); p.className = 'note'; p.setAttribute('role', 'status'); p.textContent = text; return p; };

  function mark(): void {
    links().forEach((a, i) => a.setAttribute('aria-selected', String(i === selected)));
    const current = links()[selected];
    if (current) { input!.setAttribute('aria-activedescendant', current.id); current.scrollIntoView({ block: 'nearest' }); }
    else input!.removeAttribute('aria-activedescendant');
  }

  function load(): Promise<void> {
    if (!loading) {
      loading = fetch(indexUrl)
        .then((r) => { if (!r.ok) throw new Error('status ' + r.status); return r.json(); })
        .then((rows: Entry[]) => { entries = rows; });
    }
    return loading;
  }

  function show(): void {
    const text = input!.value.trim();
    selected = -1;
    if (!text) { close(); return; }
    if (!entries) {
      box!.replaceChildren(note('Loading names…'));
      open();
      load().then(show, () => { box!.replaceChildren(note('Could not load the search list. Reload the page to try again.')); });
      return;
    }
    const { hits, total } = search(entries, text, LIMIT);
    const rows: HTMLElement[] = hits.map((hit, i) => {
      const a = document.createElement('a');
      a.href = base + hit.p + '/';
      a.id = 'q-hit-' + i;
      a.setAttribute('role', 'option');
      const name = document.createElement('span'); name.className = 'grow'; name.textContent = hit.n;
      const kind = document.createElement('span'); kind.className = 't-label'; kind.textContent = hit.e ? hit.k + ' · ' + hit.e : hit.k;
      // A fixed-size slot, so names line up whether or not a thing has a picture.
      const slot = document.createElement('span'); slot.className = 'pic-slot';
      if (hit.i) {
        const img = document.createElement('img');
        img.src = base + 'img/' + hit.i; img.alt = ''; img.width = 24; img.height = 24; img.loading = 'lazy'; img.className = 'pic';
        slot.append(img);
      }
      a.append(slot, name, kind);
      return a;
    });
    if (!hits.length) rows.push(note('Nothing is named "' + text + '".'));
    else if (total > hits.length) rows.push(note('Showing ' + hits.length + ' of ' + total.toLocaleString('en-US') + '. Keep typing to narrow it.'));
    box!.replaceChildren(...rows);
    open();
  }

  input.addEventListener('input', show);
  input.addEventListener('focus', () => { load().catch(() => {}); if (input.value.trim()) show(); });
  input.addEventListener('keydown', (ev) => {
    const count = links().length;
    if (ev.key === 'ArrowDown' && count) { ev.preventDefault(); selected = (selected + 1) % count; mark(); }
    else if (ev.key === 'ArrowUp' && count) { ev.preventDefault(); selected = (selected - 1 + count) % count; mark(); }
    else if (ev.key === 'Enter') { const go = links()[selected < 0 ? 0 : selected]; if (go) { ev.preventDefault(); location.href = go.href; } }
    else if (ev.key === 'Escape') { close(); }
  });
  document.addEventListener('click', (ev) => { if (!(ev.target as HTMLElement).closest('[role="search"]')) close(); });
  // "/" jumps to the search box, unless the reader is already typing somewhere.
  document.addEventListener('keydown', (ev) => {
    const el = ev.target as HTMLElement;
    const typing = el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName);
    if (ev.key === '/' && !typing && !ev.ctrlKey && !ev.metaKey && !ev.altKey) { ev.preventDefault(); input.focus(); input.select(); }
  });
}
