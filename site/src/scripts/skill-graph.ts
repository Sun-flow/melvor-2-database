// Wires the skill graph page: reads the graph from the page, draws it, and connects the
// connection-type boxes, the zoom buttons and the selection panel.
import { forceGraph, type GEdge, type GNode } from './graph-view';

interface NodeData { id: string; name: string; is_skill: number; href: string | null }
interface EdgeData { from: string; to: string; kinds: Record<string, number>; total: number }
interface GraphData { nodes: NodeData[]; edges: EdgeData[]; kinds: { key: string; label: string }[] }

const host = document.getElementById('graph');
const source = document.getElementById('graph-data');
if (host && source) {
  const data: GraphData = JSON.parse(source.textContent || '{}');
  const on: Record<string, boolean> = Object.fromEntries(data.kinds.map((k) => [k.key, true]));
  const kindLabel = new Map(data.kinds.map((k) => [k.key, k.label]));
  const byId = new Map(data.nodes.map((n) => [n.id, n]));
  const most = Math.max(1, ...data.edges.map((e) => e.total));
  const count = (n: number) => n.toLocaleString('en-US');

  const nodes: GNode[] = data.nodes.map((n) => ({
    id: n.id, label: n.name, r: 9, color: n.is_skill ? 'var(--link)' : 'var(--muted)', data: n, x: 0, y: 0, vx: 0, vy: 0, deg: 0,
  }));
  const edges = data.edges.map((e) => ({ source: e.from, target: e.to, data: e })) as GEdge[];
  const shown = (e: GEdge) => Object.entries((e.data as EdgeData).kinds).reduce((sum, [k, n]) => sum + (on[k] ? n : 0), 0);
  const restyle = () => edges.forEach((e) => { const t = shown(e); e.hidden = t === 0; e.width = 0.7 + 6 * Math.sqrt(t / most); });
  restyle();

  const info = document.getElementById('graph-info')!;
  const idle = info.innerHTML;
  let pinned: GEdge | null = null;

  function skillLink(id: string): HTMLElement {
    const n = byId.get(id);
    const el = document.createElement(n?.href ? 'a' : 'span');
    el.textContent = n?.name || id;
    if (n?.href) (el as HTMLAnchorElement).href = n.href;
    return el;
  }
  function renderInfo(): void {
    if (!pinned) { info.innerHTML = idle; return; }
    const e = pinned.data as EdgeData;
    const title = document.createElement('p');
    title.className = 't-key';
    title.append(skillLink(e.from), ' supports ', skillLink(e.to));
    const list = document.createElement('ul');
    list.className = 'plain mt-1';
    for (const [k, n] of Object.entries(e.kinds)) {
      const li = document.createElement('li');
      li.textContent = (kindLabel.get(k) || k) + ': ' + count(n) + (on[k] ? '' : ' (switched off)');
      if (!on[k]) li.className = 'text-muted';
      list.appendChild(li);
    }
    const total = document.createElement('p');
    total.className = 't-label mt-1';
    total.textContent = count(e.total) + ' connections in total';
    info.replaceChildren(title, list, total);
  }

  const graph = forceGraph(host, nodes, edges, {
    linkDist: 230, charge: 5200, curve: 0.12, ariaLabel: host.dataset.label || 'Graph',
    onNodeClick: (n) => { const to = (n.data as NodeData).href; if (to) location.href = to; },
    onEdgeClick: (e) => { if (pinned) pinned.pin = false; pinned = e; e.pin = true; renderInfo(); },
    tip: (hit) => {
      if (hit.node) return hit.node.label;
      if (!hit.edge) return null;
      const e = hit.edge.data as EdgeData;
      const parts = Object.entries(e.kinds).filter(([k]) => on[k]).map(([k, n]) => (kindLabel.get(k) || k) + ': ' + count(n));
      return (byId.get(e.from)?.name || e.from) + ' → ' + (byId.get(e.to)?.name || e.to) + ' · ' + parts.join(', ');
    },
  });

  document.querySelectorAll<HTMLInputElement>('input[data-kind]').forEach((box) => {
    box.addEventListener('change', () => { on[box.dataset.kind!] = box.checked; restyle(); graph.refresh(0.35); renderInfo(); });
  });
  document.querySelectorAll<HTMLButtonElement>('button[data-zoom]').forEach((b) => {
    b.addEventListener('click', () => { const f = b.dataset.zoom; if (f === 'fit') graph.fit(); else graph.zoom(Number(f)); });
  });
  document.querySelectorAll<HTMLElement>('[data-graph-controls]').forEach((el) => { el.hidden = false; });
}
