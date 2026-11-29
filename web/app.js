/* Melvor Idle 2 Explorer front end. Vanilla JS, no external requests.
   Everything shown comes from the local /api/ endpoints; all text is inserted
   as DOM text nodes (never innerHTML), so it is escaped by construction. */
(function () {
  'use strict';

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

  // ---------------------------------------------------------------- formatting
  function num(v) {
    if (v == null) return '';
    if (typeof v !== 'number') return String(v);
    if (Number.isInteger(v)) return v.toLocaleString('en-US');
    return String(parseFloat(v.toFixed(4)));
  }
  function pct(x) {
    const p = x * 100;
    let t;
    if (p === 0) t = '0';
    else if (Math.abs(p) >= 10) t = p.toFixed(1);
    else if (Math.abs(p) >= 1) t = p.toFixed(2);
    else t = p.toPrecision(2);
    return String(parseFloat(t)) + '%';
  }
  function qtyRange(a, b) {
    if (a == null && b == null) return '';
    if (a == null || b == null || a === b) return num(a == null ? b : a);
    return num(a) + '–' + num(b);
  }
  function hashHue(str) {
    let x = 0;
    for (let i = 0; i < str.length; i++) x = (x * 31 + str.charCodeAt(i)) >>> 0;
    return (x * 137) % 360;
  }
  function parseJSON(text, fallback) {
    if (typeof text !== 'string') return text == null ? fallback : text;
    try { return JSON.parse(text); } catch (e) { return fallback; }
  }

  const METHOD_HUE = {
    monster_drop: 5, dungeon_reward: 28, open_container: 48, shop: 95, quest_reward: 150,
    upgrade: 180, craft: 205, skill_action: 245, event: 285, reward_mode: 325,
  };
  const KINDS = ['level_requirement', 'object_requirement', 'modifier', 'item_flow'];
  const KIND_HUE = { level_requirement: 205, object_requirement: 150, modifier: 285, item_flow: 40 };
  // Wording of the four link kinds, as defined by the backend contract.
  const KIND_TEXT = {
    level_requirement: 'the listed object requires a level in the "from" skill.',
    object_requirement: 'the listed object requires something (shown as "via") owned by the "from" skill.',
    modifier: 'the listed object, owned by the "from" skill, grants a bonus applying to the "to" skill.',
    item_flow: 'the item shown as "via", produced by the "from" skill, is consumed by the listed object in the "to" skill.',
  };

  // ---------------------------------------------------------------- small components
  function badge(text, hue, cls) {
    const b = h('span', { class: 'badge' + (cls ? ' ' + cls : '') }, text);
    b.style.setProperty('--h', String(hue));
    return b;
  }
  const typeBadge = (t) => badge(t, hashHue(t), 'type');
  const methodBadge = (m) => badge(m, METHOD_HUE[m] != null ? METHOD_HUE[m] : hashHue(m));
  const kindBadge = (k, n) => badge(n == null ? k : k + ' ' + num(n), KIND_HUE[k] != null ? KIND_HUE[k] : hashHue(k));

  function hrefObj(o) { return (o.type === 'Item' ? '#/item/' : '#/object/') + o.uid; }
  function hrefList(p) {
    const u = new URLSearchParams();
    for (const k in p) if (p[k] != null && p[k] !== '') u.set(k, p[k]);
    return '#/list?' + u.toString();
  }
  function objLink(o, opt) {
    if (!o) return h('span', { class: 'muted' }, '(none)');
    const out = [h('a', { href: hrefObj(o), title: o.type + ' ' + o.id }, o.name)];
    if (opt && opt.type) out.push(' ', typeBadge(o.type));
    return out;
  }
  function skillLink(id, name) {
    if (!id) return null;
    return h('a', { href: '#/skill/' + id, title: id }, name || id);
  }
  /** Small "src" affordance that reveals where in the game data a row came from. */
  function srcTag(path, extra) {
    if (!path && !extra) return null;
    return h('details', { class: 'src' },
      h('summary', { title: 'Show location in the game data file' }, 'src'),
      extra ? h('span', { class: 'path' }, 'field: ' + extra) : null,
      path ? h('span', { class: 'path' }, path) : null);
  }
  function derived(text) { return h('span', { class: 'derived' }, text); }

  function section(title, count, ...kids) {
    return h('section', null,
      h('h2', null, title, count != null ? h('span', { class: 'count' }, count) : null), kids);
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
  /** cols: [{h, c(row) -> node|string, cls}] */
  function table(cols, rows) {
    return h('div', { class: 'tw' }, h('table', null,
      h('thead', null, h('tr', null, cols.map((c) => h('th', { class: c.cls, scope: 'col' }, c.h)))),
      h('tbody', null, rows.map((r) => h('tr', null, cols.map((c) => h('td', { class: c.cls }, c.c(r))))))));
  }
  function kv(pairs) {
    const dl = h('dl', { class: 'kv' });
    for (const [k, v, mono] of pairs) {
      if (v == null || v === '') continue;
      add(dl, [h('dt', null, k), h('dd', { class: mono ? 'mono' : null }, v)]);
    }
    return dl;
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

  // ---------------------------------------------------------------- API
  class ApiError extends Error {
    constructor(status, msg) { super(msg); this.status = status; }
  }
  async function api(path) {
    let res;
    try { res = await fetch('/api/' + path); }
    catch (e) { throw new ApiError(0, 'Cannot reach the local server (' + e.message + ').'); }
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

  async function route() {
    const tok = ++navToken;
    cleanups.forEach((fn) => { try { fn(); } catch (e) { /* ignore */ } });
    cleanups = [];
    const { parts, params } = parseHash();
    const ctx = { stale: () => tok !== navToken, params, parts };
    const name = parts[0] || 'home';
    const pages = {
      home: pageHome, search: pageSearch, item: pageObject, object: pageObject, skills: pageSkills,
      skill: pageSkill, list: pageList, graph: pageGraph, quality: pageQuality,
    };
    let navKey = name;
    if (name === 'list') navKey = { Item: 'items', Enemy: 'monsters', ShopPurchase: 'shop' }[params.type] || '';
    if (name === 'skill') navKey = 'skills';
    setNav(navKey);
    view.replaceChildren(stateBox('Loading…'));
    const qBox = document.getElementById('q');
    if (name !== 'search' && document.activeElement !== qBox) qBox.value = '';
    window.scrollTo(0, 0);
    const fn = pages[name];
    if (!fn) { setTitle('Not found'); view.replaceChildren(notFound('No such page: ' + location.hash)); return; }
    try {
      const el = await fn(ctx);
      if (ctx.stale()) return;
      if (el) view.replaceChildren(el);
    } catch (e) {
      if (ctx.stale()) return;
      if (e instanceof ApiError && e.status === 404) { setTitle('Not found'); view.replaceChildren(notFound('The API has no record for ' + location.hash.slice(1) + '.')); }
      else {
        setTitle('Error');
        view.replaceChildren(h('div', null, h('h1', null, 'Error'), stateBox(e && e.message ? e.message : String(e), 'error')));
        if (!(e instanceof ApiError)) console.error(e);
      }
    }
  }
  function notFound(msg) {
    return h('div', null, h('h1', null, 'Not found'), h('p', { class: 'muted' }, msg), h('p', null, h('a', { href: '#/' }, 'Back to home')));
  }

  // ---------------------------------------------------------------- header search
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
        h('span', { class: 'grow' }, r.name), typeBadge(r.type)));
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
    const d = await cached('meta');
    const m = d.meta || {};
    const skip = { sourcing_rule: 1, unclassified_item_paths: 1 };
    return h('div', null,
      h('h1', null, 'Melvor Idle 2 Explorer'),
      h('p', { class: 'muted' }, 'Local, read-only browser for the data extracted from the installed game files.'),
      m.sourcing_rule ? h('div', { class: 'callout' }, h('b', null, 'Sourcing rule. '), m.sourcing_rule) : null,
      section('Database contents', null,
        h('div', { class: 'tiles' }, Object.keys(d.tables || {}).map((t) => h('div', { class: 'tile' }, h('b', null, num(d.tables[t])), h('span', null, t))))),
      section('Build', null, kv(Object.keys(m).filter((k) => !skip[k]).map((k) => [k, m[k], true]))),
      section('Source files', (d.source_files || []).length,
        (d.source_files || []).map((f) => kv([
          ['archive path', f.archive_path, true], ['container', f.container, true], ['container kind', f.container_kind],
          ['byte offset', f.byte_offset != null ? num(f.byte_offset) : null, true], ['size (bytes)', f.size != null ? num(f.size) : null, true],
          ['sha256', f.sha256, true], ['origin', f.origin], ['built at', m.built_at, true]]))),
      section('Browse by type', (d.types || []).length,
        h('ul', { class: 'cols' }, (d.types || []).map((t) => h('li', null,
          h('a', { href: hrefList({ type: t.type }) }, t.type), h('span', { class: 'n' }, num(t.n)))))));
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
    const sel = h('select', { 'aria-label': 'Type filter', onchange: () => { location.hash = '#/search?' + qs({ q: text, type: sel.value }); } },
      h('option', { value: '' }, 'All types'),
      meta.types.map((t) => h('option', { value: t.type, selected: t.type === type }, t.type + ' (' + t.n + ')')));
    const groups = groupBy(rows, (r) => r.type);
    return h('div', null,
      h('h1', null, 'Search results'),
      h('div', { class: 'subtitle' }, text ? ['for "', text, '" · ', rows.length + (rows.length >= 300 ? ' results (limit 300 reached)' : ' results')] : 'Type a query in the search box.'),
      h('div', { class: 'filters' }, h('label', null, 'Type', sel)),
      text && !rows.length ? stateBox('No matches.') : null,
      Array.from(groups, ([t, list]) => section(t, list.length, table([
        { h: 'Name', c: (r) => [h('a', { href: hrefObj(r) }, r.name), r.name_is_id ? h('span', { class: 'muted small' }, ' (name is the id)') : null] },
        { h: 'Id', cls: 'mono', c: (r) => r.id },
        { h: 'Owner', c: (r) => (r.entity ? skillLink(r.entity, r.entity.split(':').pop()) : '') },
        { h: 'Description', c: (r) => r.description || '' },
        { h: '', c: (r) => (r.registered ? '' : h('span', { class: 'flag' }, 'not registered')) },
      ], list))));
  }

  // ---------------------------------------------------------------- list
  async function pageList(ctx) {
    const p = ctx.params;
    const limit = 100;
    const offset = Math.max(0, parseInt(p.offset || '0', 10) || 0);
    setTitle((p.type || 'All objects') + ' list');
    const [d, meta, skills] = await Promise.all([
      api('list?' + qs({ type: p.type, entity: p.entity, q: p.q, offset, limit })), cached('meta'), cached('skills')]);
    const go = (np) => { location.hash = hrefList(Object.assign({ type: p.type, entity: p.entity, q: p.q }, np)); };
    const typeSel = h('select', { onchange: () => go({ type: typeSel.value, offset: null }) },
      h('option', { value: '' }, 'All types'),
      meta.types.map((t) => h('option', { value: t.type, selected: t.type === p.type }, t.type + ' (' + t.n + ')')));
    const entSel = h('select', { onchange: () => go({ entity: entSel.value, offset: null }) },
      h('option', { value: '' }, 'Any owner'),
      skills.entities.map((e) => h('option', { value: e.id, selected: e.id === p.entity }, e.name + ' (' + e.object_count + ')')));
    let timer = 0;
    const qIn = h('input', { type: 'search', value: p.q || '', placeholder: 'Name contains…', id: 'list-q',
      oninput: () => { clearTimeout(timer); timer = setTimeout(() => go({ q: qIn.value.trim(), offset: null }), 300); } });
    const pager = () => h('div', { class: 'pager' },
      offset > 0 ? h('a', { href: hrefList(Object.assign({}, p, { offset: Math.max(0, offset - limit) || null })) }, '← Previous') : h('span', { class: 'off' }, '← Previous'),
      h('span', { class: 'muted' }, d.total ? (offset + 1) + '–' + Math.min(offset + limit, d.total) + ' of ' + num(d.total) : '0 of 0'),
      offset + limit < d.total ? h('a', { href: hrefList(Object.assign({}, p, { offset: offset + limit })) }, 'Next →') : h('span', { class: 'off' }, 'Next →'));
    const el = h('div', null,
      h('h1', null, p.type || 'All objects'),
      h('div', { class: 'subtitle' }, num(d.total) + ' objects', p.entity ? [' · owner ', skillLink(p.entity, p.entity)] : null),
      h('div', { class: 'filters' }, h('label', null, 'Type', typeSel), h('label', null, 'Owner entity', entSel), h('label', null, 'Name filter', qIn)),
      pager(),
      d.rows.length ? table([
        { h: 'Name', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
        { h: 'Type', c: (r) => typeBadge(r.type) },
        { h: 'Id', cls: 'mono', c: (r) => r.id },
        { h: 'Owner', c: (r) => (r.entity ? skillLink(r.entity, r.entity.split(':').pop()) : '') },
        { h: '', c: (r) => (r.registered ? '' : h('span', { class: 'flag' }, 'not registered')) },
      ], d.rows) : stateBox('No objects match these filters.'),
      d.rows.length > 20 ? pager() : null);
    if (p.q) setTimeout(() => { const i = document.getElementById('list-q'); if (i && !ctx.stale()) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }, 0);
    return el;
  }

  // ---------------------------------------------------------------- acquisition tree
  function chanceChips(r, table) {
    const roll = table ? table.roll_chance : r.roll_chance;
    const rollField = table ? table.roll_chance_field : r.roll_chance_field;
    const kind = table ? table.kind : r.table_kind;
    const out = [];
    if (r.chance != null) out.push(h('span', { class: 'chip' }, 'chance ', h('b', null, pct(r.chance))));
    if (r.weight_share != null) out.push(h('span', { class: 'chip' }, h('b', null, pct(r.weight_share)), ' of table', r.weight != null ? ' (weight ' + num(r.weight) + ')' : ''));
    else if (r.weight != null) out.push(h('span', { class: 'chip' }, 'weight ' + num(r.weight)));
    if (roll != null) out.push(h('span', { class: 'chip', title: rollField ? 'from field ' + rollField : null }, 'table rolls ', h('b', null, pct(roll))));
    if (kind) out.push(h('span', { class: 'chip k' }, kind + ' table'));
    if (r.chance == null && r.weight_share == null && roll == null) out.push(h('span', { class: 'chip k' }, 'no chance value in data'));
    return out;
  }
  function reqInline(reqs) {
    return reqs.map((r, i) => [i ? h('span', { class: 'muted' }, r.is_or ? ' or ' : ', ') : null,
      h('span', { class: 'req' }, r.text), r.is_or ? h('span', { class: 'chip k', title: 'is_or flag set on this requirement' }, 'OR') : null,
      r.field && r.field !== 'Requirements' ? h('span', { class: 'muted small' }, ' [' + r.field + ']') : null]);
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
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Listed in'),
        h('span', null, src.locations.map((l, i) => [i ? ', ' : null, objLink(l), h('span', { class: 'muted small' }, ' ' + l.type)]))));
    }
    if (src.currencies && src.currencies.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Costs'),
        src.currencies.map((c) => [h('span', { class: 'req' }, qtyRange(c.qty_min, c.qty_max) + ' ' + c.currency), srcTag(c.json_path, c.detail)])));
    }
    if (src.inputs && src.inputs.length) {
      li.appendChild(h('div', { class: 'source-line' }, h('span', { class: 'lbl' }, 'Inputs')));
      li.appendChild(h('ul', { class: 'inputs' }, src.inputs.map((inp) =>
        h('li', null, itemNode(inp.node, { qty: inp.quantity, ancestors, src: srcTag(inp.json_path, inp.detail) })))));
    }
    return li;
  }

  /** A nested item inside the tree (an input of some source). */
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
        h('span', { class: 'flag bad' }, 'Unknown: no acquisition source found in the game files'), opt.src);
    }
    const anc = opt.ancestors.concat(item ? [item.uid] : []);
    const pending = node.sources ? null : h('span', { class: 'chip k', title: 'Not loaded at this depth; expand to load.' }, 'not loaded');
    const d = fold([head, h('span', { class: 'muted small' }, num(node.source_count) + (node.source_count === 1 ? ' source' : ' sources')),
      pending, opt.src],
    (bodyEl) => {
      if (node.sources) return sourcesList(node, anc, false);
      const wait = h('span', { class: 'muted' }, 'Loading…');
      api('item/' + item.uid + '/tree?depth=2').then((t) => {
        if (pending) pending.remove();
        bodyEl.replaceChildren(...(t.unknown
          ? [h('span', { class: 'flag bad' }, 'Unknown: no acquisition source found in the game files')]
          : sourcesList(t, anc, false, true)));
      }).catch((e) => { bodyEl.replaceChildren(h('span', { class: 'state error' }, 'Could not load: ' + e.message)); });
      return wait;
    }, false, 'inode');
    return d;
  }

  function sourcesList(node, ancestors, top, fullList) {
    const srcs = node.sources || [];
    const out = [];
    const ul = (list) => h('ul', { class: 'sources' }, list.map((x) => sourceRow(x, ancestors)));
    if (top && srcs.length > 6) {
      const groups = groupBy(srcs, (x) => x.method);
      out.push(h('p', { class: 'explain' }, num(srcs.length) + ' sources, grouped by method.'));
      for (const [m, list] of groups) {
        out.push(fold([methodBadge(m), h('span', { class: 'count' }, list.length)], () => ul(list), srcs.length <= 30 || list.length <= 8, 'fold group'));
      }
    } else {
      out.push(ul(srcs));
    }
    if (node.more_sources) {
      out.push(h('p', { class: 'muted small' }, num(node.more_sources) + ' more ' + (node.more_sources === 1 ? 'source' : 'sources') + ' not listed at this level' +
        (fullList ? '' : ' of the tree') + '. ', node.item ? h('a', { href: hrefObj(node.item) }, 'Open ' + node.item.name + ' for the full list') : null));
    }
    return out;
  }

  function unknownBox() {
    return h('div', { class: 'unknown', role: 'note' }, 'Unknown — no acquisition source found in the game files',
      h('small', null, 'The data file contains no drop, recipe, shop entry, reward or other source row that produces this item. Nothing is assumed beyond that.'));
  }

  // ---------------------------------------------------------------- object / item page
  function requirementsTable(reqs) {
    return table([
      { h: 'Requirement', c: (r) => [r.text, r.is_or ? [' ', h('span', { class: 'chip k', title: 'is_or flag set' }, 'OR')] : null] },
      { h: 'Field', cls: 'mono', c: (r) => r.field },
      { h: 'Type', cls: 'mono', c: (r) => r.type },
      { h: 'Target', c: (r) => (r.target ? objLink(r.target, { type: true }) : r.entity ? skillLink(r.entity, r.entity_name) : '') },
      { h: '', c: (r) => srcTag(r.json_path) },
    ], reqs);
  }
  function useTable(rows) {
    return table([
      { h: 'Object', c: (r) => objLink(r, { type: true }) },
      { h: 'Owner', c: (r) => (r.entity ? skillLink(r.entity, r.entity.split(':').pop()) : '') },
      { h: 'Quantity', cls: 'num', c: (r) => num(r.quantity) },
      { h: 'Field', cls: 'mono', c: (r) => r.detail || '' },
      { h: '', c: (r) => srcTag(r.json_path) },
    ], rows);
  }
  function refsSection(title, rows, total, explain) {
    if (!rows.length) return null;
    const groups = groupBy(rows, (r) => r.type);
    return section(title, total > rows.length ? 'showing ' + rows.length + ' of ' + num(total) : rows.length,
      h('p', { class: 'explain' }, explain, total > rows.length ? ' The API returns at most 300 rows here; ' + num(total - rows.length) + ' are not shown.' : ''),
      Array.from(groups, ([t, list]) => fold([typeBadge(t), h('span', { class: 'count' }, list.length)], () => table([
        { h: 'Object', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
        { h: 'Owner', c: (r) => (r.entity ? skillLink(r.entity, r.entity.split(':').pop()) : '') },
        { h: 'Relation', cls: 'mono', c: (r) => r.rel },
        { h: 'Path', cls: 'mono', c: (r) => r.path },
        { h: '', c: (r) => srcTag(r.json_path) },
      ], list), groups.size === 1 && list.length <= 25)));
  }

  function producesSection(d) {
    const rows = d.produces || [];
    const tables = d.drop_tables || [];
    if (!rows.length && !tables.length) return null;
    const byTable = groupBy(rows, (r) => (r.drop_table_id == null ? 'none' : r.drop_table_id));
    const cols = (t) => [
      { h: 'Item', c: (r) => objLink(r) },
      { h: 'Method', c: (r) => methodBadge(r.method) },
      { h: 'Qty', cls: 'num', c: (r) => qtyRange(r.qty_min, r.qty_max) },
      { h: 'Chance', cls: 'num', c: (r) => (r.chance != null ? pct(r.chance) : '') },
      { h: 'Weight', cls: 'num', c: (r) => (r.weight != null ? num(r.weight) : '') },
      { h: 'Share of table', cls: 'num', c: (r) => (r.weight_share != null ? pct(r.weight_share) : '') },
      { h: 'Table rolls', cls: 'num', c: () => (t && t.roll_chance != null ? pct(t.roll_chance) : '') },
      { h: '', c: (r) => srcTag(r.json_path, r.detail) },
    ];
    const out = [];
    if (byTable.has('none')) out.push(table(cols(null), byTable.get('none')));
    for (const t of tables) {
      const list = byTable.get(t.id) || [];
      out.push(h('h3', null, 'Drop table ', h('code', null, t.label || '#' + t.id)),
        h('div', { class: 'subtitle' },
          t.kind ? h('span', { class: 'chip k' }, t.kind + ' table') : null,
          t.roll_chance != null ? h('span', { class: 'chip' }, 'table rolls ', h('b', null, pct(t.roll_chance)), t.roll_chance_field ? ' (field ' + t.roll_chance_field + ')' : '')
            : h('span', { class: 'chip k' }, 'no roll chance in data'),
          t.total_weight != null ? h('span', { class: 'chip' }, 'total weight ' + num(t.total_weight)) : null,
          h('span', { class: 'muted small' }, list.length + ' item rows'),
          srcTag(t.json_path)),
        list.length ? table(cols(t), list) : null);
      byTable.delete(t.id);
    }
    byTable.delete('none');
    for (const [id, list] of byTable) out.push(h('h3', null, 'Drop table #' + id + ' ', h('span', { class: 'muted small' }, '(table row not returned by the API)')), table(cols(null), list));
    return section('Produces', rows.length,
      h('p', { class: 'explain' }, 'Items this object is a source of. Share of table and table roll chance are shown separately, as given; they are not multiplied together here.'), out);
  }

  function modifiersSection(mods) {
    if (!mods || !mods.length) return null;
    return section('Modifiers', mods.length >= 400 ? mods.length + ' (API limit 400 reached)' : mods.length, table([
      { h: 'Modifier', c: (m) => (m.description != null ? m.description
        : [h('code', null, (m.stats_type || '?') + '.' + (m.stat_name || '?') + ' = ' + String(m.value)), ' ', h('span', { class: 'muted small' }, '(raw; no description text in data)')]) },
      { h: 'Text basis', c: (m) => (m.description_basis ? derived(m.description_basis) : '') },
      { h: 'Raw stat', cls: 'mono', c: (m) => (m.stats_type || '') + '.' + (m.stat_name || '') + ' = ' + String(m.value) },
      { h: 'Applies to', c: (m) => (!m.target_entity ? '' : m.target_entity_known === false
        ? h('span', { class: 'mono muted', title: 'Value as written in the game file; not an entity in EntityConfig' }, m.target_entity)
        : skillLink(m.target_entity, m.target_entity_name)) },
      { h: 'Scope', cls: 'mono', c: (m) => m.scope || '' },
      { h: '', c: (m) => srcTag(m.json_path) },
    ], mods));
  }

  async function pageObject(ctx) {
    const uid = ctx.parts[1];
    if (!/^\d+$/.test(uid || '')) throw new ApiError(404, 'not found');
    const d = await api('object/' + uid);
    const o = d.object;
    const sf = d.source_file || {};
    const isItem = o.type === 'Item';
    setTitle(o.name);

    const basis = o.entity_basis;
    const basisDerived = basis && /^(inferred|loader rule)/.test(basis);
    const head = h('div', null,
      h('h1', null, o.name),
      h('div', { class: 'subtitle' },
        typeBadge(o.type), h('code', null, o.id), o.ref ? h('code', { class: 'muted' }, o.ref) : null,
        o.name_is_id ? h('span', { class: 'chip k' }, 'name is the id (no display name in data)') : null,
        o.registered ? null : h('span', { class: 'flag' }, 'not registered in any EntityConfig list'),
        h('a', { class: 'btn', href: '#/graph?uid=' + o.uid }, 'Show in graph')),
      kv([
        ['Owner entity', o.entity ? [skillLink(o.entity, o.entity_name), ' ', h('code', { class: 'muted' }, o.entity)] : h('span', { class: 'muted' }, 'none')],
        ['Owner basis', basis ? (basisDerived ? derived(basis) : basis) : null],
        ['About entity', o.about_entity ? skillLink(o.about_entity, o.about_entity_name) : null],
        ['Description', o.description],
      ]));

    const parts = [head];

    if (isItem) {
      const it = d.item || {};
      const sells = (d.currencies || []).filter((c) => c.role === 'produce' && c.detail === 'SellsFor');
      const caps = it.capabilities ? parseJSON(it.capabilities, null) : null;
      parts.push(kv([
        ['Sell value', sells.length ? sells.map((c) => h('span', null, qtyRange(c.qty_min, c.qty_max) + ' ' + c.currency + ' ', h('span', { class: 'muted small' }, '(' + c.detail + ') '), srcTag(c.json_path)))
          : it.sells_for_quantity != null ? num(it.sells_for_quantity) + ' ' + (it.sells_for_currency || '') : h('span', { class: 'muted' }, 'none in data')],
        ['Capabilities', Array.isArray(caps) ? (caps.length ? caps.map((c) => [h('span', { class: 'chip' }, c), ' ']) : h('span', { class: 'muted' }, 'none')) : it.capabilities],
        ['ignore_completion', it.ignore_completion ? 'yes' : null],
      ]));
      const treeHost = h('div', { class: 'tree' }, d.source_count === 0 ? unknownBox() : stateBox('Loading acquisition tree…'));
      parts.push(section('How do I get this?', d.source_count + (d.source_count === 1 ? ' source' : ' sources'), treeHost));
      api('item/' + o.uid + '/tree?depth=2').then((t) => {
        if (ctx.stale()) return;
        treeHost.replaceChildren(...(t.unknown ? [unknownBox()] : [].concat(
          t.cycle ? [h('span', { class: 'flag' }, 'cycle')] : [], sourcesList(t, [o.uid], true, true))));
      }).catch((e) => { if (!ctx.stale()) treeHost.replaceChildren(stateBox('Could not load the acquisition tree: ' + e.message, 'error')); });

      const used = d.used_in || [];
      if (used.length) {
        const order = ['consume', 'requirement', 'reference'];
        const groups = groupBy(used, (r) => r.role);
        const keys = Array.from(groups.keys()).sort((a, b) => (order.indexOf(a) + 99) % 99 - (order.indexOf(b) + 99) % 99);
        const label = { consume: 'Consumed by', requirement: 'Required by', reference: 'Referenced by' };
        parts.push(section('Used in', d.used_in_total > used.length ? 'showing ' + used.length + ' of ' + num(d.used_in_total) : used.length,
          keys.map((k) => fold([h('b', null, label[k] || k), h('code', { class: 'muted' }, 'role=' + k), h('span', { class: 'count' }, groups.get(k).length)],
            () => useTable(groups.get(k)), groups.get(k).length <= 40))));
      } else {
        parts.push(section('Used in', 0, h('p', { class: 'muted' }, 'No object in the data uses this item.')));
      }
    }

    if (d.monster) {
      const mo = d.monster;
      const lv = mo.levels ? parseJSON(mo.levels, null) : null;
      parts.push(section('Monster data', null, kv([
        ['Levels', lv && typeof lv === 'object' ? Object.keys(lv).map((k) => [h('span', { class: 'chip' }, k + ' ', h('b', null, String(lv[k]))), ' ']) : mo.levels],
        ['damage_type', mo.damage_type, true], ['element', mo.element, true],
      ]), srcTag(mo.json_path)));
    }
    if (d.locations && d.locations.length) {
      parts.push(section('Listed in', d.locations.length,
        h('p', { class: 'explain' }, 'Area-type objects whose data lists this object.'),
        table([{ h: 'Object', c: (l) => objLink(l, { type: true }) }, { h: 'Relation', cls: 'mono', c: (l) => l.rel }], d.locations)));
    }
    if (d.requirements && d.requirements.length) parts.push(section('Requirements', d.requirements.length, requirementsTable(d.requirements)));
    parts.push(modifiersSection(d.modifiers));
    parts.push(producesSection(d));
    if (d.consumes && d.consumes.length) {
      const groups = groupBy(d.consumes, (r) => r.role);
      parts.push(section('Consumes / uses items', d.consumes.length,
        Array.from(groups, ([role, list]) => [h('h3', null, h('code', null, 'role=' + role), h('span', { class: 'count' }, list.length)), table([
          { h: 'Item', c: (r) => objLink(r) },
          { h: 'Quantity', cls: 'num', c: (r) => num(r.quantity) },
          { h: 'Field', cls: 'mono', c: (r) => r.detail || '' },
          { h: '', c: (r) => srcTag(r.json_path) },
        ], list)])));
    }
    if (d.currencies && d.currencies.length) {
      parts.push(section('Currencies', d.currencies.length, table([
        { h: 'Role', cls: 'mono', c: (c) => c.role },
        { h: 'Currency', c: (c) => c.currency },
        { h: 'Amount', cls: 'num', c: (c) => qtyRange(c.qty_min, c.qty_max) },
        { h: 'Field', cls: 'mono', c: (c) => c.detail || '' },
        { h: '', c: (c) => srcTag(c.json_path) },
      ], d.currencies)));
    }
    if (d.memberships && d.memberships.length) {
      parts.push(section('EntityConfig memberships', d.memberships.length, table([
        { h: 'Entity', c: (m) => skillLink(m.entity, m.entity) },
        { h: 'List', cls: 'mono', c: (m) => m.list_key },
        { h: 'Priority', cls: 'num', c: (m) => (m.priority != null ? m.priority : '') },
        { h: '', c: (m) => srcTag(m.json_path) },
      ], d.memberships)));
    }
    parts.push(refsSection('References out', d.refs_out || [], d.refs_out_total || 0, 'Objects that this object\'s data points to.'));
    parts.push(refsSection('References in', d.refs_in || [], d.refs_in_total || 0, 'Objects whose data points to this object.'));
    if (d.unresolved && d.unresolved.length) {
      parts.push(section('Unresolved references', d.unresolved.length,
        h('p', { class: 'explain' }, 'Reference values in this object that could not be matched to exactly one object. They are listed as found, not guessed.'),
        table([
          { h: 'Value', cls: 'mono', c: (u) => u.value },
          { h: 'Reason', c: (u) => h('span', { class: 'flag' }, u.reason) },
          { h: 'Candidates', cls: 'mono', c: (u) => u.candidates || '' },
          { h: 'Relation', cls: 'mono', c: (u) => u.rel },
          { h: 'Path', cls: 'mono', c: (u) => u.path },
          { h: '', c: (u) => srcTag(u.json_path) },
        ], d.unresolved)));
    }
    parts.push(section('Provenance', null, kv([
      ['json_path', o.json_path, true], ['archive path', sf.archive_path, true], ['container', sf.container, true],
      ['container kind', sf.container_kind], ['sha256', sf.sha256, true], ['icon path (as referenced)', o.icon, true],
    ])));
    parts.push(section('Raw JSON', null,
      fold(['Show raw JSON for ', h('code', null, o.json_path || o.id)], () => h('pre', { class: 'json' }, JSON.stringify(o.json, null, 2)), false)));
    return h('div', null, parts);
  }

  // ---------------------------------------------------------------- skills
  async function pageSkills() {
    setTitle('Skills');
    const d = await cached('skills');
    const grid = (list) => h('div', { class: 'entgrid' }, list.map((e) =>
      h('a', { href: '#/skill/' + e.id, title: e.id }, h('span', null, e.name), h('span', { class: 'n' }, num(e.object_count)))));
    const sk = d.entities.filter((e) => e.is_skill);
    const other = d.entities.filter((e) => !e.is_skill);
    return h('div', null, h('h1', null, 'Skills and entities'),
      h('p', { class: 'explain' }, 'Entities from the EntityConfig section of the data file. The number is how many objects each one owns.'),
      section('Skills', sk.length, h('p', { class: 'explain' }, 'Entities flagged is_skill.'), grid(sk)),
      section('Other entities', other.length, h('p', { class: 'explain' }, 'Entities not flagged is_skill.'), grid(other)));
  }

  function linkRowsTable(rows) {
    return table([
      { h: 'Object', c: (r) => objLink(r.object, { type: true }) },
      { h: 'Via', c: (r) => (r.via ? objLink(r.via, { type: true }) : '') },
      { h: 'From → To', c: (r) => (r.from_name || '(none)') + ' → ' + (r.to_name || '(none)') },
      { h: 'Detail', c: (r) => [r.text || '', r.text && r.detail ? ' ' : '', r.detail ? h('code', { class: 'muted' }, r.detail) : null] },
      { h: 'Derived from', cls: 'mono', c: (r) => r.derived_from_table + '#' + r.derived_from_id },
      { h: '', c: (r) => srcTag(r.json_path) },
    ], rows);
  }
  function linkGroups(eid, direction, list, known) {
    if (!list.length) return h('p', { class: 'muted' }, 'No links in the data.');
    return list.map((g) => fold([
      !g.entity ? h('span', null, g.name) : known.has(g.entity) ? skillLink(g.entity, g.name)
        : [h('span', null, g.name), h('code', { class: 'muted' }, g.entity), h('span', { class: 'flag' }, 'id not in the entity list')],
      h('span', { class: 'grow' }),
      KINDS.filter((k) => g.kinds[k]).concat(Object.keys(g.kinds).filter((k) => KINDS.indexOf(k) < 0)).map((k) => kindBadge(k, g.kinds[k])),
      h('span', { class: 'count' }, 'total ' + num(g.total)),
    ], (bodyEl) => {
      api('skill/' + encodeURIComponent(eid) + '/links?' + qs({ direction, other: g.entity || 'none', limit: 2000 })).then((res) => {
        const byKind = groupBy(res.rows, (r) => r.kind);
        bodyEl.replaceChildren(
          res.total > res.rows.length ? h('p', { class: 'muted small' }, 'Showing ' + res.rows.length + ' of ' + num(res.total) + ' links (API limit).') : '',
          ...Array.from(byKind, ([k, rows]) => h('div', null,
            h('h3', null, kindBadge(k), h('span', { class: 'count' }, rows.length)),
            h('p', { class: 'explain' }, KIND_TEXT[k] ? k + ': ' + KIND_TEXT[k] : k),
            linkRowsTable(rows))));
      }).catch((e) => { bodyEl.replaceChildren(stateBox('Could not load links: ' + e.message, 'error')); });
      return h('span', { class: 'muted' }, 'Loading…');
    }, false));
  }

  async function pageSkill(ctx) {
    const eid = ctx.parts.slice(1).join('/');
    const [d, all] = await Promise.all([api('skill/' + encodeURIComponent(eid)), cached('skills')]);
    const known = new Set(all.entities.map((x) => x.id));
    const e = d.entity;
    const sf = d.source_file || {};
    setTitle(e.name);
    const selfKinds = Object.keys(d.self_links || {});
    const derivedNote = () => h('p', { class: 'explain' }, derived('Links are computed by the database build from requirement, modifier and item rows; each row names the table and row id it was derived from.'));
    return h('div', null,
      h('h1', null, e.name),
      h('div', { class: 'subtitle' }, h('code', null, e.id), h('span', { class: 'chip k' }, e.is_skill ? 'is_skill = 1' : 'is_skill = 0'),
        h('a', { class: 'btn', href: '#/graph' }, 'Skill graph')),
      section('How it is unlocked', d.unlock.length,
        h('p', { class: 'explain' }, 'Navigation option objects that are about this entity, with the requirements stated on them.'),
        d.unlock.length ? d.unlock.map((u) => h('div', null,
          h('h3', null, objLink(u.option, { type: true })),
          u.requirements.length ? requirementsTable(u.requirements) : h('p', { class: 'muted' }, 'No requirements listed on this option.')))
          : h('p', { class: 'muted' }, 'No navigation option in the data refers to this entity, so the data states no unlock condition.')),
      section('What this skill enables elsewhere', d.enables.length, derivedNote(),
        h('p', { class: 'explain' }, 'Links from this entity to others. Expand a row to load the individual links.'),
        linkGroups(e.id, 'out', d.enables, known)),
      section('What feeds this skill', d.enabled_by.length, derivedNote(),
        h('p', { class: 'explain' }, 'Links from other entities to this one. Expand a row to load the individual links.'),
        linkGroups(e.id, 'in', d.enabled_by, known)),
      selfKinds.length ? section('Links within this entity', null,
        h('p', { class: 'explain' }, 'Links where both ends are this entity.'),
        linkGroups(e.id, 'out', [{ entity: e.id, name: e.name, kinds: d.self_links, total: selfKinds.reduce((a, k) => a + d.self_links[k], 0) }], known)) : null,
      section('Owned object types', d.owned_types.length,
        h('ul', { class: 'cols' }, d.owned_types.map((t) => h('li', null,
          h('a', { href: hrefList({ type: t.type, entity: e.id }) }, t.type), h('span', { class: 'n' }, num(t.n)))))),
      section('EntityConfig member lists', d.members.length, d.members.length ? table([
        { h: 'List', cls: 'mono', c: (m) => m.list_key },
        { h: 'Object type', c: (m) => h('a', { href: hrefList({ type: m.type, entity: e.id }) }, m.type) },
        { h: 'Count', cls: 'num', c: (m) => num(m.n) },
      ], d.members) : h('p', { class: 'muted' }, 'None.')),
      section('Provenance', null, kv([
        ['json_path', e.json_path, true], ['archive path', sf.archive_path, true], ['container', sf.container, true],
        ['container kind', sf.container_kind], ['sha256', sf.sha256, true],
        ['config keys', (e.config_keys || []).join(', '), true],
      ])));
  }

  // ---------------------------------------------------------------- quality
  async function pageQuality() {
    setTitle('Data quality');
    const d = await api('quality');
    return h('div', null,
      h('h1', null, 'Data quality'),
      h('p', { class: 'explain' }, 'What the database build could not determine from the game files. These lists are reported as they are; nothing is filled in.'),
      section('Items with unknown acquisition', d.unknown_items.length,
        h('p', { class: 'explain' }, 'Items for which no source row (drop, recipe, shop, reward, etc.) exists in the data.'),
        d.unknown_items.length ? table([
          { h: 'Item', c: (r) => h('a', { href: hrefObj(r) }, r.name) },
          { h: 'Id', cls: 'mono', c: (r) => r.id },
          { h: '', c: (r) => (r.registered ? '' : h('span', { class: 'flag' }, 'not registered')) },
        ], d.unknown_items) : h('p', { class: 'muted' }, 'None.')),
      section('Unresolved references', d.unresolved.length + ' groups',
        h('p', { class: 'explain' }, 'Reference values that could not be matched to exactly one object, grouped by reason, relation and path. One example value is given per group.'),
        d.unresolved.length ? table([
          { h: 'Reason', c: (r) => r.reason },
          { h: 'Relation', cls: 'mono', c: (r) => r.rel },
          { h: 'Path', cls: 'mono', c: (r) => r.path },
          { h: 'Count', cls: 'num', c: (r) => num(r.n) },
          { h: 'Example value', cls: 'mono', c: (r) => r.example || '' },
          { h: 'Candidate types', cls: 'mono', c: (r) => r.candidates || '' },
        ], d.unresolved) : h('p', { class: 'muted' }, 'None.')),
      section('Ownership basis', null,
        h('p', { class: 'explain' }, 'How each object\'s owner entity was assigned. Bases starting with "inferred" or "loader rule" are derived by the build, not stated directly in the data.'),
        table([
          { h: 'Basis', c: (r) => (/^(inferred|loader rule)/.test(r.basis) ? derived(r.basis) : r.basis) },
          { h: 'Objects', cls: 'num', c: (r) => num(r.n) },
        ], d.ownership)),
      section('Unregistered objects', d.unregistered.length + ' types',
        h('p', { class: 'explain' }, 'Objects that do not appear in any EntityConfig list, counted by type.'),
        h('ul', { class: 'cols' }, d.unregistered.map((t) => h('li', null, h('a', { href: hrefList({ type: t.type }) }, t.type), h('span', { class: 'n' }, num(t.n)))))),
      section('Unclassified item paths', d.unclassified_item_paths.length,
        h('p', { class: 'explain' }, 'Places in the data where an item is referenced but the build did not classify the reference as a source, a cost or a requirement.'),
        d.unclassified_item_paths.length ? table([
          { h: 'Object type', c: (r) => h('a', { href: hrefList({ type: r.type }) }, r.type) },
          { h: 'Path', cls: 'mono', c: (r) => r.path },
          { h: 'Count', cls: 'num', c: (r) => num(r.count) },
        ], d.unclassified_item_paths) : h('p', { class: 'muted' }, 'None.')),
      section('Modifiers without description text', null,
        h('p', { class: 'explain' }, 'Modifier rows for which the game data has no description template. They are shown as raw stat name and value.'),
        h('p', null, h('b', null, num(d.modifiers_without_text)), ' modifier rows.')));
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

  const GRAPH_HELP = 'Drag a node to move it, drag the background to pan, scroll to zoom. With the graph focused: arrow keys pan, + and - zoom, 0 fits.';

  async function pageGraph(ctx) {
    return ctx.params.uid ? graphObject(ctx) : graphSkills(ctx);
  }

  async function graphSkills(ctx) {
    setTitle('Skill graph');
    const d = await api('graph/skills');
    const on = { level_requirement: true, object_requirement: true, modifier: true, item_flow: true };
    const allKinds = KINDS.concat(Array.from(new Set(d.edges.flatMap((e) => Object.keys(e.kinds)))).filter((k) => KINDS.indexOf(k) < 0));
    allKinds.forEach((k) => { on[k] = true; });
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
      return [h('h3', null, skillLink(e.data.from, nameOf.get(e.data.from)), ' → ', skillLink(e.data.to, nameOf.get(e.data.to))),
        h('div', null, kinds.map((k) => h('div', { class: on[k] ? null : 'muted' }, kindBadge(k, e.data.kinds[k]), on[k] ? '' : ' (hidden by toggle)'))),
        h('div', { class: 'muted small' }, 'total ' + num(e.data.total) + ' links')];
    };
    const resetInfo = () => info.replaceChildren(h('h3', null, 'Selection'), h('p', { class: 'ghelp' }, 'Hover or click an edge to see link counts by kind. Click a node to open that skill.'));
    resetInfo();
    let pinned = null;
    const g = { api: null };
    const el = h('div', null,
      h('h1', null, 'Skill graph'),
      h('p', { class: 'explain' }, 'Entities and the derived links between them. An arrow from A to B stands for links whose "from" is A and whose "to" is B; thickness grows with the number of links of the selected kinds. ',
        derived('Links are computed by the database build; open a skill page for the rows behind each count.')),
      orphan.length ? h('div', { class: 'callout warn' }, 'Not drawn: ' + orphan.length + ' edge' + (orphan.length === 1 ? '' : 's') + ' returned by the API point to an entity id that is not in its node list: ',
        orphan.map((e, i) => [i ? '; ' : '', h('code', null, e.from + ' → ' + e.to), ' (' + num(e.total) + ')'])) : null,
      h('div', { class: 'graphwrap' }, host,
        h('div', { class: 'gside' },
          h('div', { class: 'box' }, h('h3', null, 'Link kinds'),
            allKinds.map((k) => h('label', { class: 'gtools', title: KIND_TEXT[k] || k },
              h('input', { type: 'checkbox', checked: true, onchange: (ev) => { on[k] = ev.target.checked; style(); g.api.refresh(0.35); if (pinned) info.replaceChildren(...edgeInfo(pinned)); } }),
              kindBadge(k))),
            h('p', { class: 'ghelp' }, allKinds.filter((k) => KIND_TEXT[k]).map((k) => h('span', null, h('b', null, k), ': ', KIND_TEXT[k], ' ')))),
          info,
          h('div', { class: 'box' }, h('h3', null, 'Legend'),
            h('ul', { class: 'legend' },
              h('li', null, h('span', { class: 'dot', style: 'background:var(--accent)' }), 'is_skill = 1'),
              h('li', null, h('span', { class: 'dot', style: 'background:var(--muted)' }), 'is_skill = 0')),
            h('p', { class: 'ghelp' }, GRAPH_HELP)))),
      fold(['Nodes as a list', h('span', { class: 'count' }, d.nodes.length)],
        () => h('ul', { class: 'cols' }, d.nodes.map((n) => h('li', null, skillLink(n.id, n.name)))), false));
    // The graph needs layout dimensions, so mount first.
    view.replaceChildren(el);
    g.api = forceGraph(host, nodes, edges, {
      linkDist: 230, charge: 5200, curve: 0.12, labels: true, ariaLabel: 'Skill to skill link graph',
      onNodeClick: (n) => { location.hash = '#/skill/' + n.id; },
      onEdgeClick: (e) => {
        if (pinned) { pinned.pin = false; pinned.el.classList.remove('pin'); }
        pinned = e; e.pin = true; e.el.classList.add('pin');
        info.replaceChildren(...edgeInfo(e)); g.api.repaint();
      },
      nodeTip: (n) => [h('b', null, n.label), h('div', { class: 'muted small' }, n.id)],
      edgeTip: (e) => [h('b', null, (nameOf.get(e.data.from) || e.data.from) + ' → ' + (nameOf.get(e.data.to) || e.data.to)),
        h('div', null, Object.keys(e.data.kinds).filter((k) => on[k]).map((k) => h('div', null, k + ': ' + num(e.data.kinds[k]))))],
    });
    cleanups.push(g.api.destroy);
    return null;
  }

  async function graphObject(ctx) {
    const uid = ctx.params.uid;
    const depth = ctx.params.depth === '2' ? 2 : 1;
    if (!/^\d+$/.test(uid)) throw new ApiError(404, 'not found');
    const d = await api('graph?' + qs({ uid, depth, limit: 150 }));
    const center = d.nodes.find((n) => n.uid === d.center) || { name: '#' + uid, type: '?', uid: d.center };
    setTitle('Graph: ' + center.name);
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
    const depthLink = (n) => h('a', { class: 'btn', href: '#/graph?' + qs({ uid, depth: n }), 'aria-current': depth === n ? 'true' : null,
      style: depth === n ? 'border-color:var(--accent);background:var(--accent-bg)' : null }, 'Depth ' + n);
    const el = h('div', null,
      h('h1', null, 'Graph around ', center.name),
      h('div', { class: 'subtitle' }, typeBadge(center.type), h('a', { href: hrefObj(center) }, 'Open page for ' + center.name),
        h('span', null, d.nodes.length + ' nodes, ' + d.edges.length + ' edges'), h('a', { href: '#/graph' }, 'Skill graph')),
      d.truncated ? h('div', { class: 'callout warn' }, 'Truncated: the neighbourhood is larger than the 150-node limit requested from the API, so some connected objects are not drawn.') : null,
      h('div', { class: 'graphwrap' }, host,
        h('div', { class: 'gside' },
          h('div', { class: 'box' }, h('h3', null, 'View'),
            h('div', { class: 'gtools' }, depthLink(1), depthLink(2),
              h('label', null, h('input', { type: 'checkbox', checked: labelsOn, onchange: (ev) => g.api.setLabels(ev.target.checked) }), 'Labels')),
            h('p', { class: 'ghelp' }, 'Click a node to recentre on it; double-click to open its page. Hover an edge for its relation names. Arrows point from the referring object to the referenced one. ', GRAPH_HELP)),
          h('div', { class: 'box' }, h('h3', null, 'Node colour = type'),
            h('ul', { class: 'legend' }, types.map((t) => h('li', null, h('span', { class: 'dot', style: 'background:' + color(t) }), t, h('span', { class: 'n' }, counts.get(t).length))))))),
      fold(['Nodes as a list', h('span', { class: 'count' }, d.nodes.length)], () => table([
        { h: 'Object', c: (n) => h('a', { href: hrefObj(n) }, n.name) },
        { h: 'Type', c: (n) => typeBadge(n.type) },
        { h: '', c: (n) => h('a', { href: '#/graph?' + qs({ uid: n.uid, depth }) }, 'recentre') },
      ], d.nodes.slice().sort((a, b) => a.type.localeCompare(b.type) || a.name.localeCompare(b.name))), false));
    view.replaceChildren(el);
    let clickTimer = 0, lastId = null;
    g.api = forceGraph(host, nodes, edges, {
      linkDist: depth === 2 ? 70 : 110, charge: depth === 2 ? 700 : 1400, curve: 0, labels: labelsOn, ariaLabel: 'Object neighbourhood graph around ' + center.name,
      onNodeClick: (n) => {
        if (clickTimer && lastId === n.id) { clearTimeout(clickTimer); clickTimer = 0; location.hash = hrefObj(n.data); return; }
        clearTimeout(clickTimer); lastId = n.id;
        clickTimer = setTimeout(() => { clickTimer = 0; if (!n.center) location.hash = '#/graph?' + qs({ uid: n.id, depth }); }, 280);
      },
      nodeTip: (n) => [h('b', null, n.data.name), h('div', { class: 'muted small' }, n.data.type + ' · ' + n.data.id)],
      edgeTip: (e) => {
        const a = byUid.get(e.data.src), b = byUid.get(e.data.dst);
        return [h('b', null, (a ? a.name : e.data.src) + ' → ' + (b ? b.name : e.data.dst)), h('div', { class: 'mono small' }, e.data.rels.join(', '))];
      },
    });
    cleanups.push(g.api.destroy, () => clearTimeout(clickTimer));
    return null;
  }

  // ---------------------------------------------------------------- boot
  window.addEventListener('hashchange', route);
  route();
})();
