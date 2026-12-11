import { useEffect, useRef, useState } from 'react';
import { Pause, Play, RotateCcw, Route } from 'lucide-react';
import { api, type Layout, type MovementResponse, type MovementTransition } from './api';
import { markerAt, type MovementOverlay } from './movement';

const format = new Intl.NumberFormat('en', { maximumFractionDigits: 1 });
const distance = (value?: number | null) => value == null ? '—' : format.format(value) + ' m';

export function MovementExplorer({ worldId, layout, onOverlay, onSlot, isolated }: {
  worldId?: string; layout?: Layout; onOverlay: (overlay?: MovementOverlay) => void;
  onSlot: (slot: string) => void; isolated: boolean;
}) {
  const [department, setDepartment] = useState('');
  const [cohort, setCohort] = useState('');
  const [day, setDay] = useState('monday');
  const [selection, setSelection] = useState('');
  const [result, setResult] = useState<MovementResponse>();
  const [cohorts, setCohorts] = useState<MovementResponse['cohorts']>([]);
  const [error, setError] = useState('');
  const [progress, setProgress] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [visible, setVisible] = useState(true);
  const [speed, setSpeed] = useState(1);
  const progressRef = useRef(0);
  const current = result?.world_id === worldId && result?.cohort_id === (cohort || null) && result?.day === day
    ? result : undefined;
  const eligibleCohorts = new Set(cohorts.filter(item => !department || item.department_id === department).map(item => item.id));
  const transitions = current?.transitions.filter(item => eligibleCohorts.has(item.cohort_id)) ?? [];
  const transition = transitions.find(item => item.id === selection) ?? transitions[0];
  const selectedCohort = cohorts.find(item => item.id === (cohort || transition?.cohort_id));
  const daily = current?.daily.find(item => item.day === day)?.summary;
  const weekly = current?.weekly;

  useEffect(() => {
    if (!worldId) return;
    const controller = new AbortController();
    setError('');
    void api.movement(worldId, cohort, day, controller.signal).then(data => {
      if (controller.signal.aborted) return;
      setResult(data);
      setCohorts(data.cohorts);
      setError('');
    }).catch(error => { if (!controller.signal.aborted) setError(error.message); });
    return () => controller.abort();
  }, [worldId, cohort, day]);

  function reset() {
    progressRef.current = 0;
    setProgress(0);
    setPlaying(false);
  }

  useEffect(() => {
    progressRef.current = 0;
    setProgress(0);
    setPlaying(false);
    if (transition) onSlot(transition.origin_slot_id);
  }, [transition, onSlot]);

  useEffect(() => {
    onOverlay(visible && transition?.path.length
      ? { path: transition.path, marker: markerAt(transition.path, progress) } : undefined);
  }, [visible, transition, progress, onOverlay]);

  useEffect(() => () => onOverlay(undefined), [onOverlay]);

  useEffect(() => {
    if (!playing || !transition?.distance_m) return;
    let last = performance.now();
    let frame: number;
    const animate = (now: number) => {
      progressRef.current = Math.min(1, progressRef.current + (now - last) * speed / 5000);
      last = now;
      setProgress(progressRef.current);
      if (progressRef.current < 1) frame = requestAnimationFrame(animate);
      else setPlaying(false);
    };
    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed, transition]);

  function describe(transition: MovementTransition) {
    return [transition.origin_room_id, transition.destination_room_id].map(id =>
      layout?.rooms.find(room => room.id === id)?.room_code ?? id).join(' → ');
  }

  return <section className="panel detail movement-explorer" aria-label="Movement controls">
    <h2><Route size={18} /> Cohort movement</h2>
    <div className="filter-row">
      <label>Department<select value={department} onChange={event => {
        const id = event.target.value;
        setDepartment(id);
        setCohort(id ? cohorts.find(item => item.department_id === id)?.id ?? '' : '');
        setSelection('');
      }}><option value="">All departments</option>
        {[...new Set(cohorts.map(item => item.department_id))].map(id => <option key={id} value={id}>{id.replace(/^dept-/, '').toUpperCase()}</option>)}
      </select></label>
      <label>Cohort<select value={cohort} onChange={event => { setCohort(event.target.value); setSelection(''); }}>
        {!department && <option value="">All cohorts</option>}
        {cohorts.filter(item => eligibleCohorts.has(item.id)).map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select></label>
      <label>Day<select value={day} onChange={event => { setDay(event.target.value); setSelection(''); }}>
        {['monday', 'tuesday', 'wednesday', 'thursday', 'friday'].map(item =>
          <option key={item} value={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}
      </select></label>
      <label>Transition<select value={transition?.id ?? ''} onChange={event => setSelection(event.target.value)} disabled={!transitions.length}>
        {!transitions.length && <option value="">No transitions</option>}
        {transitions.map(item => <option key={item.id} value={item.id}>
          {item.destination_start_time} · {describe(item)}
        </option>)}
      </select></label>
    </div>
    {error && <p role="alert">{error}</p>}
    {!error && !current && <p role="status">{worldId ? 'Loading routes…' : 'Open a campus world to inspect movement.'}</p>}
    {transition && <>
      <div className="movement-trip"><strong>{describe(transition)}</strong><span>{distance(transition.distance_m)}</span></div>
      <p>{selectedCohort?.name} · {transition.cohort_size} students</p>
      <p>Class ends {transition.origin_end_time} · Next class {transition.destination_start_time}</p>
      <p>{transition.available_minutes} min between classes · {transition.status.replaceAll('_', ' ')}</p>
      <div className="movement-actions">
        <button className="icon-button" aria-label="Play movement" disabled={!transition.distance_m || !visible || playing}
          onClick={() => { if (progressRef.current >= 1) reset(); setPlaying(true); }}><Play size={16} /></button>
        <button className="icon-button" aria-label="Pause movement" disabled={!playing} onClick={() => setPlaying(false)}><Pause size={16} /></button>
        <button className="icon-button" aria-label="Reset movement" onClick={reset}><RotateCcw size={16} /></button>
        <label>Speed <select value={speed} onChange={event => setSpeed(Number(event.target.value))}>
          {[0.5, 1, 2, 4].map(item => <option key={item} value={item}>{item}×</option>)}</select></label>
        <label><input type="checkbox" checked={visible} onChange={event => {
          setVisible(event.target.checked); if (!event.target.checked) setPlaying(false);
        }} /> Show path</label>
      </div>
      <progress aria-label="Movement animation progress" value={progress} max={1} />
    </>}
    {weekly && daily && <>
      <dl className="movement-summary">
        <div><dt>Daily cohort distance</dt><dd>{distance(daily.representative_distance_m)}</dd></div>
        <div><dt>Weekly cohort distance</dt><dd>{distance(weekly.representative_distance_m)}</dd></div>
        <div><dt>Daily student total</dt><dd>{distance(daily.student_distance_m)}</dd></div>
        <div><dt>Weekly student total</dt><dd>{distance(weekly.student_distance_m)}</dd></div>
        <div><dt>Routes today / week</dt><dd>{daily.transitions} / {weekly.transitions}</dd></div>
        <div><dt>Scheduled sessions</dt><dd>{current.scheduled_sessions} / {current.required_sessions}</dd></div>
      </dl>
      <p>Weekly mean {distance(weekly.average_transition_m)} · Longest {distance(weekly.longest_transition_m)}</p>
      <p>{weekly.inter_building_transitions} between buildings · {weekly.inter_floor_transitions} between floors</p>
      <p>{weekly.unavailable_routes} unavailable · {weekly.omitted_transitions} omitted for unresolved sessions</p>
      {weekly.distance_status !== 'available' && <p>{weekly.distance_status === 'incomplete_routes'
        ? 'A complete total requires a route for every included transition.' : 'No consecutive activities support a distance estimate.'}</p>}
    </>}
    <p className="movement-note">{cohort ? 'Cohort distance represents one student. ' : 'Cohort distance sums one representative per cohort. '}
      Student totals weight each route by cohort size. Animation simulates timetable movement.
      {isolated && ' The map shows only the selected floor’s route segments.'}</p>
  </section>;
}
