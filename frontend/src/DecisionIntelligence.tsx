import { useEffect, useState } from 'react';
import { api, type DecisionExplanation } from './api';
import { bookingText, decisionFacts, decisionLabel } from './decisionData';
import './decisions.css';

export function DecisionIntelligence({ campus, scenario, solution }: { campus: string; scenario: string; solution: string }) {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<DecisionExplanation>();
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [session, setSession] = useState('');
  useEffect(() => {
    if (!open || data) return;
    const controller = new AbortController();
    void api.decisions(campus, scenario, solution, controller.signal).then(result => {
      if (!controller.signal.aborted) setData(result);
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); });
    return () => controller.abort();
  }, [open, data, campus, scenario, solution, attempt]);
  const decision = data?.decisions.find(item => item.session_id === session) ?? data?.decisions[0];
  return <section className="panel detail decision-explanation" aria-label="Decision Intelligence">
    <div className="table-header"><h2>Decision Intelligence</h2>
      <button className="secondary" aria-expanded={open} aria-controls="decision-evidence" onClick={() => {
        setError(''); setOpen(!open);
      }}>{open ? 'Hide explanation' : 'Why this decision?'}</button>
    </div>
    {open && <div id="decision-evidence">
      {error ? <><p role="alert">{error}</p><button className="secondary" onClick={() => {
        setError(''); setAttempt(attempt + 1);
      }}>Retry</button></> : !data ? <p role="status">Loading saved decision evidence…</p> : <>
        <p>{data.summary}</p>
        <dl className="decision-facts">{decisionFacts(data).map(([label, value]) => <div key={label}>
          <dt>{label}</dt><dd>{typeof value === 'number' ? Number(value.toFixed(3)) : value}</dd>
        </div>)}</dl>
        <h3>Optimization preference</h3><p>{data.objective}</p>
        <details><summary>Benefits and trade-offs</summary><div className="table-scroll"><table>
          <thead><tr><th>Measure</th><th>Current</th><th>Optimized</th><th>Change</th><th>Relative change</th></tr></thead>
          <tbody>{data.measures.map(row => <tr key={row.label}><th scope="row">{row.label}</th>
            {[row.current, row.optimized, row.change, row.change_percent].map((value, index) =>
              <td key={index}>{value == null ? '—' : `${Number(value.toFixed(2))}${index === 4 ? '%' : ''}`}</td>)}</tr>)}</tbody>
        </table></div><p>Change is Optimized minus Current. Seat utilization change is in percentage points.</p></details>
        {decision ? <>
          <div className="filter-row"><label>Session<select value={decision.session_id} onChange={e => setSession(e.target.value)}>
            {data.decisions.map(item => <option key={item.session_id} value={item.session_id}>
              {item.subject} · {item.cohort} · {item.session_id}
            </option>)}
          </select></label></div>
          <h3>{decision.subject} <span className="decision-status" data-status={decision.status}>{decision.status}</span></h3>
          <p>{decision.department} · {decision.cohort} · {decision.students} students</p>
          <p>{decision.summary}</p>
          <dl className="decision-facts"><div><dt>Original assignment</dt><dd>{bookingText(decision.original)}</dd></div>
            <div><dt>Optimized assignment</dt><dd>{bookingText(decision.optimized)}</dd></div></dl>
          <h3>Disruption trigger</h3>
          {decision.triggers.length ? <ul>{decision.triggers.map(finding => <li key={finding.id}>
            {finding.message} {finding.slot_ids.join(', ')}.
            {data.events.filter(event => finding.event_ids.includes(event.id)).map(event => <span key={event.id}>
              {' '}{decisionLabel(event.kind)} · {event.target}{event.floor ? ` · Floor ${event.floor}` : ''}
              {event.seat_limit != null ? ` · ${event.seat_limit} seats` : ''}.
            </span>)}
          </li>)}</ul> : <p>No recorded disruption finding for this session.</p>}
          {decision.reasons.length > 0 && <><h3>Decision evidence</h3><ul>{decision.reasons.map(reason => <li key={reason}>{reason}</li>)}</ul></>}
          {decision.constraints.length > 0 && <details open><summary>Mandatory constraints</summary>
            <ul>{decision.constraints.map(check => <li key={check.constraint}>
              <strong className="decision-status" data-status={check.satisfied ? 'verified' : 'ineligible'}>{check.satisfied ? 'Satisfied' : 'Violated'}</strong>
              {' '}{check.constraint} · {check.detail}
            </li>)}</ul>
          </details>}
          {decision.alternative_basis && <details open><summary>Alternative classrooms</summary>
            <p>Local check for {bookingText(decision.alternative_basis)}.</p>
            <div className="table-scroll"><table><thead><tr><th>Classroom</th><th>Status</th><th>Evidence</th></tr></thead>
              <tbody>{decision.alternatives.map(room => <tr key={room.room}>
                <th scope="row">{room.room} · {room.building}, floor {room.floor} · {room.seats} seats</th>
                <td><span className="decision-status" data-status={room.status}>{room.status === 'feasible' ? 'Feasible alternative' : room.status}</span></td>
                <td>{room.blockers.length ? room.blockers.map(check => check.detail).join(' ') : 'Passes the local mandatory checks.'}</td>
              </tr>)}</tbody>
            </table></div>
          </details>}
          {decision.routes.length > 0 && <details><summary>Graph routes involving this session</summary><ul>
            {decision.routes.map((route, index) => <li key={index}>{route.world} · {route.origin} → {route.destination}
              {' · '}{route.origin_slot} → {route.destination_slot} · {route.distance_m == null ? decisionLabel(route.status) : `${Number(route.distance_m.toFixed(2))} m`}</li>)}
          </ul></details>}
        </> : <p>This run has no affected, changed or unresolved sessions.</p>}
        <details><summary>Evidence limitations</summary><ul>{data.limitations.map(note => <li key={note}>{note}</li>)}</ul></details>
      </>}
    </div>}
  </section>;
}
