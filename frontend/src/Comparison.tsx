import { Check, CircleAlert, GitCompareArrows, Workflow } from 'lucide-react';
import type { Metrics, Solution, World } from './api';
import { affectedRecovery, assignmentChanges } from './operations';
import { walkingDifference } from './movement';

const count = new Intl.NumberFormat('en');
const percent = new Intl.NumberFormat('en', { maximumFractionDigits: 1 });
const measures: { label: string; key: keyof Metrics }[] = [
  { label: 'Affected sessions', key: 'affected_sessions' },
  { label: 'Active conflicts', key: 'conflict_count' },
  { label: 'Hard constraint violations', key: 'hard_violations' },
  { label: 'Room changes', key: 'room_changes' },
  { label: 'Start-slot changes', key: 'slot_changes' },
  { label: 'Faculty changes', key: 'faculty_changes' },
  { label: 'Room utilization', key: 'room_utilization_percent' },
  { label: 'Estimated walking distance (student-metres)', key: 'estimated_walking_distance_m' },
];

function booking(assignment: World['assignments'][number]) {
  return assignment.status === 'scheduled'
    ? `${assignment.slot_id} · ${assignment.room_id} · ${assignment.faculty_id}`
    : 'Unscheduled';
}

export function Comparison({ current, problem, solution, busy, onOptimize }: {
  current?: World; problem?: World; solution?: Solution; busy: boolean; onOptimize: () => void;
}) {
  const optimized = solution?.optimized_world ?? undefined;
  const snapshots = [
    { key: 'current', label: 'Current world', world: current },
    { key: 'problem', label: 'Problem world', world: problem },
    { key: 'optimized', label: 'Optimized world', world: optimized },
  ];
  const recovery = affectedRecovery(problem, optimized);
  const changes = assignmentChanges(current, optimized);
  const changeInWalking = walkingDifference(current, optimized);
  return <div className="decision-dashboard">
    <div className="world-cards">{snapshots.map(({ key, label, world }) => {
      const metrics = world?.metrics;
      const scheduled = metrics?.scheduled_sessions ?? 0;
      const available = metrics?.total_sessions ? scheduled / metrics.total_sessions * 100 : 0;
      return <article className={`panel scorecard ${key}`} key={key}>
        <h2>{label}</h2>
        {metrics ? <>
          <div className="score"><strong>{count.format(scheduled)}</strong><span> / {count.format(metrics.total_sessions)} scheduled</span></div>
          <div className="coverage" aria-hidden="true"><i style={{ width: available + '%' }} /></div>
          <p>{count.format(metrics.unscheduled_sessions)} unscheduled</p>
        </> : <p>{key === 'optimized' && solution ? 'No usable recovery' : 'Awaiting world data'}</p>}
      </article>;
    })}</div>
    <section className="panel detail decision-summary">
      <div className="table-header"><h2><GitCompareArrows size={18} /> Recovery decision</h2>
        {problem && <button className="secondary" disabled={busy} onClick={onOptimize}><Workflow size={15} /> Run optimization</button>}</div>
      {solution ? <>
        <div className={`verification ${solution.verification?.passed ? '' : 'caution'}`} role="status">
          {solution.verification?.passed ? <Check size={17} /> : <CircleAlert size={17} />}
          <strong>{solution.recovery_status === 'complete' ? 'Complete recovery verified' : solution.recovery_status === 'partial' ? 'Partial recovery verified' : 'Recovery unavailable'}</strong>
          <span>{solution.solver_status.replaceAll('_', ' ')} · {solution.runtime_seconds.toFixed(2)} s</span>
        </div>
        <p>{recovery
          ? `${count.format(recovery.recovered)} of ${count.format(recovery.total)} affected sessions recovered (${percent.format(recovery.percentage)}%). ${optimized?.metrics.unscheduled_sessions ?? 0} sessions remain unscheduled.`
          : solution.recovery_status === 'unavailable'
            ? `The engine returned ${solution.solver_status.replaceAll('_', ' ')} without a usable recovery. ${problem?.metrics.unscheduled_sessions ?? 0} sessions remain unscheduled in the Problem World.`
            : 'The verified timetable has no affected sessions to recover.'}</p>
      </> : <p>{problem ? 'Run optimization to evaluate recovery for this disruption.' : 'Simulate a disruption to compare outcomes.'}</p>}
    </section>
    <section className="panel detail table-panel"><h2>Operational impact</h2>
      <div className="table-scroll"><table><thead><tr><th>Metric</th>{snapshots.map(({label}) => <th key={label}>{label}</th>)}</tr></thead>
        <tbody>{measures.map(({ label, key }) => <tr key={key}><th scope="row">{label}</th>{snapshots.map(({key: worldKey, world}) => {
          const value = world?.metrics[key];
          return <td key={worldKey}>{value == null ? '—' : key === 'room_utilization_percent' ? percent.format(value) + '%' :
            key === 'estimated_walking_distance_m' ? percent.format(value) : count.format(value)}</td>;
        })}</tr>)}</tbody></table></div>
      <p className="movement-note">Walking distance weights each route by cohort size. The optimizer targets disruption recovery.</p>
      {changeInWalking != null && <p>
        Optimized vs. Current with matching scheduled sessions · {changeInWalking > 0 ? '+' : ''}{percent.format(changeInWalking)} student-metres
      </p>}
      {problem && problem.metrics.scheduled_sessions !== current?.metrics.scheduled_sessions &&
        <p className="movement-note">The Problem World has fewer scheduled sessions. Its walking total reflects the reduced coverage.</p>}
      {optimized && changeInWalking == null &&
        <p className="movement-note">A walking-distance difference requires matching scheduled sessions and complete route totals in both worlds.</p>}
    </section>
    {!!changes.length && <section className="panel detail table-panel"><h2>Assignment changes</h2>
      <div className="table-scroll"><table><thead><tr><th>Session</th><th>Baseline assignment</th><th>Recovered assignment</th></tr></thead>
        <tbody>{changes.map(({before,after}) => <tr key={after.session_id}><th scope="row">{after.session_id}</th><td>{booking(before)}</td><td>{booking(after)}</td></tr>)}</tbody></table></div>
    </section>}
  </div>;
}
