import axios from 'axios';

const BASE_URL = 'http://localhost:8000';

export const api = axios.create({
  baseURL: BASE_URL,
});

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
