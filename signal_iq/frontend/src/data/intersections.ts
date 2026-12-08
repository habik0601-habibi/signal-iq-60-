export interface Intersection {
  id: string;
  name: string;
  location: string;
  status: 'active' | 'offline' | 'manual';
  roads: string[];
  cameras: number;
}

// The intersection served by the edge controller in the demo (matches INTERSECTION_ID in config.py).
export const EDGE_INTERSECTION_ID = 'int-001';

// lane_0..lane_3 are always the approaches in this order.
export const APPROACHES = ['North', 'East', 'South', 'West'];

// roads[] are listed in APPROACHES order.
export const intersections: Intersection[] = [
  {
    id: 'int-001',
    name: 'Faizabad Interchange',
    location: 'Islamabad',
    status: 'active',
    roads: ['Murree Road (North)', 'Islamabad Highway', 'Murree Road (South)', 'IJP Road'],
    cameras: 4,
  },
  {
    id: 'int-002',
    name: 'Zero Point',
    location: 'Islamabad',
    status: 'active',
    roads: ['Kashmir Highway (East)', 'Kashmir Highway (West)', 'Islamabad Highway', 'Faisal Avenue'],
    cameras: 4,
  },
  {
    id: 'int-003',
    name: 'Peshawar Mor',
    location: 'Islamabad',
    status: 'manual',
    roads: ['Kashmir Highway', '9th Avenue (North)', '9th Avenue (South)'],
    cameras: 3,
  },
  {
    id: 'int-004',
    name: 'Koral Interchange',
    location: 'Islamabad',
    status: 'offline',
    roads: ['Islamabad Highway (North)', 'Islamabad Highway (South)', 'Lehtrar Road', 'Airport Road'],
    cameras: 4,
  },
  {
    id: 'cam-001',
    name: 'Camera junction (recorded footage)',
    location: 'Islamabad Safe City clips, shadow mode',
    status: 'offline',
    roads: ['Safe City camera 1', 'Safe City camera 2', 'Safe City camera 3', 'Safe City camera 4'],
    cameras: 4,
  },
];
