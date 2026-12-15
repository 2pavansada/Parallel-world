import { strategyLabels, type DecisionExplanation, type Layout, type MovementResponse, type Summary, type Timetable, type World } from './api';
import { bookingText, decisionFacts, decisionLabel } from './decisionData';
import type { components } from './contract';
import { affectedRecovery, assignmentChanges, calendarPlacement } from './operations';
import { walkingComparison } from './movement';
import { resourceChange, summarize } from './utilization';
import type { Cell } from './reportCsv';

type Schema = components['schemas'];
export type History = Schema['ReportHistory'];
export type Snapshot = Schema['ReportSnapshot'];
export type Filter = { department: string; building: string; cohort: string; faculty: string; room: string; day: string; period: string };
export type Table = { title: string; headings: string[]; rows: Cell[][] };
type Chart = { title: string; max: number; values: [string, number | null][]; unit: string };
export type Report = { facts: [string, Cell][]; notes: string[]; tables: Table[]; charts: Chart[] };
export const reportTypes = {
  executive: 'Executive Summary', impact: 'Disruption Impact Report', comparison: 'Three-World Comparison Report',
  timetable: 'Timetable Report', resources: 'Resource Utilization Report', movement: 'Student Movement Report',
  verification: 'Optimization and Verification Report',
  decisions: 'Optimization Decision Explanation Report',
};
export type ReportType = keyof typeof reportTypes;
export const label = (value?: string | null) => value?.replaceAll('_', ' ') ?? 'Unavailable';
const table = (title: string, headings: string[], rows: Cell[][]): Table => ({ title, headings, rows });

export function buildDecisionReport(data: DecisionExplanation): Report {
  return {
    facts: decisionFacts(data),
    notes: [data.scenario, data.summary, data.objective, ...data.limitations,
      'Change is Optimized minus Current. Seat utilization change is in percentage points.'],
    charts: [],
    tables: [
      table('Measures and trade-offs', ['Measure', 'Current', 'Optimized', 'Change', 'Relative change (%)'],
        data.measures.map(row => [row.label, row.current, row.optimized, row.change, row.change_percent])),
      table('Disruption events', ['Event ID', 'Event', 'Target', 'Days', 'Periods', 'Floor', 'Seat limit'],
        data.events.map(e => [e.id, decisionLabel(e.kind), e.target, e.days.join(', '), e.periods.join(', '), e.floor, e.seat_limit])),
      table('Session decisions', ['Session', 'Subject', 'Department', 'Cohort', 'Students', 'Recovery',
        'Original assignment', 'Optimized assignment', 'Summary', 'Trigger evidence', 'Reasons and limitations'],
      data.decisions.map(d => [d.session_id, d.subject, d.department, d.cohort, d.students, d.status,
        bookingText(d.original), bookingText(d.optimized), d.summary,
        d.triggers.map(t => `${t.message} ${t.event_ids.join(', ')} · ${t.slot_ids.join(', ')}`).join(' '), d.reasons.join(' ')])),
      table('Mandatory constraints', ['Session', 'Check', 'Result', 'Evidence'],
        data.decisions.flatMap(d => d.constraints.map(c => [d.session_id, c.constraint, c.satisfied ? 'Satisfied' : 'Violated', c.detail]))),
      table('Alternative classrooms', ['Session', 'Fixed time and faculty', 'Classroom', 'Building', 'Floor', 'Seats', 'Status', 'Evidence'],
        data.decisions.flatMap(d => d.alternatives.map(a => [d.session_id, bookingText(d.alternative_basis),
          a.room, a.building, a.floor, a.seats, a.status,
          a.blockers.length ? a.blockers.map(b => b.detail).join(' ') : 'Passes the local mandatory checks.']))),
      ...(data.decisions.some(d => d.routes.length) ? [table('Graph routes', ['Session', 'World', 'From', 'To', 'Origin slot',
        'Destination slot', 'Metres', 'Route status'], data.decisions.flatMap(d => d.routes.map(r =>
        [d.session_id, r.world, r.origin, r.destination, r.origin_slot, r.destination_slot, r.distance_m, decisionLabel(r.status)])))] : []),
      ...(data.verification?.violations.length ? [table('Independent verification findings', ['Finding', 'Sessions', 'Slots'],
        data.verification.violations.map(v => [v.message, v.session_ids.join(', '), v.slot_ids.join(', ')]))] : []),
    ],
  };
}

export function buildReport(type: ReportType, data: {
  snapshot: Snapshot; metadata: History; layout: Layout; summary: Summary; world?: World;
  timetable?: Timetable; movement?: MovementResponse; filter: Filter;
}): Report {
  const { snapshot, metadata, layout, summary, world, timetable, movement, filter } = data;
  const { current, problem, scenario, solution } = snapshot;
  const optimized = solution?.optimized_world ?? undefined;
  const recovery = affectedRecovery(problem ?? undefined, optimized);
  const alterations = assignmentChanges(current, optimized);
  const resource = resourceChange(current, optimized);
  const walking = current.metrics.unscheduled_sessions || optimized?.metrics.unscheduled_sessions
    ? null : walkingComparison(current, optimized);
  const report: Report = { facts: [], notes: [], charts: [], tables: [] };
  const { facts, notes, charts, tables } = report;
  const byRoom = new Map(layout.rooms.map(room => [room.id, room]));
  const building = (id?: string | null) => layout.buildings.find(b => b.id === id)?.name ?? id;
  const staff = (id?: string | null) => metadata.faculty.find(f => f.id === id)?.name ?? id;
  const department = (id?: string | null) => metadata.departments.find(d => d.id === id)?.name ?? id;
  const roomCode = (id?: string | null) => id ? byRoom.get(id)?.room_code ?? id : null;
  const timetableRows = new Map(timetable?.rows.map(row => [row.session.id, row]));
  const metric = (key: keyof World['metrics'], w?: World | null): Cell => {
    const value = w?.metrics[key];
    return typeof value === 'number' ? value : null;
  };
  const affected = problem?.affected_session_ids ?? [];
  const recoveryFacts: [string, Cell][] = [
    ['Strategy', solution ? strategyLabels[solution.strategy] : 'No saved solution selected'],
    ['Solver status', solution ? label(solution.solver_status) : null],
    ['Execution time (s)', solution?.runtime_seconds],
    ['Recovery status', solution ? label(solution.recovery_status) : null],
    ['Independent verification', solution?.verification ? (solution.verification.passed ? 'Passed' : 'Failed') : 'No verified Optimized World'],
    ['Hard violations in verified result', solution?.verification?.hard_violations],
    ['Affected sessions', problem ? affected.length : null],
    ['Recovered sessions', optimized ? recovery?.recovered ?? 0 : null],
    ['Recovery (%)', recovery?.percentage],
    ['Unresolved sessions', (optimized ?? problem)?.metrics.unscheduled_sessions],
  ];
  const impactRows = (ids: string[]) => ids.map(id => {
    const row = timetableRows.get(id);
    return [id, row?.session.subject_name, department(row?.department_id), row?.cohort_name,
      problem?.unresolved_session_ids.includes(id) ? 'Unresolved in Problem World' : 'Affected'];
  });
  const effects = () => (problem?.resource_effects ?? []).map(e => {
    const room = byRoom.get(e.resource_id);
    return [label(e.resource_type), room?.room_code ?? staff(e.resource_id), building(room?.building_id), room?.floor_number,
      e.slot_id, e.unavailable ? 'Unavailable' : 'Capacity limited', e.capacity_limit];
  });
  const scenarioNote = () => {
    if (scenario) notes.push(scenario.original_statement ?? scenario.name);
    if (!problem) notes.push(scenario ? 'This scenario has no saved simulation.' : 'Select a saved scenario to include disruption results.');
  };
  const solverNotes = () => {
    if (!solution) notes.push('Select a saved optimization run to include verification and recovery results.');
    else if (!optimized) notes.push('This run produced no usable optimized timetable. Problem World assignments remain unresolved.');
    else if (solution.recovery_status === 'partial') notes.push('The verified result retains unresolved sessions.');
    if (solution && solution.solver_status !== 'optimal' && optimized)
      notes.push('The solver returned a usable result. Global optimality has no certificate for this run.');
  };

  if (type === 'executive') {
    facts.push(['Buildings', summary.building_count], ['Floors', summary.floor_count], ['Classrooms', summary.room_count],
      ['Students', summary.student_count], ['Faculty', summary.faculty_count], ...recoveryFacts);
    scenarioNote();
    solverNotes();
    if (problem) {
      notes.push(`The confirmed disruption affected ${affected.length} sessions across ${new Set(problem.resource_effects.map(e => e.resource_id)).size} resources.`);
      if (optimized) notes.push(`The selected run schedules ${optimized.metrics.scheduled_sessions} of ${optimized.metrics.total_sessions} sessions.`);
      tables.push(table('Affected resources', ['Type', 'Resource', 'Building', 'Floor', 'Slot', 'Effect', 'Seat limit'], effects()));
      tables.push(table('Affected sessions', ['Session', 'Subject', 'Department', 'Cohort', 'Problem status'], impactRows([...affected])));
    }
    notes.push('The baseline uses generated academic data and estimated movement distances.');
  }
  if (type === 'impact') {
    scenarioNote();
    if (scenario) tables.push(table('Confirmed events', ['Event', 'Target', 'Days', 'Periods', 'Floor', 'Seat limit'],
      scenario.events.map(e => [label(e.type), roomCode(e.target_id) ?? e.target_id, e.days.join(', '), e.periods.join(', '),
        'floor_number' in e ? e.floor_number : null, 'new_capacity' in e ? e.new_capacity : null])));
    if (problem) {
      tables.push(table('Affected sessions', ['Session', 'Subject', 'Department', 'Cohort', 'Problem status'], impactRows([...affected])));
      const affectedRows = affected.map(id => timetableRows.get(id));
      facts.push(['Affected departments', new Set(affectedRows.map(row => row?.department_id).filter(Boolean)).size],
        ['Affected cohorts', new Set(affectedRows.map(row => row?.session.cohort_id).filter(Boolean)).size],
        ['Affected buildings', new Set(problem.resource_effects.map(e => byRoom.get(e.resource_id)?.building_id).filter(Boolean)).size],
        ['Affected floors', new Set(problem.resource_effects.flatMap(e => {
          const room = byRoom.get(e.resource_id);
          return room ? [room.building_id + '/' + room.floor_number] : [];
        })).size]);
      tables.push(table('Resource restrictions by period', ['Type', 'Resource', 'Building', 'Floor', 'Slot', 'Effect', 'Seat limit'], effects()));
      tables.push(table('Unresolved sessions', ['Session', 'Subject', 'Department', 'Cohort', 'Problem status'], impactRows([...problem.unresolved_session_ids])));
      for (const [title, historical] of [['Historical disruption impact', true], ['Active scheduling conflicts', false]] as const)
        tables.push(table(title, ['Category', 'Type', 'Finding', 'Sessions', 'Resources', 'Slots'],
          problem.conflicts.filter(c => (c.category === 'disruption_impact') === historical)
            .map(c => [label(c.category), label(c.type), c.message, c.session_ids.join(', '), c.entity_ids.join(', '), c.slot_ids.join(', ')])));
    }
  }
  if (type === 'comparison') {
    const worlds = [current, problem, optimized];
    const names = ['Current', 'Problem', 'Optimized'];
    const metrics: [string, keyof World['metrics']][] = [
      ['Total academic sessions', 'total_sessions'], ['Scheduled sessions', 'scheduled_sessions'],
      ['Unscheduled sessions', 'unscheduled_sessions'], ['Affected sessions', 'affected_sessions'],
      ['Active conflicts', 'conflict_count'], ['Hard constraint violations', 'hard_violations'],
      ['Room changes', 'room_changes'], ['Start-slot changes', 'slot_changes'], ['Faculty changes', 'faculty_changes'],
      ['Room occupancy (%)', 'room_utilization_percent'], ['Estimated walking (student-metres)', 'estimated_walking_distance_m'],
    ];
    tables.push(table('World metrics', ['Metric', ...names], [
      ...metrics.map(([title, key]) => [title, ...worlds.map(w => metric(key, w))]),
      ['Recovered sessions', null, null, optimized ? recovery?.recovered ?? 0 : null],
      ['Recovery (%)', null, null, recovery?.percentage],
      ['Seat-capacity utilization (%)', ...worlds.map(w => w?.metrics.resources?.seat_utilization_percent)],
      ['Unused seat-periods', ...worlds.map(w => w?.metrics.resources?.unused_seat_periods)],
      ['Solver status', null, null, solution ? label(solution.solver_status) : null],
      ['Solver runtime (s)', null, null, solution?.runtime_seconds],
      ['Independent verification', null, null, recoveryFacts[4][1]],
    ]));
    charts.push({ title: 'Scheduled academic sessions', max: current.metrics.total_sessions, unit: '',
      values: worlds.map((w, i) => [names[i], w?.metrics.scheduled_sessions ?? null]) },
      { title: 'Seat-capacity utilization', max: 100, unit: '%',
        values: worlds.map((w, i) => [names[i], w?.metrics.resources?.seat_utilization_percent ?? null]) });
    facts.push(...recoveryFacts.slice(0, 5));
    if (resource) facts.push(['Seat utilization change (percentage points)', resource.points],
      ['Seat utilization change (relative %)', resource.relative], ['Unused seat-period change', resource.unused],
      ['Unused seat-period change (relative %)', resource.unusedPercent]);
    if (walking) facts.push(['Walking change (student-metres)', walking.change],
      ['Walking change (relative %)', walking.percentage == null ? null : Math.sign(walking.change) * walking.percentage]);
    if (!resource || !walking) notes.push('Improvement calculations require matching complete schedules and available measures.');
    if (problem && problem.metrics.unscheduled_sessions) notes.push('Problem World totals cover fewer sessions. Differences caused by cancellation do not count as gains.');
    solverNotes();
  }
  if (type === 'timetable' && timetable) {
    const rows = timetable.rows.flatMap(row => {
      const a = row.assignment;
      const room = a.room_id ? byRoom.get(a.room_id) : undefined;
      const placement = calendarPlacement(row, timetable.time_slots);
      if ((filter.department && row.department_id !== filter.department) ||
          (filter.building && room?.building_id !== filter.building) ||
          (filter.cohort && row.session.cohort_id !== filter.cohort) ||
          (filter.faculty && a.faculty_id !== filter.faculty) ||
          (filter.room && a.room_id !== filter.room) ||
          (filter.day && placement?.day !== filter.day) ||
          (filter.period && (!placement || +filter.period < placement.period || +filter.period > placement.lastPeriod))) return [];
      return [[placement?.day, placement?.period, placement?.start, placement?.end, row.session.subject_name,
        department(row.department_id), row.cohort_name, row.assigned_faculty_name, row.room_code,
        building(room?.building_id), room?.floor_number, label(a.status), row.session.duration_periods]];
    });
    tables.push(table('Weekly timetable', ['Day', 'Start period', 'Start', 'End', 'Subject', 'Department', 'Cohort',
      'Faculty', 'Classroom', 'Building', 'Floor', 'Status', 'Duration (periods)'], rows));
    notes.push('A single row covers each session. The end time includes all periods in a laboratory block.');
  }
  if (type === 'resources' && world?.metrics.resources) {
    const usage = world.metrics.resources.rooms;
    const rooms = layout.rooms.filter(r => !filter.building || r.building_id === filter.building);
    const total = summarize(rooms.map(r => usage[r.id]));
    const headings = ['Group', 'Occupied periods', 'Available periods', 'Room occupancy (%)', 'Seat utilization (%)', 'Unused seat-periods'];
    const row = (name: string, s: typeof total) => [name, s.occupied, s.available, s.occupancy, s.efficiency, s.unused];
    const groups = (key: (r: Layout['rooms'][number]) => string) => [...new Set(rooms.map(key))]
      .map(name => [name, summarize(rooms.filter(r => key(r) === name).map(r => usage[r.id]))] as const);
    facts.push(['Room occupancy (%)', total.occupancy], ['Seat utilization (%)', total.efficiency],
      ['Occupied room-periods', total.occupied], ['Available room-periods', total.available], ['Unused seat-periods', total.unused]);
    tables.push(table('Classroom utilization', [...headings, 'Building', 'Floor', 'Type', 'Status'], rooms.map(r => {
      const s = summarize([usage[r.id]]);
      return [...row(r.room_code, s), building(r.building_id), r.floor_number, r.room_type,
        !s.available ? 'Unavailable' : !s.occupied ? 'Idle' : s.occupancy! < total.occupancy! ? 'Below selected occupancy average' : 'In use'];
    })));
    for (const [title, key] of [
      ['Building utilization', r => building(r.building_id)!],
      ['Floor utilization', r => `${building(r.building_id)} / Floor ${r.floor_number}`],
      ['Room-type utilization', r => r.room_type],
    ] as [string, (r: Layout['rooms'][number]) => string][]) {
      const grouped = groups(key);
      tables.push(table(title, headings, grouped.map(([name, s]) => row(name, s))));
      if (title === 'Building utilization') charts.push({ title: 'Occupied seat capacity by building', max: 100, unit: '%',
        values: grouped.map(([name, s]) => [name, s.efficiency]) });
    }
    notes.push('Room occupancy uses available room-periods. Seat efficiency uses effective seats in occupied periods, including temporary capacity reductions.');
    if (world.metrics.unscheduled_sessions) notes.push('This world has unresolved sessions. Figures reflect scheduled classes.');
    if (world.id === optimized?.id && solution?.strategy === 'balance_utilization') {
      notes.push('The selected resource optimization run prioritized classroom fit.');
      if (resource && !filter.building) facts.push(['Campus seat utilization change (percentage points)', resource.points],
        ['Campus unused seat-period change', resource.unused]);
    }
  }
  if (type === 'movement' && movement) {
    const summaries = [['Weekly', movement.weekly], ...movement.daily.map(d => [d.day, d.summary] as const)] as const;
    const cohort = movement.cohorts.find(c => c.id === movement.cohort_id);
    const walkingUnit = cohort ? 'metres per student' : 'student-metres';
    const distances = (s: MovementResponse['weekly']) => cohort ? s.representative_distance_m : s.student_distance_m;
    facts.push(['Cohort', cohort?.name ?? 'All cohorts'], ['Students in selected cohort', cohort?.student_count],
      ['Scheduled sessions', movement.scheduled_sessions], ['Required sessions', movement.required_sessions]);
    tables.push(table('Movement summaries', ['Window', 'Cohort', `Distance (${walkingUnit})`, 'Transitions', 'Between buildings', 'Between floors',
      'Unavailable routes', 'Omitted transitions', 'Coverage'], summaries.map(([name, s]) =>
      [name, cohort?.name ?? 'All cohorts', distances(s), s.transitions, s.inter_building_transitions, s.inter_floor_transitions, s.unavailable_routes, s.omitted_transitions, label(s.distance_status)])));
    tables.push(table('Classroom transitions', ['Day', 'Cohort', 'From room', 'To room', 'From building', 'To building',
      'Available minutes', 'Route length (m)', 'Route status'], movement.transitions.map(t =>
      [t.day, movement.cohorts.find(c => c.id === t.cohort_id)?.name, roomCode(t.origin_room_id), roomCode(t.destination_room_id),
        building(byRoom.get(t.origin_room_id)?.building_id), building(byRoom.get(t.destination_room_id)?.building_id),
        t.available_minutes, t.distance_m, label(t.status)])));
    notes.push('Distances are estimates from the procedural campus movement graph. The model uses student timetables and cohort size.');
    if (filter.day) notes.push('Day selection filters classroom transitions. Weekly and daily summaries retain their labelled windows.');
    if (world?.id === optimized?.id && solution?.strategy === 'minimize_walking')
      notes.push('The selected walking optimization run prioritized distances between consecutive activities.');
    if (world?.id === optimized?.id && walking && !filter.cohort && !filter.day) {
      facts.push(['Campus walking change (student-metres)', walking.change],
        ['Campus walking change (relative %)', walking.percentage == null ? null : Math.sign(walking.change) * walking.percentage]);
    } else if (world?.id === optimized?.id) notes.push('Comparable campus-wide improvement is available in the unfiltered report when route and schedule coverage are complete.');
  }
  if (type === 'verification') {
    facts.push(...recoveryFacts, ['Room changes', optimized?.metrics.room_changes],
      ['Start-slot changes', optimized?.metrics.slot_changes], ['Faculty changes', optimized?.metrics.faculty_changes]);
    solverNotes();
    const assignmentFields = (a?: World['assignments'][number]) => [roomCode(a?.room_id), a?.slot_id, staff(a?.faculty_id)];
    if (optimized) {
      tables.push(table('Assignment changes', ['Session', 'Original room', 'Original slot', 'Original faculty',
        'Optimized room', 'Optimized slot', 'Optimized faculty', 'Status'], alterations.map(({ before, after }) =>
        [after.session_id, ...assignmentFields(before), ...assignmentFields(after), label(after.status)])));
      const previous = new Map(current.assignments.map(a => [a.session_id, a]));
      tables.push(table('Original and optimized assignments', ['Session', 'Original room', 'Original slot', 'Original faculty',
        'Optimized room', 'Optimized slot', 'Optimized faculty', 'Status'], optimized.assignments.map(after =>
        [after.session_id, ...assignmentFields(previous.get(after.session_id)), ...assignmentFields(after), label(after.status)])));
    }
    if (solution?.verification) tables.push(table('Independent verification findings', ['Finding', 'Sessions', 'Slots'],
      solution.verification.violations.map(c => [c.message, c.session_ids.join(', '), c.slot_ids.join(', ')])));
  }
  if (!report.tables.length && ['timetable', 'resources', 'movement'].includes(type)) notes.push('Select an available world to load records.');
  return report;
}
