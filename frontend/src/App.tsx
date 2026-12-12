import { useEffect, useMemo, useRef, useState } from 'react';
import {
  FileText, Activity, ArrowRight, ArrowUpRight, Box, Building2, CalendarDays, Maximize2, Minimize2, PanelLeftClose, PanelLeftOpen,
  ChevronDown, ChevronRight, CircleAlert, Crosshair, GitCompareArrows, Layers3, LoaderCircle,
  Map, Route, ScanLine, SlidersHorizontal, Users, Workflow,
} from 'lucide-react';
import { api, RequestError, strategyLabels, type Layout, type ParseResult, type RecoveryStrategy, type Room, type Solution, type Summary, type Timetable, type World } from './api';
import { Twin } from './Twin';
import { ScenarioStudio } from './ScenarioStudio';
import { TimetableView } from './TimetableView';
import { CampusBuilder } from './CampusBuilder';
import { builder, type Config, type SavedCampus } from './builder';
import { ReportCenter } from './ReportCenter';
import { ResourceAnalytics } from './ResourceAnalytics';
import { Comparison } from './Comparison';
import { availabilityLabel, campusAvailability } from './restrictions';
import { buildingDepartmentName } from './operations';
import { MovementExplorer } from './MovementExplorer';
import type { MovementOverlay } from './movement';

type Page = 'twin' | 'scenarios' | 'timetable' | 'comparison' | 'movement' | 'resources' | 'builder' | 'reports';
type WorldKey = 'current' | 'problem' | 'optimized';
const navigation = [
  { id: 'twin', label: 'Digital twin', icon: Box },
  { id: 'movement', label: 'Movement Explorer', icon: Route },
  { id: 'reports', label: 'Report Center', icon: FileText },
  { id: 'builder', label: 'Campus Builder', icon: Building2 },
  { id: 'resources', label: 'Resource Analytics', icon: Building2 },
  { id: 'scenarios', label: 'Scenarios', icon: Workflow },
  { id: 'timetable', label: 'Timetable', icon: CalendarDays },
  { id: 'comparison', label: 'Comparison', icon: GitCompareArrows },
] as const;
const worlds = [
  { key: 'current', label: 'Current world', detail: 'Verified baseline operations' },
  { key: 'problem', label: 'Problem world', detail: 'Disruption and affected sessions' },
  { key: 'optimized', label: 'Optimized world', detail: 'Verified recovery and remaining restrictions' },
] as const;
const roomLabels = { lecture: 'Lecture room', lab: 'Laboratory', seminar: 'Seminar room' } as const;
const number = new Intl.NumberFormat('en');
const message = (error: unknown) => error instanceof Error ? error.message : 'Something went wrong. Try again.';

function Metric({ label, value, icon: Icon }: { label: string; value: string | number; icon: typeof Box }) {
  return <div className="metric"><span><Icon size={15} />{label}</span><strong>{value}</strong></div>;
}


export function App() {
  const [page, setPage] = useState<Page>('twin');
  const [active, setActive] = useState<WorldKey>('current');
  const [campuses, setCampuses] = useState<SavedCampus[]>([]);
  const [reference, setReference] = useState<{ id: string; config: Config }>();
  const [layout, setLayout] = useState<Layout>();
  const [summary, setSummary] = useState<Summary>();
  const [current, setCurrent] = useState<World>();
  const [problem, setProblem] = useState<World>();
  const [solution, setSolution] = useState<Solution>();
  const [strategy, setStrategy] = useState<RecoveryStrategy>('minimize_disruption');
  const [selection, setSelection] = useState('');
  const [floor, setFloor] = useState(1);
  const [selectedRoom, setSelectedRoom] = useState<string>();
  const [timeSlots, setTimeSlots] = useState<Timetable['time_slots']>([]);
  const [slotId, setSlotId] = useState('');
  const [mode, setMode] = useState<'3D' | '2D'>('3D');
  const [reset, setReset] = useState(0);
  const [statement, setStatement] = useState('');
  const [parsed, setParsed] = useState<ParseResult>();
  const [activity, setActivity] = useState('Connecting to campus');
  const [notice, setNotice] = useState('');
  const [table, setTable] = useState<Timetable>();
  const [connected, setConnected] = useState<boolean | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [isolated, setIsolated] = useState(false);
  const [movement, setMovement] = useState<MovementOverlay>();
  const [full, setFull] = useState(false);
  const [expandedViewer, setExpandedViewer] = useState(false);
  const viewer = useRef<HTMLElement>(null);
  const [tableError, setTableError] = useState('');
  const abort = useRef<AbortController | null>(null);

  const baselineTable = useRef<Timetable | undefined>(undefined);

  async function connect() {
    setNotice('');
    setActivity('Connecting to campus');
    try {
      let id = sessionStorage.getItem('pw-campus');
      let inventory = await builder.campuses();
      if (!id || !inventory.some(campus => campus.id === id)) {
        id = inventory.find(campus => !campus.custom)?.id ?? (await api.generate()).campus_id;
        if (!inventory.some(campus => campus.id === id)) inventory = await builder.campuses();
      }
      setCampuses(inventory);
      const isCustom = inventory.find(campus => campus.id === id)?.custom;
      const [nextLayout, nextSummary, nextCurrent, nextReference] = await Promise.all([
        api.layout(id), api.summary(id), api.current(id),
        isCustom ? builder.configuration(id) as Promise<{ id: string; config: Config }> : undefined,
      ]);
      const baseline = await api.timetable(nextCurrent.id);
      baselineTable.current = baseline;
      sessionStorage.setItem('pw-campus', id);
      setReference(nextReference);
      setLayout(nextLayout);
      setSummary(nextSummary);
      setCurrent(nextCurrent);
      setTimeSlots(baseline.time_slots);
      setSlotId(baseline.time_slots[0]?.id ?? '');
      setSelection(nextLayout.buildings[0]?.id ?? '');
    } catch (error) {
      setNotice(message(error));
    } finally { setActivity(''); }
  }

  useEffect(() => { void connect(); return () => abort.current?.abort(); }, []);
  useEffect(() => {
    const controller = new AbortController();
    const refresh = () => api.health(controller.signal).then(() => {
      if (!controller.signal.aborted) setConnected(true);
    }).catch(() => { if (!controller.signal.aborted) setConnected(false); });
    void refresh();
    const interval = window.setInterval(refresh, 15000);
    const onFullscreen = () => setFull(document.fullscreenElement === viewer.current);
    document.addEventListener('fullscreenchange', onFullscreen);
    return () => {
      controller.abort();
      window.clearInterval(interval);
      document.removeEventListener('fullscreenchange', onFullscreen);
    };
  }, []);

  async function toggleFullscreen() {
    if (expandedViewer) {
      setExpandedViewer(false);
      return;
    }
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (viewer.current?.requestFullscreen) await viewer.current.requestFullscreen();
      else setExpandedViewer(true);
    } catch { setExpandedViewer(true); }
  }

  useEffect(() => {
    if (!expandedViewer) return;
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setExpandedViewer(false); };
    document.addEventListener('keydown', escape);
    return () => document.removeEventListener('keydown', escape);
  }, [expandedViewer]);

  const optimized = solution?.optimized_world ?? undefined;
  const snapshot = { current, problem, optimized }[active];
  const busy = !!activity;
  const building = layout?.buildings.find((b) => b.id === selection);
  const roomList = layout?.rooms.filter((r) => r.building_id === selection && r.floor_number === floor) ?? [];
  const availability = useMemo(() => campusAvailability(layout, snapshot, slotId), [layout, snapshot, slotId]);
  const selectedSlot = timeSlots.find((slot) => slot.id === slotId);
  const days = [...new Set(timeSlots.map((slot) => slot.day))];
  const activeWorldId = snapshot?.id;

  useEffect(() => {
    if (page !== 'timetable' || !activeWorldId) return;
    if (baselineTable.current?.world_id === activeWorldId) {
      setTable(baselineTable.current);
      setTableError('');
      return;
    }
    const controller = new AbortController();
    setTable(undefined);
    setTableError('');
    void api.timetable(activeWorldId, controller.signal).then(setTable).catch((error) => {
      if (!controller.signal.aborted) setTableError(message(error));
    });
    return () => controller.abort();
  }, [page, activeWorldId]);

  function activateCampus(id: string) {
    sessionStorage.setItem('pw-campus', id);
    window.location.reload();
  }

  function selectFloor(nextFloor: number) { setFloor(nextFloor); setSelectedRoom(undefined); }
  function selectBuilding(id: string) {
    if (id !== selection) {
      setSelection(id);
      selectFloor(1);
    }
  }
  function selectRoom(room: Room) {
    setSelection(room.building_id);
    setFloor(room.floor_number);
    setSelectedRoom(room.id);
    setIsolated(true);
  }

  function clearSimulation() {
    setProblem(undefined);
    setSolution(undefined);
    setActive('current');
    setNotice('');
  }

  function editStatement(text: string) {
    clearSimulation();
    setStatement(text);
    setParsed(undefined);
  }

  async function parse() {
    if (!summary || !statement.trim() || busy) return;
    clearSimulation();
    setParsed(undefined);
    setActivity('Interpreting scenario');
    try { setParsed(await api.parse(summary.campus_id, statement.trim())); }
    catch (error) { setNotice(message(error)); }
    finally { setActivity(''); }
  }

  async function simulate() {
    if (!summary || parsed?.status !== 'parsed' || busy) return;
    setNotice('');
    setActivity('Simulating disruption');
    try {
      const confirmed = await api.confirm(summary.campus_id, statement.trim(), parsed.events);
      const world = await api.simulate(confirmed.scenario_id);
      setProblem(world);
      setIsolated(false);
      setSelectedRoom(undefined);
      const firstAffectedSlot = timeSlots.find((slot) => world.resource_effects.some(
        (effect) => effect.resource_type === 'room' && effect.slot_id === slot.id,
      ));
      if (firstAffectedSlot) setSlotId(firstAffectedSlot.id);
      setSolution(undefined);
      setActive('problem');
      setPage('twin');
    } catch (error) { setNotice(message(error)); }
    finally { setActivity(''); }
  }

  async function optimize() {
    if (!problem?.scenario_id || busy) return;
    setNotice('');
    setSolution(undefined);
    setActive('problem');
    const label = strategyLabels[strategy];
    setActivity(`Queuing optimization · ${label}`);
    const controller = new AbortController();
    abort.current = controller;
    try {
      const start = await api.optimize(problem.scenario_id, problem.id, strategy);
      const deadline = Date.now() + 90_000;
      let failures = 0;
      while (!controller.signal.aborted && Date.now() < deadline) {
        let job;
        try {
          job = await api.job(start.job_id, controller.signal);
          failures = 0;
        } catch (error) {
          if (controller.signal.aborted || (error instanceof RequestError && error.status === 404) || ++failures > 3) throw error;
          setActivity('Reconnecting to optimization job');
          await new Promise(resolve => setTimeout(resolve, 1000));
          continue;
        }
        if (job.status === 'failed') throw new Error(job.error?.message ?? 'Optimization failed.');
        if (job.status === 'completed' && job.solution_id) {
          const next = await api.solution(job.solution_id, controller.signal);
          setSolution(next);
          setPage('comparison');
          setActive(next.optimized_world ? 'optimized' : 'problem');
          return;
        }
        setActivity(job.status === 'running' ? `Optimizing timetable · ${label}` : `Queued for optimization · ${label}`);
        await new Promise((resolve) => setTimeout(resolve, 750));
      }
      if (!controller.signal.aborted) throw new Error('The result is still pending. Check Report Center for a saved result before submitting another run.');
    } catch (error) { if (!controller.signal.aborted) setNotice(message(error)); }
    finally { if (!controller.signal.aborted) setActivity(''); }
  }

  const worldLabel = worlds.find((world) => world.key === active)!;
  return <div className={`shell theme-${active}${collapsed ? ' collapsed' : ''}`}>
    <aside className="sidebar">
      <a className="brand" href="#campus" onClick={() => setPage('twin')} aria-label="Parallel World home">
        <span className="brand-mark"><Layers3 size={21} strokeWidth={2.2} /></span>
        <span>PARALLEL WORLD<small>Simulate Before You Decide</small></span>
      </a>
      <div className="workspace"><span className="workspace-icon"><Building2 size={16} /></span>
        <div><b>Campus Operations</b><small>Simulation workspace</small></div>
      </div>
      <nav aria-label="Workspace">
        <div className="nav-title">WORKSPACE</div>
        {navigation.map(({ id, label, icon: Icon }) =>
          <button key={id} className={page === id ? 'nav-item active' : 'nav-item'} aria-label={label} aria-current={page === id ? 'page' : undefined}
            onClick={() => setPage(id)}><Icon size={17} /><span>{label}</span>{page === id && <ChevronRight size={14} />}</button>)}
      </nav>
      <div className="sidebar-foot"><span className="team-mark">S</span><div><b>Team SYNORA</b><small>Campus intelligence</small></div></div>
    </aside>

    <div className="main" id="campus">
      <header className="topbar">
        <div className="breadcrumb"><button className="icon-button sidebar-toggle" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}</button><span>Campus Operations</span><ChevronRight size={13} /><b>{navigation.find((n) => n.id === page)?.label}</b></div>
        {campuses.length > 0 && <label className="campus-switch">Campus <select aria-label="Campus" value={summary?.campus_id ?? ''} disabled={busy}
          onChange={event => activateCampus(event.target.value)}>
          {campuses.map(c => <option key={c.id} value={c.id}>{c.name}{c.custom ? '' : ' · Demo'}</option>)}
        </select></label>}
        <span className="connection" role="status"><i className={connected === true ? 'connected' : connected === false ? 'offline' : ''} />{connected === true ? 'Backend online' : connected === false ? 'Backend offline' : 'Checking backend'}</span>
      </header>
      <main className="content">
        <div className="page-heading">
          <div><span className="eyebrow"><ScanLine size={15} /> CAMPUS OPERATIONS</span>
            <h1>{page === 'twin' ? 'Campus digital twin' : page === 'scenarios' ? 'Disruption scenarios' : page === 'timetable' ? 'Campus timetable' : page === 'movement' ? 'Movement Explorer' : page === 'resources' ? 'Resource Analytics' : page === 'builder' ? 'Campus Builder' : page === 'reports' ? 'Report Center' : 'World comparison'}</h1>
            <p>{page === 'twin' ? 'Inspect campus resources and trace the impact of operational disruptions.' :
              page === 'scenarios' ? 'Define a disruption, review its scope, and simulate its impact.' :
              page === 'timetable' ? 'Inspect the session assignments for the selected world.' :
              page === 'reports' ? 'Review and export reports from saved campus data.' :
              page === 'builder' ? 'Configure campus geometry and academics, then generate a verified timetable.' :
              page === 'resources' ? 'Explore weekly room occupancy and seat efficiency for the selected world.' :
              page === 'movement' ? 'Explore timetable-based cohort routes across the campus.' : 'Review baseline, disruption, and recovery outcomes from the engine.'}</p>
          </div>
          <button className="primary" disabled={busy} onClick={() => { editStatement(''); setPage('scenarios'); }}><Workflow size={16} /> New scenario <ArrowUpRight size={15} /></button>
        </div>

        {notice && <div className="notice" role="alert"><CircleAlert size={17} /><span>{notice}</span>{!summary && <button className="secondary" onClick={() => void connect()}>Reconnect</button>}</div>}
        {activity && <div className="activity" role="status"><LoaderCircle size={15} />{activity}</div>}
        {page !== 'builder' && page !== 'reports' && <><div className="worlds" aria-label="World view">
          {worlds.map(({ key, label }) => <button key={key} aria-pressed={active === key} disabled={key !== 'current' && !(key === 'problem' ? problem : optimized)}
            className={`world ${key}${active === key ? ' active' : ''}`} onClick={() => setActive(key)}>
            {label}{active === key && <i />}{key === 'optimized' && solution?.recovery_status === 'unavailable' && <small>Unavailable</small>}
          </button>)}
        </div>

        <div className="world-context"><span>{worldLabel.detail}</span>{snapshot && <span>{snapshot.metrics.scheduled_sessions} scheduled · {snapshot.metrics.unscheduled_sessions} unresolved</span>}</div></>}
        {(page === 'twin' || page === 'movement') && <div className="operations">
          <section ref={viewer} className={expandedViewer ? 'viewer panel expanded-viewer' : 'viewer panel'} aria-label="Campus model">
            <header className="panel-header">
              <div className="panel-label"><Box size={18} /><div><h2>Campus model</h2><small>{summary?.name ?? 'Campus geometry'}</small></div></div>
              <div className="viewer-tools"><div className="segmented" aria-label="View mode">
                <button aria-pressed={mode === '3D'} onClick={() => setMode('3D')}><Box size={14} /> 3D</button>
                <button aria-pressed={mode === '2D'} onClick={() => setMode('2D')}><Map size={14} /> 2D</button>
              </div><button className="icon-button" title="Reset camera" aria-label="Reset camera" onClick={() => setReset((x) => x + 1)}><Crosshair size={16} /></button><button className="icon-button" title={full || expandedViewer ? "Exit fullscreen" : "Fullscreen"} aria-label={full || expandedViewer ? "Exit fullscreen" : "Fullscreen"} onClick={() => void toggleFullscreen()}>{full || expandedViewer ? <Minimize2 size={16} /> : <Maximize2 size={16} />}</button></div>
            </header>
            <div className="restriction-controls" aria-label="Restriction time">
              <label>Day <select value={selectedSlot?.day ?? ''} disabled={!selectedSlot} onChange={(event) => {
                const targetDay = event.target.value;
                const daySlots = timeSlots.filter((slot) => slot.day === targetDay);
                setSlotId((daySlots.find((slot) => slot.period === selectedSlot?.period) ?? daySlots[0])?.id ?? '');
              }}>{days.map((day) => <option key={day} value={day}>{day[0].toUpperCase() + day.slice(1)}</option>)}</select></label>
              <label>Period <select value={slotId} disabled={!selectedSlot} onChange={(event) => setSlotId(event.target.value)}>
                {timeSlots.filter((slot) => slot.day === selectedSlot?.day).map((slot) => (
                  <option key={slot.id} value={slot.id}>{slot.period} · {slot.start_time.slice(0, 5)}–{slot.end_time.slice(0, 5)}</option>
                ))}
              </select></label>
            </div>
            <div className="viewport">
              {layout ? <Twin layout={layout} selected={selection} selectedRoom={selectedRoom} availability={availability}
                onSelect={selectBuilding} onSelectRoom={selectRoom} mode={mode} reset={reset} floor={floor}
                isolated={isolated} world={active} movement={page === 'movement' ? movement : undefined} /> : <div className="empty-scene"><Box size={34} /><p>{busy ? 'Loading campus geometry' : 'Campus geometry unavailable'}</p></div>}
              <div className="scene-caption"><i className="available-dot" /> Available <i className="partial-dot" /> Partial <i className="unavailable-dot" /> Unavailable
                {page === 'movement' && <><i className="movement-dot" /> Cohort route</>}</div>
              <div className="scene-help">{mode === '3D' ? 'Drag to orbit · Scroll to zoom' : 'Select a building to inspect'}</div>
            </div>
            <div className="metrics">
              <Metric label="Buildings" value={summary?.building_count ?? '—'} icon={Building2} />
              <Metric label="Rooms" value={summary?.room_count ?? '—'} icon={Layers3} />
              <Metric label="Students" value={summary ? number.format(summary.student_count) : '—'} icon={Users} />
              <Metric label="Scheduled" value={snapshot ? `${snapshot.metrics.scheduled_sessions} / ${snapshot.metrics.total_sessions}` : '—'} icon={CalendarDays} />
            </div>
          </section>

          <div className="operations-rail">
          {page === 'movement' && <MovementExplorer worldId={activeWorldId} layout={layout} onOverlay={setMovement} onSlot={setSlotId} isolated={isolated} />}
          <aside className="inspector panel" aria-label="Campus inspector">
            <header className="panel-header"><div className="panel-label"><SlidersHorizontal size={17} /><div><h2>Inspector</h2><small>Campus resources</small></div></div></header>
            <div className="inspector-body"><h3>Building inventory</h3>
              <div className="building-list">{layout?.buildings.map((item) => {
                const status = availability.buildings.get(item.id) ?? 'available';
                return <button key={item.id} data-availability={status}
                className={item.id === selection ? 'building-row active' : 'building-row'}
                aria-pressed={item.id === selection} onClick={() => selectBuilding(item.id)}>
                <span className="building-code">{item.code}</span><span><b>{item.name}</b><small>{item.floors} floors · {layout.rooms.filter((room) => room.building_id === item.id).length} rooms</small></span>
                {status !== 'available' ? <CircleAlert size={15} className="restriction-icon" aria-label={availabilityLabel[status]} /> : <ChevronRight size={15} />}
              </button>;})}</div>
              {building && <div className="floor-section">
                <dl className="inspector-department">
                  <dt>Department</dt>
                  <dd>{buildingDepartmentName(layout?.departments, building.department_id)}</dd>
                </dl>
                {reference?.config.buildings.find(b => b.code === building.code)?.photos?.length ?
                  <div className="builder-images">{reference.config.buildings.find(b => b.code === building.code)?.photos?.map(id =>
                    <img key={id} src={builder.imageUrl(reference.id, id)} alt={building.name + ' reference'} />)}</div> : null}
                <div className="floor-title"><h3>Floor details</h3><button className="chip isolate-toggle" aria-pressed={isolated} onClick={() => setIsolated(!isolated)}>{isolated ? "Show campus" : "Isolate"}</button>
                <label className="select-label"><select aria-label="Floor" value={floor} onChange={(event) => selectFloor(Number(event.target.value))}>
                  {Array.from({ length: building.floors }, (_, i) => {
                    const status = availability.floors.get(building.id)?.get(i + 1) ?? 'available';
                    return <option key={i} value={i + 1}>Floor {i + 1}{status !== 'available' ? ` · ${availabilityLabel[status]}` : ''}</option>;
                  })}
                </select><ChevronDown size={13} /></label></div>
                {roomList.map((room) => {
                  const status = availability.rooms.get(room.id) ?? 'available';
                  const effect = availability.effects.get(room.id);
                  return <div key={room.id} className="room-entry">
                    <button className="room-row room-select" data-availability={status} aria-pressed={selectedRoom === room.id} onClick={() => selectRoom(room)}>
                      <span><b>{room.room_code}</b><small>{room.name && room.name !== room.room_code ? room.name + ' · ' : ''}{roomLabels[room.room_type]}{effect ? ` · ${availabilityLabel[status]}` : ''}</small></span>
                      <span>{effect?.unavailable ? 'Closed' : `${effect?.capacity_limit ?? room.capacity} seats`}</span>
                    </button>
                  </div>;
                })}
              </div>}
            </div>
          </aside>
          </div>
        </div>}

        {page === 'twin' && <div className="bottom-band"><div className="bottom-title"><Activity size={17} /><span>{active === 'current' ? 'Operational baseline' : 'Simulation state'}</span></div>
          <span>{snapshot ? (snapshot.metrics.hard_violations === 0 ? '0 hard constraint violations' : `${snapshot.metrics.hard_violations} hard constraint violations`) : 'Waiting for campus data'}</span>
          {problem && !solution ? <button className="text-button" disabled={busy} title={strategyLabels[strategy]} onClick={() => void optimize()}>Run optimization <ArrowRight size={15} /></button>
            : <button className="text-button" onClick={() => setPage('timetable')}>Open timetable <ArrowRight size={15} /></button>}
        </div>}

        {page === 'scenarios' && <ScenarioStudio layout={layout} statement={statement}
          setStatement={editStatement} parsed={parsed} setParsed={(next) => { clearSimulation(); setParsed(next); }}
          problem={problem} solution={solution} busy={busy} activity={activity} strategy={strategy} setStrategy={setStrategy}
          onParse={() => void parse()} onSimulate={() => void simulate()} onOptimize={() => void optimize()} />}
        {page === 'timetable' && <TimetableView key={activeWorldId} table={table?.world_id === activeWorldId ? table : undefined}
          world={snapshot} error={tableError} />}
        {page === 'reports' && <ReportCenter campusId={summary?.campus_id} campuses={campuses} />}
        {page === 'builder' && <CampusBuilder activate={activateCampus} />}
        {page === 'resources' && <ResourceAnalytics layout={layout} world={snapshot} />}
        {page === 'comparison' && <Comparison current={current} problem={problem} solution={solution} strategy={strategy} busy={busy} onOptimize={() => void optimize()} />}
      </main>
    </div>
  </div>;
}
