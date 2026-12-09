import React, { useState } from 'react';
import { Lock, LogIn } from 'lucide-react';
import { login, Session } from '../api/client';

interface Props {
  onLogin: (s: Session) => void;
}

export default function Login({ onLogin }: Props) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      onLogin(await login(username.trim(), password));
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Cannot reach the Signal-IQ server on port 8000.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: 420, paddingTop: '12vh' }}>
      <div style={{ textAlign: 'center', marginBottom: 32 }}>
        <span className="brand-mark large" aria-hidden="true" style={{ marginBottom: 18 }}><i /><i /><i /></span>
        <h1 className="text-gradient" style={{ fontSize: 52, fontWeight: 700, margin: '0 0 6px', lineHeight: 1.05 }}>Signal-IQ</h1>
        <p style={{ color: 'var(--text-secondary)', margin: 0, fontSize: 16 }}>Traffic control centre sign-in</p>
      </div>
      <form className="glass-card" onSubmit={submit}
        style={{ display: 'flex', flexDirection: 'column', gap: 14, position: 'relative', overflow: 'hidden' }}>
        <span aria-hidden="true" style={{ position: 'absolute', inset: '0 0 auto 0', height: 3, background: 'var(--grad-signal)' }} />
        <label className="field-label" htmlFor="username">Username</label>
        <input id="username" className="text-input" autoComplete="username" autoFocus
          value={username} onChange={(e) => setUsername(e.target.value)} />
        <label className="field-label" htmlFor="password">Password</label>
        <input id="password" className="text-input" type="password" autoComplete="current-password"
          value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <p className="notice notice-bad">{error}</p>}
        <button className="btn-primary" type="submit" disabled={busy || !username || !password}
          style={{ justifyContent: 'center', marginTop: 6, opacity: busy || !username || !password ? 0.6 : 1 }}>
          <LogIn size={16} /> {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <p style={{ color: 'var(--text-secondary)', fontSize: 12, display: 'flex', gap: 6, alignItems: 'center' }}>
          <Lock size={12} /> Viewers can watch and export; operators can also override signals.
        </p>
      </form>
    </div>
  );
}
