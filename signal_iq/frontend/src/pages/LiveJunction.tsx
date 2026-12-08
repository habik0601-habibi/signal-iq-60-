import React, { useEffect, useMemo, useState } from 'react';
import { Siren, Eye, EyeOff, Cpu, Radio } from 'lucide-react';
import { APPROACHES } from '../data/intersections';
import { ApproachTable, controlHeadline, junctionName, roadNames } from '../components/junctionShared';
import { connectWebSocket, getEvents, getIntersections, sendAmbulance, canOperate, Session } from '../api/client';
import JunctionCanvas, { Scene } from '../components/JunctionCanvas';
import FootageView from '../components/FootageView';
import EventLog from '../components/EventLog';

type Tab = 'sim' | 'real';

export default function LiveJunction({ session }: { session: Session }) {
  const [tab, setTab] = useState<Tab>('sim');
  const [edges, setEdges] = useState<Record<string, any>>({});
  const [chosen, setChosen] = useState<Record<Tab, string>>({ sim: '', real: '' });

  useEffect(() => {
    const poll = () => getIntersections().then(setEdges).catch(() => setEdges({}));
    poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, []);

  const byKind = useMemo(() => {
    const online = Object.entries(edges).filter(([, e]) => e?.online);
    return {
      sim: online.filter(([, e]) => e.mode === 'simulation').map(([iid]) => iid).sort(),
      real: online.filter(([, e]) => e.mode !== 'simulation').map(([iid]) => iid).sort(),
    };
  }, [edges]);
  const options = byKind[tab];
  const iid = options.includes(chosen[tab]) ? chosen[tab] : options[0] || '';

  return (
    <div className="container lj">
      <div className="lj-head">
        <h1 className="lj-title">Live junction</h1>
        <div className="seg" role="tablist" aria-label="Choose the view">
          <button role="tab" aria-selected={tab === 'sim'} className={tab === 'sim' ? 'on' : ''} onClick={() => setTab('sim')}>
            Simulated traffic
          </button>
          <button role="tab" aria-selected={tab === 'real'} className={tab === 'real' ? 'on' : ''} onClick={() => setTab('real')}>
            Real junction footage
          </button>
        </div>
        {options.length > 1 && (
          <select className="select-input" value={iid} aria-label="Junction"
            onChange={(e) => setChosen({ ...chosen, [tab]: e.target.value })}>
            {options.map((o) => <option key={o} value={o}>{junctionName(o)}</option>)}
          </select>
        )}
      </div>

      {!iid ? (
        <div className="glass-card lj-empty">
          <Radio size={20} color="var(--text-secondary)" />
          {tab === 'sim' ? (
            <p>No simulated junction is running. Start one with <code>start_all.BAT</code>, or on its own with{' '}
              <code>python -m signal_iq.edge.edge_runner --sumo morning_rush</code>.</p>
          ) : (
            <p>No camera junction is running. Start one with <code>start_all.BAT</code>, or on its own with{' '}
              <code>python -m signal_iq.edge.edge_runner --id cam-001 --video N E S W</code> (four video files,
              camera numbers or RTSP addresses).</p>
          )}
        </div>
      ) : tab === 'sim' ? (
        <SimulatedView key={iid} iid={iid} session={session} />
      ) : (
        <FootageView key={iid} iid={iid} session={session} />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Simulated traffic
// ---------------------------------------------------------------------------

function SimulatedView({ iid, session }: { iid: string; session: Session }) {
  const [live, setLive] = useState<any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [zones, setZones] = useState(true);
  const [evLane, setEvLane] = useState(2);
  const [sent, setSent] = useState<{ lane: number; at: number } | null>(null);
  const [notice, setNotice] = useState<{ text: string; ok: boolean } | null>(null);
  const names = roadNames(iid);

  useEffect(() => {
    const ws = connectWebSocket(iid, setLive);
    return () => ws.close();
  }, [iid]);

  useEffect(() => {
    const poll = () => getEvents(iid, 10).then(setEvents).catch(() => {});
    poll();
    const id = setInterval(poll, 2500);
    return () => clearInterval(id);
  }, [iid]);

  const edge = live?.edge || {};
  const scene: Scene | null = edge.scene || null;
  const signalState = live?.signal_state || {};
  const metrics = live?.lane_metrics || {};
  const emergency = edge.online ? edge.emergency : null;
  const operator = canOperate(session);

  // The "on its way" note lasts until the edge reports the priority (or 45 s, if the ambulance never arrives).
  useEffect(() => {
    if (sent && (emergency || Date.now() - sent.at > 45000)) setSent(null);
  }, [sent, emergency, live]);

  const send = async () => {
    try {
      await sendAmbulance(iid, `lane_${evLane}`);
      setSent({ lane: evLane, at: Date.now() });
      setNotice(null);
    } catch (err: any) {
      setNotice({ text: err?.response?.data?.detail || 'The ambulance could not be sent.', ok: false });
    }
  };

  const control = emergency ? 'emergency' : edge.control;
  const headline = controlHeadline(edge, names);
  const decision = edge.decision;

  return (
    <div className="lj-grid">
      <div className="glass-card lj-stage">
        <div className="lj-stage-bar">
          <p className="lj-sub">
            {junctionName(iid)}, simulated in SUMO ({edge.perception?.replace(/^SUMO \((.*)\)$/, '$1').replace('_', ' ') || 'loading'}).
            Left-hand traffic, two lanes each way.
          </p>
          <button className="btn-ghost" onClick={() => setZones(!zones)} aria-pressed={zones}>
            {zones ? <EyeOff size={15} /> : <Eye size={15} />} {zones ? 'Hide camera zones' : 'Show camera zones'}
          </button>
        </div>
        <JunctionCanvas scene={scene} signalState={signalState} showZones={zones} roadNames={names}
          emergencyApproach={emergency ? emergency.approach : null} />
        <ul className="lj-legend" aria-label="Legend">
          <li><i className="sw sw-car" /> Car</li>
          <li><i className="sw sw-moto" /> Motorbike</li>
          <li><i className="sw sw-bus" /> Bus</li>
          <li><i className="sw sw-truck" /> Truck</li>
          <li><i className="sw sw-amb" /> Ambulance</li>
          {zones && <li><i className="sw sw-zone" /> Camera view (80 m)</li>}
        </ul>
      </div>

      <aside className="lj-side">
        <section className={`glass-card lj-control ${control === 'emergency' ? 'is-emergency' : ''}`}>
          <h2><Cpu size={16} /> {headline}</h2>
          {decision ? (
            <p className="lj-sub">
              Last decision: {decision.keep ? 'keep' : 'switch to'} {names[decision.approach]},{' '}
              {Math.max(0, Math.round((live?.timestamp || 0) - decision.at))} s ago. {edge.decisions} decisions so far,
              one every 5 s.
            </p>
          ) : <p className="lj-sub">Waiting for the first decision.</p>}
        </section>

        <section className="glass-card">
          <h2 className="lj-h2">Approaches</h2>
          <ApproachTable signalState={signalState} metrics={metrics} names={names} />
        </section>

        <section className="glass-card">
          <h2 className="lj-h2"><Siren size={16} color="var(--neon-red)" /> Emergency vehicle</h2>
          {emergency ? (
            <p className="lj-status lj-status-red">
              The ambulance on {names[emergency.approach]} was seen by the camera and has priority green
              ({emergency.held_s} s so far). The light returns to normal control once it has crossed.
            </p>
          ) : sent ? (
            <p className="lj-status">
              Ambulance on its way from {names[sent.lane]}. The light changes once the camera has seen it for 3 s.
            </p>
          ) : (
            <>
              <p className="lj-sub">Send an ambulance into the simulation and watch the signal give it a clear path.</p>
              <div className="seg seg-small" role="radiogroup" aria-label="Approach the ambulance comes from">
                {APPROACHES.map((a, i) => (
                  <button key={a} role="radio" aria-checked={evLane === i} className={evLane === i ? 'on' : ''}
                    onClick={() => setEvLane(i)}>{a}</button>
                ))}
              </div>
              <button className="btn-emergency lj-send" onClick={send} disabled={!operator}>
                <Siren size={16} /> Send ambulance
              </button>
              {!operator && <p className="lj-sub">Sending an ambulance needs the operator role.</p>}
            </>
          )}
          {edge.last_emergency && !emergency && !sent && (
            <p className="lj-sub lj-last">
              Last one: {names[edge.last_emergency.lane]}, green held {edge.last_emergency.held_s} s
              ({edge.last_emergency.reason}).
            </p>
          )}
          {notice && <p className={`notice ${notice.ok ? 'notice-good' : 'notice-bad'}`}>{notice.text}</p>}
        </section>

        <section className="glass-card">
          <h2 className="lj-h2">Recent events</h2>
          <div className="lj-events"><EventLog events={events} compact /></div>
        </section>
      </aside>
    </div>
  );
}
