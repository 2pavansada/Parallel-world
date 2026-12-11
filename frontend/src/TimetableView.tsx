import { useState } from 'react';
import { CalendarDays, List } from 'lucide-react';
import type { Timetable, World } from './api';
import { calendarPlacement, sessionState } from './operations';

const week = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'];
type Row = Timetable['rows'][number];
const filters = [
  { key: 'department', value: (r: Row) => r.department_id, label: (r: Row) => r.department_id.replace(/^dept-/, '').toUpperCase() },
  { key: 'cohort', value: (r: Row) => r.session.cohort_id, label: (r: Row) => r.cohort_name },
  { key: 'faculty', value: (r: Row) => r.assignment.faculty_id, label: (r: Row) => r.assigned_faculty_name },
  { key: 'room', value: (r: Row) => r.assignment.room_id, label: (r: Row) => r.room_code },
] as const;

export function TimetableView({ table, world, error }: { table?: Timetable; world?: World; error: string }) {
  const [view, setView] = useState<'calendar' | 'table'>('calendar');
  const [values, setValues] = useState<Record<string, string>>({});
  const [selected, setSelected] = useState<Row>();
  const rows = table?.rows.filter((row) => filters.every(({ key, value }) => !values[key] || value(row) === values[key]));
  const scheduled = rows?.flatMap((row) => {
    const placement = calendarPlacement(row, table!.time_slots);
    return placement ? [{ row, placement }] : [];
  });
  const unscheduled = rows?.filter((row) => row.assignment.status === 'unscheduled');
  return <section className="panel detail table-panel">
    <div className="table-header"><h2><CalendarDays size={18} /> Weekly timetable</h2>
      <div className="segmented">
        <button aria-pressed={view === 'calendar'} onClick={() => setView('calendar')}><CalendarDays size={14} /> Calendar</button>
        <button aria-pressed={view === 'table'} onClick={() => setView('table')}><List size={14} /> Table</button>
      </div>
    </div>
    {error ? <p role="alert">{error}</p> : !table || !rows ? <p role="status">{world ? 'Loading timetable…' : 'Connect a campus to view its timetable.'}</p> : <>
      <div className="filter-row">
        {filters.map(({key, value, label}) => {
          const options = new Map(table.rows.flatMap((row) => {
            const id = value(row);
            return id ? [[id, label(row) ?? id] as const] : [];
          }));
          return <label key={key}>{key}<select aria-label={key} value={values[key] ?? ''}
            onChange={(event) => { setValues({...values, [key]: event.target.value}); setSelected(undefined); }}>
            <option value="">All</option>{[...options.entries()].sort((a,b) => a[1].localeCompare(b[1])).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </select></label>;
        })}
      </div>
      {!rows.length && <p className="quiet">No sessions match the selected filters.</p>}
      {view === 'calendar' ? <>
        {selected && rows.includes(selected) && <div className="session-detail">
          <strong>{selected.session.subject_name}</strong><span>{selected.cohort_name} · {selected.room_code} · {selected.assigned_faculty_name}</span>
        </div>}
        <div className="calendar-scroll"><div className="weekly">
          {week.map((day) => <section className="weekday" key={day}>
            <h3>{day}</h3>
            {table.time_slots.filter((slot) => slot.day === day).map((slot) => {
              const starts = scheduled?.filter(({ placement }) => placement.day === day && placement.period === slot.period) ?? [];
              const continuing = scheduled?.filter(({ placement }) => placement.day === day && placement.period < slot.period && placement.lastPeriod >= slot.period) ?? [];
              return <div className="calendar-period" key={slot.id}>
                <div className="period-time">{slot.start_time}–{slot.end_time}</div>
                {starts.map(({ row, placement }) => {
                  const status = sessionState(world, row.session.id);
                  return <button className={`calendar-event ${status?.toLowerCase() ?? ''}`} key={row.session.id}
                    aria-pressed={selected === row} onClick={() => setSelected(row)}>
                    <strong>{row.session.subject_name}</strong><small>{row.room_code ?? '—'} · {row.cohort_name}</small>
                    {row.session.duration_periods > 1 && <small>Lab block · {placement.start}–{placement.end}</small>}
                    {status && <small>{status}</small>}
                  </button>;
                })}
                {continuing.map(({ row }) => <span className="continuation" key={row.session.id}>↳ {row.room_code} · continued</span>)}
              </div>;
            })}
          </section>)}
        </div></div>
        {!!unscheduled?.length && <section className="unresolved-list"><h3>Unresolved sessions</h3>
          {unscheduled.map((row) => <div key={row.session.id}>{row.session.subject_name} · {row.cohort_name}</div>)}
        </section>}
      </> : <div className="table-scroll"><table><thead><tr><th>Session</th><th>Cohort</th><th>Day and time</th><th>Room</th><th>Instructor</th></tr></thead>
        <tbody>{rows.map((row) => {
          const placement = calendarPlacement(row, table.time_slots);
          const status = sessionState(world, row.session.id);
          return <tr key={row.session.id}><td>{row.session.subject_name}{status && <small className={`row-status ${status.toLowerCase()}`}>{status}</small>}</td>
            <td>{row.cohort_name}</td><td className="slot-text">{placement ? `${placement.day} · ${placement.start}–${placement.end}` : 'Unscheduled'}</td>
            <td>{row.room_code ?? '—'}</td><td>{row.assigned_faculty_name ?? '—'}</td></tr>;
        })}</tbody></table></div>}
    </>}
  </section>;
}
