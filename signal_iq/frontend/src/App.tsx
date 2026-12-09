import React, { useEffect, useState } from 'react';
import { BarChart3, LayoutGrid, LogOut, MonitorPlay, Settings as SettingsIcon, UserCircle } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import IntersectionDetail from './pages/IntersectionDetail';
import Analytics from './pages/Analytics';
import Login from './pages/Login';
import Settings from './pages/Settings';
import LiveJunction from './pages/LiveJunction';
import { Intersection } from './data/intersections';
import { loadSession, logout, Session, setUnauthorizedHandler } from './api/client';

type View = 'dashboard' | 'live' | 'analytics' | 'settings';

function App() {
  const [session, setSession] = useState<Session | null>(loadSession());
  const [view, setView] = useState<View>('dashboard');
  const [selectedIntersection, setSelectedIntersection] = useState<Intersection | null>(null);

  useEffect(() => {
    setUnauthorizedHandler(() => setSession(null));   // expired token or server restarted with new accounts
  }, []);

  if (!session) {
    return <Login onLogin={setSession} />;
  }

  const go = (v: View) => {
    setView(v);
    setSelectedIntersection(null);
  };

  return (
    <div>
      <header className="top-bar">
        <div className="top-bar-inner">
          <span className="brand">
            <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
            Signal-IQ
          </span>
          <button className={`nav-tab ${view === 'dashboard' ? 'active' : ''}`} onClick={() => go('dashboard')}>
            <LayoutGrid size={15} /> Intersections
          </button>
          <button className={`nav-tab ${view === 'live' ? 'active' : ''}`} onClick={() => go('live')}>
            <MonitorPlay size={15} /> Live junction
          </button>
          <button className={`nav-tab ${view === 'analytics' ? 'active' : ''}`} onClick={() => go('analytics')}>
            <BarChart3 size={15} /> Analytics &amp; reports
          </button>
          <button className={`nav-tab ${view === 'settings' ? 'active' : ''}`} onClick={() => go('settings')}>
            <SettingsIcon size={15} /> Settings
          </button>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 12, fontSize: 14 }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-secondary)' }}>
              <UserCircle size={16} /> {session.username}
              <span className="kind-tag kind-system">{session.role}</span>
            </span>
            <button className="nav-tab" onClick={() => { logout(); setSession(null); }}>
              <LogOut size={15} /> Sign out
            </button>
          </div>
        </div>
      </header>

      {view === 'live' ? (
        <LiveJunction session={session} />
      ) : view === 'settings' ? (
        <Settings session={session} />
      ) : view === 'analytics' ? (
        <Analytics />
      ) : selectedIntersection ? (
        <IntersectionDetail
          intersection={selectedIntersection}
          session={session}
          onBack={() => setSelectedIntersection(null)}
        />
      ) : (
        <Dashboard onSelect={setSelectedIntersection} />
      )}
    </div>
  );
}

export default App;
