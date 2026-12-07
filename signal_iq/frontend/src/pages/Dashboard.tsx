import React, { useEffect, useState } from 'react';
import { Activity, Clock, ActivitySquare, MapPin, Video, Navigation, AlertTriangle } from 'lucide-react';
import { intersections, Intersection, EDGE_INTERSECTION_ID } from '../data/intersections';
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

  // The edge-connected site shows its real state; the others are static demo entries.
  const liveStatus = (it: Intersection): Intersection['status'] => {
    if (it.id !== EDGE_INTERSECTION_ID) return it.status;
    const e = edges[it.id];
    if (!e?.online) return 'offline';
    return e.control === 'ai' ? 'active' : 'manual';
  };

  return (
    <div className="container">
      {/* Header */}
      <div style={{ marginBottom: '40px', textAlign: 'center' }}>
        <h1 className="text-gradient" style={{ fontSize: '48px', fontWeight: '700', marginBottom: '8px' }}>
          Signal-IQ
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '18px' }}>
          Autonomous Traffic Intelligence Platform
        </p>
      </div>

      {/* Global Stats */}
      {metrics && (
        <div className="grid-3" style={{ marginBottom: '48px' }}>
          <StatCard icon={<Clock color="var(--neon-blue)" size={28} />} label="System-wide Avg Wait Time" value={`${metrics.global_avg_wait}s`} color="var(--neon-blue)" />
          <StatCard icon={<Activity color="var(--neon-green)" size={28} />} label="Network Throughput" value={`${metrics.global_throughput} veh/h`} color="var(--neon-green)" />
          <StatCard icon={<ActivitySquare color="#a78bfa" size={28} />} label="System Uptime" value={`${Math.round(metrics.uptime_seconds / 60)}m`} color="#a78bfa" />
        </div>
      )}

      {/* Intersection List */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h2 style={{ fontSize: '24px', fontWeight: '600' }}>Monitored Intersections</h2>
      </div>

      <div className="grid-2">
        {intersections.map((it) => ({ ...it, status: liveStatus(it) })).map((intersection) => (
          <div
            key={intersection.id}
            onClick={() => onSelect(intersection)}
            className="glass-card"
            style={{ cursor: 'pointer' }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
              <div>
                <h3 style={{ fontSize: '20px', fontWeight: '600', marginBottom: '4px' }}>{intersection.name}</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <MapPin size={14} /> {intersection.location}
                </p>
              </div>
              <span className={`badge ${intersection.status}`}>
                {intersection.status === 'active' && <span className="signal-dot signal-green" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'manual' && <span className="signal-dot signal-yellow" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'offline' && <span className="signal-dot signal-red" style={{width: 8, height: 8}}></span>}
                {intersection.status === 'active' ? 'Autonomous' : intersection.status === 'manual' ? 'Manual Override' : 'System Offline'}
              </span>
            </div>
            
            <div style={{ display: 'flex', gap: '24px', marginTop: '24px', color: 'var(--text-secondary)', fontSize: '14px' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Navigation size={16} color="var(--neon-blue)" /> {intersection.roads.length} Roads
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Video size={16} color="var(--neon-blue)" /> {intersection.cameras} Cameras Active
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
    <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
      <div style={{ padding: '16px', background: 'rgba(255,255,255,0.03)', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.05)' }}>
        {icon}
      </div>
      <div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '14px', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '4px' }}>{label}</p>
        <p className="monospace" style={{ color, fontSize: '32px', fontWeight: '700' }}>{value}</p>
      </div>
    </div>
  );
}