import React, { useEffect, useState } from 'react';
import { RotateCcw, Save, Trash2, UserPlus } from 'lucide-react';
import { deleteUser, getSettings, getUsers, saveSettings, saveUser, Session, SettingItem } from '../api/client';
import { intersections } from '../data/intersections';

// System settings screen (FR-32): alert thresholds, accounts and system information.
// Signal-timing safety limits are deliberately not editable here; they belong to the edge and the Arduino.
export default function Settings({ session }: { session: Session }) {
  const admin = session.role === 'admin';
  const [items, setItems] = useState<SettingItem[]>([]);
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [system, setSystem] = useState<any>(null);
  const [users, setUsers] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<{ text: string; ok: boolean } | null>(null);
  const [nu, setNu] = useState({ username: '', password: '', role: 'viewer' });

  const flash = (text: string, ok: boolean) => {
    setNotice({ text, ok });
    setTimeout(() => setNotice(null), 4000);
  };
  const fail = (e: any) => flash(e?.response?.data?.detail?.toString?.() || 'Request failed', false);

  const apply = (list: SettingItem[]) => {
    setItems(list);
    setDraft(Object.fromEntries(list.map((s) => [s.key, String(s.value)])));
  };

  useEffect(() => {
    getSettings().then((d) => { apply(d.settings); setSystem(d.system); }).catch(fail);
    if (admin) getUsers().then(setUsers).catch(fail);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admin]);

  const changed = items.filter((s) => draft[s.key] !== String(s.value));

  const save = () => {
    const body = Object.fromEntries(changed.map((s) => [s.key, Number(draft[s.key])]));
    saveSettings(body).then((d) => { apply(d.settings); flash('Settings saved and applied', true); }).catch(fail);
  };

  const addUser = (e: React.FormEvent) => {
    e.preventDefault();
    saveUser(nu.username.trim(), nu.password, nu.role)
      .then((u) => { setUsers(u); setNu({ username: '', password: '', role: 'viewer' }); flash(`Account ${nu.username} saved`, true); })
      .catch(fail);
  };

  const removeUser = (name: string) => {
    if (!window.confirm(`Remove the account "${name}"? They will be signed out.`)) return;
    deleteUser(name).then((u) => { setUsers(u); flash(`Account ${name} removed`, true); }).catch(fail);
  };

  const name = (iid: string) => intersections.find((i) => i.id === iid)?.name || iid;

  return (
    <div className="container" style={{ maxWidth: 1000 }}>
      <h1 style={{ fontSize: 36, fontWeight: 700, margin: '0 0 4px', lineHeight: 1.1 }}>System settings</h1>
      <p style={{ color: 'var(--text-secondary)', fontSize: 15, marginBottom: 24 }}>
        {admin ? 'Changes apply immediately and are written to the event log.' : 'Read-only: changing settings needs the admin role.'}
      </p>
      {notice && <p className={`notice ${notice.ok ? 'notice-good' : 'notice-bad'}`} style={{ marginBottom: 16 }}>{notice.text}</p>}

      <div className="glass-card" style={{ marginBottom: 24 }}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>Alerts and labels</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginBottom: 8 }}>
          Minimum green, yellow and all-red times are safety limits enforced by the edge controller and the
          signal hardware, so they cannot be changed from the dashboard.
        </p>
        {items.map((s) => (
          <div key={s.key} className="settings-row">
            <label htmlFor={`set-${s.key}`}>
              {s.label}
              <span style={{ color: 'var(--text-secondary)', fontSize: 12 }}> (default {s.default}, {s.min}–{s.max})</span>
            </label>
            <input id={`set-${s.key}`} className="text-input monospace" type="number" disabled={!admin}
              min={s.min} max={s.max} step={s.integer ? 1 : 0.5}
              value={draft[s.key] ?? ''} onChange={(e) => setDraft({ ...draft, [s.key]: e.target.value })} />
            <span style={{ color: 'var(--text-secondary)', fontSize: 13 }}>{s.unit}</span>
          </div>
        ))}
        {admin && (
          <div style={{ display: 'flex', gap: 8, marginTop: 16 }}>
            <button className="btn-primary" disabled={!changed.length} style={{ opacity: changed.length ? 1 : 0.5 }} onClick={save}>
              <Save size={15} /> Save {changed.length ? `(${changed.length})` : ''}
            </button>
            <button className="btn-secondary"
              onClick={() => setDraft(Object.fromEntries(items.map((s) => [s.key, String(s.default)])))}>
              <RotateCcw size={15} /> Fill in defaults
            </button>
          </div>
        )}
      </div>

      {admin && (
        <div className="glass-card" style={{ marginBottom: 24 }}>
          <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12 }}>Accounts</h2>
          <table className="event-table" style={{ marginBottom: 16 }}>
            <thead><tr><th>User</th><th>Role</th><th /></tr></thead>
            <tbody>
              {Object.entries(users).map(([u, role]) => (
                <tr key={u}>
                  <td>{u}{u === session.username && <span style={{ color: 'var(--text-secondary)' }}> (you)</span>}</td>
                  <td><span className="kind-tag kind-system">{role}</span></td>
                  <td style={{ textAlign: 'right' }}>
                    {u !== session.username && (
                      <button className="nav-tab" onClick={() => removeUser(u)} aria-label={`Remove ${u}`}>
                        <Trash2 size={14} /> Remove
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <form onSubmit={addUser} style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            <input className="text-input" placeholder="username" aria-label="New username" value={nu.username}
              onChange={(e) => setNu({ ...nu, username: e.target.value })} required pattern="[A-Za-z0-9_.\-]+" />
            <input className="text-input" type="password" placeholder="password (6+ characters)" aria-label="New password"
              value={nu.password} onChange={(e) => setNu({ ...nu, password: e.target.value })} required minLength={6} />
            <select className="select-input" value={nu.role} onChange={(e) => setNu({ ...nu, role: e.target.value })} aria-label="Role">
              <option value="viewer">viewer</option>
              <option value="operator">operator</option>
              <option value="admin">admin</option>
            </select>
            <button className="btn-primary" type="submit"><UserPlus size={15} /> Add / update</button>
          </form>
          <p style={{ color: 'var(--text-secondary)', fontSize: 12, marginTop: 8 }}>
            Saving an existing username replaces its password and role.
          </p>
        </div>
      )}

      {system && (
        <div className="glass-card">
          <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12 }}>System</h2>
          <table className="event-table">
            <tbody>
              <tr><td>Server version</td><td className="monospace">{system.version}</td></tr>
              <tr><td>Server uptime</td><td className="monospace">{Math.round(system.uptime_seconds / 60)} min</td></tr>
              <tr><td>Sign-in required</td><td>{system.auth_enabled ? 'yes' : 'no'}</td></tr>
              <tr><td>Traffic log</td><td className="monospace" style={{ wordBreak: 'break-all' }}>{system.traffic_log}</td></tr>
              <tr><td>Sample interval</td><td className="monospace">{system.sample_every_s} s</td></tr>
              <tr>
                <td>Edge controllers seen</td>
                <td>
                  {Object.keys(system.edges || {}).length === 0 ? 'none since the server started' :
                    Object.entries(system.edges).map(([iid, on]) => (
                      <span key={iid} className={`badge ${on ? 'active' : 'offline'}`} style={{ marginRight: 6 }}>
                        {name(iid)}: {on ? 'online' : 'offline'}
                      </span>
                    ))}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
