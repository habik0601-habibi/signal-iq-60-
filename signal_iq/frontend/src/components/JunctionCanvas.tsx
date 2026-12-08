import React, { useEffect, useRef } from 'react';

// Bird's-eye view of the SUMO junction. Geometry matches signal_iq/sumo/build_network.py:
// four 3.2 m lanes per road (two each way), left-hand traffic, stop lines 10.4 m from the centre.
// Vehicles arrive about once a second from the edge; positions are interpolated between snapshots.

export type SceneVehicle = [number, number, number, number, string, number]; // id, x, y, angle, type, stopped

export interface Scene {
  vehicles: SceneVehicle[];
  radius_m: number;
  zone_m: number;
  lefthand: boolean;
}

interface Props {
  scene: Scene | null;
  signalState: Record<string, { signal: string; remaining: number }>;
  emergencyApproach: number | null;
  showZones: boolean;
  roadNames: string[];
}

const LANE = 3.2;
const HALF = 2 * LANE;          // half road width: 6.4 m
const STOP = 10.4;              // stop line distance from the centre
const VIEW = 85;                // metres from the centre to the canvas edge
const SIZE = 760;               // logical canvas size (px)
const K = SIZE / (2 * VIEW);    // px per metre

const COLOURS = {
  verge: '#14261c',
  vergeEdge: '#1b3324',
  pavement: '#3a4250',
  asphalt: '#262d38',
  junction: '#2a313d',
  paint: '#e7e5dd',
  centre: '#e3b341',
  zone: 'rgba(56, 189, 248, 0.10)',
  zoneEdge: 'rgba(56, 189, 248, 0.55)',
};
const SIGNAL = { GREEN: '#22c55e', YELLOW: '#f59e0b', RED: '#ef4444' } as Record<string, string>;
const CAR_PAINT = ['#f1f3f5', '#d9dde3', '#b8bec7', '#8d96a3', '#f1f3f5', '#2f4a6d', '#7a2e33', '#e9ecef', '#c9ced6'];
const SIZE_M: Record<string, [number, number]> = {
  car: [4.5, 1.8], moto: [2.2, 0.8], bus: [11, 2.5], truck: [9, 2.4], emergency: [6, 2.1],
};

// Inbound half of each approach (N, E, S, W): which side of the centre line it uses, and its axis.
const APPROACH_GEOM = [
  { axis: 'y', sign: 1, side: 1 },    // North arm, y > 0, inbound lanes at x in [0, 6.4]
  { axis: 'x', sign: 1, side: -1 },   // East arm, x > 0, inbound lanes at y in [-6.4, 0]
  { axis: 'y', sign: -1, side: -1 },  // South arm, y < 0, inbound lanes at x in [-6.4, 0]
  { axis: 'x', sign: -1, side: 1 },   // West arm, x < 0, inbound lanes at y in [0, 6.4]
];

const px = (x: number) => SIZE / 2 + x * K;
const py = (y: number) => SIZE / 2 - y * K;

interface Snap { at: number; byId: Map<number, SceneVehicle> }

export default function JunctionCanvas({ scene, signalState, emergencyApproach, showZones, roadNames }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const prev = useRef<Snap | null>(null);
  const next = useRef<Snap | null>(null);
  const props = useRef({ signalState, emergencyApproach, showZones, roadNames });
  props.current = { signalState, emergencyApproach, showZones, roadNames };

  useEffect(() => {
    if (!scene) return;
    const byId = new Map<number, SceneVehicle>(scene.vehicles.map((v) => [v[0], v]));
    prev.current = next.current;
    next.current = { at: performance.now(), byId };
  }, [scene]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = SIZE * dpr;
    canvas.height = SIZE * dpr;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0;

    const draw = (now: number) => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const { signalState: sig, emergencyApproach: ev, showZones: zones, roadNames: names } = props.current;
      drawRoads(ctx);
      if (zones) drawZones(ctx);
      drawMarkings(ctx);
      if (ev !== null) drawEmergencyApproach(ctx, ev, now, reduceMotion);
      drawVehicles(ctx, now, prev.current, next.current, reduceMotion);
      for (let i = 0; i < 4; i++) drawSignalHead(ctx, i, sig[`lane_${i}`]);
      drawRoadNames(ctx, names);
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="junction-canvas"
      role="img"
      aria-label="Bird's-eye view of the simulated junction with live vehicles and signals"
      style={{ width: '100%', maxWidth: SIZE, aspectRatio: '1 / 1' }}
    />
  );
}

// ---------------------------------------------------------------------------
// Static layers
// ---------------------------------------------------------------------------

function drawRoads(ctx: CanvasRenderingContext2D) {
  ctx.fillStyle = COLOURS.verge;
  ctx.fillRect(0, 0, SIZE, SIZE);
  // faint verge texture: tree crowns in the corners
  ctx.fillStyle = COLOURS.vergeEdge;
  for (const [x, y] of [[-40, 40], [-62, 28], [40, 52], [58, 30], [-34, -48], [-60, -30], [44, -40], [62, -62], [-66, 64], [24, 70]]) {
    ctx.beginPath();
    ctx.arc(px(x), py(y), 3.2 * K, 0, Math.PI * 2);
    ctx.fill();
  }
  // pavements (2 m) then carriageway
  const pave = HALF + 2;
  ctx.fillStyle = COLOURS.pavement;
  ctx.fillRect(px(-pave), 0, 2 * pave * K, SIZE);
  ctx.fillRect(0, py(pave), SIZE, 2 * pave * K);
  ctx.fillStyle = COLOURS.asphalt;
  ctx.fillRect(px(-HALF), 0, 2 * HALF * K, SIZE);
  ctx.fillRect(0, py(HALF), SIZE, 2 * HALF * K);
  // junction box with rounded kerbs
  ctx.fillStyle = COLOURS.junction;
  ctx.beginPath();
  const r = (STOP - HALF) * K;
  ctx.moveTo(px(-HALF), py(STOP));
  ctx.lineTo(px(HALF), py(STOP));
  ctx.arcTo(px(HALF), py(HALF), px(STOP), py(HALF), r);
  ctx.lineTo(px(STOP), py(-HALF));
  ctx.arcTo(px(HALF), py(-HALF), px(HALF), py(-STOP), r);
  ctx.lineTo(px(-HALF), py(-STOP));
  ctx.arcTo(px(-HALF), py(-HALF), px(-STOP), py(-HALF), r);
  ctx.lineTo(px(-STOP), py(HALF));
  ctx.arcTo(px(-HALF), py(HALF), px(-HALF), py(STOP), r);
  ctx.closePath();
  ctx.fill();
}

function drawZones(ctx: CanvasRenderingContext2D) {
  ctx.save();
  ctx.fillStyle = COLOURS.zone;
  ctx.strokeStyle = COLOURS.zoneEdge;
  ctx.setLineDash([6, 5]);
  ctx.lineWidth = 1.2;
  APPROACH_GEOM.forEach((g) => {
    const far = Math.min(VIEW, STOP + 80);
    let x0, y0, x1, y1;
    if (g.axis === 'y') {
      x0 = g.side > 0 ? 0 : -HALF; x1 = g.side > 0 ? HALF : 0;
      y0 = g.sign * STOP; y1 = g.sign * far;
    } else {
      y0 = g.side > 0 ? 0 : -HALF; y1 = g.side > 0 ? HALF : 0;
      x0 = g.sign * STOP; x1 = g.sign * far;
    }
    const left = px(Math.min(x0, x1)), top = py(Math.max(y0, y1));
    const w = Math.abs(x1 - x0) * K, h = Math.abs(y1 - y0) * K;
    ctx.fillRect(left, top, w, h);
    ctx.strokeRect(left, top, w, h);
  });
  ctx.restore();
}

function drawMarkings(ctx: CanvasRenderingContext2D) {
  ctx.save();
  // yellow centre line on each arm
  ctx.strokeStyle = COLOURS.centre;
  ctx.lineWidth = 0.25 * K;
  for (const s of [1, -1]) {
    line(ctx, 0, s * STOP, 0, s * VIEW);
    line(ctx, s * STOP, 0, s * VIEW, 0);
  }
  // dashed lane lines
  ctx.strokeStyle = COLOURS.paint;
  ctx.lineWidth = 0.15 * K;
  ctx.setLineDash([3 * K, 4 * K]);
  for (const s of [1, -1]) {
    for (const o of [LANE, -LANE]) {
      line(ctx, o, s * (STOP + 1), o, s * VIEW);
      line(ctx, s * (STOP + 1), o, s * VIEW, o);
    }
  }
  ctx.setLineDash([]);
  // stop lines on the inbound half
  ctx.lineWidth = 0.4 * K;
  APPROACH_GEOM.forEach((g) => {
    if (g.axis === 'y') line(ctx, g.side > 0 ? 0 : -HALF, g.sign * STOP, g.side > 0 ? HALF : 0, g.sign * STOP);
    else line(ctx, g.sign * STOP, g.side > 0 ? 0 : -HALF, g.sign * STOP, g.side > 0 ? HALF : 0);
  });
  ctx.restore();
}

function line(ctx: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number) {
  ctx.beginPath();
  ctx.moveTo(px(x0), py(y0));
  ctx.lineTo(px(x1), py(y1));
  ctx.stroke();
}

function drawEmergencyApproach(ctx: CanvasRenderingContext2D, i: number, now: number, still: boolean) {
  const g = APPROACH_GEOM[i];
  const a = still ? 0.35 : 0.2 + 0.2 * (0.5 + 0.5 * Math.sin(now / 180));
  ctx.save();
  ctx.fillStyle = `rgba(239, 68, 68, ${a})`;
  if (g.axis === 'y') {
    const x0 = g.side > 0 ? 0 : -HALF;
    ctx.fillRect(px(x0), py(g.sign > 0 ? VIEW : -STOP), HALF * K, (VIEW - STOP) * K);
  } else {
    const y1 = g.side > 0 ? HALF : 0;
    ctx.fillRect(px(g.sign > 0 ? STOP : -VIEW), py(y1), (VIEW - STOP) * K, HALF * K);
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// Vehicles
// ---------------------------------------------------------------------------

function lerpAngle(a: number, b: number, t: number) {
  const d = ((b - a + 540) % 360) - 180;
  return a + d * t;
}

function drawVehicles(ctx: CanvasRenderingContext2D, now: number, a: Snap | null, b: Snap | null, still: boolean) {
  if (!b) return;
  const span = a ? Math.max(200, b.at - a.at) : 1000;
  const t = a ? Math.min(1, (now - b.at) / span) : 1;
  b.byId.forEach((v) => {
    const old = a?.byId.get(v[0]);
    let x = v[1], y = v[2], ang = v[3];
    if (old) {
      // draw the previous snapshot moving toward the latest one (one snapshot of latency, smooth motion)
      x = old[1] + (v[1] - old[1]) * t;
      y = old[2] + (v[2] - old[2]) * t;
      ang = lerpAngle(old[3], v[3], t);
    }
    drawVehicle(ctx, v[0], x, y, ang, v[4], v[5] === 1, now, still);
  });
}

function drawVehicle(ctx: CanvasRenderingContext2D, id: number, x: number, y: number, angle: number,
                     kind: string, stopped: boolean, now: number, still: boolean) {
  const [len, wid] = SIZE_M[kind] || SIZE_M.car;
  const L = len * K, W = wid * K;
  ctx.save();
  ctx.translate(px(x), py(y));
  ctx.rotate((angle * Math.PI) / 180);       // SUMO: 0 = north, clockwise; the body is drawn pointing up
  // SUMO reports the front bumper, so the body extends backwards (+y in local coordinates)
  ctx.fillStyle = 'rgba(0,0,0,0.35)';
  roundRect(ctx, -W / 2 + 1, 1, W, L, Math.min(3, W / 3));
  ctx.fill();
  if (kind === 'moto') {
    ctx.fillStyle = '#1f2937';
    roundRect(ctx, -W / 2, 0, W, L, W / 2);
    ctx.fill();
    ctx.fillStyle = '#d6b48a';                  // rider
    ctx.beginPath();
    ctx.arc(0, L * 0.55, W * 0.62, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.fillStyle = kind === 'bus' ? '#2f8f5b' : kind === 'truck' ? '#d08a2e' : kind === 'emergency' ? '#f8fafc'
      : CAR_PAINT[id % CAR_PAINT.length];
    roundRect(ctx, -W / 2, 0, W, L, Math.min(4, W / 3));
    ctx.fill();
    // windscreen and roof
    ctx.fillStyle = 'rgba(15, 23, 42, 0.55)';
    if (kind === 'car' || kind === 'emergency') {
      ctx.fillRect(-W / 2 + 1.5, L * 0.2, W - 3, L * 0.18);
      ctx.fillRect(-W / 2 + 1.5, L * 0.72, W - 3, L * 0.1);
    } else if (kind === 'bus') {
      ctx.fillRect(-W / 2 + 1.5, 1.5, W - 3, L * 0.06);
      ctx.fillStyle = 'rgba(248, 250, 252, 0.8)';
      ctx.fillRect(-W / 2 + 1.5, L * 0.12, W - 3, L * 0.8);
      ctx.fillStyle = '#2f8f5b';
      ctx.fillRect(-W / 2 + 2.5, L * 0.14, W - 5, L * 0.76);
    } else if (kind === 'truck') {
      ctx.fillRect(-W / 2 + 1.5, L * 0.08, W - 3, L * 0.1);
      ctx.fillStyle = '#7c4a1d';
      ctx.fillRect(-W / 2, L * 0.28, W, L * 0.72);
    }
    if (kind === 'emergency') {
      ctx.fillStyle = '#ef4444';
      ctx.fillRect(-W / 2, L * 0.48, W, L * 0.08);
      const on = still ? true : Math.floor(now / 250) % 2 === 0;
      ctx.fillStyle = on ? '#ef4444' : '#3b82f6';
      ctx.fillRect(-W / 2 + 1, L * 0.4, W / 2 - 1, L * 0.06);
      ctx.fillStyle = on ? '#3b82f6' : '#ef4444';
      ctx.fillRect(0, L * 0.4, W / 2 - 1, L * 0.06);
    }
  }
  if (stopped && kind !== 'moto') {
    ctx.fillStyle = '#ff3b3b';
    ctx.fillRect(-W / 2 + 0.5, L - 1.6, 2.2, 1.6);
    ctx.fillRect(W / 2 - 2.7, L - 1.6, 2.2, 1.6);
  }
  ctx.restore();
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// ---------------------------------------------------------------------------
// Signal heads and labels
// ---------------------------------------------------------------------------

// Pole position for each approach: on the kerb at the driver's left (left-hand traffic), just before the stop line.
const HEAD_POS = [
  { x: HALF + 4.5, y: STOP + 4 },
  { x: STOP + 4, y: -HALF - 4.5 },
  { x: -HALF - 4.5, y: -STOP - 4 },
  { x: -STOP - 4, y: HALF + 4.5 },
];

function drawSignalHead(ctx: CanvasRenderingContext2D, i: number, s?: { signal: string; remaining: number }) {
  const { x, y } = HEAD_POS[i];
  const cx = px(x), cy = py(y);
  const lamp = 6.5, gap = 3, w = lamp * 2 + 8, h = lamp * 6 + gap * 2 + 8;
  const state = s?.signal || 'RED';
  ctx.save();
  ctx.fillStyle = '#0b1018';
  ctx.strokeStyle = '#475569';
  ctx.lineWidth = 1;
  roundRect(ctx, cx - w / 2, cy - h / 2, w, h, 5);
  ctx.fill();
  ctx.stroke();
  (['RED', 'YELLOW', 'GREEN'] as const).forEach((c, k) => {
    const ly = cy - h / 2 + 4 + lamp + k * (2 * lamp + gap);
    const lit = state === c;
    ctx.beginPath();
    ctx.arc(cx, ly, lamp, 0, Math.PI * 2);
    ctx.fillStyle = lit ? SIGNAL[c] : 'rgba(148, 163, 184, 0.12)';
    if (lit) { ctx.shadowColor = SIGNAL[c]; ctx.shadowBlur = 14; }
    ctx.fill();
    ctx.shadowBlur = 0;
  });
  // countdown beside the head
  if (s && s.remaining > 0) {
    const txt = String(Math.round(s.remaining));
    ctx.font = '600 15px "Fira Code", monospace';
    ctx.textBaseline = 'middle';
    const side = i === 0 || i === 1 ? 1 : -1;
    ctx.textAlign = side > 0 ? 'left' : 'right';
    ctx.fillStyle = SIGNAL[state] || '#94a3b8';
    ctx.fillText(txt, cx + side * (w / 2 + 6), cy);
  }
  ctx.restore();
}

function drawRoadNames(ctx: CanvasRenderingContext2D, names: string[]) {
  ctx.save();
  ctx.font = '500 13px "Fira Sans", sans-serif';
  ctx.fillStyle = 'rgba(226, 232, 240, 0.85)';
  ctx.textBaseline = 'middle';
  const pad = 14;
  ctx.textAlign = 'center';
  ctx.fillText(names[0] || 'North', px(HALF + 22), pad);
  ctx.fillText(names[2] || 'South', px(-HALF - 22), SIZE - pad);
  ctx.textAlign = 'right';
  ctx.fillText(names[1] || 'East', SIZE - pad, py(-HALF - 6));
  ctx.textAlign = 'left';
  ctx.fillText(names[3] || 'West', pad, py(HALF + 6));
  ctx.restore();
}
