// Wires the page's few controls. The rules live in table-tools.ts; this file only connects them.
import { enhanceTables } from './table-tools';
import { wireSearch } from './search-box';

const WIDE = '(min-width: 64rem)';

function save(key: string, value: string): void {
  try { localStorage.setItem(key, value); } catch { /* private mode: the choice lasts for this page only */ }
}

function wireToggle(id: string, isOn: () => boolean, set: (on: boolean) => void): void {
  const button = document.getElementById(id);
  if (!button) return;
  const show = () => button.setAttribute('aria-pressed', String(isOn()));
  button.addEventListener('click', () => { set(!isOn()); show(); });
  show();
}

wireToggle('theme-toggle',
  () => document.documentElement.classList.contains('light'),
  (on) => { document.documentElement.classList.toggle('light', on); save('theme', on ? 'light' : 'dark'); });

// Player view or Data view: two buttons, one pressed.
const modeButtons = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-view-mode]'));
function showMode(): void {
  const data = document.body.classList.contains('view-data');
  modeButtons.forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.viewMode === 'data') === data)));
}
modeButtons.forEach((b) => b.addEventListener('click', () => {
  const data = b.dataset.viewMode === 'data';
  document.body.classList.toggle('view-data', data);
  save('m2explorer.view', data ? 'data' : 'player');
  showMode();
}));
showMode();

// On a phone the header's links and switches fold behind a Menu button.
const menu = document.getElementById('menu');
const menuToggle = document.getElementById('menu-toggle');
if (menu && menuToggle) {
  const setOpen = (open: boolean) => { menu.classList.toggle('closed', !open); menuToggle.setAttribute('aria-expanded', String(open)); };
  menuToggle.hidden = false;
  setOpen(false);
  menuToggle.addEventListener('click', () => setOpen(menu.classList.contains('closed')));
}

// The contents list is open beside the page on wide screens and closed above it on narrow ones.
const toc = document.getElementById('toc') as HTMLDetailsElement | null;
if (toc) {
  const wide = window.matchMedia(WIDE);
  const sync = () => { toc.open = wide.matches; };
  wide.addEventListener('change', sync);
  sync();
  toc.addEventListener('click', (ev) => {
    const link = (ev.target as HTMLElement).closest('a[data-toc]');
    if (link && !wide.matches) toc.open = false;
  });
  // Mark the section being read.
  const links = new Map<string, HTMLElement>();
  toc.querySelectorAll<HTMLElement>('a[data-toc]').forEach((a) => links.set(a.dataset.toc!, a));
  const seen = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      links.forEach((a) => a.removeAttribute('aria-current'));
      links.get(entry.target.id)?.setAttribute('aria-current', 'location');
    }
  }, { rootMargin: '0px 0px -70% 0px' });
  links.forEach((_, id) => { const el = document.getElementById(id); if (el) seen.observe(el); });
}

enhanceTables(document);
wireSearch();
