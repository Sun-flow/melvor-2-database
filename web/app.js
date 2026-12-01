/* Melvor Idle 2 Explorer front end. Vanilla JS, no external requests.
   Every fact about the game shown here comes from the local /api/ endpoints; this file
   only relabels, groups and formats those facts. All text is inserted as DOM text nodes
   (never innerHTML), so it is escaped by construction.

   Two views share one DOM: "Player view" (default) and "Data view". Anything technical is
   rendered with data-view="data" and hidden by a class on <body>, so nothing is removed. */
(function () {
  'use strict';

  // ---------------------------------------------------------------- view mode
  const MODE_KEY = 'm2explorer.view';
  let mode = 'player';
  try { if (localStorage.getItem(MODE_KEY) === 'data') mode = 'data'; } catch (e) { /* storage unavailable */ }
  function applyMode() {
    document.body.classList.toggle('view-player', mode === 'player');
    document.body.classList.toggle('view-data', mode === 'data');
    document.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === mode)));
    document.querySelectorAll('[data-dtitle]').forEach((el) => {
      if (mode === 'data') el.setAttribute('title', el.dataset.dtitle); else el.removeAttribute('title');
    });
  }
  function setMode(m) {
    mode = m === 'data' ? 'data' : 'player';
    try { localStorage.setItem(MODE_KEY, mode); } catch (e) { /* ignore */ }
    applyMode();
  }
  document.querySelectorAll('[data-mode]').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
  applyMode();

  // ---------------------------------------------------------------- DOM helpers
  const SVGNS = 'http://www.w3.org/2000/svg';

  function add(el, kids) {
    for (const k of kids) {
      if (k == null || k === false || k === '') continue;
      if (Array.isArray(k)) add(el, k);
      else el.appendChild(k.nodeType ? k : document.createTextNode(String(k)));
    }
    return el;
  }
  function setAttrs(el, attrs) {
    if (!attrs) return;
    for (const k in attrs) {
      const v = attrs[k];
      if (v == null || v === false) continue;
      if (k === 'class') el.setAttribute('class', v);
      else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
      // data-dtitle: a tooltip that only exists in Data view (ids, raw names).
      if (k === 'data-dtitle' && mode === 'data') el.setAttribute('title', v);
    }
  }
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    setAttrs(el, attrs);
    return add(el, kids);
  }
  function s(tag, attrs, ...kids) {
    const el = document.createElementNS(SVGNS, tag);
    setAttrs(el, attrs);
    return add(el, kids);
  }
  /** Wrap content that only Data view shows. */
  function dataOnly(...kids) { return h('span', { 'data-view': 'data' }, kids); }

  // ---------------------------------------------------------------- formatting
  const ALWAYS = 0.9995;
  function num(v) {
    if (v == null) return '';
    if (typeof v !== 'number') return String(v);
    if (Number.isInteger(v)) return v.toLocaleString('en-US');
    return String(parseFloat(v.toFixed(4)));
  }
  /** Same rule as fmt_pct in m2db/server.py, so a sentence and a table cell never disagree:
      "99%" from 99.5% (never a rounded-up 100%), whole percent from 10%, else two significant figures. */
  function pct(x) {
    const p = x * 100;
    if (x >= ALWAYS) return '100%';
    if (p >= 99.5) return '99%';
    if (p >= 10) { const f = Math.floor(p); return String(p - f === 0.5 ? f + (f % 2) : Math.round(p)) + '%'; }
    if (p === 0) return '0%';
    const t = String(parseFloat(p.toPrecision(2)));
    return (t.indexOf('e') >= 0 ? p.toFixed(10).replace(/0+$/, '').replace(/\.$/, '') : t) + '%';
  }
  /** A chance as shown in a cell or sentence: "Always" from 99.95%. */
  function chanceText(x) { return x >= ALWAYS ? 'Always' : pct(x); }
  /** "about 1 in N" for chances below 10%. */
  function oneIn(p) {
    if (!(p > 0) || p >= 0.1) return null;
    const n = 1 / p;
    return 'about 1 in ' + (n >= 10 ? num(Math.round(n)) : String(parseFloat(n.toFixed(1))));
  }
  function secs(ms) { return String(parseFloat((ms / 1000).toFixed(2))) + ' s'; }
  function qtyRange(a, b) {
    if (a == null && b == null) return '';
    if (a == null || b == null || a === b) return num(a == null ? b : a);
    return num(a) + '–' + num(b);
  }
  function plural(n, one, many) { return num(n) + ' ' + (n === 1 ? one : (many || one + 's')); }
  function hashHue(str) {
    let x = 0;
    for (let i = 0; i < str.length; i++) x = (x * 31 + str.charCodeAt(i)) >>> 0;
    return (x * 137) % 360;
  }
  function parseJSON(text, fallback) {
    if (typeof text !== 'string') return text == null ? fallback : text;
    try { return JSON.parse(text); } catch (e) { return fallback; }
  }
  /** "SkipStepChance" -> "Skip step chance". Only re-spaces a name that is in the data. */
  function splitWords(name) {
    const w = String(name).replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/([A-Z])([A-Z][a-z])/g, '$1 $2').split(' ');
    return [w[0]].concat(w.slice(1).map((x) => (x === x.toUpperCase() ? x : x.toLowerCase()))).join(' ');
  }
  function capFirst(t) { return t ? t.charAt(0).toUpperCase() + t.slice(1) : t; }

  // ---------------------------------------------------------------- labels (from /api/labels)
  let LAB = { types: {}, methods: {}, categories: [], use_categories: [], requirement_groups: [], link_kinds: {}, glossary: [], note: '' };
  let labelsLoaded = false;
  // Lookups used only to turn names the API gives into links: currencies by name, skills by id tail.
  let CUR = {}, ENT = {};
  let lookupsLoaded = false;
  async function loadLookups() {
    const [sk, cu] = await Promise.all([cached('skills'), cached('list?type=Currency&limit=500')]);
    const cur = {}, ent = {};
    for (const r of cu.rows) cur[r.name] = r.name in cur ? null : r;       // a name shared by two currencies is not linked
    for (const e of sk.entities) { const t = e.id.split(':').pop(); ent[t] = t in ent ? null : e; }
    CUR = cur; ENT = ent; lookupsLoaded = true;
  }

  const METHOD_HUE = {
    monster_drop: 5, dungeon_reward: 28, open_container: 48, shop: 95, quest_reward: 150,
    upgrade: 180, craft: 205, skill_action: 245, event: 285, reward_mode: 325,
  };
  const KINDS = ['level_requirement', 'object_requirement', 'modifier', 'item_flow'];
  const KIND_HUE = { level_requirement: 205, object_requirement: 150, modifier: 285, item_flow: 40 };

  /** Plain label for a type name or an object summary. */
  function typeLabel(t, entName) {
    if (t && typeof t === 'object') { entName = t.entity_name; t = t.type; }
    if (t === 'ArtisanRecipe' && entName) return entName + ' recipe';
    return LAB.types[t] || t || '';
  }
  /** Plural of a type label for a list title: the nav's word where there is one. */
  const TYPE_PLURALS = { Item: 'Items', Enemy: 'Monsters', ShopPurchase: 'Shop' };
  function typePlural(t) {
    if (TYPE_PLURALS[t]) return TYPE_PLURALS[t];
    const l = typeLabel(t);
    if (!l || /(species|equipment)$/i.test(l)) return l;
    if (/[^aeiou]y$/.test(l)) return l.slice(0, -1) + 'ies';
    return l + (/(s|x|ch|sh)$/.test(l) ? 'es' : 's');
  }
  function methodLabel(m) { return LAB.methods[m] || m; }
  function kindLabel(k) { return (LAB.link_kinds[k] && LAB.link_kinds[k].label) || k; }
  // Singular wording for a link-kind label: the API's own `label_one`, else this fallback map.
  const ONE_KIND = { 'level requirements': 'level requirement', 'other requirements': 'other requirement', bonuses: 'bonus', 'items supplied': 'item supplied' };
  function kindsSummary(kinds) {
    return KINDS.filter((k) => kinds[k]).concat(Object.keys(kinds).filter((k) => KINDS.indexOf(k) < 0))
      .map((k) => {
        const l = kindLabel(k).toLowerCase();
        const one = (LAB.link_kinds[k] && LAB.link_kinds[k].label_one) || ONE_KIND[l];
        return num(kinds[k]) + ' ' + (kinds[k] === 1 && one ? one : l);
      }).join(', ');
  }

  // ---------------------------------------------------------------- small components
  function badge(text, hue, cls) {
    const b = h('span', { class: 'badge' + (cls ? ' ' + cls : '') }, text);
    b.style.setProperty('--h', String(hue));
    return b;
  }
  /** Raw name shown next to a plain label, Data view only. */
  function rawName(raw, label) { return raw && raw !== label ? h('span', { class: 'raw', 'data-view': 'data' }, raw) : null; }
  function typeBadge(t, entName) {
    const raw = t && typeof t === 'object' ? t.type : t;
    const label = typeLabel(t, entName);
    return add(badge(label, hashHue(raw || ''), 'type'), [rawName(raw, label)]);
  }
  function methodBadge(m) {
    return add(badge(methodLabel(m), METHOD_HUE[m] != null ? METHOD_HUE[m] : hashHue(m)), [rawName(m, methodLabel(m))]);
  }
  function kindBadge(k, n) {
    const label = kindLabel(k);
    return add(badge(n == null ? label : label + ' ' + num(n), KIND_HUE[k] != null ? KIND_HUE[k] : hashHue(k)), [rawName(k, label)]);
  }
  /** Small "?" that opens the glossary at a term. */
  function gloss(term) {
    return h('a', { class: 'gloss', href: '#/glossary?t=' + encodeURIComponent(term), title: 'What does "' + term + '" mean?', 'aria-label': 'Glossary: ' + term }, '?');
  }

  /** Note for a name the game's data does not give: 2 = composed by the explorer, 1 = the id shown as the name. */
  function nameNote(v, chip) {
    if (!v) return null;
    const own = v === 2;
    const text = own ? 'name written by the explorer' : 'no display name in the game data';
    const tip = own ? 'The game\'s data gives this no name, so the explorer composed one from its contents.'
      : 'The game\'s data gives this no name, so its id is shown instead.';
    return chip ? h('span', { class: 'chip k', title: tip }, text) : h('span', { class: 'muted small', title: tip }, ' (' + text + ')');
  }
  function hrefObj(o) { return (o.type === 'Item' ? '#/item/' : '#/object/') + o.uid; }
  function hrefList(p) {
    const u = new URLSearchParams();
    for (const k in p) if (p[k] != null && p[k] !== '') u.set(k, p[k]);
    return '#/list?' + u.toString();
  }
  function objLink(o, opt) {
    if (!o) return h('span', { class: 'muted' }, '(none)');
    const out = [h('a', { href: hrefObj(o), 'data-dtitle': o.type + ' ' + o.id }, o.name)];
    if (opt && opt.type) out.push(' ', typeBadge(o));
    if (opt && opt.kind) out.push(' ', h('span', { class: 'muted small' }, typeLabel(o)));
    return out;
  }
  // A sentence from the API as linkable parts: plain text, object links and skill links.
  function rich(x) {
    if (!x || !Array.isArray(x.parts)) return x ? x.text || '' : '';
    return x.parts.map((p) => (p.uid != null ? objLink({ uid: p.uid, type: p.type, id: p.id || '', name: p.t })
      : p.entity ? skillLink(p.entity, p.t) : p.t));
  }
  function skillLink(id, name) {
    if (!id) return null;
    return h('a', { href: '#/skill/' + id, 'data-dtitle': id }, name || id.split(':').pop());
  }
  function belongsLink(o) { return o && o.entity ? skillLink(o.entity, o.entity_name) : ''; }
  /** A currency name as a link to its page; `uid` when the API gives it, else looked up by exact name. */
  function currencyLink(name, uid) {
    const hit = uid != null ? { uid, id: '' } : CUR[name];
    return hit ? h('a', { href: '#/object/' + hit.uid, 'data-dtitle': 'Currency ' + (hit.id || name) }, name) : name;
  }
  function moneyParts(c) { return [h('span', { class: 'nowrap' }, qtyRange(c.qty_min, c.qty_max)), ' ', currencyLink(c.currency, c.currency_uid)]; }
  /** Description text from the game: [b]..[/b] becomes bold, other formatting tags are dropped. */
  function gameText(text) {
    if (!text) return '';
    // An inline image tag wraps a file path, not words, so it goes with its content.
    text = String(text).replace(/\[img\b[^\]]*\][^[]*\[\/img\]/gi, '');
    const re = /\[(\/?)([a-z_]+)(?:[= ][^\]]*)?\]/gi;
    // Only names that also appear as a closing tag are formatting; "[Player Name]" and the like stay as written.
    const closed = new Set();
    let bold = 0, last = 0, m;
    while ((m = re.exec(text))) if (m[1]) closed.add(m[2].toLowerCase());
    const out = [];
    const push = (t) => { if (t) out.push(bold ? h('b', null, t) : t); };
    while ((m = re.exec(text))) {
      const tag = m[2].toLowerCase();
      if (!closed.has(tag)) continue;
      push(text.slice(last, m.index));
      last = re.lastIndex;
      if (tag === 'b') bold = m[1] ? Math.max(0, bold - 1) : bold + 1;
    }
    push(text.slice(last));
    return out;
  }
  function notListed(small) {
    return h('span', { class: 'flag' + (small ? ' small' : '') }, 'Not listed in the game', gloss('Not listed in the game'));
  }
  /** Small "Found at" affordance (Data view) that reveals where in the data file a fact was read from. */
  function srcTag(path, extra) {
    if (!path && !extra) return null;
    return h('details', { class: 'src', 'data-view': 'data' },
      h('summary', { title: 'Show where this was read from in the data file' }, 'Found at'),
      extra ? h('span', { class: 'path' }, 'field: ' + extra) : null,
      path ? h('span', { class: 'path' }, path) : null);
  }
  function derived(text) { return h('span', { class: 'derived', 'data-view': 'data' }, h('span', { class: 'derived-tag' }, 'derived'), ' ', text); }

  function section(title, count, ...kids) {
    return h('section', null,
      h('h2', null, title, count != null && count !== '' ? h('span', { class: 'count' }, count) : null), kids);
  }
  function dataSection(title, count, ...kids) {
    const el = section(title, count, kids);
    el.setAttribute('data-view', 'data');
    return el;
  }
  /** <details> block; `body` may be a function, evaluated on first open (lazy). */
  function fold(summaryKids, body, open, cls) {
    const bodyEl = h('div', { class: 'body' });
    const d = h('details', { class: cls || 'fold' }, h('summary', null, summaryKids), bodyEl);
    let done = false;
    const fill = () => {
      if (done) return;
      done = true;
      add(bodyEl, [typeof body === 'function' ? body(bodyEl) : body]);
    };
    if (open) { d.open = true; fill(); }
    d.addEventListener('toggle', () => { if (d.open) fill(); });
    return d;
  }
  /** Fill `box` with the first `cap` rendered items and a "Show all N" button for the rest. */
  function capped(box, items, render, cap) {
    cap = cap || 10;
    add(box, items.slice(0, cap).map(render));
    if (items.length <= cap) return box;
    const btn = h('button', { type: 'button', class: 'more', onclick: () => { add(box, items.slice(cap).map(render)); btn.remove(); } },
      'Show all ' + num(items.length));
    return [box, btn];
  }
  /** cols: [{h, c(row) -> node|string, cls, dv}] ; dv marks a Data-view-only column. cap: rows shown before "Show all". */
  function table(cols, rows, cap) {
    cols = cols.filter(Boolean);
    const dv = (c) => (c.dv ? 'data' : null);
    const body = h('tbody');
    const out = capped(body, rows, (r) => h('tr', null, cols.map((c) => h('td', { class: c.cls, 'data-view': dv(c) }, c.c(r)))), cap || 1e9);
    const tw = h('div', { class: 'tw' }, h('table', null,
      h('thead', null, h('tr', null, cols.map((c) => h('th', { class: c.cls, scope: 'col', 'data-view': dv(c) }, c.h)))), body));
    return Array.isArray(out) ? [tw, out[1]] : tw;
  }
  function kv(pairs) {
    const dl = h('dl', { class: 'kv' });
    for (const p of pairs) {
      if (!p) continue;
      const [k, v, mono, dvOnly] = p;
      if (v == null || v === '') continue;
      add(dl, [h('dt', { 'data-view': dvOnly ? 'data' : null }, k), h('dd', { class: mono ? 'mono' : null, 'data-view': dvOnly ? 'data' : null }, v)]);
    }
    return dl.childNodes.length ? dl : null;
  }
  function groupBy(rows, fn) {
    const m = new Map();
    for (const r of rows) {
      const k = fn(r);
      if (!m.has(k)) m.set(k, []);
      m.get(k).push(r);
    }
    return m;
  }
  function stateBox(text, cls) { return h('div', { class: 'state' + (cls ? ' ' + cls : ''), role: 'status' }, text); }
  /** Quiet link at the end of a detail page (Player view) that switches to Data view. */
  function techLink() {
    return h('p', { class: 'techlink', 'data-view': 'player' },
      h('button', { type: 'button', class: 'linkbtn', onclick: () => setMode('data') }, 'Show technical details'),
      h('span', { class: 'muted small' }, ' (ids, where each fact was read from, raw data)'));
  }

  // ---------------------------------------------------------------- API
  class ApiError extends Error {
    constructor(status, msg) { super(msg); this.status = status; }
  }
  async function api(path) {
    let res;
    try { res = await fetch('/api/' + path); }
    catch (e) { throw new ApiError(0, 'Cannot reach the local server (' + e.message + '). Is "python -m m2db.server" running?'); }
    let body = null;
    try { body = await res.json(); } catch (e) { /* non-JSON body */ }
    if (!res.ok) throw new ApiError(res.status, (body && body.error) || ('HTTP ' + res.status));
    return body;
  }
  const cache = {};
  function cached(path) {
    if (!cache[path]) cache[path] = api(path).catch((e) => { delete cache[path]; throw e; });
    return cache[path];
  }
  const qs = (p) => {
    const u = new URLSearchParams();
    for (const k in p) if (p[k] != null && p[k] !== '') u.set(k, p[k]);
    return u.toString();
  };

  // ---------------------------------------------------------------- router
  const view = document.getElementById('view');
  let navToken = 0;
  let cleanups = [];

  function parseHash() {
    let raw = location.hash.replace(/^#\/?/, '');
    let query = '';
    const i = raw.indexOf('?');
    if (i >= 0) { query = raw.slice(i + 1); raw = raw.slice(0, i); }
    const parts = raw.split('/').filter(Boolean).map((p) => { try { return decodeURIComponent(p); } catch (e) { return p; } });
    return { parts, params: Object.fromEntries(new URLSearchParams(query)) };
  }
  function setNav(key) {
    document.querySelectorAll('.nav a').forEach((a) => {
      if (a.dataset.nav === key) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }
  function setTitle(t) { document.title = (t ? t + ' · ' : '') + 'Melvor Idle 2 Explorer'; }

  /* ---------- "On this page": a fixed contents list built from the page's own headings ---------- */
  const toc = (function () {
    const box = document.getElementById('toc');
    let entries = [];          // {h, link, group, kids:[{h, link}]}
    let timer = null;
    let observer = null;
    let lastSig = '';
    const opened = new Set();  // section titles the reader expanded by hand
    const visible = (el) => !!(el && el.offsetParent !== null);
    function titleOf(hd) {
      const own = Array.from(hd.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
      if (own) return own;
      const copy = hd.cloneNode(true);
      copy.querySelectorAll('.count, button, .gl-q, [data-view="data"]').forEach((n) => n.remove());
      return copy.textContent.replace(/\s+/g, ' ').trim();
    }
    const countOf = (hd) => { const c = hd.querySelector(':scope > .count'); return c ? c.textContent.trim() : ''; };
    function jump(hd) {
      const d = hd.closest('details');
      if (d && !d.open) d.open = true;
      hd.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (!hd.hasAttribute('tabindex')) hd.setAttribute('tabindex', '-1');
      hd.focus({ preventScroll: true });
    }
    function item(hd, cls) {
      const n = countOf(hd);
      const link = h('button', { type: 'button', class: 'toc-link ' + cls, onclick: () => jump(hd) },
        h('span', { class: 'toc-text' }, titleOf(hd)), n ? h('span', { class: 'toc-count' }, n) : null);
      return link;
    }
    function build() {
      if (!box) return;
      const heads = Array.from(view.querySelectorAll('section > h2')).filter(visible);
      if (heads.length < 2) { hide(); return; }
      // Rebuild only when the headings actually changed. Rebuilding replaces the buttons,
      // and a button replaced between mouse-down and mouse-up never receives its click.
      const subsOf = (hd) => Array.from(hd.parentElement.querySelectorAll('h3')).filter((x) => visible(x) && x.closest('section') === hd.parentElement && titleOf(x));
      const sig = heads.map((hd) => titleOf(hd) + '#' + countOf(hd) + '>' + subsOf(hd).map((x) => titleOf(x) + '#' + countOf(x)).join(',')).join('|');
      if (sig === lastSig && !box.hidden && entries.length === heads.length && entries.every((e, i) => e.h === heads[i] && e.kids.length === subsOf(heads[i]).length && e.kids.every((k, j) => k.h === subsOf(heads[i])[j]))) { mark(); return; }
      lastSig = sig;
      entries = heads.map((hd) => {
        const sec = hd.parentElement;
        const subs = Array.from(sec.querySelectorAll('h3')).filter((s) => visible(s) && s.closest('section') === sec && titleOf(s));
        const title = titleOf(hd);
        const e = { h: hd, title, link: item(hd, 'toc-h2'), kids: subs.map((s) => ({ h: s, link: item(s, 'toc-h3') })), group: null, caret: null };
        if (e.kids.length) {
          e.group = h('div', { class: 'toc-kids' }, e.kids.map((k) => k.link));
          e.caret = h('button', { type: 'button', class: 'toc-caret', 'aria-label': 'Show or hide the parts of ' + title,
            onclick: () => { const open = e.group.hidden; setOpen(e, open); if (open) opened.add(title); else opened.delete(title); } }, '▸');
        }
        return e;
      });
      const top = view.querySelector('h1');
      box.replaceChildren(h('div', { class: 'toc-body' },
        h('div', { class: 'toc-title' }, 'On this page'),
        top ? h('button', { type: 'button', class: 'toc-link toc-top', onclick: () => window.scrollTo({ top: 0, behavior: 'smooth' }) }, titleOf(top)) : null,
        entries.map((e) => h('div', { class: 'toc-entry' }, h('div', { class: 'toc-row' }, e.caret || h('span', { class: 'toc-caret none' }), e.link), e.group))));
      entries.forEach((e) => { if (e.group) setOpen(e, opened.has(e.title)); });
      const head = document.querySelector('header.top');
      box.style.top = ((head ? head.getBoundingClientRect().bottom : 0) + 12) + 'px';
      box.hidden = false;
      if (!document.body.classList.contains('has-toc')) document.body.classList.add('has-toc');
      mark();
    }
    function setOpen(e, open) {
      e.group.hidden = !open;
      e.caret.textContent = open ? '▾' : '▸';
      e.caret.setAttribute('aria-expanded', String(open));
    }
    /** Highlight the section being read, and open its parts while it is current. */
    function mark() {
      if (!entries.length || box.hidden) return;
      const line = (parseFloat(box.style.top) || 0) + 24;
      let cur = null; let curKid = null;
      entries.forEach((e) => {
        if (e.h.getBoundingClientRect().top <= line) { cur = e; curKid = null; }
        e.kids.forEach((k) => { if (cur === e && k.h.getBoundingClientRect().top <= line) curKid = k; });
      });
      entries.forEach((e) => {
        e.link.classList.toggle('current', e === cur);
        if (e.group) setOpen(e, e === cur || opened.has(e.title));
        e.kids.forEach((k) => k.link.classList.toggle('current', k === curKid));
      });
    }
    function hide() {
      entries = [];
      lastSig = '';
      if (box && !box.hidden) { box.hidden = true; box.replaceChildren(); }
      if (document.body.classList.contains('has-toc')) document.body.classList.remove('has-toc');
    }
    function schedule() { clearTimeout(timer); timer = setTimeout(build, 120); }
    function start() {
      if (!box || observer) return;
      // Sections load in pieces and the view switch hides some, so rebuild when the page changes.
      observer = new MutationObserver(schedule);
      observer.observe(view, { childList: true, subtree: true });
      new MutationObserver(schedule).observe(document.body, { attributes: true, attributeFilter: ['class'] });
      let ticking = false;
      window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; mark(); }); } }, { passive: true });
      window.addEventListener('resize', schedule);
    }
    return { start, hide, reset: () => { opened.clear(); hide(); } };
  }());

  async function route() {
    const tok = ++navToken;
    cleanups.forEach((fn) => { try { fn(); } catch (e) { /* ignore */ } });
    cleanups = [];
    const { parts, params } = parseHash();
    const ctx = { stale: () => tok !== navToken, params, parts };
    const name = parts[0] || 'home';
    const pages = {
      home: pageHome, search: pageSearch, item: pageObject, object: pageObject, skills: pageSkills,
      skill: pageSkill, list: pageList, graph: pageGraph, quality: pageQuality, glossary: pageGlossary,
    };
    let navKey = name;
    if (name === 'list') navKey = { Item: 'items', Enemy: 'monsters', ShopPurchase: 'shop' }[params.type] || '';
    if (name === 'skill') navKey = 'skills';
    setNav(navKey);
    toc.reset();
    toc.start();
    view.replaceChildren(stateBox('Loading…'));
    const qBox = document.getElementById('q');
    if (name !== 'search' && document.activeElement !== qBox) qBox.value = '';
    window.scrollTo(0, 0);
    const fn = pages[name];
    if (!fn) { setTitle('Not found'); view.replaceChildren(notFound('No page for that link.')); return; }
    try {
      if (!labelsLoaded) {
        // Plain-language labels; pages still work (with raw names) if this fails.
        try { LAB = Object.assign(LAB, await cached('labels')); labelsLoaded = true; } catch (e) { /* fall back to raw names */ }
        if (ctx.stale()) return;
      }
      if (!lookupsLoaded) {
        try { await loadLookups(); } catch (e) { /* names stay plain text */ }
        if (ctx.stale()) return;
      }
      const el = await fn(ctx);
      if (ctx.stale()) return;
      if (el) view.replaceChildren(el);
    } catch (e) {
      if (ctx.stale()) return;
      if (e instanceof ApiError && e.status === 404) { setTitle('Not found'); view.replaceChildren(notFound('No page for that link.')); }
      else {
        setTitle('Error');
        view.replaceChildren(h('div', null, h('h1', null, 'Something went wrong'), stateBox(e && e.message ? e.message : String(e), 'error')));
        if (!(e instanceof ApiError)) console.error(e);
      }
    }
  }
  function notFound(msg) {
    return h('div', null, h('h1', null, 'Not found'), h('p', { class: 'muted' }, msg), h('p', null, h('a', { href: '#/' }, 'Back to home')));
  }

  // ---------------------------------------------------------------- header search
  function goSearch(text) {
    const target = '#/search?' + qs({ q: text });
    if (location.hash === target) route(); else location.hash = target;
  }
  (function initSearch() {
    const input = document.getElementById('q');
    const box = document.getElementById('q-results');
    let timer = 0, seq = 0, sel = -1;

    function close() { box.hidden = true; input.setAttribute('aria-expanded', 'false'); sel = -1; }
    function open() { box.hidden = false; input.setAttribute('aria-expanded', 'true'); }
    function items() { return Array.from(box.querySelectorAll('a')); }
    function mark() { items().forEach((a, i) => a.classList.toggle('sel', i === sel)); const it = items()[sel]; if (it) it.scrollIntoView({ block: 'nearest' }); }

    async function run() {
      const text = input.value.trim();
      const my = ++seq;
      if (!text) { close(); return; }
      let res;
      try { res = await api('search?' + qs({ q: text, limit: 12 })); }
      catch (e) { if (my === seq) { box.replaceChildren(h('div', { class: 'note' }, 'Search failed: ' + e.message)); open(); } return; }
      if (my !== seq || input.value.trim() !== text) return;
      sel = -1;
      const rows = res.results.map((r) => h('a', { href: hrefObj(r), role: 'option' },
        h('span', { class: 'grow' }, r.name), typeBadge(r)));
      box.replaceChildren(...(rows.length ? rows : [h('div', { class: 'note' }, 'No matches.')]),
        h('a', { href: '#/search?' + qs({ q: text }), role: 'option' }, h('span', { class: 'grow muted' }, 'All results for "' + text + '"')));
      open();
    }
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 180); });
    input.addEventListener('focus', () => { if (input.value.trim() && box.childNodes.length) open(); });
    input.addEventListener('keydown', (e) => {
      const list = items();
      if (e.key === 'ArrowDown' && !box.hidden) { e.preventDefault(); sel = Math.min(list.length - 1, sel + 1); mark(); }
      else if (e.key === 'ArrowUp' && !box.hidden) { e.preventDefault(); sel = Math.max(-1, sel - 1); mark(); }
      else if (e.key === 'Enter') {
        e.preventDefault();
        clearTimeout(timer); seq++;
        const target = !box.hidden && sel >= 0 && list[sel] ? list[sel].getAttribute('href') : '#/search?' + qs({ q: input.value.trim() });
        close();
        if (location.hash === target) route(); else location.hash = target;
      } else if (e.key === 'Escape') { close(); }
    });
    box.addEventListener('click', (e) => { if (e.target.closest('a')) close(); });
    document.addEventListener('click', (e) => { if (!e.target.closest('.searchbox')) close(); });
    document.addEventListener('keydown', (e) => {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
      const t = e.target;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
      e.preventDefault(); input.focus(); input.select();
    });
  })();

  // ---------------------------------------------------------------- home
  async function pageHome() {
    setTitle('');
    const [d, sk] = await Promise.all([cached('meta'), cached('skills')]);
    const m = d.meta || {};
    const skip = { sourcing_rule: 1, unclassified_item_paths: 1 };
    const nOf = (t) => { const r = (d.types || []).find((x) => x.type === t); return r ? r.n : 0; };
    const skills = sk.entities.filter((e) => e.is_skill);
    const others = sk.entities.filter((e) => !e.is_skill && e.object_count > 0);
    const big = h('input', { type: 'search', class: 'bigsearch', autocomplete: 'off', spellcheck: 'false',
      placeholder: 'Search for an item, monster, skill, shop purchase…', 'aria-label': 'Search from the home page',
      onkeydown: (e) => { if (e.key === 'Enter' && big.value.trim()) goSearch(big.value.trim()); } });
    const entry = (href, title, n, text) => h('a', { class: 'entry', href }, h('b', null, title),
      n ? h('span', { class: 'n' }, num(n)) : null, h('span', { class: 'what' }, text));
    return h('div', { class: 'home' },
      h('h1', null, 'Melvor Idle 2 Explorer'),
      h('p', { class: 'lead' }, 'Look up how to get an item, what a monster drops, and what each skill unlocks.'),
      h('div', { class: 'bigsearch-row' }, big,
        h('button', { type: 'button', class: 'btn primary', onclick: () => { if (big.value.trim()) goSearch(big.value.trim()); else big.focus(); } }, 'Search')),
      h('div', { class: 'entries' },
        entry(hrefList({ type: 'Item' }), 'Browse items', nOf('Item'), 'Where each one comes from and what it is used for.'),
        entry(hrefList({ type: 'Enemy' }), 'Browse monsters', nOf('Enemy'), 'Where they are found and what they drop.'),
        entry(hrefList({ type: 'ShopPurchase' }), 'Browse the shop', nOf('ShopPurchase'), 'What each purchase costs, needs and gives.'),
        entry('#/skills', 'All skills', skills.length, 'What you can do at each level, and what it unlocks.')),
      section('Skills', null,
        h('div', { class: 'chips' }, skills.map((e) => h('a', { class: 'pill', href: '#/skill/' + e.id, 'data-dtitle': e.id }, e.name)))),
      others.length ? section('Other systems', null,
        h('div', { class: 'chips' }, others.map((e) => h('a', { class: 'pill', href: '#/skill/' + e.id, 'data-dtitle': e.id }, e.name)))) : null,
      section('Where this information comes from', null,
        h('p', { class: 'prose' }, 'Everything shown here was read from the copy of ', m.game || 'the game', ' installed on this computer. ',
          m.sourcing_rule ? m.sourcing_rule + ' ' : '', 'The explorer rewords and groups what it finds, and where it works a figure out itself (such as a chance per kill) it says how. ',
          'Words used on these pages are explained in the ', h('a', { href: '#/glossary' }, 'glossary'), '. ',
          'What the game\'s data does not say is listed under ', h('a', { href: '#/quality' }, 'Data quality'), '.'),
        m.built_at ? h('p', { class: 'muted small' }, 'Game data read on ' + String(m.built_at).replace('T', ' at ') + '.') : null),
      h('p', { class: 'techlink', 'data-view': 'player' },
        h('button', { type: 'button', class: 'linkbtn', onclick: () => setMode('data') }, 'Show technical details'),
        h('span', { class: 'muted small' }, ' (database contents, source files)')),
      dataSection('Database contents', null,
        h('div', { class: 'tiles' }, Object.keys(d.tables || {}).map((t) => h('div', { class: 'tile' }, h('b', null, num(d.tables[t])), h('span', null, t))))),
      dataSection('Build', null, kv(Object.keys(m).filter((k) => !skip[k]).map((k) => [k, m[k], true]))),
      dataSection('Source files', (d.source_files || []).length,
        (d.source_files || []).map((f) => kv([
          ['archive path', f.archive_path, true], ['container', f.container, true], ['container kind', f.container_kind],
          ['byte offset', f.byte_offset != null ? num(f.byte_offset) : null, true], ['size (bytes)', f.size != null ? num(f.size) : null, true],
          ['sha256', f.sha256, true], ['origin', f.origin], ['built at', m.built_at, true]]))),
      dataSection('Browse by type', (d.types || []).length,
        h('ul', { class: 'cols' }, (d.types || []).map((t) => h('li', null,
          h('a', { href: hrefList({ type: t.type }), 'data-dtitle': t.type }, typeLabel(t.type), rawName(t.type, typeLabel(t.type))), h('span', { class: 'n' }, num(t.n)))))));
  }

  // ---------------------------------------------------------------- glossary
  async function pageGlossary(ctx) {
    setTitle('Glossary');
    const want = (ctx.params.t || '').toLowerCase();
    let target = null;
    const el = h('div', { class: 'glossary' },
      h('h1', null, 'Glossary'),
      h('p', { class: 'lead' }, 'What the words on these pages mean.'),
      LAB.note ? h('p', { class: 'explain' }, LAB.note) : null,
      !LAB.glossary.length ? stateBox('The glossary could not be loaded.') : null,
      h('dl', { class: 'gl' }, LAB.glossary.map((g) => {
        const dt = h('dt', { tabindex: '-1' }, g.term);
        const hit = want && g.term.toLowerCase() === want;
        if (hit) target = dt;
        return h('div', { class: 'gl-row' + (hit ? ' hit' : '') }, dt,
          h('dd', null, rich(g),
            h('div', { class: 'gl-data', 'data-view': 'data' },
              h('div', null, h('span', { class: 'lbl' }, 'Name in the data '), h('code', null, g.data_name)),
              h('div', null, h('span', { class: 'lbl' }, 'Basis '), g.basis))));
      })),
      LAB.categories.length ? section('Where items come from', LAB.categories.length,
        h('p', { class: 'explain' }, 'The Acquisition part of an item page sorts every source of the item into these categories, in this order.'),
        h('dl', { class: 'gl' }, LAB.categories.map((c) => {
          const parent = c.parent ? LAB.categories.find((x) => x.key === c.parent) : null;
          return h('div', { class: 'gl-row' }, h('dt', null, c.label),
            h('dd', null, c.blurb, parent ? ' Shown under ' + parent.label + '.' : '',
              h('div', { class: 'gl-data', 'data-view': 'data' }, h('span', { class: 'lbl' }, 'Key '), h('code', null, c.key),
                h('span', { class: 'lbl' }, ' · Columns '), (c.columns || []).map((x) => [h('code', null, x.key), ' ']))));
        }))) : null,
      LAB.use_categories.length ? section('What items are used for', LAB.use_categories.length,
        h('p', { class: 'explain' }, 'The Uses part of an item page sorts everything that needs the item into these categories.'),
        h('dl', { class: 'gl' }, LAB.use_categories.map((c) => h('div', { class: 'gl-row' }, h('dt', null, c.label),
          h('dd', null, c.blurb, h('div', { class: 'gl-data', 'data-view': 'data' }, h('span', { class: 'lbl' }, 'Key '), h('code', null, c.key))))))) : null,
      techLink());
    if (target) setTimeout(() => { if (!ctx.stale()) { target.scrollIntoView({ block: 'center' }); target.focus({ preventScroll: true }); } }, 0);
    return el;
  }

  // ---------------------------------------------------------------- search
  async function pageSearch(ctx) {
    const text = (ctx.params.q || '').trim();
    const type = ctx.params.type || '';
    setTitle('Search: ' + text);
    const input = document.getElementById('q');
    if (document.activeElement !== input) input.value = text;
    const [res, meta] = await Promise.all([
      text ? api('search?' + qs({ q: text, type, limit: 300 })) : Promise.resolve({ results: [] }), cached('meta')]);
    const rows = res.results;
    const sel = h('select', { 'aria-label': 'Type', onchange: () => { location.hash = '#/search?' + qs({ q: text, type: sel.value }); } },
      h('option', { value: '' }, 'Everything'), typeOptions(meta, type));
    const groups = groupBy(rows, (r) => r.type);
    return h('div', null,
      h('h1', null, 'Search results'),
      h('div', { class: 'subtitle' }, text ? ['for "', text, '" · ', num(rows.length) + (rows.length >= 300 ? ' results (only the first 300 are shown)' : rows.length === 1 ? ' result' : ' results')] : 'Type something in the search box.'),
      h('div', { class: 'filters' }, h('label', null, 'Show only', sel)),
      text && !rows.length ? stateBox('No matches.') : null,
      Array.from(groups, ([t, list]) => section([typeLabel(t), rawName(t, typeLabel(t))], list.length, table([
        { h: 'Name', c: (r) => [h('a', { href: hrefObj(r) }, r.name), nameNote(r.name_is_id, false)] },
        { h: 'Id', cls: 'mono', dv: true, c: (r) => r.id },
        { h: 'Part of', c: (r) => belongsLink(r) },
        { h: 'Description', c: (r) => gameText(r.description) },
        { h: 'Status', dv: true, c: (r) => (r.registered ? '' : notListed(true)) },
      ], list, 25))));
  }
  function typeOptions(meta, current) {
    return meta.types.map((t) => ({ t, label: typeLabel(t.type) })).sort((a, b) => a.label.localeCompare(b.label))
      .map((x) => h('option', { value: x.t.type, selected: x.t.type === current }, x.label + ' (' + num(x.t.n) + ')'));
  }

  // ---------------------------------------------------------------- list
  async function pageList(ctx) {
    const p = ctx.params;
    const limit = 100;
    const offset = Math.max(0, parseInt(p.offset || '0', 10) || 0);
    const title = p.type ? typePlural(p.type) : 'Everything';
    setTitle('Browse: ' + title);
    const [d, meta, skills] = await Promise.all([
      api('list?' + qs({ type: p.type, entity: p.entity, q: p.q, offset, limit })), cached('meta'), cached('skills')]);
    const go = (np) => { location.hash = hrefList(Object.assign({ type: p.type, entity: p.entity, q: p.q }, np)); };
    const typeSel = h('select', { onchange: () => go({ type: typeSel.value, offset: null }) },
      h('option', { value: '' }, 'Everything'), typeOptions(meta, p.type));
    const entSel = h('select', { onchange: () => go({ entity: entSel.value, offset: null }) },
      h('option', { value: '' }, 'Any skill or system'),
      skills.entities.map((e) => h('option', { value: e.id, selected: e.id === p.entity }, e.name + ' (' + num(e.object_count) + ')')));
    let timer = 0;
    const qIn = h('input', { type: 'search', value: p.q || '', placeholder: 'Name contains…', id: 'list-q',
      oninput: () => { clearTimeout(timer); timer = setTimeout(() => go({ q: qIn.value.trim(), offset: null }), 300); } });
    const pager = () => h('div', { class: 'pager' },
      offset > 0 ? h('a', { href: hrefList(Object.assign({}, p, { offset: Math.max(0, offset - limit) || null })) }, '← Previous') : h('span', { class: 'off' }, '← Previous'),
      h('span', { class: 'muted' }, d.total ? num(offset + 1) + '–' + num(Math.min(offset + limit, d.total)) + ' of ' + num(d.total) : '0 of 0'),
      offset + limit < d.total ? h('a', { href: hrefList(Object.assign({}, p, { offset: offset + limit })) }, 'Next →') : h('span', { class: 'off' }, 'Next →'));
    const ent = p.entity ? skills.entities.find((e) => e.id === p.entity) : null;
    const el = h('div', null,
      h('h1', null, 'Browse: ', title, rawName(p.type, title)),
      h('div', { class: 'subtitle' }, num(d.total) + ' found', p.entity ? [' · part of ', skillLink(p.entity, ent ? ent.name : null)] : null),
      h('div', { class: 'filters' }, h('label', null, 'Type', typeSel), h('label', null, 'Part of', entSel), h('label', null, 'Name', qIn)),
      pager(),
      d.rows.length ? table([
        { h: 'Name', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
        p.type && p.type !== 'ArtisanRecipe' ? null : { h: 'Type', c: (r) => typeBadge(r) },
        { h: 'Id', cls: 'mono', dv: true, c: (r) => r.id },
        { h: 'Part of', c: (r) => belongsLink(r) },
        { h: 'Status', dv: true, c: (r) => (r.registered ? '' : notListed(true)) },
      ], d.rows) : stateBox('Nothing matches these filters.'),
      d.rows.length > 20 ? pager() : null);
    if (p.q) setTimeout(() => { const i = document.getElementById('list-q'); if (i && !ctx.stale()) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }, 0);
    return el;
  }

  // ---------------------------------------------------------------- raw acquisition tree (Data view)
  function chanceChips(r) {
    const out = [];
    if (r.chance_estimate != null) out.push(h('span', { class: 'chip', title: r.chance_basis || null }, 'estimate ', h('b', null, pct(r.chance_estimate))));
    if (r.chance != null) out.push(h('span', { class: 'chip' }, 'entry chance ', h('b', null, pct(r.chance))));
    if (r.weight_share != null) out.push(h('span', { class: 'chip' }, h('b', null, pct(r.weight_share)), ' of list', r.weight != null ? ' (weight ' + num(r.weight) + ')' : ''));
    else if (r.weight != null) out.push(h('span', { class: 'chip' }, 'weight ' + num(r.weight)));
    if (r.roll_chance != null) out.push(h('span', { class: 'chip', title: r.roll_chance_field ? 'from field ' + r.roll_chance_field : null }, 'list rolled ', h('b', null, pct(r.roll_chance))));
    if (r.table_kind) out.push(h('span', { class: 'chip k' }, r.table_kind + ' list'));
    if (r.chance == null && r.weight_share == null && r.roll_chance == null) out.push(h('span', { class: 'chip k' }, 'no chance value in data'));
    return out;
  }
  function reqInline(reqs) {
    return reqs.map((r, i) => [i ? h('span', { class: 'muted' }, r.is_or ? ' or ' : ', ') : null,
      h('span', { class: 'req' }, rich(r)),
      r.field && r.field !== 'Requirements' ? h('span', { class: 'muted small', 'data-view': 'data' }, ' [' + r.field + ']') : null,
      srcTag(r.json_path)]);
  }
  function sourceRow(src, ancestors) {
    const o = src.source;
    const qty = qtyRange(src.qty_min, src.qty_max);
    const li = h('li', { class: 'source' },
      h('div', { class: 'source-head' },
        methodBadge(src.method),
        o ? objLink(o, { type: true }) : h('span', { class: 'muted' }, '(no source object)'),
        o && o.entity ? h('span', { class: 'muted' }, 'in ', skillLink(o.entity, src.source_entity_name)) : null,
        qty ? h('span', { class: 'chip' }, 'qty ', h('b', null, qty)) : null,
        chanceChips(src),
        srcTag(src.json_path, src.detail)));
    if (src.requirements && src.requirements.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Requires'), h('span', null, reqInline(src.requirements))));
    }
    if (src.locations && src.locations.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Found in'),
        h('span', null, src.locations.map((l, i) => [i ? ', ' : null, objLink(l, { kind: true })]))));
    }
    if (src.currencies && src.currencies.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Costs'),
        src.currencies.map((c) => [h('span', { class: 'req' }, moneyParts(c)), srcTag(c.json_path, c.detail)])));
    }
    if (src.inputs && src.inputs.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Inputs')));
      li.appendChild(h('ul', { class: 'inputs' }, src.inputs.map((inp) =>
        h('li', null, itemNode(inp.node, { qty: inp.quantity, ancestors, src: srcTag(inp.json_path, inp.detail) })))));
    }
    return li;
  }
  function itemNode(node, opt) {
    const item = node.item;
    const head = [opt.qty != null ? h('span', { class: 'nowrap' }, num(opt.qty) + ' ×') : null,
      item ? h('a', { href: hrefObj(item) }, item.name) : h('span', { class: 'muted' }, '(unresolved item)')];
    const cyc = node.cycle || (item && opt.ancestors.indexOf(item.uid) >= 0);
    if (cyc) {
      return h('div', { class: 'inode-static' }, head,
        h('span', { class: 'flag', title: 'This item is already on the path above; not expanded again.' }, 'cycle: already on this path'), opt.src);
    }
    if (node.unknown) {
      return h('div', { class: 'inode-static' }, head,
        h('span', { class: 'flag bad' }, 'Unknown: no source found in the game\'s data'), opt.src);
    }
    const anc = opt.ancestors.concat(item ? [item.uid] : []);
    const pending = node.sources ? null : h('span', { class: 'chip k', title: 'Not loaded at this depth; expand to load.' }, 'not loaded');
    return fold([head, h('span', { class: 'muted small' }, plural(node.source_count, 'source')), pending, opt.src],
      (bodyEl) => {
        if (node.sources) return sourcesList(node, anc, false);
        api('item/' + item.uid + '/tree?depth=2').then((t) => {
          if (pending) pending.remove();
          bodyEl.replaceChildren(...(t.unknown
            ? [h('span', { class: 'flag bad' }, 'Unknown: no source found in the game\'s data')]
            : sourcesList(t, anc, false, true)));
        }).catch((e) => { bodyEl.replaceChildren(h('span', { class: 'state error' }, 'Could not load: ' + e.message)); });
        return h('span', { class: 'muted' }, 'Loading…');
      }, false, 'inode');
  }
  function sourcesList(node, ancestors, top, fullList) {
    const srcs = node.sources || [];
    const out = [];
    const ul = (list) => h('ul', { class: 'sources' }, list.map((x) => sourceRow(x, ancestors)));
    if (top && srcs.length > 6) {
      for (const [m, list] of groupBy(srcs, (x) => x.method)) {
        out.push(fold([methodBadge(m), h('span', { class: 'count' }, list.length)], () => ul(list), srcs.length <= 30 || list.length <= 8, 'fold group'));
      }
    } else {
      out.push(ul(srcs));
    }
    if (node.more_sources) {
      out.push(h('p', { class: 'muted small' }, plural(node.more_sources, 'more source') + ' not listed at this level' +
        (fullList ? '' : ' of the tree') + '. ', node.item ? h('a', { href: hrefObj(node.item) }, 'Open ' + node.item.name + ' for the full list') : null));
    }
    return out;
  }

  // ---------------------------------------------------------------- item guide (Player-first "how to get")
  function unknownBox() {
    return h('div', { class: 'unknown', role: 'note' }, 'Unknown: nothing in the game\'s data produces this item', gloss('Unknown'),
      h('small', null, 'No recipe, drop, shop purchase, container or reward in the game\'s data gives it. It may be unfinished, or handed out by game code rather than data. No guess is made here.'));
  }
  /** The chance pieces the data gives for a source row, in plain words. */
  function chancePieces(o) {
    const out = [];
    if (o.chance != null) out.push(['Chance given in the game\'s data', o.chance > 1 ? num(o.chance) + ' (as written)' : pct(o.chance), null]);
    if (o.weight_share != null) out.push(['Share of its drop list', pct(o.weight_share), o.weight != null ? 'weight ' + num(o.weight) : null]);
    if (o.roll_chance != null) out.push(['Chance the list is rolled', pct(o.roll_chance), o.roll_chance_field ? 'field ' + o.roll_chance_field : null]);
    return out;
  }
  /** How a chance was worked out, in plain words, from the pieces the API gives. The loader's own
      wording (chance_basis) names fields of the data file, so it is kept for Data view. */
  function chancePlain(o) {
    const e = o.chance_estimate;
    const share = o.weight_share != null ? pct(o.weight_share) : null;
    if (e == null) {
      if (o.chance != null) return 'The game\'s data gives ' + num(o.chance) + ' as the chance here, which is not a probability';
      if (share && o.roll_chance == null) return 'Its share of the list is ' + share + ', but the game\'s data does not say how often the list is rolled';
      return 'The game\'s data gives no chance for this';
    }
    const parts = [];
    if (o.chance != null) parts.push('chance given in the game\'s data (' + pct(o.chance) + ')');
    if (share) parts.push('its share of the list (' + share + ')');
    if (o.roll_chance != null) parts.push('how often the list is rolled (' + pct(o.roll_chance) + ')');
    if (e >= ALWAYS) return 'Always given';
    if (!parts.length) {
      if (/^JunkItem/.test(o.detail || '')) return 'Caught when the fish roll fails (' + pct(e) + '). The explorer assumes this; the game\'s data does not say it';
      return 'Worked out by the explorer from figures in the game\'s data (' + pct(e) + ')';
    }
    let text = capFirst(parts.join(' × '));
    if (share && o.roll_chance == null && o.chance == null) text += ', taking one roll per open (the explorer assumes this; the game\'s data does not say how often the list is rolled)';
    return text;
  }
  /** The loader's wording of the same thing, Data view only. */
  function chanceRaw(o) {
    return o.chance_basis ? h('div', { class: 'muted small', 'data-view': 'data' }, 'chance_basis: ', h('code', null, o.chance_basis)) : null;
  }
  function piecesList(o) {
    const ps = chancePieces(o);
    if (!ps.length) return null;
    return h('ul', { class: 'pieces' }, ps.map((p) => h('li', null, p[0] + ': ', h('b', null, p[1]), p[2] ? h('span', { class: 'muted small', 'data-view': 'data' }, ' (' + p[2] + ')') : null)));
  }
  /** The short answer: one line per category, best option of each. `jump(key)` scrolls to that category. */
  function headlineList(g, jump) {
    return h('ul', { class: 'headline' }, g.headline.map((x) => h('li', null,
      h('b', { class: 'verb' }, x.label || x.verb), h('span', { class: 'htext' }, rich(x),
        x.more ? [' ', jump ? h('button', { type: 'button', class: 'linkbtn', onclick: () => jump(x.way) }, '+' + num(x.more) + ' more')
          : h('span', { class: 'muted' }, '+' + num(x.more) + ' more')] : null))));
  }
  /** Lazy panel: how to get one ingredient (the short answer of its own guide). */
  function ingredientPanel(item) {
    const body = h('div', null, h('span', { class: 'muted' }, 'Loading…'));
    cached('item/' + item.uid + '/guide').then((g) => {
      body.replaceChildren(g.unknown ? h('span', { class: 'flag bad' }, 'Unknown: nothing in the game\'s data produces this item') : headlineList(g, null),
        h('a', { class: 'small', href: hrefObj(item) }, 'Everything about ' + item.name + ' →'));
    }).catch((e) => { body.replaceChildren(h('span', { class: 'state error' }, 'Could not load: ' + e.message)); });
    return h('div', { class: 'subpanel' }, h('div', { class: 'subtitle2' }, 'How to get ', objLink(item)), body);
  }
  function chancePanel(o) {
    return h('div', { class: 'subpanel' }, h('div', { class: 'subtitle2' }, 'How is this worked out? ', h('span', { class: 'muted' }, '(', objLink(o.source), ')')),
      h('div', null, chancePlain(o) + '.'), piecesList(o), chanceRaw(o),
      o.list_label ? h('div', { class: 'muted small', 'data-view': 'data' }, 'list: ', h('code', null, o.list_label)) : null);
  }
  function itemAmount(inp, ctx, expandable) {
    const item = inp.item;
    const out = [h('span', { class: 'nowrap' }, num(inp.quantity) + ' ×'), ' ',
      item ? objLink(item) : h('span', { class: 'muted' }, '(item not found in the data)')];
    if (item && item.uid === ctx.rootUid) out.push(h('span', { class: 'muted small' }, ' (this item)'));
    else if (item && expandable) out.push(ctx.toggle('ing' + item.uid, '▸', 'How to get ' + item.name, () => ingredientPanel(item)));
    out.push(srcTag(inp.json_path));
    return out;
  }
  function priceList(o) { return (o.price || []).map((c) => h('li', null, moneyParts(c), srcTag(c.json_path))); }
  /** One renderer per column key of a category table. ctx: {rootUid, toggle(key, glyph, label, build)}. */
  const CELLS = {
    source: (o) => [objLink(o.source), o.listed ? null : [' ', notListed(true)]],
    skill_level: (o) => (o.skill_entity ? h('span', { class: 'lvl' }, skillLink(o.skill_entity, o.skill), o.level != null ? ' level ' + num(o.level) : null) : ''),
    skill: (o) => (o.skill_entity ? skillLink(o.skill_entity, o.skill) : ''),
    ingredients: (o, ctx) => {
      const inputs = o.inputs || [], auto = o.automation_inputs || [];
      if (!inputs.length && !auto.length && !(o.price || []).length) return h('span', { class: 'muted' }, '—');
      return [h('ul', { class: 'ings' }, inputs.map((i) => h('li', null, itemAmount(i, ctx, true))), priceList(o)),
        auto.length ? h('ul', { class: 'ings auto' }, h('li', { class: 'lbl' }, 'to automate'), auto.map((i) => h('li', null, itemAmount(i, ctx, true)))) : null];
    },
    cost: (o, ctx) => {
      if (!(o.inputs || []).length && !(o.price || []).length) return h('span', { class: 'muted' }, '—');
      return h('ul', { class: 'ings' }, priceList(o), (o.inputs || []).map((i) => h('li', null, itemAmount(i, ctx, false))));
    },
    amount: (o) => qtyRange(o.qty_min, o.qty_max),
    xp: (o) => (o.experience != null ? num(o.experience) : ''),
    time: (o) => (o.interval != null ? secs(o.interval) : ''),
    chance: (o, ctx) => {
      const e = o.chance_estimate;
      const why = o.chance_basis || chancePieces(o).length ? ctx.toggle('why', '?', 'How is this worked out? (' + o.source.name + ')', () => chancePanel(o)) : null;
      if (e == null) {
        return h('div', { class: 'odds none' }, h('span', null, 'No single figure'), why,
          h('span', { class: 'reason' }, chancePlain(o) + '.'));
      }
      const n = oneIn(e);
      return h('div', { class: 'odds' }, h('b', null, chanceText(e)), why, n ? h('span', { class: 'onein' }, n) : null);
    },
    zone: (o) => {
      const locs = o.locations || [];
      if (!locs.length) return [h('span', { class: 'muted' }, '—'), h('span', { class: 'muted small', 'data-view': 'data' }, ' no area in the data lists it')];
      return h('ul', { class: 'ings' }, locs.map((l) => h('li', null, objLink(l), ' ',
        h('span', { class: 'muted small' }, typeLabel(l)), dataOnly(' ', h('code', { class: 'muted' }, l.rel)))));
    },
    description: (o) => gameText(o.description),
    limit: (o) => {
      // The data's own number. What 0 means is not stated in the game file, so it is not reworded as "No limit".
      if (o.buy_limit == null) return '';
      return h('span', { title: o.buy_limit === 0 ? 'The game\'s data gives a buy limit of 0 and does not say what 0 means.' : null }, num(o.buy_limit),
        o.buy_limit === 0 ? h('span', { class: 'muted small' }, ' (as written)') : null);
    },
    requirements: (o) => ((o.other_requirements || []).length ? reqInline(o.other_requirements) : ''),
    list: (o) => [o.list_name || '', o.list_label || o.detail ? h('code', { class: 'raw', 'data-view': 'data' }, o.list_label || o.detail) : null],
    origin: (o) => {
      const from = o.origin || [];
      return [from.length ? from.map((c, i) => [i ? ', ' : null, c.label]) : h('span', { class: 'muted' }, 'No source in the game\'s data'),
        h('span', { class: 'muted' }, ' · '), h('a', { class: 'small', href: hrefObj(o.source) }, 'how to get ' + o.source.name)];
    },
    act: (o) => (o.act ? objLink(o.act) : h('span', { class: 'muted' }, '—')),
  };
  const lower = (x) => (x ? String(x).toLowerCase() : null);
  /** Columns a table can be sorted by: value getter and whether the first click sorts high-to-low. */
  const SORTS = {
    source: [(o) => lower(o.source.name), false],
    skill_level: [(o) => o.level, false],
    skill: [(o) => lower(o.skill), false],
    amount: [(o) => (o.qty_max != null ? o.qty_max : o.qty_min), true],
    xp: [(o) => o.experience, true],
    time: [(o) => o.interval, false],
    chance: [(o) => o.chance_estimate, true],
    zone: [(o) => lower(((o.locations || [])[0] || {}).name), false],
    list: [(o) => lower(o.list_name), false],
    limit: [(o) => o.buy_limit, true],
    act: [(o) => lower(o.act && o.act.name), false],
  };
  const CAT_CAP = 8, CAT_FILTER_FROM = 15;
  /** A category's sources as a table driven by the category's own column list. */
  function categoryTable(g, rootUid) {
    const opts = g.options;
    const cols = (g.columns || []).filter((c) => CELLS[c.key]);
    const span = String(cols.length + 1);
    const keys = opts.map((o) => [o.source.name, o.skill, typeLabel(o.source), o.list_name, o.description]
      .concat((o.locations || []).map((l) => l.name + ' ' + typeLabel(l)),(o.inputs || []).map((i) => (i.item ? i.item.name : '')),
        (o.price || []).map((c) => c.currency), (o.other_requirements || []).map((r) => r.text), o.act ? [o.act.name] : []).join(' ').toLowerCase());
    // Each source row is built once, so open disclosures survive sorting and filtering.
    const built = new Map();
    const rowOf = (i) => {
      if (built.has(i)) return built.get(i);
      const o = opts[i];
      const st = { tr: null, sub: null, box: null, panels: new Map() };
      const ctx = {
        rootUid,
        toggle: (key, glyph, label, build) => {
          const btn = h('button', { type: 'button', class: 'xbtn', 'aria-expanded': 'false', 'aria-label': label, title: label }, glyph);
          btn.addEventListener('click', () => {
            if (st.panels.has(key)) {
              st.panels.get(key).remove(); st.panels.delete(key);
              btn.setAttribute('aria-expanded', 'false');
              if (!st.panels.size && st.sub) st.sub.remove();
              return;
            }
            if (!st.sub) { st.box = h('td', { colspan: span }); st.sub = h('tr', { class: 'subrow' }, st.box); }
            const panel = build();
            st.panels.set(key, panel);
            st.box.appendChild(panel);
            btn.setAttribute('aria-expanded', 'true');
            if (!st.sub.isConnected) st.tr.after(st.sub);
          });
          return btn;
        },
      };
      st.tr = h('tr', null, cols.map((c) => h('td', { class: 'c-' + c.key }, CELLS[c.key](o, ctx))),
        h('td', { 'data-view': 'data' }, methodBadge(o.method), ' ', srcTag(o.json_path, o.detail)));
      built.set(i, st);
      return st;
    };
    const body = h('tbody');
    const btn = h('button', { type: 'button', class: 'more' });
    const filter = opts.length >= CAT_FILTER_FROM ? h('input', { type: 'search', class: 'optfilter', placeholder: 'Filter these ' + num(opts.length) + '…', 'aria-label': 'Filter ' + g.label }) : null;
    let showAll = false, sortKey = null, sortDesc = false;
    const heads = cols.map((c) => {
      if (!SORTS[c.key] || opts.length < 2) return h('th', { scope: 'col', class: 'c-' + c.key }, c.label);
      const arrow = h('span', { class: 'arrow', 'aria-hidden': 'true' });
      const th = h('th', { scope: 'col', class: 'c-' + c.key, 'aria-sort': 'none' },
        h('button', { type: 'button', class: 'sortbtn', title: 'Sort by ' + c.label.toLowerCase(), onclick: () => {
          // first click: natural direction; second: reversed; third: back to the order the page loaded with
          if (sortKey !== c.key) { sortKey = c.key; sortDesc = SORTS[c.key][1]; }
          else if (sortDesc === SORTS[c.key][1]) sortDesc = !sortDesc;
          else sortKey = null;
          render();
        } }, c.label, arrow));
      th.__key = c.key; th.__arrow = arrow;
      return th;
    });
    const render = () => {
      const t = filter ? filter.value.trim().toLowerCase() : '';
      let idx = opts.map((o, i) => i);
      if (t) idx = idx.filter((i) => keys[i].indexOf(t) >= 0);
      if (sortKey) {
        const get = SORTS[sortKey][0];
        idx.sort((a, b) => {
          const x = get(opts[a]), y = get(opts[b]);
          if (x == null || y == null) return x == null ? (y == null ? a - b : 1) : -1;   // rows without a value stay last
          const d = typeof x === 'string' ? x.localeCompare(y) : x - y;
          return (sortDesc ? -d : d) || a - b;
        });
      }
      const total = idx.length;
      if (!showAll && !t) idx = idx.slice(0, CAT_CAP);
      const rows = [];
      for (const i of idx) { const st = rowOf(i); rows.push(st.tr); if (st.panels.size) rows.push(st.sub); }
      if (!total) rows.push(h('tr', null, h('td', { colspan: span, class: 'muted' }, 'Nothing here matches "' + filter.value.trim() + '".')));
      body.replaceChildren(...rows);
      btn.hidden = !!t || opts.length <= CAT_CAP;
      btn.textContent = showAll ? 'Show the first ' + CAT_CAP + ' only' : 'Show all ' + num(opts.length);
      heads.forEach((th) => {
        if (!th.__key) return;
        const on = th.__key === sortKey;
        th.setAttribute('aria-sort', on ? (sortDesc ? 'descending' : 'ascending') : 'none');
        th.__arrow.textContent = on ? (sortDesc ? ' ▼' : ' ▲') : '';
      });
    };
    btn.addEventListener('click', () => { showAll = !showAll; render(); });
    if (filter) filter.addEventListener('input', render);
    render();
    return [filter, h('div', { class: 'tw' }, h('table', { class: 'cat-table cat-' + g.key },
      h('thead', null, h('tr', null, heads, h('th', { scope: 'col', 'data-view': 'data' }, 'Found at'))), body)), btn];
  }
  function categoryBlock(g, rootUid, nested, kids) {
    return h('div', { class: 'cat' + (nested ? ' nested' : ''), id: 'cat-' + g.key, tabindex: '-1' },
      h(nested ? 'h4' : 'h3', null, g.label, h('span', { class: 'count' }, num(g.count)), rawName(g.key, g.label)),
      h('p', { class: 'explain' }, g.blurb, g.options.length > 1 && (g.columns || []).some((c) => c.key === 'chance') ? ' Most likely first.' : ''),
      categoryTable(g, rootUid), kids);
  }
  /** Item page: where the item comes from, one table per category; a child category sits inside its parent. */
  function acquisitionSection(guide, err, rootUid) {
    if (err) return section('Acquisition', null, stateBox('Could not load how to get this item: ' + err.message, 'error'));
    if (guide.unknown) return section('Acquisition', null, unknownBox());
    const jump = (key) => { const el = document.getElementById('cat-' + key); if (el) { el.scrollIntoView({ block: 'start' }); el.focus({ preventScroll: true }); } };
    const present = new Set(guide.groups.map((g) => g.key));
    const childrenOf = (key) => guide.groups.filter((g) => g.parent === key);
    const blocks = guide.groups.filter((g) => !(g.parent && present.has(g.parent)))
      .map((g) => categoryBlock(g, rootUid, false, childrenOf(g.key).map((c) => categoryBlock(c, rootUid, true))));
    const total = guide.groups.reduce((a, g) => a + g.count, 0);
    return section('Acquisition', plural(total, 'source'),
      h('div', { class: 'answer' }, headlineList(guide, jump)),
      h('p', { class: 'explain' }, guide.note, gloss('Chance per action')), blocks);
  }
  /** Item page: what the item is used for, one compact table per use category. */
  function usesSection(uses, err) {
    if (err) return section('Uses', null, stateBox('Could not load what this item is used for: ' + err.message, 'error'));
    if (!uses || !uses.groups.length) return null;
    const tbl = (g) => {
      const anyQty = g.rows.some((r) => r.quantity != null);
      const anySkill = g.rows.some((r) => r.activity || r.entity);
      // The type is only worth saying where one skill or system has sources of different types.
      const kindsBy = new Map();
      g.rows.forEach((r) => { const k = r.activity || r.entity || ''; if (!kindsBy.has(k)) kindsBy.set(k, new Set()); kindsBy.get(k).add(r.type); });
      const mixed = (r) => kindsBy.get(r.activity || r.entity || '').size > 1;
      return table([
        { h: 'Used by', c: (r) => [objLink(r), mixed(r) ? [' ', h('span', { class: 'muted small' }, typeLabel(r))] : dataOnly(' ', h('span', { class: 'muted small' }, typeLabel(r), rawName(r.type, typeLabel(r)))),
          r.registered ? null : dataOnly(' ', notListed(true))] },
        anySkill ? { h: 'Used in', c: (r) => (r.activity ? skillLink(r.activity, r.activity_name) : belongsLink(r)) } : null,
        anyQty ? { h: 'Amount', cls: 'num', c: (r) => (r.quantity != null ? num(r.quantity) : '') } : null,
        { h: 'Field', cls: 'mono', dv: true, c: (r) => r.detail || '' },
        { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path) },
      ], g.rows, 8);
    };
    return section('Uses', plural(uses.total, 'use'), uses.groups.map((g) => {
      const head = [g.label, h('span', { class: 'count' }, num(g.count)), rawName(g.key, g.label)];
      if (g.key === 'mention') return fold([h('b', null, g.label), h('span', { class: 'count' }, num(g.count)), rawName(g.key, g.label)], () => [h('p', { class: 'explain' }, g.blurb), tbl(g)], false);
      return h('div', { class: 'cat usecat' }, h('h3', null, head), h('p', { class: 'explain' }, g.blurb), tbl(g));
    }));
  }

  // ---------------------------------------------------------------- shared object sections
  const GATING = { Requirements: 'General', UnlockRequirements: 'To unlock', AccessRequirements: 'To access' };
  const UI_FIELDS = { HighlightRequirements: 1, DisplayRequirements: 1, PriorityRequirements: 1 };
  function requirementsTable(reqs, cap) {
    return table([
      { h: 'Requirement', c: (r) => [rich(r), r.is_or ? [' ', h('span', { class: 'chip k', 'data-dtitle': 'is_or flag set' }, 'or')] : null] },
      { h: 'About', c: (r) => (r.target ? objLink(r.target, { kind: true }) : r.entity ? skillLink(r.entity, r.entity_name) : '') },
      { h: 'Field', cls: 'mono', dv: true, c: (r) => r.field },
      { h: 'Type', cls: 'mono', dv: true, c: (r) => r.type },
      { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path) },
    ], reqs, cap);
  }
  /** Requirement rows under a small heading per requirement group; no headings when there is one group. */
  function groupedRequirements(reqs, cap) {
    const order = (LAB.requirement_groups || []).map((g) => g.key);
    const by = groupBy(reqs, (r) => r.group || 'other');
    const keys = order.filter((k) => by.has(k)).concat(Array.from(by.keys()).filter((k) => order.indexOf(k) < 0));
    if (keys.length <= 1) return requirementsTable(reqs, cap);
    return keys.map((k) => {
      const g = (LAB.requirement_groups || []).find((x) => x.key === k);
      const label = g ? g.label : splitWords(k);
      return h('div', { class: 'reqgroup' }, h('h4', null, label, h('span', { class: 'count' }, num(by.get(k).length)), rawName(k, label)),
        requirementsTable(by.get(k), cap));
    });
  }
  function requirementsSection(reqs) {
    if (!reqs || !reqs.length) return null;
    const groups = groupBy(reqs, (r) => r.field);
    const fields = Array.from(groups.keys()).sort((a, b) => (GATING[a] ? 0 : 1) - (GATING[b] ? 0 : 1));
    const playerVisible = fields.some((f) => !UI_FIELDS[f]);
    const el = section('Requirements', null, fields.map((f) => h('div', { 'data-view': UI_FIELDS[f] ? 'data' : null },
      fields.length > 1 || !GATING[f] ? h('h3', null, GATING[f] || splitWords(f), rawName(f, GATING[f] || '')) : null,
      groupedRequirements(groups.get(f), 10))));
    if (!playerVisible) el.setAttribute('data-view', 'data');
    return el;
  }
  function modifiersSection(mods) {
    if (!mods || !mods.length) return null;
    const rawStat = (m) => (m.stats_type || '?') + '.' + (m.stat_name || '?') + ' = ' + String(m.value);
    return section('Bonuses', [mods.length >= 400 ? mods.length + ' (only the first 400 are shown)' : mods.length, gloss('Bonus')], table([
      { h: 'Bonus', c: (m) => (m.description != null ? rich(m)
        : [splitWords(m.stat_name || '?') + ': ' + String(m.value), ' ', h('span', { class: 'muted small' }, '(the game\'s data has no sentence for this one)')]) },
      { h: 'Applies to', c: (m) => (!m.target_entity ? '' : m.target_entity_known === false
        ? h('span', { class: 'muted', 'data-dtitle': 'Value as written in the game file; not an entity in EntityConfig' }, m.target_entity.split(':').pop())
        : skillLink(m.target_entity, m.target_entity_name)) },
      { h: 'Text basis', dv: true, c: (m) => (m.description_basis ? derived(m.description_basis) : '') },
      { h: 'Raw stat', cls: 'mono', dv: true, c: rawStat },
      { h: 'Scope', cls: 'mono', dv: true, c: (m) => m.scope || '' },
      { h: 'Found at', dv: true, c: (m) => srcTag(m.json_path) },
    ], mods, 10));
  }
  /** "Output" / "Drops": currency, directly listed items, then each drop list sorted by chance. */
  function givesSection(d, o) {
    const rows = d.produces || [];
    const tables = d.drop_tables || [];
    const money = (d.currencies || []).filter((c) => c.role === 'produce' && !(o.type === 'Item' && c.detail === 'SellsFor'));
    if (!rows.length && !money.length) return null;
    const isMonster = o.type === 'Enemy';
    const unit = isMonster ? 'per kill' : o.type === 'Item' ? 'per open' : o.type === 'Dungeon' ? 'per completion' : 'per action';
    const tById = new Map(tables.map((t) => [t.id, t]));
    const weightedIds = [];
    const direct = [];
    const byTable = new Map();
    for (const r of rows) {
      const t = r.drop_table_id == null ? null : tById.get(r.drop_table_id);
      const kind = t ? t.kind : r.table_kind;
      if (r.drop_table_id == null || kind === 'fixed') { direct.push(r); continue; }
      if (!byTable.has(r.drop_table_id)) { byTable.set(r.drop_table_id, []); weightedIds.push(r.drop_table_id); }
      byTable.get(r.drop_table_id).push(r);
    }
    // The per-action estimate lives on the item's guide; fill each cell in once that loads.
    const pending = new Map();
    const estCell = (r) => {
      const cell = h('span', { class: 'est' }, h('span', { class: 'muted' }, '…'));
      if (!pending.has(r.uid)) pending.set(r.uid, []);
      pending.get(r.uid).push({ cell, r });
      return cell;
    };
    const fallback = (r) => {
      if (r.chance != null) return [h('b', null, pct(r.chance))];
      if (r.weight_share != null) return [h('span', { class: 'muted' }, pct(r.weight_share) + ' of this list')];
      return [h('span', { class: 'muted' }, 'not given')];
    };
    const fill = (cell, r, opt) => {
      if (!opt) { cell.replaceChildren(...fallback(r)); return; }
      const e = opt.chance_estimate;
      if (e == null) { cell.replaceChildren(...fallback(r)); cell.title = chancePlain(opt) + '.'; return; }
      const n = oneIn(e);
      cell.replaceChildren(h('b', null, chanceText(e)), n ? h('span', { class: 'onein' }, ' ' + n) : '');
      cell.title = 'How this is worked out: ' + chancePlain(opt) + '.';
    };
    const cols = [
      { h: 'Item', c: (r) => objLink(r) },
      { h: 'Amount', cls: 'num', c: (r) => qtyRange(r.qty_min, r.qty_max) },
      { h: 'Chance ' + unit, c: estCell },
      { h: 'Entry chance', cls: 'num', dv: true, c: (r) => (r.chance != null ? pct(r.chance) : '') },
      { h: 'Share of list', cls: 'num', dv: true, c: (r) => (r.weight_share != null ? pct(r.weight_share) : '') },
      { h: 'Weight', cls: 'num', dv: true, c: (r) => (r.weight != null ? num(r.weight) : '') },
      { h: 'Chance basis', dv: true, c: (r) => r.chance_basis || '' },
      { h: 'Method', dv: true, c: (r) => methodBadge(r.method) },
      { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path, r.detail) },
    ];
    const byChance = (a, b) => ((b.weight_share != null ? b.weight_share : b.chance != null ? b.chance : -1) - (a.weight_share != null ? a.weight_share : a.chance != null ? a.chance : -1));
    const out = [];
    if (money.length) {
      out.push(h('p', { class: 'moneyline' }, h('span', { class: 'lbl' }, isMonster ? 'Currency dropped ' : 'Currency given '),
        money.map((c, i) => [i ? ', ' : null, h('b', null, moneyParts(c)),
          dataOnly(' ', h('code', { class: 'muted' }, c.detail || ''), ' ', srcTag(c.json_path))])));
    }
    if (direct.length) {
      const noPieces = direct.every((r) => r.chance == null && r.weight == null);
      if (weightedIds.length || money.length) out.push(h('h3', null, noPieces ? (isMonster ? 'Dropped without a roll' : 'Given without a roll') : 'Items'));
      out.push(table(cols, direct, 10));
    }
    weightedIds.forEach((id, i) => {
      const t = tById.get(id);
      const list = byTable.get(id).slice().sort(byChance);
      out.push(h('h3', null, 'Drop list' + (weightedIds.length > 1 ? ' ' + (i + 1) : ''), gloss('Drop list'),
        h('span', { class: 'count' }, plural(list.length, 'item'))),
      h('p', { class: 'explain' },
        t && t.roll_chance != null ? 'This list is rolled ' + (t.roll_chance >= ALWAYS ? 'every time' : pct(t.roll_chance) + ' of the time') + ', and one roll gives one of these.'
          : 'One roll gives one of these. The game\'s data gives no chance for the list itself being rolled.',
        t ? dataOnly(' ', h('code', null, t.label || '#' + t.id), t.kind ? ' ' + t.kind : '', t.total_weight != null ? ', total weight ' + num(t.total_weight) : '',
          t.roll_chance_field ? ', roll chance field ' + t.roll_chance_field : '', ' ', srcTag(t.json_path)) : dataOnly(' (list #' + id + ' not returned by the API)')),
      table(cols, list, 10));
    });
    const uids = Array.from(pending.keys());
    uids.forEach((uid, i) => {
      const cells = pending.get(uid);
      if (cells.length && 'chance_basis' in cells[0].r) { cells.forEach((c) => fill(c.cell, c.r, c.r)); return; }
      if (i >= 60) { cells.forEach((c) => fill(c.cell, c.r, null)); return; }
      cached('item/' + uid + '/guide').then((g) => {
        const all = [].concat(...g.groups.map((x) => x.options));
        cells.forEach((c) => fill(c.cell, c.r, all.find((x) => x.json_path === c.r.json_path && x.source.uid === o.uid)));
      }).catch(() => cells.forEach((c) => fill(c.cell, c.r, null)));
    });
    return section(isMonster ? 'Drops' : 'Output', rows.length ? plural(rows.length, 'item') : null,
      rows.length ? h('p', { class: 'explain' }, 'Chances are worked out from the figures in the game\'s data and ignore any bonuses you have.', gloss('Chance per action')) : null, out);
  }
  function costsSection(d) {
    const money = (d.currencies || []).filter((c) => c.role === 'consume');
    const uses = groupBy(d.consumes || [], (r) => r.role);
    const eaten = uses.get('consume') || [];
    const out = [];
    if (money.length || eaten.length) {
      out.push(table([
        { h: 'Cost', c: (r) => (r.currency ? currencyLink(r.currency, r.currency_uid) : objLink(r)) },
        { h: 'Amount', cls: 'num', c: (r) => (r.currency ? qtyRange(r.qty_min, r.qty_max) : num(r.quantity)) },
        { h: 'Field', cls: 'mono', dv: true, c: (r) => r.detail || '' },
        { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path) },
      ], money.concat(eaten), 10));
    }
    const itemTable = (list) => table([
      { h: 'Item', c: (r) => objLink(r) },
      { h: 'Amount', cls: 'num', c: (r) => num(r.quantity) },
      { h: 'Field', cls: 'mono', dv: true, c: (r) => r.detail || '' },
      { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path) },
    ], list, 10);
    const sections = [out.length ? section('Costs', null, out) : null];
    if (uses.get('requirement')) sections.push(section('Item costs', uses.get('requirement').length, itemTable(uses.get('requirement'))));
    const rest = Array.from(uses.keys()).filter((k) => k !== 'consume' && k !== 'requirement');
    if (rest.length) {
      sections.push(section('Item mentions', null, rest.map((k) => fold([h('b', null, k === 'reference' ? 'Named in its data' : splitWords(k)),
        h('span', { class: 'count' }, uses.get(k).length), rawName('role=' + k)], () => itemTable(uses.get(k)), false))));
    }
    return sections;
  }
  function refsSection(title, rows, total, explain) {
    if (!rows.length) return null;
    const groups = groupBy(rows, (r) => r.type);
    return dataSection(title, total > rows.length ? 'showing ' + rows.length + ' of ' + num(total) : rows.length,
      h('p', { class: 'explain' }, explain, total > rows.length ? ' The API returns at most 300 rows here; ' + num(total - rows.length) + ' are not shown.' : ''),
      Array.from(groups, ([t, list]) => fold([typeBadge(t), h('span', { class: 'count' }, list.length)], () => table([
        { h: 'Object', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
        { h: 'Part of', c: (r) => belongsLink(r) },
        { h: 'Relation', cls: 'mono', c: (r) => r.rel },
        { h: 'Path', cls: 'mono', c: (r) => r.path },
        { h: 'Found at', c: (r) => srcTag(r.json_path) },
      ], list), groups.size === 1 && list.length <= 25)));
  }

  // ---------------------------------------------------------------- object / item / monster page
  async function pageObject(ctx) {
    const uid = ctx.parts[1];
    if (!/^\d+$/.test(uid || '')) throw new ApiError(404, 'not found');
    const d = await api('object/' + uid);
    const o = d.object;
    const sf = d.source_file || {};
    const isItem = o.type === 'Item';
    let guide = null, guideErr = null, uses = null, usesErr = null;
    if (isItem) {
      await Promise.all([
        api('item/' + uid + '/guide').then((x) => { guide = x; }, (e) => { guideErr = e; }),
        api('item/' + uid + '/uses').then((x) => { uses = x; }, (e) => { usesErr = e; })]);
    }
    if (ctx.stale()) return null;
    setTitle(o.name);

    const basis = o.entity_basis;
    const basisDerived = basis && /^(inferred|derived|loader rule)/.test(basis);
    const hasPlace = d.locations && d.locations.length;
    const summaryObj = { type: o.type, entity_name: o.entity_name };
    const parts = [h('div', { class: 'pagehead' },
      h('h1', null, o.name),
      h('div', { class: 'subtitle' },
        typeBadge(summaryObj), dataOnly(h('code', null, o.id), ' ', o.ref ? h('code', { class: 'muted' }, o.ref) : null),
        nameNote(o.name_is_id, true),
        // Monsters are never in the game's registration lists; a place that lists one says more to a player.
        o.registered ? null : h('span', { 'data-view': hasPlace ? 'data' : null }, notListed()),
        h('a', { class: 'btn', href: '#/graph?uid=' + o.uid }, 'Show connections')),
      o.description ? h('p', { class: 'desc' }, gameText(o.description)) : null,
      kv([
        o.entity ? ['Part of', [skillLink(o.entity, o.entity_name), gloss('Part of'), dataOnly(' ', h('code', { class: 'muted' }, o.entity))]] : null,
        ['How that was decided', basis ? (basisDerived ? derived(basis) : basis) : null, false, true],
        ['Is about', o.about_entity ? skillLink(o.about_entity, o.about_entity_name) : null],
      ]))];

    if (isItem) {
      const it = d.item || {};
      const sells = (d.currencies || []).filter((c) => c.role === 'produce' && c.detail === 'SellsFor');
      const caps = it.capabilities ? parseJSON(it.capabilities, null) : null;
      parts.push(kv([
        ['Sells for', sells.length ? sells.map((c, i) => [i ? ', ' : null, moneyParts(c), srcTag(c.json_path, c.detail)])
          : it.sells_for_quantity != null ? [num(it.sells_for_quantity) + ' ', currencyLink(String(it.sells_for_currency || '').split(':').pop())] : null],
        ['Item features', Array.isArray(caps) && caps.length ? caps.map((c) => [h('span', { class: 'chip', 'data-dtitle': c }, splitWords(c)), ' ']) : null],
        ['ignore_completion', it.ignore_completion ? 'yes' : null, true, true],
      ]));

      parts.push(acquisitionSection(guide, guideErr, o.uid));
      if (d.source_count) {
        parts.push(dataSection('Source rows as a tree', d.source_count,
          fold(['Show every source row with its ingredients expanded'], (bodyEl) => {
            bodyEl.classList.add('tree');
            api('item/' + o.uid + '/tree?depth=2').then((t) => {
              bodyEl.replaceChildren(...(t.unknown ? [unknownBox()] : sourcesList(t, [o.uid], true, true)));
            }).catch((e) => { bodyEl.replaceChildren(stateBox('Could not load the tree: ' + e.message, 'error')); });
            return h('span', { class: 'muted' }, 'Loading…');
          }, false)));
      }
    }

    if (d.monster) {
      const mo = d.monster;
      const lv = mo.levels ? parseJSON(mo.levels, null) : null;
      const named = (rel, raw) => {
        if (!raw) return null;
        const hit = (d.refs_out || []).find((r) => r.rel === rel && r.path === '.' + rel);
        return [hit ? objLink(hit) : String(raw).split(':').pop(), dataOnly(' ', h('code', { class: 'muted' }, raw))];
      };
      parts.push(section('Locations', null,
        hasPlace ? h('ul', { class: 'plain places' }, d.locations.map((l) => h('li', null, objLink(l, { kind: true }), dataOnly(' ', h('code', { class: 'muted' }, l.rel)))))
          : h('p', { class: 'muted' }, 'No area in the game\'s data lists this monster.')));
      parts.push(section('Levels', null,
        lv && typeof lv === 'object' ? h('div', { class: 'levels' }, Object.keys(lv).map((k) => h('span', { class: 'stat' }, h('b', null, num(lv[k])),
          h('span', null, ENT[k] ? skillLink(ENT[k].id, ENT[k].name) : splitWords(k)))))
          : mo.levels ? h('p', null, String(mo.levels)) : null,
        kv([['Damage type', named('DamageType', mo.damage_type)], ['Element', named('Element', mo.element)]]),
        srcTag(mo.json_path)));
      parts.push(givesSection(d, o));
    } else if (hasPlace) {
      parts.push(section('Locations', d.locations.length,
        h('ul', { class: 'plain places' }, d.locations.map((l) => h('li', null, objLink(l, { kind: true }), dataOnly(' ', h('code', { class: 'muted' }, l.rel)))))));
    }
    parts.push(requirementsSection(d.requirements));
    if (!d.monster) parts.push(givesSection(d, o));
    parts.push(costsSection(d));
    parts.push(modifiersSection(d.modifiers));
    if (isItem) parts.push(usesSection(uses, usesErr));

    // --- technical sections (Data view)
    if (d.memberships && d.memberships.length) {
      parts.push(dataSection('EntityConfig memberships', d.memberships.length, table([
        { h: 'Entity', c: (m) => skillLink(m.entity, m.entity) },
        { h: 'List', cls: 'mono', c: (m) => m.list_key },
        { h: 'Priority', cls: 'num', c: (m) => (m.priority != null ? m.priority : '') },
        { h: 'Found at', c: (m) => srcTag(m.json_path) },
      ], d.memberships)));
    }
    parts.push(refsSection('References out', d.refs_out || [], d.refs_out_total || 0, 'Objects that this object\'s data points to.'));
    parts.push(refsSection('References in', d.refs_in || [], d.refs_in_total || 0, 'Objects whose data points to this object.'));
    if (d.unresolved && d.unresolved.length) {
      parts.push(dataSection('Unresolved references', d.unresolved.length,
        h('p', { class: 'explain' }, 'Reference values in this object that could not be matched to exactly one object. They are listed as found, not guessed.'),
        table([
          { h: 'Value', cls: 'mono', c: (u) => u.value },
          { h: 'Reason', c: (u) => h('span', { class: 'flag' }, u.reason) },
          { h: 'Candidates', cls: 'mono', c: (u) => u.candidates || '' },
          { h: 'Relation', cls: 'mono', c: (u) => u.rel },
          { h: 'Path', cls: 'mono', c: (u) => u.path },
          { h: 'Found at', c: (u) => srcTag(u.json_path) },
        ], d.unresolved)));
    }
    parts.push(dataSection('Found at', null, kv([
      ['json_path', o.json_path, true], ['archive path', sf.archive_path, true], ['container', sf.container, true],
      ['container kind', sf.container_kind], ['sha256', sf.sha256, true], ['icon path (as referenced)', o.icon, true],
    ])));
    parts.push(dataSection('Raw JSON', null,
      fold(['Show raw JSON for ', h('code', null, o.json_path || o.id)], () => h('pre', { class: 'json' }, JSON.stringify(o.json, null, 2)), false)));
    parts.push(techLink());
    return h('div', { class: 'detail' }, parts);
  }

  // ---------------------------------------------------------------- skills
  async function pageSkills() {
    setTitle('Skills');
    const d = await cached('skills');
    const grid = (list) => h('div', { class: 'entgrid' }, list.map((e) =>
      h('a', { href: '#/skill/' + e.id, 'data-dtitle': e.id }, h('span', null, e.name), h('span', { class: 'n', 'data-view': 'data' }, num(e.object_count)))));
    const sk = d.entities.filter((e) => e.is_skill);
    const other = d.entities.filter((e) => !e.is_skill);
    return h('div', null, h('h1', null, 'Skills'),
      h('p', { class: 'lead' }, 'Pick a skill to see what you can do at each level and what it unlocks.', gloss('Skill')),
      section('Skills', sk.length, grid(sk)),
      section('Other systems', other.length,
        h('p', { class: 'explain' }, 'Systems the game\'s data sets up the same way as skills, such as the shop and combat.',
          dataOnly(' Entities from the EntityConfig section with is_skill = 0. The number is how many objects each one owns.')), grid(other)),
      techLink());
  }

  function linkRowsTable(rows) {
    const anyVia = rows.some((r) => r.via);
    const anyText = rows.some((r) => r.text);
    return table([
      { h: 'What', c: (r) => objLink(r.object, { kind: true }) },
      anyVia ? { h: 'Through', c: (r) => (r.via ? objLink(r.via, { kind: true }) : '') } : null,
      anyText ? { h: 'Needs', c: (r) => rich(r) } : null,
      { h: 'From → To', dv: true, c: (r) => (r.from_name || '(none)') + ' → ' + (r.to_name || '(none)') },
      { h: 'Detail', cls: 'mono', dv: true, c: (r) => r.detail || '' },
      { h: 'Derived from', cls: 'mono', dv: true, c: (r) => r.derived_from_table + '#' + r.derived_from_id },
      { h: 'Found at', dv: true, c: (r) => srcTag(r.json_path) },
    ], rows, 10);
  }
  function linkGroups(eid, direction, list, known) {
    return list.map((g) => fold([
      !g.entity ? h('span', null, g.name) : known.has(g.entity) ? skillLink(g.entity, g.name)
        : [h('span', null, g.name), dataOnly(h('code', { class: 'muted' }, g.entity), ' ', h('span', { class: 'flag' }, 'id not in the entity list'))],
      h('span', { class: 'muted' }, kindsSummary(g.kinds)),
      h('span', { class: 'grow' }),
      h('span', { class: 'count', 'data-view': 'data' }, 'total ' + num(g.total)),
    ], (bodyEl) => {
      api('skill/' + encodeURIComponent(eid) + '/links?' + qs({ direction, other: g.entity || 'none', limit: 2000 })).then((res) => {
        const byKind = groupBy(res.rows, (r) => r.kind);
        bodyEl.replaceChildren(
          res.total > res.rows.length ? h('p', { class: 'muted small' }, 'Showing ' + num(res.rows.length) + ' of ' + num(res.total) + '.') : '',
          ...Array.from(byKind, ([k, rows]) => h('div', null,
            h('h3', null, kindLabel(k), rawName(k, kindLabel(k)), h('span', { class: 'count' }, rows.length)),
            LAB.link_kinds[k] ? h('p', { class: 'explain' }, LAB.link_kinds[k][direction === 'out' ? 'out' : 'in']) : null,
            linkRowsTable(rows))));
      }).catch((e) => { bodyEl.replaceChildren(stateBox('Could not load: ' + e.message, 'error')); });
      return h('span', { class: 'muted' }, 'Loading…');
    }, false));
  }

  function bandOf(level) { return level == null ? -1 : level >= 90 ? 9 : Math.max(0, Math.floor(level / 10)); }
  function bandLabel(i) { return i < 0 ? 'No level given' : i === 0 ? 'Levels 1–9' : i === 9 ? 'Level 90 and up' : 'Levels ' + i * 10 + '–' + (i * 10 + 9); }
  function lvTag(level) { return h('span', { class: 'lv' }, level == null ? '–' : 'Level ' + num(level)); }

  function unlockSection(d, e) {
    const opts = d.unlock || [];
    const gating = (u) => u.requirements.filter((r) => GATING[r.field]);
    const sigs = groupBy(opts, (u) => gating(u).map((r) => (r.is_or ? 'or ' : '') + r.text).join(' | '));
    const sentence = (reqs) => (reqs.length
      ? h('p', { class: 'unlock' }, 'You need ', reqs.map((r, i) => [i ? (r.is_or ? ' or ' : ' and ') : null,
        r.entity && r.type === 'Level' ? [skillLink(r.entity, r.entity_name), ' level ' + num(r.level)] : rich(r)]), '.')
      : h('p', { class: 'unlock' }, 'The game\'s data lists no requirement for it.'));
    let player;
    if (!opts.length) player = h('p', { class: 'muted' }, 'Nothing in the game\'s data says how ' + e.name + ' is unlocked.');
    else if (sigs.size === 1) player = sentence(gating(opts[0]));
    else player = opts.map((u) => h('div', null, h('h3', null, typeLabel(u.option)), sentence(gating(u))));
    return section('Unlock', null,
      h('div', { 'data-view': 'player' }, player),
      h('div', { 'data-view': 'data' },
        h('p', { class: 'explain' }, 'Navigation option objects that are about this entity, with the requirements stated on them.'),
        opts.length ? opts.map((u) => h('div', null,
          h('h3', null, objLink(u.option, { type: true })),
          u.requirements.length ? groupedRequirements(u.requirements) : h('p', { class: 'muted' }, 'No requirements listed on this option.')))
          : h('p', { class: 'muted' }, 'No navigation option in the data refers to this entity, so the data states no unlock condition.')));
  }
  function hereSection(prog) {
    const here = prog.here || [];
    if (!here.length) return null;
    const manyTypes = new Set(here.map((r) => r.object.type)).size > 1;
    const row = (r) => {
      const meta = [];
      if (r.products && r.products.length) meta.push(h('span', null, h('span', { class: 'lbl' }, 'Gives '), r.products.map((p, i) => [i ? ', ' : null, objLink(p)])));
      if (r.inputs && r.inputs.length) meta.push(h('span', null, h('span', { class: 'lbl' }, 'Uses '), r.inputs.map((p, i) => [i ? ', ' : null, num(p.quantity) + ' × ', objLink(p.item), srcTag(p.json_path)])));
      if (r.experience != null) meta.push(h('span', { class: 'nowrap' }, num(r.experience) + ' XP'));
      if (r.interval != null) meta.push(h('span', { class: 'nowrap' }, secs(r.interval)));
      return h('li', { class: 'prow' }, lvTag(r.level),
        h('div', { class: 'pmain' },
          h('div', null, objLink(r.object), manyTypes ? [' ', h('span', { class: 'muted small' }, typeLabel(r.object))] : null,
            r.object.registered ? null : dataOnly(' ', notListed(true))),
          meta.length ? h('div', { class: 'pmeta' }, meta) : null));
    };
    const bands = groupBy(here, (r) => bandOf(r.level));
    const keys = Array.from(bands.keys()).sort((a, b) => a - b);
    const first = keys.find((k) => k >= 0);
    return section('Unlocks by level', plural(here.length, 'thing'),
      h('p', { class: 'explain' }, 'Everything in this skill that needs a level in it, grouped by the level needed.',
        here.some((r) => r.experience != null) ? ' XP and time are the base figures for one action.' : ''),
      keys.map((k) => fold([h('b', null, bandLabel(k)), h('span', { class: 'count' }, bands.get(k).length)],
        () => h('ul', { class: 'prows' }, bands.get(k).map(row)), k === (first == null ? keys[0] : first))));
  }
  function elsewhereSection(prog, e, known) {
    const rows = prog.elsewhere || [];
    if (!rows.length) return null;
    const groups = groupBy(rows, (r) => r.belongs || '');
    const keys = Array.from(groups.keys()).sort((a, b) => groups.get(b).length - groups.get(a).length);
    const row = (r) => h('li', { class: 'prow' }, lvTag(r.level),
      h('div', { class: 'pmain' }, h('div', null, objLink(r.object, { kind: true }),
        dataOnly(' ', h('code', { class: 'muted' }, r.field), ' ', srcTag(r.json_path)))));
    return section('Unlocks elsewhere', plural(rows.length, 'thing'),
      h('p', { class: 'explain' }, 'Things outside ' + e.name + ' that need a level in it.'),
      keys.map((k) => {
        const list = groups.get(k);
        const lo = list[0].level, hi = list[list.length - 1].level;
        return fold([k ? h('b', null, known.has(k) ? skillLink(k, list[0].belongs_name) : list[0].belongs_name || k.split(':').pop()) : h('b', null, 'Items and other things'),
          h('span', { class: 'muted' }, plural(list.length, 'thing') + (lo != null ? ', level ' + (lo === hi ? num(lo) : num(lo) + ' to ' + num(hi)) : '')),
          k ? dataOnly(h('code', { class: 'muted' }, k)) : null],
        () => capped(h('ul', { class: 'prows' }), list, row, 15), false);
      }));
  }

  async function pageSkill(ctx) {
    const eid = ctx.parts.slice(1).join('/');
    const [d, all, prog] = await Promise.all([api('skill/' + encodeURIComponent(eid)), cached('skills'),
      api('skill/' + encodeURIComponent(eid) + '/progression').catch(() => ({ here: [], elsewhere: [], failed: true }))]);
    const known = new Set(all.entities.map((x) => x.id));
    const e = d.entity;
    const sf = d.source_file || {};
    setTitle(e.name);
    const selfKinds = Object.keys(d.self_links || {});
    const derivedNote = () => h('p', { class: 'explain', 'data-view': 'data' }, derived('Links are computed by the database build from requirement, modifier and item rows; each row names the table and row id it was derived from.'));
    const connect = [];
    if (d.enables.length) {
      connect.push(h('h3', null, 'Supports', h('span', { class: 'count' }, d.enables.length)),
        h('p', { class: 'explain' }, 'Other skills and systems that rely on ' + e.name + '. Open one to see exactly how.'),
        linkGroups(e.id, 'out', d.enables, known));
    }
    if (d.enabled_by.length) {
      connect.push(h('h3', null, 'Relies on', h('span', { class: 'count' }, d.enabled_by.length)),
        h('p', { class: 'explain' }, 'Other skills and systems that ' + e.name + ' relies on.'),
        linkGroups(e.id, 'in', d.enabled_by, known));
    }
    return h('div', { class: 'detail' },
      h('div', { class: 'pagehead' },
        h('h1', null, e.name),
        h('div', { class: 'subtitle' }, h('span', { class: 'chip k' }, e.is_skill ? 'Skill' : 'System'),
          dataOnly(h('code', null, e.id), ' ', h('span', { class: 'chip k' }, 'is_skill = ' + (e.is_skill ? 1 : 0))),
          h('a', { class: 'btn', href: '#/graph' }, 'Skill graph'))),
      unlockSection(d, e),
      prog.failed ? stateBox('Could not load the level-by-level list.', 'error') : null,
      hereSection(prog),
      elsewhereSection(prog, e, known),
      connect.length ? section('Connections', null, derivedNote(), connect) : null,
      d.owned_types.length ? section('Everything in ' + e.name, null,
        h('ul', { class: 'cols' }, d.owned_types.map((t) => h('li', null,
          h('a', { href: hrefList({ type: t.type, entity: e.id }), 'data-dtitle': t.type }, typeLabel(t.type, e.name)), h('span', { class: 'n' }, num(t.n)))))) : null,
      selfKinds.length ? dataSection('Links within this entity', null,
        h('p', { class: 'explain' }, 'Links where both ends are this entity.'),
        linkGroups(e.id, 'out', [{ entity: e.id, name: e.name, kinds: d.self_links, total: selfKinds.reduce((a, k) => a + d.self_links[k], 0) }], known)) : null,
      d.members.length ? dataSection('EntityConfig member lists', d.members.length, table([
        { h: 'List', cls: 'mono', c: (m) => m.list_key },
        { h: 'Object type', c: (m) => h('a', { href: hrefList({ type: m.type, entity: e.id }) }, m.type) },
        { h: 'Count', cls: 'num', c: (m) => num(m.n) },
      ], d.members)) : null,
      dataSection('Found at', null, kv([
        ['json_path', e.json_path, true], ['archive path', sf.archive_path, true], ['container', sf.container, true],
        ['container kind', sf.container_kind], ['sha256', sf.sha256, true],
        ['config keys', (e.config_keys || []).join(', '), true],
      ])),
      techLink());
  }

  // ---------------------------------------------------------------- quality
  async function pageQuality() {
    setTitle('Data quality');
    const d = await api('quality');
    const tl = (t) => [typeLabel(t), rawName(t, typeLabel(t))];
    return h('div', null,
      h('h1', null, 'Data quality'),
      h('p', { class: 'lead' }, 'What the game\'s data does not say, or says unclearly. Nothing on this page is filled in by guessing.'),
      h('p', { class: 'explain' }, 'This page is more technical than the rest. Most players only need the first list: items that nothing in the game\'s data produces.'),
      section(['Items with no known source', gloss('Unknown')], d.unknown_items.length,
        h('p', { class: 'explain' }, 'Items that no drop, recipe, shop purchase, container or reward in the data gives.'),
        d.unknown_items.length ? table([
          { h: 'Item', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
          { h: 'Id', cls: 'mono', dv: true, c: (r) => r.id },
          { h: 'Status', c: (r) => (r.registered ? '' : notListed(true)) },
        ], d.unknown_items, 25) : h('p', { class: 'muted' }, 'None.')),
      section('References that could not be matched', plural(d.unresolved.length, 'group'),
        h('p', { class: 'explain' }, 'Places where the data names something that could not be matched to exactly one thing, grouped by reason. One example is given per group.'),
        d.unresolved.length ? table([
          { h: 'Reason', c: (r) => r.reason },
          { h: 'Relation', cls: 'mono', c: (r) => r.rel },
          { h: 'Path', cls: 'mono', c: (r) => r.path },
          { h: 'Count', cls: 'num', c: (r) => num(r.n) },
          { h: 'Example value', cls: 'mono', c: (r) => r.example || '' },
          { h: 'Candidate types', cls: 'mono', c: (r) => r.candidates || '' },
        ], d.unresolved, 15) : h('p', { class: 'muted' }, 'None.')),
      section(['How "Part of" was decided', gloss('Part of')], null,
        h('p', { class: 'explain' }, 'How each thing was assigned to a skill or system. Rows starting with "inferred", "derived" or "loader rule" were worked out by the explorer, not stated directly in the data.'),
        table([
          { h: 'Basis', c: (r) => [r.basis, /^(inferred|derived|loader rule)/.test(r.basis) ? [' ', h('span', { class: 'chip k' }, 'worked out')] : null] },
          { h: 'Count', cls: 'num', c: (r) => num(r.n) },
        ], d.ownership)),
      section(['Not listed in the game', gloss('Not listed in the game')], plural(d.unregistered.length, 'type'),
        h('p', { class: 'explain' }, 'Things in the data file that no list in the game names and nothing in the game refers to, counted by type.'),
        h('ul', { class: 'cols' }, d.unregistered.map((t) => h('li', null, h('a', { href: hrefList({ type: t.type }) }, tl(t.type)), h('span', { class: 'n' }, num(t.n)))))),
      section('Item mentions that were not classified', d.unclassified_item_paths.length,
        h('p', { class: 'explain' }, 'Places in the data where an item is named but the explorer did not classify it as a source, a cost or a requirement.'),
        d.unclassified_item_paths.length ? table([
          { h: 'Type', c: (r) => h('a', { href: hrefList({ type: r.type }) }, tl(r.type)) },
          { h: 'Path', cls: 'mono', c: (r) => r.path },
          { h: 'Count', cls: 'num', c: (r) => num(r.count) },
        ], d.unclassified_item_paths, 15) : h('p', { class: 'muted' }, 'None.')),
      section(['Bonuses without a sentence', gloss('Bonus')], null,
        h('p', { class: 'explain' }, 'Bonuses for which the game\'s data has no description sentence. They are shown as a stat name and a value.'),
        h('p', null, h('b', null, num(d.modifiers_without_text)), ' bonuses.')));
  }

  // ---------------------------------------------------------------- force-directed graph
  /**
   * nodes: [{id, label, r, color, cls, data}], edges: [{source, target, width, hidden, data}] (source/target = node ids)
   * opt: {linkDist, charge, curve, labels, onNodeClick, onEdgeClick, nodeTip, edgeTip, ariaLabel}
   */
  function forceGraph(host, nodes, edges, opt) {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    edges = edges.filter((e) => byId.has(e.source) && byId.has(e.target) && e.source !== e.target);
    edges.forEach((e) => { e.s = byId.get(e.source); e.t = byId.get(e.target); });

    const svg = s('svg', { class: 'graph-svg' + (opt.labels ? '' : ' nolabels'), tabindex: '0', role: 'img', 'aria-label': opt.ariaLabel || 'Graph' });
    const mk = (id, cls) => s('marker', { id, class: cls, viewBox: '0 0 10 10', refX: '9', refY: '5', markerWidth: '7', markerHeight: '7', markerUnits: 'userSpaceOnUse', orient: 'auto' },
      s('path', { d: 'M0,1 L10,5 L0,9 z' }));
    const uidp = 'm' + Math.random().toString(36).slice(2, 8);
    const root = s('g'), gE = s('g'), gN = s('g');
    add(svg, [s('defs', null, mk(uidp + 'a', ''), mk(uidp + 'h', 'hl')), add(root, [gE, gN])]);
    const tip = h('div', { class: 'gtip', hidden: true });
    host.replaceChildren(svg, tip);

    const spread = opt.linkDist * 0.6;
    nodes.forEach((n, i) => {
      const a = i * 2.399963, r = n.center ? 0 : spread * Math.sqrt(i + 1);
      n.x = r * Math.cos(a); n.y = r * Math.sin(a); n.vx = 0; n.vy = 0; n.edges = [];
      n.el = s('g', { class: 'node' + (n.center ? ' center' : '') + (n.cls ? ' ' + n.cls : '') },
        s('circle', { r: n.r, fill: n.color }), s('text', { y: n.r + 11 }, n.label));
      n.el.__n = n;
      gN.appendChild(n.el);
    });
    edges.forEach((e) => {
      e.el = s('path', { class: 'edge', 'marker-end': 'url(#' + uidp + 'a)' });
      e.hit = s('path', { class: 'hit' });
      e.hit.__e = e;
      add(gE, [e.el, e.hit]);
      e.s.edges.push(e); e.t.edges.push(e);
    });

    let active = [], alpha = 1, raf = 0, dead = false;
    const vw = { x: 0, y: 0, k: 1 };

    function refresh() {
      active = edges.filter((e) => !e.hidden);
      nodes.forEach((n) => { n.deg = 0; });
      active.forEach((e) => { e.s.deg++; e.t.deg++; });
      edges.forEach((e) => {
        e.el.style.display = e.hit.style.display = e.hidden ? 'none' : '';
        e.el.setAttribute('stroke-width', e.width || 1);
      });
    }
    function tick() {
      const n = nodes.length, C = opt.charge, L = opt.linkDist, cut2 = 9 * L * L;
      for (let i = 0; i < n; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < n; j++) {
          const b = nodes[j];
          let dx = b.x - a.x, dy = b.y - a.y;
          let d2 = dx * dx + dy * dy;
          if (d2 < 1) { dx = (Math.random() - 0.5); dy = (Math.random() - 0.5); d2 = 1; }
          if (d2 > cut2) continue;
          const f = C * alpha / Math.max(d2, 144);
          a.vx -= dx * f; a.vy -= dy * f; b.vx += dx * f; b.vy += dy * f;
        }
      }
      for (const e of active) {
        const dx = e.t.x - e.s.x, dy = e.t.y - e.s.y;
        const d = Math.sqrt(dx * dx + dy * dy) || 1;
        const k = (d - L) / d * alpha * (1 / Math.min(e.s.deg, e.t.deg)) * 0.9;
        const ws = e.s.deg / (e.s.deg + e.t.deg);
        e.t.vx -= dx * k * ws; e.t.vy -= dy * k * ws;
        e.s.vx += dx * k * (1 - ws); e.s.vy += dy * k * (1 - ws);
      }
      for (const a of nodes) {
        const gr = (a.deg ? 0.012 : 0.2) * alpha;
        a.vx -= a.x * gr; a.vy -= a.y * gr;
        if (a.fixed) { a.vx = a.vy = 0; continue; }
        a.vx *= 0.6; a.vy *= 0.6;
        const sp = Math.sqrt(a.vx * a.vx + a.vy * a.vy);
        if (sp > 40) { a.vx *= 40 / sp; a.vy *= 40 / sp; }
        a.x += a.vx; a.y += a.vy;
      }
      alpha *= 0.985;
    }
    function draw() {
      for (const n of nodes) n.el.setAttribute('transform', 'translate(' + n.x.toFixed(1) + ',' + n.y.toFixed(1) + ')');
      for (const e of active) {
        const dx = e.t.x - e.s.x, dy = e.t.y - e.s.y;
        const d = Math.sqrt(dx * dx + dy * dy) || 1;
        const ux = dx / d, uy = dy / d;
        const x1 = e.s.x + ux * e.s.r, y1 = e.s.y + uy * e.s.r;
        const x2 = e.t.x - ux * (e.t.r + 2), y2 = e.t.y - uy * (e.t.r + 2);
        let p;
        if (opt.curve) {
          const cx = (x1 + x2) / 2 - uy * d * opt.curve, cy = (y1 + y2) / 2 + ux * d * opt.curve;
          p = 'M' + x1.toFixed(1) + ',' + y1.toFixed(1) + ' Q' + cx.toFixed(1) + ',' + cy.toFixed(1) + ' ' + x2.toFixed(1) + ',' + y2.toFixed(1);
        } else {
          p = 'M' + x1.toFixed(1) + ',' + y1.toFixed(1) + ' L' + x2.toFixed(1) + ',' + y2.toFixed(1);
        }
        e.el.setAttribute('d', p); e.hit.setAttribute('d', p);
      }
    }
    function applyView() {
      const r = svg.getBoundingClientRect();
      root.setAttribute('transform', 'translate(' + (r.width / 2 + vw.x).toFixed(1) + ',' + (r.height / 2 + vw.y).toFixed(1) + ') scale(' + vw.k.toFixed(4) + ')');
    }
    function fit() {
      if (!nodes.length) return;
      const r = svg.getBoundingClientRect();
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (const n of nodes) { x0 = Math.min(x0, n.x); x1 = Math.max(x1, n.x); y0 = Math.min(y0, n.y); y1 = Math.max(y1, n.y); }
      const k = Math.max(0.15, Math.min(1.6, (r.width || 800) / (x1 - x0 + 140), (r.height || 600) / (y1 - y0 + 100)));
      vw.k = k; vw.x = -(x0 + x1) / 2 * k; vw.y = -(y0 + y1) / 2 * k;
      applyView();
    }
    function loop() {
      raf = 0;
      if (dead) return;
      tick(); draw();
      if (alpha > 0.02 || dragging()) raf = requestAnimationFrame(loop);
      else if (!touched) fit();
    }
    function start(a) { if (a) alpha = Math.max(alpha, a); if (!raf && !dead) raf = requestAnimationFrame(loop); }

    // interaction
    let drag = null, touched = false;
    const dragging = () => !!(drag && drag.node && drag.moved);
    function world(ev) {
      const r = svg.getBoundingClientRect();
      return { x: (ev.clientX - r.left - r.width / 2 - vw.x) / vw.k, y: (ev.clientY - r.top - r.height / 2 - vw.y) / vw.k };
    }
    function hitOf(target) {
      let el = target;
      while (el && el !== svg) { if (el.__n) return { node: el.__n }; if (el.__e) return { edge: el.__e }; el = el.parentNode; }
      return {};
    }
    function highlight(hit) {
      svg.querySelectorAll('.hl').forEach((el) => el.classList.remove('hl'));
      edges.forEach((e) => e.el.setAttribute('marker-end', 'url(#' + uidp + (e.pin ? 'h' : 'a') + ')'));
      if (!hit || (!hit.node && !hit.edge)) { svg.classList.remove('dim'); return; }
      svg.classList.add('dim');
      const es = hit.node ? hit.node.edges.filter((e) => !e.hidden) : [hit.edge];
      if (hit.node) hit.node.el.classList.add('hl');
      es.forEach((e) => { e.el.classList.add('hl'); e.el.setAttribute('marker-end', 'url(#' + uidp + 'h)'); e.s.el.classList.add('hl'); e.t.el.classList.add('hl'); });
    }
    function showTip(ev, hit) {
      const content = hit.node ? (opt.nodeTip ? opt.nodeTip(hit.node) : hit.node.label) : hit.edge && opt.edgeTip ? opt.edgeTip(hit.edge) : null;
      if (!content) { tip.hidden = true; return; }
      tip.replaceChildren(...[].concat(content));
      tip.hidden = false;
      const r = host.getBoundingClientRect();
      const x = ev.clientX - r.left + 14, y = ev.clientY - r.top + 14;
      tip.style.left = Math.min(x, Math.max(0, r.width - tip.offsetWidth - 6)) + 'px';
      tip.style.top = Math.min(y, Math.max(0, r.height - tip.offsetHeight - 6)) + 'px';
    }
    let lastHit = null;
    svg.addEventListener('pointerdown', (ev) => {
      if (ev.button !== 0) return;
      const hit = hitOf(ev.target);
      drag = { node: hit.node, edge: hit.edge, x: ev.clientX, y: ev.clientY, moved: false };
      try { svg.setPointerCapture(ev.pointerId); } catch (e) { /* ignore */ }
      svg.classList.add('grabbing');
      touched = true;
      tip.hidden = true;
    });
    svg.addEventListener('pointermove', (ev) => {
      if (!drag) {
        const hit = hitOf(ev.target);
        const key = hit.node || hit.edge || null;
        if (key !== lastHit) { lastHit = key; highlight(hit); }
        if (key) showTip(ev, hit); else tip.hidden = true;
        return;
      }
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      if (!drag.moved && dx * dx + dy * dy < 16) return;
      drag.moved = true;
      if (drag.node) {
        const w = world(ev);
        drag.node.fixed = true; drag.node.x = w.x; drag.node.y = w.y;
        start(0.25);
      } else {
        vw.x += dx; vw.y += dy; drag.x = ev.clientX; drag.y = ev.clientY;
        applyView();
      }
    });
    function endDrag(ev, cancel) {
      if (!drag) return;
      const dg = drag;
      drag = null;
      svg.classList.remove('grabbing');
      if (dg.node) dg.node.fixed = false;
      if (cancel || dg.moved) { if (dg.node) start(0.1); return; }
      if (dg.node && opt.onNodeClick) opt.onNodeClick(dg.node, ev);
      else if (dg.edge && opt.onEdgeClick) opt.onEdgeClick(dg.edge, ev);
    }
    svg.addEventListener('pointerup', (ev) => endDrag(ev, false));
    svg.addEventListener('pointercancel', (ev) => endDrag(ev, true));
    svg.addEventListener('pointerleave', () => { if (!drag) { tip.hidden = true; lastHit = null; highlight(null); } });
    function zoomAt(px, py, factor) {
      const k2 = Math.max(0.12, Math.min(5, vw.k * factor));
      vw.x = px - (px - vw.x) * k2 / vw.k; vw.y = py - (py - vw.y) * k2 / vw.k; vw.k = k2;
      applyView();
    }
    svg.addEventListener('wheel', (ev) => {
      ev.preventDefault();
      touched = true;
      const r = svg.getBoundingClientRect();
      zoomAt(ev.clientX - r.left - r.width / 2, ev.clientY - r.top - r.height / 2, Math.exp(-ev.deltaY * 0.0015));
    }, { passive: false });
    svg.addEventListener('keydown', (ev) => {
      const step = 40;
      if (ev.key === 'ArrowLeft') vw.x += step; else if (ev.key === 'ArrowRight') vw.x -= step;
      else if (ev.key === 'ArrowUp') vw.y += step; else if (ev.key === 'ArrowDown') vw.y -= step;
      else if (ev.key === '+' || ev.key === '=') { zoomAt(0, 0, 1.2); return; }
      else if (ev.key === '-') { zoomAt(0, 0, 1 / 1.2); return; }
      else if (ev.key === '0') { fit(); return; }
      else return;
      ev.preventDefault(); applyView();
    });
    const onResize = () => applyView();
    window.addEventListener('resize', onResize);

    refresh();
    const pre = nodes.length > 250 ? 120 : 260;
    for (let i = 0; i < pre; i++) tick();
    alpha = Math.max(alpha, 0.08);
    draw(); fit(); start();

    return {
      svg, fit,
      refresh(reheat) { refresh(); draw(); highlight(null); if (reheat) start(reheat); },
      setLabels(on) { svg.classList.toggle('nolabels', !on); },
      repaint() { highlight(null); },
      destroy() { dead = true; if (raf) cancelAnimationFrame(raf); window.removeEventListener('resize', onResize); },
    };
  }

  const GRAPH_HELP = 'Drag a dot to move it, drag the background to pan, scroll to zoom. With the graph focused: arrow keys pan, + and - zoom, 0 fits.';

  async function pageGraph(ctx) {
    return ctx.params.uid ? graphObject(ctx) : graphSkills(ctx);
  }

  async function graphSkills(ctx) {
    setTitle('Skill graph');
    const d = await api('graph/skills');
    if (ctx.stale()) return null;
    const on = {};
    const allKinds = KINDS.concat(Array.from(new Set(d.edges.flatMap((e) => Object.keys(e.kinds)))).filter((k) => KINDS.indexOf(k) < 0));
    allKinds.forEach((k) => { on[k] = true; });
    const kindText = (k) => (LAB.link_kinds[k] ? LAB.link_kinds[k].out : k);
    const maxTotal = Math.max(1, ...d.edges.map((e) => e.total));
    const nameOf = new Map(d.nodes.map((n) => [n.id, n.name]));
    const nodes = d.nodes.map((n) => ({ id: n.id, label: n.name, r: 9, color: n.is_skill ? 'var(--accent)' : 'var(--muted)', data: n }));
    const edges = d.edges.map((e) => ({ source: e.from, target: e.to, data: e }));
    const orphan = d.edges.filter((e) => !nameOf.has(e.from) || !nameOf.has(e.to));
    const visTotal = (e) => Object.keys(e.data.kinds).reduce((a, k) => a + (on[k] ? e.data.kinds[k] : 0), 0);
    const style = () => edges.forEach((e) => { const t = visTotal(e); e.hidden = t === 0; e.width = 0.7 + 6 * Math.sqrt(t / maxTotal); });
    style();

    const host = h('div', { class: 'ghost' });
    const info = h('div', { class: 'box', 'aria-live': 'polite' });
    const edgeInfo = (e) => {
      const kinds = Object.keys(e.data.kinds);
      return [h('h3', null, skillLink(e.data.from, nameOf.get(e.data.from)), ' supports ', skillLink(e.data.to, nameOf.get(e.data.to))),
        h('div', null, kinds.map((k) => h('div', { class: on[k] ? null : 'muted' }, kindBadge(k, e.data.kinds[k]), on[k] ? '' : ' (switched off)'))),
        h('div', { class: 'muted small' }, num(e.data.total) + ' connections in total')];
    };
    const resetInfo = () => info.replaceChildren(h('h3', null, 'Selection'), h('p', { class: 'ghelp' }, 'Hover or click a line to see how two skills connect. Click a dot to open that skill.'));
    resetInfo();
    let pinned = null;
    const g = { api: null };
    const el = h('div', null,
      h('h1', null, 'Skill graph'),
      h('p', { class: 'explain' }, 'How skills and other systems feed into each other. An arrow from A to B means A supports B: B needs levels or items from A, or A gives bonuses to B. Thicker lines mean more connections. ',
        derived('Links are computed by the database build; open a skill page for the rows behind each count.')),
      orphan.length ? h('div', { class: 'callout warn', 'data-view': 'data' }, 'Not drawn: ' + orphan.length + ' edge' + (orphan.length === 1 ? '' : 's') + ' returned by the API point to an entity id that is not in its node list: ',
        orphan.map((e, i) => [i ? '; ' : '', h('code', null, e.from + ' → ' + e.to), ' (' + num(e.total) + ')'])) : null,
      h('div', { class: 'graphwrap' }, host,
        h('div', { class: 'gside' },
          h('div', { class: 'box' }, h('h3', null, 'Connection types'),
            allKinds.map((k) => h('label', { class: 'gtools' },
              h('input', { type: 'checkbox', checked: true, onchange: (ev) => { on[k] = ev.target.checked; style(); g.api.refresh(0.35); if (pinned) info.replaceChildren(...edgeInfo(pinned)); } }),
              kindBadge(k))),
            h('p', { class: 'ghelp' }, allKinds.map((k) => h('span', null, h('b', null, kindLabel(k)), ': ', kindText(k), ' ')))),
          info,
          h('div', { class: 'box' }, h('h3', null, 'Legend'),
            h('ul', { class: 'legend' },
              h('li', null, h('span', { class: 'dot', style: 'background:var(--accent)' }), 'Skill'),
              h('li', null, h('span', { class: 'dot', style: 'background:var(--muted)' }), 'System')),
            h('p', { class: 'ghelp' }, GRAPH_HELP)))),
      fold(['Everything in the graph as a list', h('span', { class: 'count' }, d.nodes.length)],
        () => h('ul', { class: 'cols' }, d.nodes.map((n) => h('li', null, skillLink(n.id, n.name)))), false));
    // The graph needs layout dimensions, so mount first.
    view.replaceChildren(el);
    g.api = forceGraph(host, nodes, edges, {
      linkDist: 230, charge: 5200, curve: 0.12, labels: true, ariaLabel: 'Graph of how skills connect',
      onNodeClick: (n) => { location.hash = '#/skill/' + n.id; },
      onEdgeClick: (e) => {
        if (pinned) { pinned.pin = false; pinned.el.classList.remove('pin'); }
        pinned = e; e.pin = true; e.el.classList.add('pin');
        info.replaceChildren(...edgeInfo(e)); g.api.repaint();
      },
      nodeTip: (n) => [h('b', null, n.label), h('div', { class: 'muted small', 'data-view': 'data' }, n.id)],
      edgeTip: (e) => [h('b', null, (nameOf.get(e.data.from) || e.data.from) + ' → ' + (nameOf.get(e.data.to) || e.data.to)),
        h('div', null, Object.keys(e.data.kinds).filter((k) => on[k]).map((k) => h('div', null, kindLabel(k) + ': ' + num(e.data.kinds[k]))))],
    });
    cleanups.push(g.api.destroy);
    return null;
  }

  async function graphObject(ctx) {
    const uid = ctx.params.uid;
    const depth = ctx.params.depth === '2' ? 2 : 1;
    if (!/^\d+$/.test(uid)) throw new ApiError(404, 'not found');
    const d = await api('graph?' + qs({ uid, depth, limit: 150 }));
    if (ctx.stale()) return null;
    const center = d.nodes.find((n) => n.uid === d.center) || { name: '#' + uid, type: '?', uid: d.center };
    setTitle('Connections: ' + center.name);
    const counts = groupBy(d.nodes, (n) => n.type);
    const types = Array.from(counts.keys()).sort((a, b) => counts.get(b).length - counts.get(a).length);
    const color = (t) => 'hsl(' + hashHue(t) + ' 52% 56%)';
    const nodes = d.nodes.map((n) => ({ id: n.uid, label: n.name.length > 22 ? n.name.slice(0, 21) + '…' : n.name, r: n.uid === d.center ? 10 : 6, color: color(n.type), center: n.uid === d.center, data: n }));
    nodes.sort((a, b) => (b.center ? 1 : 0) - (a.center ? 1 : 0));
    const edges = d.edges.map((e) => ({ source: e.src, target: e.dst, width: 1, data: e }));
    const byUid = new Map(d.nodes.map((n) => [n.uid, n]));

    const host = h('div', { class: 'ghost' });
    const labelsOn = d.nodes.length <= 70;
    const g = { api: null };
    const depthLink = (n, text) => h('a', { class: 'btn', href: '#/graph?' + qs({ uid, depth: n }), 'aria-current': depth === n ? 'true' : null,
      style: depth === n ? 'border-color:var(--accent);background:var(--accent-bg)' : null }, text);
    const el = h('div', null,
      h('h1', null, 'Connections of ', center.name),
      h('div', { class: 'subtitle' }, typeBadge(center), h('a', { href: hrefObj(center) }, 'Open the page for ' + center.name),
        h('span', null, num(d.nodes.length) + ' things, ' + num(d.edges.length) + ' connections'), h('a', { href: '#/graph' }, 'Skill graph')),
      h('p', { class: 'explain' }, 'Everything in the game\'s data that names ' + center.name + ', or that it names.'),
      d.truncated ? h('div', { class: 'callout warn' }, 'Not everything is drawn: there are more than 150 connected things, so some are left out.') : null,
      h('div', { class: 'graphwrap' }, host,
        h('div', { class: 'gside' },
          h('div', { class: 'box' }, h('h3', null, 'View'),
            h('div', { class: 'gtools' }, depthLink(1, 'Direct only'), depthLink(2, 'One step further'),
              h('label', null, h('input', { type: 'checkbox', checked: labelsOn, onchange: (ev) => g.api.setLabels(ev.target.checked) }), 'Names')),
            h('p', { class: 'ghelp' }, 'Click a dot to put it in the centre; double-click to open its page. Arrows point from the thing that names to the thing that is named. ', GRAPH_HELP)),
          h('div', { class: 'box' }, h('h3', null, 'Colour = type'),
            h('ul', { class: 'legend' }, types.map((t) => h('li', null, h('span', { class: 'dot', style: 'background:' + color(t) }), typeLabel(t), rawName(t, typeLabel(t)), h('span', { class: 'n' }, counts.get(t).length))))))),
      fold(['Everything in the graph as a list', h('span', { class: 'count' }, d.nodes.length)], () => table([
        { h: 'Name', c: (n) => h('a', { href: hrefObj(n) }, n.name) },
        { h: 'Type', c: (n) => typeBadge(n) },
        { h: 'Graph', c: (n) => h('a', { href: '#/graph?' + qs({ uid: n.uid, depth }) }, 'Centre on ' + n.name) },
      ], d.nodes.slice().sort((a, b) => typeLabel(a).localeCompare(typeLabel(b)) || a.name.localeCompare(b.name))), false));
    view.replaceChildren(el);
    let clickTimer = 0, lastId = null;
    g.api = forceGraph(host, nodes, edges, {
      linkDist: depth === 2 ? 70 : 110, charge: depth === 2 ? 700 : 1400, curve: 0, labels: labelsOn, ariaLabel: 'Graph of things connected to ' + center.name,
      onNodeClick: (n) => {
        if (clickTimer && lastId === n.id) { clearTimeout(clickTimer); clickTimer = 0; location.hash = hrefObj(n.data); return; }
        clearTimeout(clickTimer); lastId = n.id;
        clickTimer = setTimeout(() => { clickTimer = 0; if (!n.center) location.hash = '#/graph?' + qs({ uid: n.id, depth }); }, 280);
      },
      nodeTip: (n) => [h('b', null, n.data.name), h('div', { class: 'muted small' }, typeLabel(n.data), h('span', { 'data-view': 'data' }, ' · ' + n.data.type + ' ' + n.data.id))],
      edgeTip: (e) => {
        const a = byUid.get(e.data.src), b = byUid.get(e.data.dst);
        return [h('b', null, (a ? a.name : e.data.src) + ' → ' + (b ? b.name : e.data.dst)), h('div', { class: 'mono small', 'data-view': 'data' }, e.data.rels.join(', '))];
      },
    });
    cleanups.push(g.api.destroy, () => clearTimeout(clickTimer));
    return null;
  }

  // ---------------------------------------------------------------- boot
  window.addEventListener('hashchange', route);
  route();
})();
