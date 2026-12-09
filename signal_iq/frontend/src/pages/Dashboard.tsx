import React, { useEffect, useState } from 'react';
import { Activity, Clock, ActivitySquare, MapPin, Video, Navigation, AlertTriangle } from 'lucide-react';
import { intersections, Intersection } from '../data/intersections';
import { getMetrics, getIntersections } from '../api/client';

interface Props {
  onSelect: (intersection: Intersection) => void;
}

export default function Dashboard({ onSelect }: Props) {
  const [metrics, setMetrics] = useState<any>(null);
  const [edges, setEdges] = useState<any>({});

  useEffect(() => {
    const poll = () => {
      getMetrics().then(setMetrics).catch(() => {});
      getIntersections().then(setEdges).catch(() => setEdges({}));
    };
    poll();
    const interval = setInterval(poll, 3000);
    return () => clearInterval(interval);
  }, []);

  // A junction whose edge controller has reported shows its real state; the others are static demo entries.
  const isLive = (it: Intersection) => it.id in edges;
  const liveStatus = (it: Intersection): Intersection['status'] => {
    if (!isLive(it)) return it.status;
    const e = edges[it.id];
    if (!e?.online) return 'offline';
    return e.control === 'ai' ? 'active' : 'manual';
  };
  const liveCount = intersections.filter((it) => edges[it.id]?.online).length;

  return (
    <div className="container">
      {/* Header */}
      <div style={{ marginBottom: '40px', textAlign: 'center' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: 18 }}>
          <span className="brand-mark large" aria-hidden="true"><i /><i /><i /></span>
          <h1 className="text-gradient" style={{ fontSize: '60px', fontWeight: 700, lineHeight: 1, margin: 0, letterSpacing: '0.5px' }}>
            Signal-IQ
          </h1>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '18px', marginTop: 14 }}>
          Adaptive signal control for camera-monitored junctions
        </p>
      </div>

      {/* Global Stats */}
      {metrics && (
        <div className="grid-3" style={{ marginBottom: '48px' }}>
          <StatCard icon={<Clock color="var(--neon-blue)" size={28} />} label={`Avg wait · ${liveCount} live junction${liveCount === 1 ? '' : 's'}`} value={`${metrics.global_avg_wait}s`} color="var(--neon-blue)" />
          <StatCard icon={<Activity color="var(--neon-green)" size={28} />} label="Network throughput" value={`${metrics.global_throughput} veh/h`} color="var(--neon-green)" />
          <StatCard icon={<ActivitySquare color="#a78bfa" size={28} />} label="System uptime" value={`${Math.round(metrics.uptime_seconds / 60)}m`} color="#a78bfa" />
        </div>
      )}

      {/* Intersection List */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h2 className="section-title">Monitored intersections</h2>
      </div>

      <div className="grid-2">
        {intersections.map((it) => ({ ...it, status: liveStatus(it) })).map((intersection) => (
          <div
            key={intersection.id}
            onClick={() => onSelect(intersection)}
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect(intersection); } }}
            role="button"
            tabIndex={0}
            className="glass-card card-link"
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
              <div>
                <h3 style={{ fontSize: '20px', fontWeight: '600', marginBottom: '4px' }}>{intersection.name}</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <MapPin size={14} /> {intersection.location}
                </p>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 6 }}>
              <span className={`badge ${intersection.status}`}>
                {intersection.status === 'active' && <span className="signal-dot signal-green" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'manual' && <span className="signal-dot signal-yellow" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'offline' && <span className="signal-dot signal-red" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'active' ? 'Autonomous' : intersection.status === 'manual' ? 'Manual Override' : 'System Offline'}
              </span>
              <span className={`kind-tag ${isLive(intersection) ? 'kind-system' : ''}`}
                title={isLive(intersection) ? 'An edge controller reports for this junction' : 'Static demo entry: no edge controller connected'}>
                {isLive(intersection) ? 'edge connected' : 'demo entry'}
              </span>
              </div>
            </div>
            
            <div style={{ display: 'flex', gap: '24px', marginTop: '24px', color: 'var(--text-secondary)', fontSize: '14px' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Navigation size={16} color="var(--neon-blue)" /> {intersection.roads.length} roads
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Video size={16} color="var(--neon-blue)" /> {intersection.cameras} cameras active
              </span>
              {edges[intersection.id]?.online && edges[intersection.id]?.alerts > 0 && (
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--neon-orange)' }}>
                  <AlertTriangle size={16} /> {edges[intersection.id].alerts} active alert{edges[intersection.id].alerts > 1 ? 's' : ''}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: any; color: string }) {
  return (
    <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '20px', position: 'relative', overflow: 'hidden' }}>
      {/* the card's own colour as a thin rule along the top edge */}
      <span aria-hidden="true" style={{ position: 'absolute', inset: '0 0 auto 0', height: 3, background: `linear-gradient(90deg, ${color}, transparent 75%)` }} />
      <div style={{ padding: '15px', borderRadius: '14px', border: '1px solid rgba(255,255,255,0.06)',
        background: `radial-gradient(circle at 30% 25%, color-mix(in srgb, ${color} 26%, transparent), rgba(255,255,255,0.02) 70%)` }}>
        {icon}
      </div>
      <div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '15px', fontWeight: 500, marginBottom: '2px', marginTop: 0 }}>{label}</p>
        <p className="figure" style={{ color, fontSize: '38px', lineHeight: 1.1, margin: 0 }}>{value}</p>
      </div>
    </div>
  );
}