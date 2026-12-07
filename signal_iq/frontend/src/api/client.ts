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

// Get current signal state
export const getSignalState = async () => {
  const res = await api.get('/signal');
  return res.data;
};

// Get metrics
export const getMetrics = async () => {
  const res = await api.get('/metrics');
  return res.data;
};

// Edge status per intersection id
export const getIntersections = async () => {
  const res = await api.get('/intersections');
  return res.data;
};

// ---- operator commands ----

// Override a lane
export const overrideLane = async (laneId: string, duration: number) => {
  const res = await api.post('/override', { lane_id: laneId, duration });
  return res.data;
};

export const holdAllRed = async () => {
  const res = await api.post('/override/all-red');
  return res.data;
};

export const releaseToAI = async () => {
  const res = await api.post('/override/release');
  return res.data;
};

export const requestEmergency = async (laneId: string, duration: number) => {
  const res = await api.post('/emergency', { lane_id: laneId, duration });
  return res.data;
};

export const clearEmergency = async () => {
  const res = await api.post('/emergency/clear');
  return res.data;
};

// ---- history ----

export const getEvents = async (limit = 50, minutes = 1440) => {
  const res = await api.get('/events', { params: { limit, minutes } });
  return res.data;
};

export const getAnalytics = async (minutes: number) => {
  const res = await api.get('/analytics', { params: { minutes } });
  return res.data;
};

// Download links cannot send headers, so the token goes in the query string.
export const exportUrl = (file: 'samples.csv' | 'events.csv' | 'report.pdf', minutes: number) =>
  `${BASE_URL}/export/${file}?minutes=${minutes}&token=${encodeURIComponent(session?.token || '')}`;

export const frameUrl = (intersectionId: string, lane: string, t: number) =>
  `${BASE_URL}/edge/${intersectionId}/frame/${lane}?t=${Math.floor(t)}`;

// WebSocket connection
export const connectWebSocket = (onMessage: (data: any) => void) => {
  const ws = new WebSocket('ws://localhost:8000/ws/live');
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
  };
  ws.onerror = (err) => console.error('WebSocket error:', err);
  return ws;
};
