import { useEffect, useRef, useState } from 'react';
import type { Layout, Room } from './api';
import { availabilityLabel, type CampusAvailability } from './restrictions';
import { routeOnFloor, type MovementOverlay } from './movement';

interface TwinProps {
  layout: Layout;
  selected: string;
  selectedRoom?: string;
  availability: CampusAvailability;
  onSelect: (id: string) => void;
  onSelectRoom: (room: Room) => void;
  mode: '3D' | '2D';
  reset: number;
  floor: number;
  isolated: boolean;
  world: 'current' | 'problem' | 'optimized';
  movement?: MovementOverlay;
}

function PlanRoute({ overlay, x, y, width, depth, building, floor, elevation }: {
  overlay?: MovementOverlay; x: number; y: number; width: number; depth: number;
  building?: string; floor?: number; elevation?: number;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = canvas.current?.getContext('2d');
    if (!ctx || !overlay) return;
    const { width: pixels, height } = ctx.canvas;
    const coordinates = (point: { x: number; y: number }) =>
      [(point.x - x) / width * pixels, (point.y - y) / depth * height] as const;
    ctx.clearRect(0, 0, pixels, height);
    ctx.lineWidth = 5;
    ctx.strokeStyle = '#d1adff';
    ctx.beginPath();
    for (const [start, end] of routeOnFloor(overlay.path, building, floor)) {
      ctx.moveTo(...coordinates(start));
      ctx.lineTo(...coordinates(end));
    }
    ctx.stroke();
    if (overlay.marker && (elevation === undefined || Math.abs(overlay.marker.elevation - elevation) < .01)) {
      ctx.fillStyle = '#f2dfff';
      ctx.beginPath();
      ctx.arc(...coordinates(overlay.marker), 7, 0, Math.PI * 2);
      ctx.fill();
    }
  }, [overlay, x, y, width, depth, building, floor, elevation]);
  return overlay ? <canvas ref={canvas} className="plan-route" width={900} height={Math.round(900 * depth / width)}
    aria-label="Simulated cohort route in 2D" role="img" /> : null;
}

function Plan({ layout, selected, selectedRoom, availability, onSelect, onSelectRoom, isolated, floor, movement }: TwinProps) {
  const building = layout.buildings.find((item) => item.id === selected);
  if (isolated && building) return <div className="plan floor-plan" style={{ aspectRatio: building.width / building.depth }}
    aria-label={`${building.name} floor ${floor} plan`}>
    {layout.rooms.filter((room) => room.building_id === selected && room.floor_number === floor).map((room) => {
      const status = availability.rooms.get(room.id) ?? 'available';
      const effect = availability.effects.get(room.id);
      return <button key={room.id} className="plan-room" data-availability={status}
        aria-label={`${room.room_code} · ${availabilityLabel[status]}`} aria-pressed={selectedRoom === room.id}
        onClick={() => onSelectRoom(room)} style={{
        left: room.rect.x / building.width * 100 + '%', top: room.rect.y / building.depth * 100 + '%',
        width: room.rect.width / building.width * 100 + '%', height: room.rect.depth / building.depth * 100 + '%',
      }}><strong>{room.room_code}</strong><small>{effect?.unavailable ? 'Closed' : `${effect?.capacity_limit ?? room.capacity} seats`}</small></button>;
    })}
    <PlanRoute overlay={movement} x={building.origin.x} y={building.origin.y} width={building.width}
      depth={building.depth} building={building.id} floor={floor} elevation={(floor - 1) * building.floor_height} />
  </div>;
  const minX = Math.min(...layout.buildings.map((b) => b.origin.x)) - 8;
  const minY = Math.min(...layout.buildings.map((b) => b.origin.y)) - 8;
  const width = Math.max(...layout.buildings.map((b) => b.origin.x + b.width)) - minX + 8;
  const depth = Math.max(...layout.buildings.map((b) => b.origin.y + b.depth)) - minY + 8;
  return <div className="plan" style={{ aspectRatio: width / depth }} aria-label="Interactive campus map">
    {layout.buildings.map((b) => {
      const status = availability.buildings.get(b.id) ?? 'available';
      return <button key={b.id} aria-pressed={selected === b.id} data-availability={status}
      aria-label={`${b.name} · ${availabilityLabel[status]}`}
      className={`plan-building ${selected === b.id ? 'selected' : ''}`}
      style={{ left: `${100 * (b.origin.x - minX) / width}%`, top: `${100 * (b.origin.y - minY) / depth}%`,
        width: `${100 * b.width / width}%`, height: `${100 * b.depth / depth}%`, backgroundColor: status === 'available' && b.color ? b.color + '55' : undefined }}
      onClick={() => onSelect(b.id)}><strong>{b.code}</strong><span>{b.name}</span>
    </button>;})}
    <PlanRoute overlay={movement} x={minX} y={minY} width={width} depth={depth} />
  </div>;
}

export function Twin(props: TwinProps) {
  const host = useRef<HTMLDivElement>(null);
  const latest = useRef(props);
  const refreshScene = useRef<(() => void) | undefined>(undefined);
  latest.current = props;
  const [fallback, setFallback] = useState(false);
  useEffect(() => {
    if (props.mode === '2D' || fallback || !host.current) return;
    const element = host.current;
    let active = true;
    let scene: ReturnType<typeof import('./scene')['mountScene']> | undefined;
    void import('./scene').then(({ mountScene }) => {
      if (active) {
        scene = mountScene(element, () => latest.current);
        refreshScene.current = scene.refresh;
      }
    }).catch(() => { if (active) setFallback(true); });
    return () => { active = false; refreshScene.current = undefined; scene?.dispose(); };
  }, [props.layout, props.mode, props.reset, fallback]);
  useEffect(() => { refreshScene.current?.(); }, [props.selected, props.selectedRoom, props.availability, props.floor, props.isolated, props.world, props.movement]);
  return props.mode === '2D' || fallback
    ? <div className="map-host">{fallback && props.mode === '3D' && <span className="map-note">3D unavailable · showing 2D</span>}<Plan {...props} /></div>
    : <div ref={host} className="scene-host" role="img" aria-label={props.movement
      ? '3D campus model with a simulated cohort route'
      : '3D campus model. Use the campus inspector for keyboard selection.'} />;
}

export type { TwinProps };
