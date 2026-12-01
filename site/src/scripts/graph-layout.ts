// Where the dots of a graph go. Pure arithmetic with no page access: dots push each other
// apart, lines pull their two ends together, and everything drifts gently to the middle.

export interface Dot { x: number; y: number; vx: number; vy: number; deg: number; fixed?: boolean }
export interface Line<D extends Dot = Dot> { s: D; t: D; hidden?: boolean }
export interface Forces { charge: number; linkDist: number }

/** Start the dots on a spiral, so the first frames are already spread out. */
export function seed(dots: Dot[], linkDist: number): void {
  const spread = linkDist * 0.6;
  dots.forEach((d, i) => {
    const angle = i * 2.399963, radius = spread * Math.sqrt(i + 1);
    d.x = radius * Math.cos(angle); d.y = radius * Math.sin(angle); d.vx = 0; d.vy = 0; d.deg = 0;
  });
}

/** Count the visible lines at each dot. Call after lines are shown or hidden. */
export function countDegrees(dots: Dot[], lines: Line[]): void {
  dots.forEach((d) => { d.deg = 0; });
  lines.forEach((l) => { if (!l.hidden) { l.s.deg++; l.t.deg++; } });
}

/** Move every dot one step. `alpha` runs from 1 (lively) towards 0 (settled). */
export function tick(dots: Dot[], lines: Line[], f: Forces, alpha: number): void {
  const far = 9 * f.linkDist * f.linkDist;
  for (let i = 0; i < dots.length; i++) {
    const a = dots[i];
    for (let j = i + 1; j < dots.length; j++) {
      const b = dots[j];
      let dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy;
      if (d2 < 1) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = 1; }
      if (d2 > far) continue;
      const push = f.charge * alpha / Math.max(d2, 144);
      a.vx -= dx * push; a.vy -= dy * push; b.vx += dx * push; b.vy += dy * push;
    }
  }
  for (const l of lines) {
    if (l.hidden) continue;
    const dx = l.t.x - l.s.x, dy = l.t.y - l.s.y;
    const d = Math.sqrt(dx * dx + dy * dy) || 1;
    const pull = (d - f.linkDist) / d * alpha * (1 / Math.min(l.s.deg, l.t.deg)) * 0.9;
    const share = l.s.deg / (l.s.deg + l.t.deg);
    l.t.vx -= dx * pull * share; l.t.vy -= dy * pull * share;
    l.s.vx += dx * pull * (1 - share); l.s.vy += dy * pull * (1 - share);
  }
  for (const a of dots) {
    const centre = (a.deg ? 0.012 : 0.2) * alpha;
    a.vx -= a.x * centre; a.vy -= a.y * centre;
    if (a.fixed) { a.vx = a.vy = 0; continue; }
    a.vx *= 0.6; a.vy *= 0.6;
    const speed = Math.sqrt(a.vx * a.vx + a.vy * a.vy);
    if (speed > 40) { a.vx *= 40 / speed; a.vy *= 40 / speed; }
    a.x += a.vx; a.y += a.vy;
  }
}

/** The box that holds every dot. */
export function bounds(dots: Dot[]): { x0: number; x1: number; y0: number; y1: number } {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const d of dots) { x0 = Math.min(x0, d.x); x1 = Math.max(x1, d.x); y0 = Math.min(y0, d.y); y1 = Math.max(y1, d.y); }
  return { x0, x1, y0, y1 };
}
