import React, { useEffect, useRef } from 'react';

interface Props {
  signalState: any;
  laneMetrics: any;
}

interface Car {
  id: number;
  x: number;
  y: number;
  targetX: number;
  targetY: number;
  lane: string;
  direction: 'north' | 'south' | 'east' | 'west';
  laneOffset: number; // which lane column (0 or 1)
  stopped: boolean;
  passedCenter: boolean;
}

let carIdCounter = 0;

const W = 400;
const H = 400;
const CX = W / 2;
const CY = H / 2;
const RW = 80;          // total road width
const LANE_W = RW / 2;  // each lane is half road width
const CAR_R = 5;
const CAR_SPEED = 0.6;  // slow and realistic

// Stop line positions (where cars must stop at red)
const STOP = {
  north: CY - RW / 2 - 10,
  south: CY + RW / 2 + 10,
  east:  CX + RW / 2 + 10,
  west:  CX - RW / 2 - 10,
};

// Lane center X/Y for each direction
// North/South traffic: two lanes side by side horizontally
// East/West traffic: two lanes side by side vertically
const getLaneX = (direction: string, laneOffset: number) => {
  if (direction === 'north') return CX - LANE_W / 2; // incoming from north = left lane
  if (direction === 'south') return CX + LANE_W / 2; // incoming from south = right lane
  if (direction === 'east')  return CX + LANE_W / 2; // irrelevant for east/west
  if (direction === 'west')  return CX - LANE_W / 2;
  return CX;
};

const getLaneY = (direction: string) => {
  if (direction === 'east') return CY - LANE_W / 2;  // incoming from east = top lane
  if (direction === 'west') return CY + LANE_W / 2;  // incoming from west = bottom lane
  return CY;
};

export default function AerialView({ signalState, laneMetrics }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const carsRef   = useRef<Car[]>([]);
  const frameRef  = useRef<number>(0);
  const signalRef = useRef<any>(signalState);

  // Keep signal ref in sync
  useEffect(() => {
    signalRef.current = signalState;
  }, [signalState]);

  // Spawn cars periodically
  useEffect(() => {
    const directions: Array<{ dir: 'north'|'south'|'east'|'west', lane: string }> = [
      { dir: 'north', lane: 'lane_0' },
      { dir: 'east',  lane: 'lane_1' },
      { dir: 'south', lane: 'lane_2' },
      { dir: 'west',  lane: 'lane_3' },
    ];

    const spawnCar = (dir: 'north'|'south'|'east'|'west', lane: string) => {
      // Count existing cars in this lane
      const laneCars = carsRef.current.filter(c => c.direction === dir && !c.passedCenter);
      if (laneCars.length >= 8) return; // max 8 queued cars per lane

      let x = 0, y = 0;
      const laneX = getLaneX(dir, 0);
      const laneY = getLaneY(dir);

      if (dir === 'north') { x = laneX; y = -10; }
      if (dir === 'south') { x = laneX; y = H + 10; }
      if (dir === 'east')  { x = W + 10; y = laneY; }
      if (dir === 'west')  { x = -10; y = laneY; }

      const car: Car = {
        id: carIdCounter++,
        x, y,
        targetX: x,
        targetY: y,
        lane,
        direction: dir,
        laneOffset: 0,
        stopped: false,
        passedCenter: false,
      };
      carsRef.current.push(car);
    };

    const interval = setInterval(() => {
      directions.forEach(({ dir, lane }) => {
        if (Math.random() < 0.4) spawnCar(dir, lane);
      });
    }, 1200);

    return () => clearInterval(interval);
  }, []);

  // Main animation loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const getSignalColor = (lane: string) => {
      const sig = signalRef.current?.[lane]?.signal;
      if (sig === 'GREEN')  return '#22c55e';
      if (sig === 'YELLOW') return '#f59e0b';
      return '#ef4444';
    };

    const isGreen = (lane: string) => signalRef.current?.[lane]?.signal === 'GREEN';

    const draw = () => {
      // --- Background ---
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(0, 0, W, H);

      // --- Grass / pavement areas ---
      ctx.fillStyle = '#1a2e1a';
      ctx.fillRect(0, 0, CX - RW/2, CY - RW/2);
      ctx.fillRect(CX + RW/2, 0, W - CX - RW/2, CY - RW/2);
      ctx.fillRect(0, CY + RW/2, CX - RW/2, H - CY - RW/2);
      ctx.fillRect(CX + RW/2, CY + RW/2, W - CX - RW/2, H - CY - RW/2);

      // --- Roads ---
      ctx.fillStyle = '#2d3748';
      ctx.fillRect(CX - RW/2, 0, RW, H);       // vertical
      ctx.fillRect(0, CY - RW/2, W, RW);       // horizontal

      // --- Center box ---
      ctx.fillStyle = '#374151';
      ctx.fillRect(CX - RW/2, CY - RW/2, RW, RW);

      // --- Lane dividers (dashed center lines) ---
      ctx.strokeStyle = '#f59e0b';
      ctx.lineWidth = 1.5;
      ctx.setLineDash([8, 8]);

      // Vertical center line (divides north/south lanes)
      ctx.beginPath();
      ctx.moveTo(CX, 0);
      ctx.lineTo(CX, CY - RW/2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(CX, CY + RW/2);
      ctx.lineTo(CX, H);
      ctx.stroke();

      // Horizontal center line (divides east/west lanes)
      ctx.beginPath();
      ctx.moveTo(0, CY);
      ctx.lineTo(CX - RW/2, CY);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(CX + RW/2, CY);
      ctx.lineTo(W, CY);
      ctx.stroke();

      ctx.setLineDash([]);

      // --- Sidewalk edges ---
      ctx.strokeStyle = '#4b5563';
      ctx.lineWidth = 2;
      // Vertical road edges
      ctx.beginPath(); ctx.moveTo(CX - RW/2, 0); ctx.lineTo(CX - RW/2, CY - RW/2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(CX + RW/2, 0); ctx.lineTo(CX + RW/2, CY - RW/2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(CX - RW/2, CY + RW/2); ctx.lineTo(CX - RW/2, H); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(CX + RW/2, CY + RW/2); ctx.lineTo(CX + RW/2, H); ctx.stroke();
      // Horizontal road edges
      ctx.beginPath(); ctx.moveTo(0, CY - RW/2); ctx.lineTo(CX - RW/2, CY - RW/2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, CY + RW/2); ctx.lineTo(CX - RW/2, CY + RW/2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(CX + RW/2, CY - RW/2); ctx.lineTo(W, CY - RW/2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(CX + RW/2, CY + RW/2); ctx.lineTo(W, CY + RW/2); ctx.stroke();

      // --- Signal barriers ---
      const barriers = [
        { lane: 'lane_0', x1: CX - RW/2, y1: STOP.north, x2: CX,       y2: STOP.north }, // north incoming = left half
        { lane: 'lane_2', x1: CX,        y1: STOP.south, x2: CX + RW/2, y2: STOP.south }, // south incoming = right half
        { lane: 'lane_1', x1: STOP.east, y1: CY - RW/2,  x2: STOP.east, y2: CY         }, // east incoming = top half
        { lane: 'lane_3', x1: STOP.west, y1: CY,          x2: STOP.west, y2: CY + RW/2  }, // west incoming = bottom half
      ];

      barriers.forEach(({ lane, x1, y1, x2, y2 }) => {
        ctx.strokeStyle = getSignalColor(lane);
        ctx.lineWidth = 4;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
      });

      // --- Update and draw cars ---
      const CAR_GAP = CAR_R * 2 + 6; // minimum gap between cars

      // Sort cars by position (closest to stop line first) for queuing logic
      const northCars = carsRef.current.filter(c => c.direction === 'north' && !c.passedCenter).sort((a, b) => b.y - a.y);
      const southCars = carsRef.current.filter(c => c.direction === 'south' && !c.passedCenter).sort((a, b) => a.y - b.y);
      const eastCars  = carsRef.current.filter(c => c.direction === 'east'  && !c.passedCenter).sort((a, b) => a.x - b.x);
      const westCars  = carsRef.current.filter(c => c.direction === 'west'  && !c.passedCenter).sort((a, b) => b.x - a.x);

      const moveCar = (car: Car, idx: number, queue: Car[], stopVal: number, axis: 'x'|'y', positiveDir: boolean) => {
  const green = isGreen(car.lane);

  // Check if car has already crossed the stop line
  const crossedStopLine = axis === 'y'
    ? (positiveDir ? car.y >= stopVal : car.y <= stopVal)
    : (positiveDir ? car.x >= stopVal : car.x <= stopVal);

  // Calculate queue stop position behind the car ahead
  let stopPos = stopVal;
  if (idx > 0) {
    const carAhead = queue[idx - 1];
    stopPos = axis === 'y'
      ? (positiveDir ? carAhead.y - CAR_GAP : carAhead.y + CAR_GAP)
      : (positiveDir ? carAhead.x - CAR_GAP : carAhead.x + CAR_GAP);
  }

  const atStop = axis === 'y'
    ? (positiveDir ? car.y >= stopPos - 1 : car.y <= stopPos + 1)
    : (positiveDir ? car.x >= stopPos - 1 : car.x <= stopPos + 1);

  // Once past stop line → always move, ignore red light
  if (crossedStopLine) {
    car.stopped = false;
    if (axis === 'y') car.y += positiveDir ? CAR_SPEED : -CAR_SPEED;
    else car.x += positiveDir ? CAR_SPEED : -CAR_SPEED;
  } else if (!green && idx === 0 && atStop) {
    // First car at red — stop
    car.stopped = true;
  } else if (atStop && idx > 0) {
    // Car behind another — stop
    car.stopped = true;
  } else {
    // Move normally
    car.stopped = false;
    if (axis === 'y') car.y += positiveDir ? CAR_SPEED : -CAR_SPEED;
    else car.x += positiveDir ? CAR_SPEED : -CAR_SPEED;
  }

  // Check if past intersection center — mark for removal
  if (axis === 'y') {
    if (positiveDir && car.y > CY + RW/2 + 40) car.passedCenter = true;
    if (!positiveDir && car.y < CY - RW/2 - 40) car.passedCenter = true;
  } else {
    if (positiveDir && car.x > CX + RW/2 + 40) car.passedCenter = true;
    if (!positiveDir && car.x < CX - RW/2 - 40) car.passedCenter = true;
  }
};

      // Move all queues
      northCars.forEach((car, i) => moveCar(car, i, northCars, STOP.north, 'y', true));
      southCars.forEach((car, i) => moveCar(car, i, southCars, STOP.south, 'y', false));
      eastCars.forEach( (car, i) => moveCar(car, i, eastCars,  STOP.east,  'x', false));
      westCars.forEach( (car, i) => moveCar(car, i, westCars,  STOP.west,  'x', true));

      // Draw all cars
      carsRef.current.forEach(car => {
        // Glow effect
        ctx.shadowColor = car.stopped ? '#ef4444' : '#60a5fa';
        ctx.shadowBlur = 6;

        ctx.beginPath();
        ctx.arc(car.x, car.y, CAR_R, 0, Math.PI * 2);
        ctx.fillStyle = car.stopped ? '#93c5fd' : '#3b82f6';
        ctx.fill();

        ctx.shadowBlur = 0;
      });

      // Remove cars that passed center
      carsRef.current = carsRef.current.filter(c => !c.passedCenter || (
        c.direction === 'north' ? c.y < H + 20 :
        c.direction === 'south' ? c.y > -20 :
        c.direction === 'east'  ? c.x > -20 :
        c.x < W + 20
      ));
      carsRef.current = carsRef.current.filter(c => !c.passedCenter);

      // --- Road labels ---
      ctx.shadowBlur = 0;
      ctx.fillStyle = '#94a3b8';
      ctx.font = 'bold 11px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('N', CX, 14);
      ctx.fillText('S', CX, H - 4);
      ctx.textAlign = 'left';
      ctx.fillText('E', W - 14, CY + 4);
      ctx.textAlign = 'right';
      ctx.fillText('W', 14, CY + 4);

      frameRef.current = requestAnimationFrame(draw);
    };

    frameRef.current = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(frameRef.current);
  }, []);

  return (
    <canvas
      ref={canvasRef}
      width={W}
      height={H}
      style={{
        borderRadius: '12px',
        border: '1px solid #334155',
        width: '100%',
        maxWidth: '400px',
        display: 'block',
      }}
    />
  );
}