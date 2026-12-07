import React from 'react';
import { APPROACHES } from '../data/intersections';

export const EVENT_TEXT: Record<string, string> = {
  override_force: 'Forced green',
  override_all_red: 'All-red hold',
  override_release: 'Resumed AI',
  emergency_request: 'Emergency requested',
  emergency_clear_request: 'Emergency cleared',
  emergency_start: 'Emergency priority on',
  emergency_end: 'Emergency priority off',
  emergency_waiting: 'Emergency vehicle during all-red',
  congestion: 'Congestion',
  congestion_cleared: 'Congestion cleared',
  edge_online: 'Edge online',
  edge_offline: 'Edge offline',
  camera_lost: 'Camera lost',
  camera_restored: 'Camera restored',
  login: 'Sign-in',
  login_failed: 'Failed sign-in',
};

const kindClass = (kind: string) => {
  if (kind.startsWith('emergency')) return 'kind-emergency';
  if (kind.startsWith('override')) return 'kind-override';
  if (kind.startsWith('congestion') || kind.startsWith('camera') || kind === 'login_failed') return 'kind-alert';
  return 'kind-system';
};

const laneName = (lane?: string | null) => {
  if (!lane) return '';
  const i = Number(lane.split('_')[1]);
  return Number.isFinite(i) && APPROACHES[i] ? APPROACHES[i] : lane;
};

export const fmtTime = (ts: number) =>
  new Date(ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

export default function EventLog({ events, showDate = false }: { events: any[]; showDate?: boolean }) {
  if (!events.length) {
    return <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>No events yet.</p>;
  }
  return (
    <table className="event-table">
      <thead>
        <tr>
          <th>Time</th>
          <th>Event</th>
          <th>Approach</th>
          <th>Detail</th>
          <th>By</th>
        </tr>
      </thead>
      <tbody>
        {events.map((e) => (
          <tr key={e.id}>
            <td className="monospace" style={{ whiteSpace: 'nowrap', color: 'var(--text-secondary)' }}>
              {showDate ? new Date(e.ts * 1000).toLocaleDateString() + ' ' : ''}{fmtTime(e.ts)}
            </td>
            <td><span className={`kind-tag ${kindClass(e.kind)}`}>{EVENT_TEXT[e.kind] || e.kind}</span></td>
            <td>{laneName(e.lane)}</td>
            <td style={{ color: 'var(--text-secondary)' }}>{e.detail}</td>
            <td>{e.user || <span style={{ color: 'var(--text-secondary)' }}>system</span>}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
