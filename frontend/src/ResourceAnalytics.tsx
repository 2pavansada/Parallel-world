import { useState } from 'react';
import type { Layout, Room, World } from './api';
import { summarize } from './utilization';

const format = new Intl.NumberFormat('en', { maximumFractionDigits: 3 });
const pct = (n: number | null) => n == null ? '—' : format.format(n) + '%';

function Bar({ value }: { value: number | null }) {
  return <span className="usage-bar"><span><i style={{ width: (value ?? 0) + '%' }} /></span>{pct(value)}</span>;
}

export function ResourceAnalytics({ layout, world }: { layout?: Layout; world?: World }) {
  const [building, setBuilding] = useState('');
  const [floor, setFloor] = useState('');
  const data = world?.metrics.resources;
  if (!layout || !data) return <p role="status">Resource metrics unavailable for this world.</p>;
  const buildings = new Map(layout.buildings.map(b => [b.id, b.name]));
  const inventory = layout.rooms.filter(r => !building || r.building_id === building);
  const rooms = inventory.filter(r => !floor || r.floor_number === Number(floor));
  const usage = (room: Room) => data.rooms[room.id];
  const total = summarize(rooms.map(usage));

  function breakdown(title: string, key: (r: Room) => string) {
    const groups = new Map<string, Room[]>();
    for (const room of rooms) {
      const label = key(room);
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label)!.push(room);
    }
    return <section className="panel detail"><h2>{title}</h2>
      <div className="usage-line"><span>Group</span><span>Occupancy</span><span>Seats filled</span></div>
      {[...groups].map(([label, list]) => {
        const row = summarize(list.map(usage));
        return <div className="usage-line" key={label}><b>{label}</b>
          <Bar value={row.occupancy} /><Bar value={row.efficiency} /></div>;
      })}
    </section>;
  }
  return <div className="decision-dashboard resources">
    <div className="filter-row">
      <label>Building<select value={building} onChange={e => { setBuilding(e.target.value); setFloor(''); }}>
        <option value="">All buildings</option>
        {layout.buildings.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}
      </select></label>
      <label>Floor<select value={floor} onChange={e => setFloor(e.target.value)}>
        <option value="">All floors</option>
        {[...new Set(inventory.map(r => r.floor_number))].map(n => <option key={n} value={n}>Floor {n}</option>)}
      </select></label>
    </div>
    <div className="world-cards">
      <article className="panel scorecard"><h2>Room occupancy</h2><strong>{pct(total.occupancy)}</strong>
        <p>{format.format(total.occupied)} occupied / {format.format(total.available)} available room-periods</p></article>
      <article className="panel scorecard"><h2>Seat-capacity utilization</h2><strong>{pct(total.efficiency)}</strong>
        <p>{format.format(total.students)} student-periods / {format.format(total.seats)} occupied seat-period capacity</p></article>
      <article className="panel scorecard"><h2>Unused seat-periods</h2><strong>{format.format(total.unused)}</strong>
        <p>Empty seats in scheduled classes only</p></article>
    </div>
    {world.metrics.unscheduled_sessions > 0 && <p className="movement-note">Incomplete schedule · Totals reflect scheduled classes only.</p>}
    <div className="usage-groups">
      {breakdown('Buildings', r => buildings.get(r.building_id)!)}
      {breakdown('Room types', r => r.room_type)}
    </div>
    {breakdown('Floors', r => buildings.get(r.building_id) + ' · F' + r.floor_number)}
    <section className="panel detail table-panel"><h2>Classrooms · {rooms.length}</h2>
      <p className="movement-note">Low occupancy means below the filtered room-period average. A dash means no denominator.</p>
      <div className="table-scroll"><table><thead><tr>{['Room','Type','Occupied / available','Occupancy','Seats filled','Unused seat-periods','Status'].map(h =>
        <th key={h}>{h}</th>)}</tr></thead><tbody>
        {rooms.map(room => {
          const row = summarize([usage(room)]);
          const status = !row.available ? 'Unavailable' : !row.occupied ? 'Idle' :
            row.occupancy! < total.occupancy! ? 'Low occupancy' : 'In use';
          return <tr key={room.id}><th scope="row">{room.room_code}</th><td>{room.room_type}</td>
            <td>{row.occupied} / {row.available}</td><td>{pct(row.occupancy)}</td><td>{pct(row.efficiency)}</td>
            <td>{row.unused}</td><td className={status === 'Idle' || status === 'Low occupancy' ? 'low-use' : ''}>{status}</td></tr>;
        })}
      </tbody></table></div>
    </section>
  </div>;
}
