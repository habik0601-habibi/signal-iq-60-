import React from 'react';
import { APPROACHES } from '../data/intersections';

export interface HeatCell {
  lane: string;
  hour: number;
  samples: number;
  avg_queue: number;
  avg_count: number;
  congestion_alerts: number;
}

const HOURS = Array.from({ length: 24 }, (_, h) => h);

// Light yellow -> deep red, the usual reading for "more congestion".
function colour(v: number, max: number): string {
  const t = max > 0 ? Math.min(v / max, 1) : 0;
  const hue = 50 - 50 * t;            // 50 (yellow) -> 0 (red)
  const light = 82 - 42 * t;          // pale -> strong
  return `hsl(${hue}, 90%, ${light}%)`;
}

// Approach x hour-of-day grid of mean stopped vehicles: where and when congestion recurs (M-18, reduced form).
export default function Heatmap({ cells }: { cells: HeatCell[] }) {
  const byKey = new Map(cells.map((c) => [`${c.lane}|${c.hour}`, c]));
  const max = Math.max(0, ...cells.filter((c) => c.samples > 0).map((c) => c.avg_queue));
  if (!cells.some((c) => c.samples > 0)) {
    return <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>No stored samples in this period yet.</p>;
  }
  return (
    <div>
      <div className="heatmap" role="table" aria-label="Mean stopped vehicles by approach and hour of day">
        <div />
        {HOURS.map((h) => (
          <div key={h} className="heatmap-hour">{h % 2 === 0 ? String(h).padStart(2, '0') : ''}</div>
        ))}
        {APPROACHES.map((name, i) => (
          <React.Fragment key={name}>
            <div className="heatmap-label">{name}</div>
            {HOURS.map((h) => {
              const c = byKey.get(`lane_${i}|${h}`);
              const has = !!c && c.samples > 0;
              const tip = has
                ? `${name}, ${String(h).padStart(2, '0')}:00: ${c!.avg_queue} stopped on average (${c!.avg_count} vehicles), ` +
                  `${c!.samples} samples${c!.congestion_alerts ? `, ${c!.congestion_alerts} congestion alert(s)` : ''}`
                : `${name}, ${String(h).padStart(2, '0')}:00: no data`;
              return (
                <div key={h} className="heatmap-cell" title={tip} aria-label={tip}
                  style={{ background: has ? colour(c!.avg_queue, max) : 'transparent' }}>
                  {has && c!.congestion_alerts > 0 && <span className="heatmap-alert">{c!.congestion_alerts}</span>}
                </div>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 10, fontSize: 12, color: 'var(--text-secondary)' }}>
        <span>0</span>
        <span className="heatmap-scale" />
        <span>{max.toFixed(1)} stopped vehicles</span>
        <span style={{ marginLeft: 16 }}><span className="heatmap-alert" style={{ position: 'static' }}>n</span> congestion alerts in that hour</span>
        <span style={{ marginLeft: 16 }}>Blank = no data</span>
      </div>
    </div>
  );
}
