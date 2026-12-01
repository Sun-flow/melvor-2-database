// Draws a graph as SVG and lets a reader drag, pan and zoom it. The positions come from
// graph-layout.ts; this file only draws them and listens for the pointer and keyboard.
import { bounds, countDegrees, seed, tick, type Dot, type Line } from './graph-layout';

const SVG = 'http://www.w3.org/2000/svg';

export interface GNode extends Dot { id: string; label: string; r: number; color: string; el?: SVGGElement; edges?: GEdge[]; data?: any }
export interface GEdge extends Line<GNode> { source: string; target: string; width?: number; pin?: boolean; el?: SVGPathElement; hit?: SVGPathElement; data?: any }
export interface GraphOptions {
  linkDist: number; charge: number; curve: number; ariaLabel: string;
  onNodeClick?: (n: GNode) => void;
  onEdgeClick?: (e: GEdge) => void;
  tip?: (hit: { node?: GNode; edge?: GEdge }) => string | null;
}
export interface GraphHandle { refresh(reheat?: number): void; fit(): void; zoom(factor: number): void; destroy(): void }

function svgEl<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number> = {}): SVGElementTagNameMap[K] {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}

export function forceGraph(host: HTMLElement, nodes: GNode[], allEdges: GEdge[], opt: GraphOptions): GraphHandle {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const edges = allEdges.filter((e) => byId.has(e.source) && byId.has(e.target) && e.source !== e.target);
  edges.forEach((e) => { e.s = byId.get(e.source)!; e.t = byId.get(e.target)!; });

  const svg = svgEl('svg', { class: 'graph-svg', tabindex: 0, role: 'img', 'aria-label': opt.ariaLabel });
  const prefix = 'm' + Math.random().toString(36).slice(2, 8);
  const marker = (id: string, cls: string) => {
    const m = svgEl('marker', { id, class: cls, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, markerUnits: 'userSpaceOnUse', orient: 'auto' });
    m.appendChild(svgEl('path', { d: 'M0,1 L10,5 L0,9 z' }));
    return m;
  };
  const defs = svgEl('defs'), root = svgEl('g'), lineLayer = svgEl('g'), dotLayer = svgEl('g');
  defs.append(marker(prefix + 'a', ''), marker(prefix + 'h', 'hl'));
  root.append(lineLayer, dotLayer);
  svg.append(defs, root);
  const tip = document.createElement('div');
  tip.className = 'gtip'; tip.hidden = true;
  host.replaceChildren(svg, tip);

  seed(nodes, opt.linkDist);
  const owner = new WeakMap<Element, { node?: GNode; edge?: GEdge }>();
  nodes.forEach((n) => {
    n.edges = [];
    n.el = svgEl('g', { class: 'node' });
    const circle = svgEl('circle', { r: n.r, fill: n.color });
    const text = svgEl('text', { y: n.r + 12 });
    text.textContent = n.label;
    n.el.append(circle, text);
    owner.set(n.el, { node: n });
    dotLayer.appendChild(n.el);
  });
  edges.forEach((e) => {
    e.el = svgEl('path', { class: 'edge', 'marker-end': 'url(#' + prefix + 'a)' });
    e.hit = svgEl('path', { class: 'hit' });
    owner.set(e.hit, { edge: e });
    lineLayer.append(e.el, e.hit);
    e.s.edges!.push(e); e.t.edges!.push(e);
  });

  let alpha = 1, frame = 0, dead = false, touched = false;
  const view = { x: 0, y: 0, k: 1 };
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function refresh(): void {
    countDegrees(nodes, edges);
    edges.forEach((e) => {
      e.el!.style.display = e.hit!.style.display = e.hidden ? 'none' : '';
      e.el!.setAttribute('stroke-width', String(e.width || 1));
    });
  }
  function draw(): void {
    for (const n of nodes) n.el!.setAttribute('transform', 'translate(' + n.x.toFixed(1) + ',' + n.y.toFixed(1) + ')');
    for (const e of edges) {
      if (e.hidden) continue;
      const dx = e.t.x - e.s.x, dy = e.t.y - e.s.y;
      const d = Math.sqrt(dx * dx + dy * dy) || 1;
      const ux = dx / d, uy = dy / d;
      const x1 = e.s.x + ux * e.s.r, y1 = e.s.y + uy * e.s.r;
      const x2 = e.t.x - ux * (e.t.r + 2), y2 = e.t.y - uy * (e.t.r + 2);
      const cx = (x1 + x2) / 2 - uy * d * opt.curve, cy = (y1 + y2) / 2 + ux * d * opt.curve;
      const path = 'M' + x1.toFixed(1) + ',' + y1.toFixed(1) + ' Q' + cx.toFixed(1) + ',' + cy.toFixed(1) + ' ' + x2.toFixed(1) + ',' + y2.toFixed(1);
      e.el!.setAttribute('d', path); e.hit!.setAttribute('d', path);
    }
  }
  function applyView(): void {
    const r = svg.getBoundingClientRect();
    root.setAttribute('transform', 'translate(' + (r.width / 2 + view.x).toFixed(1) + ',' + (r.height / 2 + view.y).toFixed(1) + ') scale(' + view.k.toFixed(4) + ')');
  }
  function fit(): void {
    if (!nodes.length) return;
    const r = svg.getBoundingClientRect(), b = bounds(nodes);
    view.k = Math.max(0.15, Math.min(1.6, (r.width || 800) / (b.x1 - b.x0 + 140), (r.height || 600) / (b.y1 - b.y0 + 100)));
    view.x = -(b.x0 + b.x1) / 2 * view.k; view.y = -(b.y0 + b.y1) / 2 * view.k;
    applyView();
  }
  function zoomAt(px: number, py: number, factor: number): void {
    const k = Math.max(0.12, Math.min(5, view.k * factor));
    view.x = px - (px - view.x) * k / view.k; view.y = py - (py - view.y) * k / view.k; view.k = k;
    applyView();
  }
  function loop(): void {
    frame = 0;
    if (dead) return;
    tick(nodes, edges, opt, alpha); alpha *= 0.985; draw();
    if (alpha > 0.02 || dragging()) frame = requestAnimationFrame(loop);
    else if (!touched) fit();
  }
  function start(heat?: number): void {
    if (heat) alpha = Math.max(alpha, heat);
    if (still) { for (let i = 0; i < 120; i++) { tick(nodes, edges, opt, alpha); alpha *= 0.985; } draw(); return; }
    if (!frame && !dead) frame = requestAnimationFrame(loop);
  }

  // Pointer and keyboard
  let drag: { node?: GNode; edge?: GEdge; x: number; y: number; moved: boolean } | null = null;
  let last: GNode | GEdge | null = null;
  const dragging = () => !!(drag && drag.node && drag.moved);
  function hitOf(target: EventTarget | null): { node?: GNode; edge?: GEdge } {
    let el = target as Element | null;
    while (el && el !== svg) { const hit = owner.get(el); if (hit) return hit; el = el.parentElement; }
    return {};
  }
  function world(ev: PointerEvent): { x: number; y: number } {
    const r = svg.getBoundingClientRect();
    return { x: (ev.clientX - r.left - r.width / 2 - view.x) / view.k, y: (ev.clientY - r.top - r.height / 2 - view.y) / view.k };
  }
  function highlight(hit: { node?: GNode; edge?: GEdge } | null): void {
    svg.querySelectorAll('.hl').forEach((el) => el.classList.remove('hl'));
    edges.forEach((e) => {
      e.el!.classList.toggle('pin', !!e.pin);
      e.el!.setAttribute('marker-end', 'url(#' + prefix + (e.pin ? 'h' : 'a') + ')');
    });
    if (!hit || (!hit.node && !hit.edge)) { svg.classList.remove('dim'); return; }
    svg.classList.add('dim');
    const lit = hit.node ? hit.node.edges!.filter((e) => !e.hidden) : [hit.edge!];
    if (hit.node) hit.node.el!.classList.add('hl');
    lit.forEach((e) => {
      e.el!.classList.add('hl'); e.el!.setAttribute('marker-end', 'url(#' + prefix + 'h)');
      e.s.el!.classList.add('hl'); e.t.el!.classList.add('hl');
    });
  }
  function showTip(ev: PointerEvent, hit: { node?: GNode; edge?: GEdge }): void {
    const text = opt.tip ? opt.tip(hit) : null;
    if (!text) { tip.hidden = true; return; }
    tip.textContent = text; tip.hidden = false;
    const r = host.getBoundingClientRect();
    tip.style.left = Math.min(ev.clientX - r.left + 14, Math.max(0, r.width - tip.offsetWidth - 6)) + 'px';
    tip.style.top = Math.min(ev.clientY - r.top + 14, Math.max(0, r.height - tip.offsetHeight - 6)) + 'px';
  }
  svg.addEventListener('pointerdown', (ev) => {
    if (ev.button !== 0) return;
    const hit = hitOf(ev.target);
    drag = { node: hit.node, edge: hit.edge, x: ev.clientX, y: ev.clientY, moved: false };
    try { svg.setPointerCapture(ev.pointerId); } catch { /* the pointer is already gone */ }
    svg.classList.add('grabbing');
    touched = true; tip.hidden = true;
  });
  svg.addEventListener('pointermove', (ev) => {
    if (!drag) {
      const hit = hitOf(ev.target), key = hit.node || hit.edge || null;
      if (key !== last) { last = key; highlight(hit); }
      if (key && ev.pointerType === 'mouse') showTip(ev, hit); else tip.hidden = true;
      return;
    }
    const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (!drag.moved && dx * dx + dy * dy < 16) return;
    drag.moved = true;
    if (drag.node) {
      const w = world(ev);
      drag.node.fixed = true; drag.node.x = w.x; drag.node.y = w.y;
      if (still) draw(); else start(0.25);
    } else {
      view.x += dx; view.y += dy; drag.x = ev.clientX; drag.y = ev.clientY;
      applyView();
    }
  });
  function endDrag(cancel: boolean): void {
    if (!drag) return;
    const was = drag;
    drag = null;
    svg.classList.remove('grabbing');
    if (was.node) was.node.fixed = false;
    if (cancel || was.moved) { if (was.node && !still) start(0.1); return; }
    if (was.node && opt.onNodeClick) opt.onNodeClick(was.node);
    else if (was.edge && opt.onEdgeClick) { opt.onEdgeClick(was.edge); highlight(null); }
  }
  svg.addEventListener('pointerup', () => endDrag(false));
  svg.addEventListener('pointercancel', () => endDrag(true));
  svg.addEventListener('pointerleave', () => { if (!drag) { tip.hidden = true; last = null; highlight(null); } });
  svg.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    touched = true;
    const r = svg.getBoundingClientRect();
    zoomAt(ev.clientX - r.left - r.width / 2, ev.clientY - r.top - r.height / 2, Math.exp(-ev.deltaY * 0.0015));
  }, { passive: false });
  svg.addEventListener('keydown', (ev) => {
    const step = 40;
    if (ev.key === 'ArrowLeft') view.x += step; else if (ev.key === 'ArrowRight') view.x -= step;
    else if (ev.key === 'ArrowUp') view.y += step; else if (ev.key === 'ArrowDown') view.y -= step;
    else if (ev.key === '+' || ev.key === '=') { touched = true; zoomAt(0, 0, 1.2); return; }
    else if (ev.key === '-') { touched = true; zoomAt(0, 0, 1 / 1.2); return; }
    else if (ev.key === '0') { fit(); return; }
    else return;
    ev.preventDefault(); touched = true; applyView();
  });
  const onResize = () => applyView();
  window.addEventListener('resize', onResize);

  refresh();
  for (let i = 0; i < 260; i++) { tick(nodes, edges, opt, alpha); alpha *= 0.985; }
  alpha = Math.max(alpha, 0.08);
  draw(); fit(); start();

  return {
    refresh(reheat) { refresh(); draw(); highlight(null); if (reheat) start(reheat); },
    fit,
    zoom(factor) { touched = true; zoomAt(0, 0, factor); },
    destroy() { dead = true; if (frame) cancelAnimationFrame(frame); window.removeEventListener('resize', onResize); },
  };
}
