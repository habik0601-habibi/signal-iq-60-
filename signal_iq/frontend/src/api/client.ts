import axios from 'axios';

const BASE_URL = 'http://localhost:8000';
const TOKEN_KEY = 'signaliq_token';

export interface Session {
  token: string;
  username: string;
  role: 'viewer' | 'operator' | 'admin';
}

export const api = axios.create({
  baseURL: BASE_URL,
});

// ---- session (token kept per browser; the dashboard works without it only for live status) ----

let onUnauthorized: () => void = () => {};

export const loadSession = (): Session | null => {
  try {
    const raw = localStorage.getItem(TOKEN_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
};

const saveSession = (s: Session | null) => {
  try {
    if (s) localStorage.setItem(TOKEN_KEY, JSON.stringify(s));
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* private window: session lasts until reload */
  }
};

let session: Session | null = loadSession();

export const setUnauthorizedHandler = (fn: () => void) => {
  onUnauthorized = fn;
};

api.interceptors.request.use((config) => {
  if (session) config.headers.Authorization = `Bearer ${session.token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && session) {
      session = null;
      saveSession(null);
      onUnauthorized();
    }
    return Promise.reject(err);
  },
);

export const login = async (username: string, password: string): Promise<Session> => {
  const res = await api.post('/auth/login', { username, password });
  session = res.data;
  saveSession(session);
  return res.data;
};

export const logout = () => {
  session = null;
  saveSession(null);
};

export const canOperate = (s: Session | null) => !!s && (s.role === 'operator' || s.role === 'admin');

// ---- live status ----

// Network-wide metrics over every online edge (or one junction)
export const getMetrics = async (intersectionId?: string) => {
  const res = await api.get('/metrics', { params: intersectionId ? { intersection_id: intersectionId } : {} });
  return res.data;
};

// Edge status per intersection id
export const getIntersections = async () => {
  const res = await api.get('/intersections');
  return res.data;
};

// ---- operator commands (each names the junction it is for) ----

const at = (intersectionId: string) => ({ params: { intersection_id: intersectionId } });

export const overrideLane = async (intersectionId: string, laneId: string, duration: number) => {
  const res = await api.post('/override', { lane_id: laneId, duration }, at(intersectionId));
  return res.data;
};

export const holdAllRed = async (intersectionId: string) => {
  const res = await api.post('/override/all-red', null, at(intersectionId));
  return res.data;
};

export const releaseToAI = async (intersectionId: string) => {
  const res = await api.post('/override/release', null, at(intersectionId));
  return res.data;
};

export const requestEmergency = async (intersectionId: string, laneId: string, duration: number) => {
  const res = await api.post('/emergency', { lane_id: laneId, duration }, at(intersectionId));
  return res.data;
};

// Simulation only: the SUMO edge sends an ambulance in on this approach (emergency-priority demonstration).
export const sendAmbulance = async (intersectionId: string, laneId: string) => {
  const res = await api.post('/simulation/emergency', { lane_id: laneId }, at(intersectionId));
  return res.data;
};

// Lane regions (M-03): polygons per approach camera, points normalised to 0-1.
export type LaneRegions = Record<string, number[][][]>;
export const getLanes = async (intersectionId: string) => {
  const res = await api.get('/lanes', at(intersectionId));
  return res.data as { version: number; regions: LaneRegions; edge_version: number | null };
};
export const saveLanes = async (intersectionId: string, regions: LaneRegions) => {
  const res = await api.put('/lanes', { regions }, at(intersectionId));
  return res.data as { version: number; regions: LaneRegions };
};

export const clearEmergency = async (intersectionId: string) => {
  const res = await api.post('/emergency/clear', null, at(intersectionId));
  return res.data;
};

// ---- history ----

export const getEvents = async (intersectionId: string, limit = 50, minutes = 1440) => {
  const res = await api.get('/events', { params: { intersection_id: intersectionId, limit, minutes } });
  return res.data;
};

export const getAnalytics = async (intersectionId: string, minutes: number) => {
  const res = await api.get('/analytics', { params: { intersection_id: intersectionId, minutes } });
  return res.data;
};

// Download links cannot send headers, so the token goes in the query string.
export const exportUrl = (file: 'samples.csv' | 'events.csv' | 'report.pdf', intersectionId: string, minutes: number) =>
  `${BASE_URL}/export/${file}?intersection_id=${encodeURIComponent(intersectionId)}&minutes=${minutes}` +
  `&token=${encodeURIComponent(session?.token || '')}`;

export const frameUrl = (intersectionId: string, lane: string, t: number) =>
  `${BASE_URL}/edge/${intersectionId}/frame/${lane}?t=${Math.floor(t)}`;

// ---- system settings and accounts (admin) ----

export interface SettingItem {
  key: string; value: number; default: number; min: number; max: number; label: string; unit: string; integer: boolean;
}

export const getSettings = async () => {
  const res = await api.get('/settings');
  return res.data as { settings: SettingItem[]; system: any };
};

export const saveSettings = async (changes: Record<string, number>) => {
  const res = await api.put('/settings', changes);
  return res.data as { settings: SettingItem[] };
};

export const getUsers = async () => {
  const res = await api.get('/auth/users');
  return res.data as Record<string, string>;
};

export const saveUser = async (username: string, password: string, role: string) => {
  const res = await api.post('/auth/users', { username, password, role });
  return res.data as Record<string, string>;
};

export const deleteUser = async (username: string) => {
  const res = await api.delete(`/auth/users/${encodeURIComponent(username)}`);
  return res.data as Record<string, string>;
};

// WebSocket stream for one junction
export const connectWebSocket = (intersectionId: string, onMessage: (data: any) => void) => {
  const ws = new WebSocket(`ws://localhost:8000/ws/live?intersection_id=${encodeURIComponent(intersectionId)}`);
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
  };
  // Closing a socket that is still connecting (React StrictMode mounts pages twice in development)
  // fires an error event; only report errors on sockets we did not close ourselves.
  let closedByUs = false;
  const close = ws.close.bind(ws);
  ws.close = (...args: Parameters<WebSocket['close']>) => { closedByUs = true; close(...args); };
  ws.onerror = (err) => { if (!closedByUs) console.error('WebSocket error:', err); };
  return ws;
};
