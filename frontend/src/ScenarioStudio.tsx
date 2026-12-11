import { useState } from 'react';
import { ArrowRight, Check, CircleAlert, ListChecks, Workflow, X } from 'lucide-react';
import { strategyLabels, type Layout, type ParseResult, type RecoveryStrategy, type Solution, type World } from './api';

type Event = ParseResult['events'][number];
type Kind = Event['type'];
const days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'] as const;
const templates: { kind: Kind; label: string; text: string }[] = [
  { kind: 'room_closure', label: 'Room closure', text: 'Close room A-101 on Monday during periods 1 to 3.' },
  { kind: 'floor_closure', label: 'Floor closure', text: 'Close floor 2 of building B on Tuesday and Wednesday.' },
  { kind: 'building_closure', label: 'Building closure', text: 'Close building C on Friday.' },
  { kind: 'faculty_absence', label: 'Faculty absence', text: 'Make faculty-cse-001 unavailable on Monday.' },
  { kind: 'capacity_reduction', label: 'Capacity reduction', text: 'Reduce the capacity of room A-101 to 30 students on Monday.' },
  { kind: 'building_closure', label: 'Full-campus closure', text: 'Close all academic buildings for the entire academic week.' },
];

interface Props {
  layout?: Layout;
  statement: string;
  setStatement: (text: string) => void;
  parsed?: ParseResult;
  setParsed: (parsed?: ParseResult) => void;
  problem?: World;
  solution?: Solution;
  busy: boolean;
  activity: string;
  onParse: () => void;
  onSimulate: () => void;
  onOptimize: () => void;
  strategy: RecoveryStrategy;
  setStrategy: (strategy: RecoveryStrategy) => void;
}

export function ScenarioStudio(props: Props) {
  const { layout, parsed, setParsed, statement, setStatement, problem, solution, activity, busy } = props;
  const [input, setInput] = useState<'text' | 'structured'>('text');
  const [kind, setKind] = useState<Kind>('room_closure');
  const [target, setTarget] = useState('');
  const [floor, setFloor] = useState(1);
  const [capacity, setCapacity] = useState(30);
  const [weekdays, setWeekdays] = useState<Event['days']>(['monday']);
  const [periods, setPeriods] = useState([1, 2, 3, 4, 5, 6]);
  const targets = kind === 'building_closure' || kind === 'floor_closure'
    ? layout?.buildings.map((item) => ({ id: item.id, label: item.name })) : layout?.rooms.map((item) => ({ id: item.id, label: item.room_code }));
  const firstRoom = layout?.rooms[0];
  const firstBuilding = layout?.buildings[0];
  const examples = layout && !layout.buildings.some(item => item.id === 'building-a' && item.name === 'CSE Block')
    ? [
        ...(firstRoom ? [
          { label: 'Room closure', text: `Close room ${firstRoom.room_code} on Monday during periods 1 to 3.` },
          { label: 'Capacity reduction', text: `Reduce the capacity of room ${firstRoom.room_code} to ${Math.max(0, firstRoom.capacity - 1)} students on Monday.` },
        ] : []),
        ...(firstBuilding ? [
          { label: 'Floor closure', text: `Close floor 1 of building ${firstBuilding.code} on Tuesday and Wednesday.` },
          { label: 'Building closure', text: `Close building ${firstBuilding.code} on Friday.` },
        ] : []),
        templates[5],
      ]
    : templates;
  const floorMax = layout?.buildings.find((item) => item.id === target)?.floors ?? 1;
  const maxCapacity = (layout?.rooms.find((item) => item.id === target)?.capacity ?? 1) - 1;
  const stages = [
    { label: 'Interpret', complete: !!parsed?.events.length || !!problem },
    { label: 'Simulate', complete: !!problem },
    { label: 'Optimize', complete: !!solution, active: /optimization|optimizing/i.test(activity) },
    { label: 'Verify', complete: !!solution?.verification?.passed },
  ];

  function addEvent() {
    if (busy || !layout || !target.trim() || !weekdays.length || !periods.length) return;
    const base = { id: `event-${crypto.randomUUID()}`, target_id: target.trim(), days: weekdays, periods };
    const event = kind === 'floor_closure' ? { ...base, type: kind, floor_number: floor }
      : kind === 'capacity_reduction' ? { ...base, type: kind, new_capacity: capacity } : { ...base, type: kind };
    setParsed({ status: 'parsed', events: [...(parsed?.events ?? []), event], clarification: null });
  }
  return <>
    <ol className="workflow-steps">{stages.map(({label, complete, active}, index) => <li key={label}
      className={complete ? 'done' : active ? 'running' : ''}><span>{complete ? <Check size={14} /> : index + 1}</span>{label}</li>)}</ol>
    <div className="detail-grid studio-grid">
      <section className="panel detail"><div className="table-header"><h2><Workflow size={18} /> Define a scenario</h2>
        <div className="segmented">
          <button aria-pressed={input === 'text'} onClick={() => setInput('text')}>Natural language</button>
          <button aria-pressed={input === 'structured'} onClick={() => setInput('structured')}>Structured editor</button>
        </div>
      </div>
      {input === 'text' ? <form onSubmit={(event) => { event.preventDefault(); props.onParse(); }}>
        <label htmlFor="statement">Describe the disruption</label>
        <textarea id="statement" rows={4} disabled={busy} value={statement} onChange={(event) => setStatement(event.target.value)} />
        <div className="template-list" aria-label="Scenario templates">
          {examples.map((template) => <button key={template.label} disabled={busy} className="chip" type="button"
            onClick={() => setStatement(template.text)}>{template.label}</button>)}
        </div>
        <div className="form-actions studio-actions"><small>Rule-based interpretation</small>
          <button className="primary" disabled={busy || !statement.trim() || !layout}>Interpret scenario <ArrowRight size={15}/></button></div>
      </form> : <form className="structured" onSubmit={(event) => { event.preventDefault(); addEvent(); }}>
        <label>Event type<select value={kind} onChange={(event) => { setKind(event.target.value as Kind); setTarget(''); setFloor(1); }}>
          {templates.slice(0, 5).map((template) => <option key={template.kind} value={template.kind}>{template.label}</option>)}
        </select></label>
        <label>Target {kind === 'faculty_absence'
          ? <input value={target} onChange={(event) => setTarget(event.target.value)} placeholder="faculty-cse-001" required />
          : <select value={target} onChange={(event) => { setTarget(event.target.value); setFloor(1); }} required>
            <option value="">Select a resource</option>{targets?.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select>}
        </label>
        {kind === 'floor_closure' && <label>Floor<select value={floor} onChange={(event) => setFloor(Number(event.target.value))}>
          {Array.from({length: floorMax}, (_, index) => <option key={index} value={index + 1}>{index + 1}</option>)}
        </select></label>}
        {kind === 'capacity_reduction' && <label>New capacity<input value={capacity} min={0} max={maxCapacity} type="number" required
          onChange={(event) => setCapacity(event.target.valueAsNumber)} /></label>}
        <fieldset><legend>Academic days</legend>{days.map((day) => <label key={day}>
          <input type="checkbox" checked={weekdays.includes(day)} onChange={() => setWeekdays(
            weekdays.includes(day) ? weekdays.filter((item) => item !== day) : [...weekdays, day])} />{day.slice(0, 3)}
        </label>)}</fieldset>
        <fieldset><legend>Periods</legend>{[1,2,3,4,5,6].map((period) => <label key={period}>
          <input type="checkbox" checked={periods.includes(period)} onChange={() => setPeriods(
            periods.includes(period) ? periods.filter((item) => item !== period) : [...periods, period])} />{period}
        </label>)}</fieldset>
        <button className="primary" disabled={busy || !target.trim() || !periods.length || !weekdays.length}>Add event <ArrowRight size={15}/></button>
      </form>}
      {parsed?.clarification && <p className="notice"><CircleAlert size={16}/>{parsed.clarification}</p>}
      </section>

      <section className="panel detail"><h2><ListChecks size={18}/> Review and simulate</h2>
        {parsed?.events.length ? <><ul className="events">{parsed.events.map((event) =>
          <li key={event.id}><button className="icon-button event-remove" aria-label={`Remove ${event.target_id} event`} disabled={busy}
            onClick={() => { const events = parsed.events.filter((e) => e.id !== event.id); setParsed(events.length ? {...parsed, events} : undefined); }}><X size={14}/></button>
            <strong>{event.type.replaceAll('_', ' ')}</strong><span>{event.target_id}</span>
            <small>{event.days.join(', ')} · Periods {event.periods.join(', ')}</small>
            {'floor_number' in event && event.floor_number != null && <small>Floor {event.floor_number}</small>}
            {'new_capacity' in event && event.new_capacity != null && <small>New capacity {event.new_capacity}</small>}
          </li>)}</ul>
          <button className="primary" disabled={busy} onClick={props.onSimulate}>Confirm and simulate <ArrowRight size={15}/></button></>
          : <p>Add a structured event or interpret a statement to review it here.</p>}
        {problem && <div className="scenario-outcome"><h3>Latest simulation</h3>
          <p>{problem.metrics.affected_sessions} affected sessions · {problem.metrics.unscheduled_sessions} unresolved</p>
          <p>{new Set(problem.resource_effects.map((effect) => effect.resource_id)).size} restricted resources · {problem.metrics.conflict_count} active conflicts</p>
          <details><summary>Affected sessions and resources</summary>
            <ul>{problem.affected_session_ids.map((id) => <li key={id}>{id}</li>)}
              {[...new Set(problem.resource_effects.map((effect) => effect.resource_id))].map((id) => <li key={id}>{id}</li>)}</ul></details>
          <button className="secondary" disabled={busy} onClick={props.onOptimize}>Run optimization</button>
        </div>}
        <label className="strategy-control">Optimization strategy
          <select value={props.strategy} disabled={busy} onChange={event => props.setStrategy(event.target.value as RecoveryStrategy)}>
            {Object.entries(strategyLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </select>
        </label>
        <p className="movement-note">Recover sessions first. {props.strategy === 'balance_utilization'
          ? 'Fit classes to available seats while keeping recovered times and instructors.'
          : props.strategy === 'minimize_walking'
            ? 'Shorten cohort routes between consecutive classes.'
            : 'Keep unaffected assignments stable and minimize timetable changes.'}</p>
      </section>
    </div>
  </>;
}
