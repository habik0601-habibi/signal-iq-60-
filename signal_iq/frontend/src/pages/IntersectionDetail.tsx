import React, { useEffect, useState } from 'react';
import {
  ArrowLeft, MapPin, Video, AlertTriangle, ShieldAlert, Cpu, Radio, Play, Siren, ListChecks, CircleAlert,
  TrendingUp, TrendingDown, MoveRight,
} from 'lucide-react';
import { Intersection, APPROACHES } from '../data/intersections';
import {
  connectWebSocket, overrideLane, holdAllRed, releaseToAI, frameUrl, requestEmergency, clearEmergency,
  getEvents, canOperate, Session,
} from '../api/client';
import AerialView from '../components/AerialView';
import EventLog from '../components/EventLog';

interface Props {
  intersection: Intersection;
  session: Session;
  onBack: () => void;
}

const LANES = ['lane_0', 'lane_1', 'lane_2', 'lane_3'];
const VIDEO_FILES = ['road_north.mp4', 'road_east.mp4', 'road_south.mp4', 'road_west.mp4'];

const MODE_TEXT: Record<string, { title: string; detail: string }> = {
  shadow: {
    title: 'Shadow mode',
    detail: 'YOLO + RL run on the camera feed and decide live. The footage follows the real signal, so these decisions are shown, not applied.',
  },
  simulation: {
    title: 'Closed-loop SUMO simulation',
    detail: 'The agent’s lights are applied to simulated traffic, so queues and waits respond to its decisions.',
  },
  live: {
    title: 'Live control',
    detail: 'Decisions drive the physical signal controller (Arduino).',
  },
};

const POLICY_TEXT: Record<string, string> = {
  rl_ppo: 'RL agent (PPO)',
  rule_based_fallback: 'Rule-based (no RL model found)',
  rule_based: 'Rule-based',
  fixed_time: 'Fixed-time',
};

export default function IntersectionDetail({ intersection, session, onBack }: Props) {
  const [liveData, setLiveData] = useState<any>(null);
  const [notice, setNotice] = useState<{ text: string; ok: boolean } | null>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [evLane, setEvLane] = useState('lane_0');
  const iid = intersection.id;

  useEffect(() => {
    const ws = connectWebSocket(iid, (data) => setLiveData(data));
    return () => ws.close();
  }, [iid]);

  useEffect(() => {
    const poll = () => getEvents(iid, 12).then(setEvents).catch(() => {});
    poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, [iid]);

  const flash = (text: string, ok: boolean) => {
    setNotice({ text, ok });
    setTimeout(() => setNotice(null), 3500);
  };

  // Commands that take control from the AI ask for confirmation first (FR-20).
  const run = async (action: () => Promise<any>, okText: string, confirmText?: string) => {
    if (confirmText && !window.confirm(confirmText)) return;
    try {
      await action();
      flash(okText, true);
      getEvents(iid, 12).then(setEvents).catch(() => {});
    } catch (err: any) {
      flash(err?.response?.data?.detail || 'Command failed', false);
    }
  };

  const edge = liveData?.edge || {};
  const online = !!edge.online;
  const operator = canOperate(session);
  const signalState = liveData?.signal_state || {};
  const laneMetrics = liveData?.lane_metrics || {};
  const alerts: any[] = liveData?.alerts || [];
  const roadName = (i: number) => intersection.roads[i] || APPROACHES[i];

  const control: string = online ? edge.control : 'offline';
  const emergency = online ? edge.emergency : null;
  const badge = {
    ai: { cls: 'active', dot: 'signal-green', text: `Autonomous · ${POLICY_TEXT[edge.policy] || edge.policy}` },
    override: { cls: 'manual', dot: 'signal-yellow', text: 'Manual override' },
    all_red: { cls: 'offline', dot: 'signal-red', text: 'All-red hold' },
    emergency: { cls: 'offline', dot: 'signal-red', text: 'Emergency vehicle priority' },
    offline: { cls: 'offline', dot: 'signal-red', text: 'Edge controller offline' },
  }[control] || { cls: 'offline', dot: 'signal-red', text: control };

  const mode = online ? MODE_TEXT[edge.mode] : null;
  const decision = edge.decision;
  const frames: string[] = edge.frames || [];
  const ts = liveData?.timestamp || 0;

  return (
    <div className="container">
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '24px', flexWrap: 'wrap' }}>
        <button className="btn-ghost" onClick={onBack} style={{ padding: '8px 14px', fontSize: 14 }}>
          <ArrowLeft size={18} /> Back
        </button>
        <div>
          <h1 style={{ fontSize: '36px', fontWeight: 700, margin: '0 0 4px', lineHeight: 1.1 }}>{intersection.name}</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '15px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <MapPin size={15} /> {intersection.location}
          </p>
        </div>
        <div style={{ marginLeft: 'auto' }}>
          <span className={`badge ${badge.cls}`} style={{ fontSize: '13px', padding: '8px 16px' }}>
            <span className={`signal-dot ${badge.dot}`}></span> {badge.text}
          </span>
        </div>
      </div>

      {/* Mode banner */}
      <div className="glass-card" style={{ marginBottom: '24px', padding: '14px 20px', display: 'flex', gap: '14px', alignItems: 'center' }}>
        <Radio size={20} color={online ? 'var(--neon-blue)' : 'var(--text-secondary)'} />
        {mode ? (
          <div>
            <strong>{mode.title}</strong>
            <span style={{ color: 'var(--text-secondary)', fontSize: '14px' }}> &mdash; {mode.detail}</span>
            <div style={{ color: 'var(--text-secondary)', fontSize: '12px', marginTop: '4px' }} className="monospace">
              input: {edge.perception} &middot; output: {edge.output} &middot; local time {fmtHour(edge.hour)}
            </div>
          </div>
        ) : (
          <div style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>
            No edge controller is reporting for this junction. Start one with:{' '}
            <code>python -m signal_iq.edge.edge_runner --id {iid} --sumo midday</code> (or <code>--video N E S W</code>).
            Showing the standalone demo cycle.
          </div>
        )}
      </div>

      {/* Active alerts */}
      {alerts.length > 0 && (
        <div style={{ marginBottom: '24px' }}>
          {alerts.map((a, k) => (
            <div key={k} className={`alert-row ${a.level === 'critical' ? 'alert-critical' : 'alert-warning'}`}>
              {a.kind === 'emergency' ? <Siren size={18} /> : <CircleAlert size={18} />}
              <span>{a.text}</span>
            </div>
          ))}
        </div>
      )}

      <div className="detail-grid">
        {/* Left: camera feeds */}
        <div>
          <h2 style={{ fontSize: '20px', fontWeight: '600', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Video size={20} color="var(--neon-blue)" /> {online && edge.mode === 'simulation' ? 'Detection Zones (SUMO)' : 'Optical Telemetry Feeds'}
          </h2>
          <div className="grid-2" style={{ gap: '16px' }}>
            {LANES.map((lane, i) => {
              const m = laneMetrics[lane] || {};
              const hasFrame = online && frames.includes(lane);
              const simZone = online && edge.mode === 'simulation';
              return (
                <div key={lane} className="camera-feed">
                  {hasFrame ? (
                    <img src={frameUrl(intersection.id, lane, ts)} alt={`YOLO view ${roadName(i)}`}
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  ) : simZone ? (
                    <ZoneTile count={m.count} queue={m.queue_length} signal={signalState[lane]?.signal} />
                  ) : (
                    <video src={`/videos/${VIDEO_FILES[i]}`} autoPlay loop muted playsInline
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  )}
                  {online && m.density_level && (
                    <span className={`density-pill density-${m.density_level} density-corner`}>{m.density_level} density</span>
                  )}
                  <div className="camera-overlay">
                    <div>
                      <span className="badge active" style={{ marginBottom: '8px', background: 'rgba(34,197,94,0.2)' }}>
                        <span className="signal-dot signal-green" style={{ width: 6, height: 6 }}></span>
                        {hasFrame ? 'YOLO live' : simZone ? 'Simulated' : 'Recorded'}
                      </span>
                      <h3 style={{ fontSize: '14px', fontWeight: '600' }}>{APPROACHES[i]} &middot; {roadName(i)}</h3>
                    </div>
                    <div style={{ textAlign: 'right', fontSize: '12px', color: 'var(--text-secondary)' }}>
                      <p style={{ display: 'flex', alignItems: 'center', gap: 4, justifyContent: 'flex-end' }}>
                        Vehicles: {Math.round(m.count ?? 0)} {online && <Trend trend={m.trend} change={m.count_change} />}
                        &middot; Stopped: {Math.round(m.queue_length ?? 0)}
                      </p>
                      <p>Wait: {Math.round(m.avg_wait_time ?? 0)}s</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* AI decision panel */}
          <div className="glass-card" style={{ marginTop: '24px' }}>
            <h2 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Cpu size={16} color="var(--neon-blue)" /> Edge Decision
            </h2>
            {online && decision ? (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
                <Stat label="Controller" value={POLICY_TEXT[edge.policy] || edge.policy} />
                <Stat label="Latest decision"
                  value={`${decision.keep ? 'Hold' : 'Switch to'} ${APPROACHES[decision.approach]}`}
                  sub={`${Math.max(0, Math.round(ts - decision.at))}s ago`} />
                <Stat label="Decisions made" value={edge.decisions} sub="one every 5 s" />
              </div>
            ) : (
              <p style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>
                {online ? 'Waiting for the first decision…' : 'Decisions appear here when an edge controller is online.'}
              </p>
            )}
            {online && edge.model && (
              <p className="monospace" style={{ marginTop: '12px', fontSize: '12px', color: 'var(--text-secondary)' }}>
                model {edge.model.file} &middot; sha {edge.model.sha} &middot; saved {edge.model.saved}
              </p>
            )}
            {online && edge.last_emergency && !emergency && (
              <p style={{ marginTop: '8px', fontSize: '12px', color: 'var(--text-secondary)' }}>
                Last emergency: {APPROACHES[edge.last_emergency.lane]}, green held {edge.last_emergency.held_s}s
                ({edge.last_emergency.reason}).
              </p>
            )}
            {online && edge.hardware && edge.output === 'arduino' && (
              <p className="monospace" style={{ marginTop: '12px', fontSize: '13px', color: edge.hardware.connected ? 'var(--neon-green)' : 'var(--neon-red)' }}>
                Arduino: {edge.hardware.connected ? `showing ${edge.hardware.lights ?? '?'}` : 'disconnected'}
                {edge.hardware.fallback ? ' · FALLBACK TIMER' : ''}
                {edge.hardware.fault ? ' · CONFLICT FAULT' : ''}
                {edge.hardware.mismatch ? ' · state mismatch' : ''}
              </p>
            )}
          </div>
        </div>

        {/* Right: digital twin + controls */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div className="glass-card">
            <h2 style={{ fontSize: '18px', fontWeight: '600', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <MapPin size={18} color="var(--neon-blue)" /> Intersection Digital Twin
            </h2>
            <AerialView signalState={signalState} laneMetrics={laneMetrics} />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
            <div className="glass-card">
              <h2 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertTriangle size={16} color="var(--neon-orange)" /> Current Signal Phases
              </h2>
              {LANES.map((lane, i) => {
                const sig = signalState[lane];
                const dotClass = sig?.signal === 'GREEN' ? 'signal-green' : sig?.signal === 'YELLOW' ? 'signal-yellow' : 'signal-red';
                return (
                  <div key={lane} className="signal-state-row">
                    <span style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>{APPROACHES[i]}</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      {sig?.remaining > 0 && (
                        <span className="monospace" style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
                          {sig.signal === 'GREEN' && online ? `≤${Math.round(sig.remaining)}s` : `${Math.round(sig.remaining)}s`}
                        </span>
                      )}
                      <span className={`signal-dot ${dotClass}`} style={{ width: 10, height: 10 }}></span>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="glass-card">
              <h2 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldAlert size={16} color="var(--neon-red)" /> Signal Preemption Controls
              </h2>
              {notice && <p className={`notice ${notice.ok ? 'notice-good' : 'notice-bad'}`} style={{ marginBottom: 12 }}>{notice.text}</p>}
              {!operator && (
                <p className="notice notice-bad" style={{ marginBottom: 12 }}>
                  Signed in as a viewer: controls need the operator role.
                </p>
              )}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '16px' }}>
                {LANES.map((lane, i) => (
                  <button key={lane} className="btn-force" disabled={!operator} style={{ opacity: operator ? 1 : 0.5 }}
                    onClick={() => run(() => overrideLane(iid, lane, 30), `${APPROACHES[i]} forced green for 30 s`,
                      `Force ${APPROACHES[i]} green for 30 seconds? The AI is paused for that time.`)}>
                    Prioritize {APPROACHES[i]}
                  </button>
                ))}
              </div>
              <button className="btn-danger" disabled={!online || !operator}
                style={{ opacity: online && operator ? 1 : 0.5, marginBottom: '8px' }}
                onClick={() => run(() => holdAllRed(iid), 'All-red hold engaged',
                  'Hold every approach at RED until you resume AI control?')}>
                <AlertTriangle size={16} /> Engage All-Red Emergency Phase
              </button>
              <button className="btn-primary" disabled={!online || control === 'ai' || !operator}
                style={{ width: '100%', justifyContent: 'center', opacity: online && control !== 'ai' && operator ? 1 : 0.5 }}
                onClick={() => run(() => releaseToAI(iid), 'Control returned to the AI')}>
                <Play size={16} /> Resume AI Control
              </button>
            </div>
          </div>

          {/* Emergency vehicle priority */}
          <div className="glass-card">
            <h2 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Siren size={16} color="var(--neon-red)" /> Emergency Vehicle Priority
            </h2>
            {emergency ? (
              <div>
                <p style={{ fontSize: 14, marginBottom: 12 }}>
                  <strong>{APPROACHES[emergency.approach]}</strong> has priority green
                  ({emergency.source === 'detector' ? 'detected automatically' : 'requested by operator'}),
                  held {emergency.held_s}s of at most {emergency.max_s}s.
                </p>
                <button className="btn-primary" disabled={!operator}
                  style={{ width: '100%', justifyContent: 'center', opacity: operator ? 1 : 0.5 }}
                  onClick={() => run(() => clearEmergency(iid), 'Emergency priority ended', 'End emergency priority and resume the AI?')}>
                  End emergency priority
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)', width: '100%' }}>
                  An emergency vehicle seen on camera for 3 s gets green automatically. Use this when control is told
                  about one by radio or phone.
                </p>
                <select className="select-input" value={evLane} onChange={(e) => setEvLane(e.target.value)}
                  aria-label="Approach of the emergency vehicle">
                  {LANES.map((lane, i) => <option key={lane} value={lane}>{APPROACHES[i]}</option>)}
                </select>
                <button className="btn-emergency" disabled={!online || !operator} style={{ flex: 1, opacity: online && operator ? 1 : 0.5 }}
                  onClick={() => run(() => requestEmergency(iid, evLane, 30), 'Emergency priority requested',
                    `Give ${APPROACHES[Number(evLane.split('_')[1])]} emergency priority (up to 30 s)?`)}>
                  <Siren size={16} /> Give priority
                </button>
              </div>
            )}
          </div>

          {/* Recent events */}
          {(
            <div className="glass-card">
              <h2 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ListChecks size={16} color="var(--neon-blue)" /> Recent Events
              </h2>
              <div style={{ maxHeight: 320, overflowY: 'auto' }}>
                <EventLog events={events} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Trend of the approach's vehicle count: last 30 s against the 90 s before (FR-27).
function Trend({ trend, change }: { trend?: string; change?: number }) {
  if (!trend) return null;
  const title = `${trend === 'steady' ? 'Steady' : trend === 'up' ? 'Rising' : 'Falling'} (${change && change > 0 ? '+' : ''}${change} vehicles vs the previous 90 s)`;
  if (trend === 'up') return <span title={title} aria-label={title}><TrendingUp size={14} color="var(--neon-orange)" /></span>;
  if (trend === 'down') return <span title={title} aria-label={title}><TrendingDown size={14} color="var(--neon-green)" /></span>;
  return <span title={title} aria-label={title}><MoveRight size={14} color="var(--text-secondary)" /></span>;
}

function fmtHour(h?: number) {
  if (h === undefined || h === null) return '--:--';
  const hh = Math.floor(h);
  const mm = Math.floor((h - hh) * 60);
  return `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
}

function Stat({ label, value, sub }: { label: string; value: any; sub?: string }) {
  return (
    <div>
      <p style={{ color: 'var(--text-secondary)', fontSize: '13px', fontWeight: 500, marginBottom: '4px' }}>{label}</p>
      <p className="figure" style={{ fontSize: '18px' }}>{value}</p>
      {sub && <p style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>{sub}</p>}
    </div>
  );
}

function ZoneTile({ count, queue, signal }: { count?: number; queue?: number; signal?: string }) {
  const c = Math.round(count ?? 0);
  const q = Math.round(queue ?? 0);
  const colour = signal === 'GREEN' ? 'var(--neon-green)' : signal === 'YELLOW' ? 'var(--neon-orange)' : 'var(--neon-red)';
  return (
    <div style={{ width: '100%', height: '100%', background: 'radial-gradient(120% 90% at 50% 0%, #131D35, #070B16)', display: 'flex', alignItems: 'flex-end', gap: '3px', padding: '26px 16px 112px' }}>
      {Array.from({ length: Math.max(c, 1) }).slice(0, 24).map((_, k) => (
        <div key={k} style={{
          flex: 1, maxWidth: '14px', height: `${30 + (k % 3) * 6}%`, borderRadius: '3px',
          background: c === 0 ? 'transparent' : k < q ? colour : 'var(--neon-blue)', opacity: k < q ? 0.9 : 0.5,
        }} />
      ))}
    </div>
  );
}
