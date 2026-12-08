import React, { useEffect, useRef, useState } from 'react';
import { Cpu, PenLine, Undo2, Trash2, Check, X } from 'lucide-react';
import { APPROACHES } from '../data/intersections';
import {
  connectWebSocket, frameUrl, getEvents, getLanes, saveLanes, canOperate, LaneRegions, Session,
} from '../api/client';
import { ApproachTable, controlHeadline, junctionName, roadNames } from './junctionShared';
import EventLog from './EventLog';

// Lane colours match the edge's drawing (signal_iq/edge/perception.py LANE_COLOURS).
const LANE_COLOURS = ['#38bfff', '#22c55e', '#f59e0b', '#a78bfa'];

export default function FootageView({ iid, session }: { iid: string; session: Session }) {
  const [live, setLive] = useState<any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [lanes, setLanes] = useState<{ version: number; regions: LaneRegions; edge_version: number | null } | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const names = roadNames(iid);
  const operator = canOperate(session);

  useEffect(() => {
    const ws = connectWebSocket(iid, setLive);
    return () => ws.close();
  }, [iid]);

  useEffect(() => {
    const poll = () => {
      getEvents(iid, 8).then(setEvents).catch(() => {});
      getLanes(iid).then(setLanes).catch(() => {});
    };
    poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, [iid]);

  const edge = live?.edge || {};
  const frames: string[] = edge.frames || [];
  const ts = live?.timestamp || 0;
  const metrics = live?.lane_metrics || {};
  const signalState = live?.signal_state || {};
  const decision = edge.decision;
  const pending = lanes && lanes.version > 0 && lanes.edge_version !== lanes.version;

  return (
    <>
      <div className="lj-grid">
        <div className="glass-card lj-stage">
          <div className="lj-stage-bar">
            <p className="lj-sub">
              {junctionName(iid)}. Vehicles are detected and tracked on every camera with the fine-tuned YOLOv8 model.
              The AI decides from these counts; on recorded footage its decisions are shown, not applied.
            </p>
          </div>
          <div className="cams">
            {APPROACHES.map((a, i) => {
              const lane = `lane_${i}`;
              const m = metrics[lane] || {};
              const regions = lanes?.regions?.[lane] || [];
              const perLane: any[] = m.lanes || [];
              return (
                <figure key={lane} className="cam">
                  <div className="cam-img">
                    {frames.includes(lane)
                      ? <img src={frameUrl(iid, lane, ts)} alt={`Camera on ${names[i]} with detected vehicles`} />
                      : <span className="cam-wait">Waiting for the camera</span>}
                    <span className={`cam-light lamp lamp-${(signalState[lane]?.signal || 'RED').toLowerCase()}`}
                      aria-label={`Signal ${signalState[lane]?.signal || 'RED'}`} />
                  </div>
                  <figcaption>
                    <div>
                      <strong>{a}</strong> <span className="lj-sub">{names[i]}</span>
                      <p className="cam-stats">
                        {Math.round(m.count ?? 0)} vehicles, {Math.round(m.queue_length ?? 0)} stopped
                        {regions.length > 0 && perLane.length > 0 && (
                          <> ({perLane.map((l, k) => (
                            <span key={k} style={{ color: LANE_COLOURS[k % 4] }}>lane {k + 1}: {l.count}{k < perLane.length - 1 ? ', ' : ''}</span>
                          ))})</>
                        )}
                      </p>
                    </div>
                    {operator && (
                      <button className="btn-ghost" onClick={() => setEditing(i)} disabled={!frames.includes(lane)}>
                        <PenLine size={14} /> {regions.length ? 'Edit lanes' : 'Draw lanes'}
                      </button>
                    )}
                  </figcaption>
                </figure>
              );
            })}
          </div>
          {pending && <p className="lj-sub">Lane regions saved; waiting for the edge to pick them up.</p>}
        </div>

        <aside className="lj-side">
          <section className="glass-card lj-control">
            <h2><Cpu size={16} /> {controlHeadline(edge, names)}</h2>
            {decision ? (
              <p className="lj-sub">
                Last decision: {decision.keep ? 'keep' : 'switch to'} {names[decision.approach]},{' '}
                {Math.max(0, Math.round(ts - decision.at))} s ago.
              </p>
            ) : <p className="lj-sub">Waiting for the first decision.</p>}
          </section>
          <section className="glass-card">
            <h2 className="lj-h2">Approaches</h2>
            <ApproachTable signalState={signalState} metrics={metrics} names={names} />
          </section>
          <section className="glass-card">
            <h2 className="lj-h2">Lane regions</h2>
            <p className="lj-sub">
              Draw one area per lane on a camera. Vehicles are then counted per lane, and anything outside the lanes
              (parked cars, the other carriageway) is ignored. A camera without lanes counts its whole picture.
            </p>
          </section>
          <section className="glass-card">
            <h2 className="lj-h2">Recent events</h2>
            <div className="lj-events"><EventLog events={events} compact /></div>
          </section>
        </aside>
      </div>

      {editing !== null && lanes && (
        <LaneEditor
          title={`${APPROACHES[editing]} camera, ${names[editing]}`}
          image={frameUrl(iid, `lane_${editing}`, ts)}
          initial={lanes.regions[`lane_${editing}`] || []}
          onCancel={() => setEditing(null)}
          onSave={async (polys) => {
            const next = { ...lanes.regions, [`lane_${editing}`]: polys };
            if (!polys.length) delete next[`lane_${editing}`];
            const saved = await saveLanes(iid, next);
            setLanes({ ...saved, edge_version: lanes.edge_version });
            setEditing(null);
          }}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------------------
// Lane editor: click to place corners, finish a lane, save.
// ---------------------------------------------------------------------------

function LaneEditor({ title, image, initial, onSave, onCancel }: {
  title: string; image: string; initial: number[][][];
  onSave: (polys: number[][][]) => Promise<void>; onCancel: () => void;
}) {
  const [polys, setPolys] = useState<number[][][]>(initial);
  const [draft, setDraft] = useState<number[][]>([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const frozen = useRef(image);                // keep one still frame while drawing
  const dialog = useRef<HTMLDivElement>(null);

  useEffect(() => {
    dialog.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onCancel(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onCancel]);

  const click = (e: React.MouseEvent<SVGSVGElement>) => {
    if (polys.length >= 4 && !draft.length) { setError('A camera can have at most 4 lanes.'); return; }
    const r = e.currentTarget.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    const y = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    setDraft([...draft, [Number(x.toFixed(4)), Number(y.toFixed(4))]]);
    setError('');
  };
  const finish = () => {
    if (draft.length < 3) { setError('A lane needs at least 3 corners.'); return; }
    setPolys([...polys, draft]);
    setDraft([]);
  };
  const save = async () => {
    if (draft.length) { setError('Finish or undo the lane you are drawing first.'); return; }
    setSaving(true);
    try {
      await onSave(polys);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'The lanes could not be saved.');
      setSaving(false);
    }
  };
  const pts = (p: number[][]) => p.map(([x, y]) => `${x * 1000},${y * 1000}`).join(' ');
  const centre = (p: number[][]) => [1000 * p.reduce((t, q) => t + q[0], 0) / p.length, 1000 * p.reduce((t, q) => t + q[1], 0) / p.length];

  return (
    <div className="modal-backdrop" onClick={onCancel}>
      <div className="modal glass-card" role="dialog" aria-modal="true" aria-label={`Lane regions: ${title}`}
        tabIndex={-1} ref={dialog} onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2 className="lj-h2">Lane regions: {title}</h2>
          <button className="btn-ghost" onClick={onCancel} aria-label="Close without saving"><X size={16} /></button>
        </div>
        <p className="lj-sub">
          Click the corners of one lane, from the stop line back along the road, then press Finish lane.
          Repeat for each lane (up to 4).
        </p>
        <div className="lane-canvas">
          <img src={frozen.current} alt="Still frame from this camera" />
          <svg viewBox="0 0 1000 1000" preserveAspectRatio="none" onClick={click}>
            {polys.map((p, k) => (
              <g key={k}>
                <polygon points={pts(p)} fill={LANE_COLOURS[k % 4]} fillOpacity={0.22} stroke={LANE_COLOURS[k % 4]} strokeWidth={4} />
                <text x={centre(p)[0]} y={centre(p)[1]} fill="#f8fafc" stroke="#0f172a" strokeWidth={6} paintOrder="stroke"
                  textAnchor="middle" dominantBaseline="middle" fontSize={34} fontWeight={600}>
                  Lane {k + 1}
                </text>
              </g>
            ))}
            {draft.length > 0 && (
              <>
                <polyline points={pts(draft)} fill="none" stroke="#f8fafc" strokeWidth={4} strokeDasharray="12 8" />
                {draft.map(([x, y], k) => <circle key={k} cx={x * 1000} cy={y * 1000} r={9} fill="#f8fafc" />)}
              </>
            )}
          </svg>
        </div>
        {error && <p className="notice notice-bad">{error}</p>}
        <div className="modal-actions">
          <button className="btn-primary" onClick={finish} disabled={draft.length < 3}><Check size={15} /> Finish lane</button>
          <button className="btn-ghost" onClick={() => setDraft(draft.slice(0, -1))} disabled={!draft.length}>
            <Undo2 size={15} /> Undo corner
          </button>
          <button className="btn-ghost" onClick={() => setPolys(polys.slice(0, -1))} disabled={!polys.length || draft.length > 0}>
            <Trash2 size={15} /> Remove last lane
          </button>
          <span className="spacer" />
          <button className="btn-ghost" onClick={onCancel}>Cancel</button>
          <button className="btn-primary" onClick={save} disabled={saving}>
            {saving ? 'Saving' : polys.length ? `Save ${polys.length} lane${polys.length > 1 ? 's' : ''}` : 'Save (whole picture)'}
          </button>
        </div>
      </div>
    </div>
  );
}
