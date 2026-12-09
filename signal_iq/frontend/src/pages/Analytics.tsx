import React, { useEffect, useState } from 'react';
import { Download, FileText, Printer, RefreshCw } from 'lucide-react';
import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, BarChart, Bar,
} from 'recharts';
import { exportUrl, getAnalytics, getEvents } from '../api/client';
import { APPROACHES, intersections, EDGE_INTERSECTION_ID } from '../data/intersections';
import EventLog from '../components/EventLog';
import Heatmap from '../components/Heatmap';

const LANES = ['lane_0', 'lane_1', 'lane_2', 'lane_3'];
const COLOURS = ['#38bdf8', '#22c55e', '#f5a524', '#a78bfa'];
const RANGES = [
  { minutes: 15, label: 'Last 15 minutes' },
  { minutes: 60, label: 'Last hour' },
  { minutes: 360, label: 'Last 6 hours' },
  { minutes: 1440, label: 'Last 24 hours' },
  { minutes: 10080, label: 'Last 7 days' },
];
const AXIS = { stroke: '#6B7A96', fontSize: 12 };
const TOOLTIP = { contentStyle: { background: 'rgba(10, 15, 29, 0.95)', border: '1px solid #2F3F60', borderRadius: 10, fontSize: 13, boxShadow: '0 12px 28px -12px rgba(0,0,0,0.8)' } };

export default function Analytics() {
  const [minutes, setMinutes] = useState(60);
  const [iid, setIid] = useState(EDGE_INTERSECTION_ID);
  const [data, setData] = useState<any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [error, setError] = useState('');
  const site = intersections.find((i) => i.id === iid);

  const load = () => {
    getAnalytics(iid, minutes).then((d) => { setData(d); setError(''); })
      .catch((e) => setError(e?.response?.data?.detail || 'Cannot load analytics from the server.'));
    getEvents(iid, 50, minutes).then(setEvents).catch(() => {});
  };

  useEffect(() => {
    load();
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [minutes, iid]);

  const longRange = minutes > 1440;
  const tick = (t: number) => new Date(t * 1000).toLocaleString([], longRange
    ? { day: '2-digit', month: 'short', hour: '2-digit' }
    : { hour: '2-digit', minute: '2-digit' });
  const series = data?.series || [];
  const lanes = data?.lanes || {};
  const ev = data?.events || {};
  const hasData = series.length > 0;
  const perLane = LANES.filter((l) => lanes[l]).map((l) => ({
    name: APPROACHES[Number(l.split('_')[1])],
    green: Math.round(100 * lanes[l].green_share),
    queue: lanes[l].avg_queue,
    switches: lanes[l].switches_to,
  }));

  return (
    <div className="container">
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 16, flexWrap: 'wrap', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 36, fontWeight: 700, margin: '0 0 4px', lineHeight: 1.1 }}>Analytics &amp; reports</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 15 }}>
            {site?.name} &middot; history stored by the central server every 5 s
          </p>
        </div>
        <div className="no-print" style={{ marginLeft: 'auto', display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          <select className="select-input" value={iid} onChange={(e) => setIid(e.target.value)} aria-label="Junction">
            {intersections.map((it) => <option key={it.id} value={it.id}>{it.name}</option>)}
          </select>
          <select className="select-input" value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}
            aria-label="Time range">
            {RANGES.map((r) => <option key={r.minutes} value={r.minutes}>{r.label}</option>)}
          </select>
          <button className="btn-secondary" onClick={load}><RefreshCw size={15} /> Refresh</button>
          <a className="btn-secondary" href={exportUrl('samples.csv', iid, minutes)} style={{ textDecoration: 'none' }}>
            <Download size={15} /> Traffic CSV
          </a>
          <a className="btn-secondary" href={exportUrl('events.csv', iid, minutes)} style={{ textDecoration: 'none' }}>
            <Download size={15} /> Events CSV
          </a>
          <a className="btn-primary" href={exportUrl('report.pdf', iid, minutes)} style={{ textDecoration: 'none' }}>
            <FileText size={15} /> PDF report
          </a>
          <button className="btn-secondary" onClick={() => window.print()}><Printer size={15} /> Print</button>
        </div>
      </div>

      {error && <p className="notice notice-bad" style={{ marginBottom: 16 }}>{error}</p>}

      <div className="grid-3" style={{ marginBottom: 24, gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
        <Kpi label="AI decisions" value={data?.decisions ?? '–'} />
        <Kpi label="Operator overrides" value={(ev.override_force || 0) + (ev.override_all_red || 0)} />
        <Kpi label="Emergency priorities" value={ev.emergency_start || 0} />
        <Kpi label="Congestion alerts" value={ev.congestion || 0} />
        <Kpi label="Busiest hour"
          value={data?.busiest_hour ? `${String(data.busiest_hour.hour).padStart(2, '0')}:00` : '–'}
          sub={data?.busiest_hour ? `${data.busiest_hour.avg_queue} stopped on average` : undefined} />
      </div>

      {!hasData && !error && (
        <div className="glass-card" style={{ marginBottom: 24, color: 'var(--text-secondary)' }}>
          No traffic samples in this period. Start an edge controller (start_all.BAT) and the charts fill in within a minute.
        </div>
      )}

      {hasData && (
        <>
          <div className="grid-2" style={{ marginBottom: 24 }}>
            <ChartCard title="Stopped vehicles per approach">
              <LineChart data={series}>
                <CartesianGrid stroke="#1B2640" strokeDasharray="3 4" />
                <XAxis dataKey="t" tickFormatter={tick} {...AXIS} minTickGap={40} />
                <YAxis {...AXIS} allowDecimals={false} />
                <Tooltip {...TOOLTIP} labelFormatter={(t: any) => tick(Number(t))} />
                <Legend itemSorter={null} />
                {LANES.map((l, i) => (
                  <Line key={l} type="monotone" dataKey={`${l}_queue`} name={APPROACHES[i]} stroke={COLOURS[i]}
                    dot={false} strokeWidth={2} isAnimationActive={false} />
                ))}
              </LineChart>
            </ChartCard>
            <ChartCard title="Average wait per approach (s)">
              <LineChart data={series}>
                <CartesianGrid stroke="#1B2640" strokeDasharray="3 4" />
                <XAxis dataKey="t" tickFormatter={tick} {...AXIS} minTickGap={40} />
                <YAxis {...AXIS} />
                <Tooltip {...TOOLTIP} labelFormatter={(t: any) => tick(Number(t))} />
                <Legend itemSorter={null} />
                {LANES.map((l, i) => (
                  <Line key={l} type="monotone" dataKey={`${l}_wait`} name={APPROACHES[i]} stroke={COLOURS[i]}
                    dot={false} strokeWidth={2} isAnimationActive={false} />
                ))}
              </LineChart>
            </ChartCard>
          </div>

          <div className="glass-card chart-card" style={{ marginBottom: 24 }}>
            <h2>Congestion hotspots: mean stopped vehicles by hour of day</h2>
            <Heatmap cells={data?.heatmap || []} />
            <p style={{ color: 'var(--text-secondary)', fontSize: 12, marginTop: 8 }}>
              Built from the stored 5-second samples over the selected period. There is no accident data, so a
              hotspot here means congestion that recurs at the same approach and hour.
            </p>
          </div>

          <div className="grid-2" style={{ marginBottom: 24 }}>
            <ChartCard title="Share of green time vs average queue">
              <BarChart data={perLane}>
                <defs>
                  <linearGradient id="gGreen" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#4ade80" /><stop offset="100%" stopColor="#15803d" stopOpacity={0.85} />
                  </linearGradient>
                  <linearGradient id="gAmber" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#fbbf24" /><stop offset="100%" stopColor="#c2410c" stopOpacity={0.85} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#1B2640" strokeDasharray="3 4" />
                <XAxis dataKey="name" {...AXIS} />
                <YAxis yAxisId="g" {...AXIS} unit="%" />
                <YAxis yAxisId="q" orientation="right" {...AXIS} />
                <Tooltip {...TOOLTIP} />
                <Legend itemSorter={null} />
                <Bar yAxisId="g" dataKey="green" name="Green time %" fill="url(#gGreen)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar yAxisId="q" dataKey="queue" name="Avg stopped" fill="url(#gAmber)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ChartCard>
            <div className="glass-card chart-card">
              <h2>Per approach</h2>
              <table className="event-table">
                <thead>
                  <tr>
                    <th>Approach</th><th>Avg veh.</th><th>Avg stopped</th><th>Max stopped</th>
                    <th>Avg wait</th><th>High density</th><th>AI switches to</th>
                  </tr>
                </thead>
                <tbody>
                  {LANES.filter((l) => lanes[l]).map((l) => (
                    <tr key={l}>
                      <td><span style={{ color: COLOURS[Number(l.split('_')[1])] }}>&#9679;</span> {APPROACHES[Number(l.split('_')[1])]}</td>
                      <td className="monospace">{lanes[l].avg_count}</td>
                      <td className="monospace">{lanes[l].avg_queue}</td>
                      <td className="monospace">{lanes[l].max_queue}</td>
                      <td className="monospace">{lanes[l].avg_wait}s</td>
                      <td className="monospace">{Math.round(100 * lanes[l].high_density_share)}%</td>
                      <td className="monospace">{lanes[l].switches_to}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      <div className="glass-card">
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12 }}>Event log</h2>
        <EventLog events={events} showDate={minutes >= 1440} />
      </div>
    </div>
  );
}

function Kpi({ label, value, sub }: { label: string; value: any; sub?: string }) {
  return (
    <div className="glass-card" style={{ padding: 18 }}>
      <p style={{ color: 'var(--text-secondary)', fontSize: 14, fontWeight: 500, margin: '0 0 4px' }}>{label}</p>
      <p className="figure" style={{ fontSize: 32, lineHeight: 1.1, margin: 0 }}>{value}</p>
      {sub && <p style={{ color: 'var(--text-secondary)', fontSize: 12 }}>{sub}</p>}
    </div>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactElement }) {
  return (
    <div className="glass-card chart-card">
      <h2>{title}</h2>
      <div style={{ width: '100%', height: 260 }}>
        <ResponsiveContainer>{children}</ResponsiveContainer>
      </div>
    </div>
  );
}
