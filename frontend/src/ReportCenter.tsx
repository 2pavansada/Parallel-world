import { useEffect, useState } from 'react';
import { Download, FileText, Printer } from 'lucide-react';
import { api, request, strategyLabels, type DecisionExplanation, type Layout, type MovementResponse, type Summary, type Timetable, type World } from './api';
import type { SavedCampus } from './builder';
import { buildDecisionReport, buildReport, reportTypes, type Filter, type History, type ReportType, type Snapshot } from './reportData';
import { downloadCsv } from './reportCsv';
import './reports.css';

const display = new Intl.NumberFormat('en', { maximumFractionDigits: 3 });
const date = (value: string | Date) => new Date(value).toLocaleString();
const days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'];
const unfiltered: Filter = { department: '', building: '', cohort: '', faculty: '', room: '', day: '', period: '' };
const scopedWorld = new Set<ReportType>(['timetable', 'resources', 'movement']);
const errorText = (e: unknown) => e instanceof Error ? e.message : 'The report could not be loaded.';

function Selector({ name, value, set, choices, empty }: {
  name: string; value: string; set: (value: string) => void; choices: [string, string][]; empty?: string;
}) {
  return <label>{name}<select aria-label={name} value={value} onChange={e => set(e.target.value)}>
    {empty && <option value="">{empty}</option>}
    {choices.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
  </select></label>;
}

export function ReportCenter({ campusId, campuses }: { campusId?: string; campuses: SavedCampus[] }) {
  const [campus, setCampus] = useState(campusId ?? '');
  const selected = campus || campusId || '';
  return <div className="report-center">
    <section className="panel detail report-campus"><Selector name="Report campus" value={selected} set={setCampus}
      choices={campuses.map(c => [c.id, c.name + (c.custom ? '' : ' · Demo')])} /></section>
    {selected ? <CampusReports key={selected} campus={selected} /> : <p role="status">Connect to a campus to create a report.</p>}
  </div>;
}

function CampusReports({ campus }: { campus: string }) {
  const [context, setContext] = useState<{ metadata: History; summary: Summary; layout: Layout }>();
  const [contextError, setContextError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [type, setType] = useState<ReportType>('executive');
  const [scenario, setScenario] = useState('');
  const [solution, setSolution] = useState('');
  const [worldKey, setWorld] = useState('current');
  const [since, setSince] = useState('');
  const [until, setUntil] = useState('');
  const [filter, setFilter] = useState(unfiltered);
  useEffect(() => {
    const controller = new AbortController();
    setContextError('');
    void Promise.all([
      request<History>(`/campus/${campus}/reports/history`, undefined, controller.signal),
      api.summary(campus), api.layout(campus),
    ]).then(([metadata, summary, layout]) => {
      if (!controller.signal.aborted) setContext({ metadata, summary, layout });
    }).catch(e => { if (!controller.signal.aborted) setContextError(errorText(e)); });
    return () => controller.abort();
  }, [campus, attempt]);
  if (contextError) return <section className="panel detail"><p role="alert">{contextError}</p>
    <button className="secondary" onClick={() => setAttempt(attempt + 1)}>Retry loading reports</button></section>;
  if (!context) return <p role="status" className="activity">Loading saved campus history…</p>;
  const { metadata, layout } = context;
  const scenarioChoices = metadata.scenarios.filter(item => {
    const local = new Date(item.created_at);
    const calendarDate = local.toLocaleDateString('sv-SE');
    return (!since || calendarDate >= since) && (!until || calendarDate <= until);
  });
  const selectedScenario = scenarioChoices.find(s => s.id === scenario);
  const run = selectedScenario?.runs.find(s => s.id === solution);
  const reportWorld = worldKey === 'optimized' && run?.recovery !== 'unavailable' && run ? 'optimized'
    : worldKey === 'problem' && selectedScenario?.simulated ? 'problem' : 'current';
  const filterField = (name: string, key: keyof Filter, choices: [string, string][], empty = 'All') =>
    <Selector name={name} value={filter[key]} set={value => setFilter(prev => ({ ...prev, [key]: value }))} choices={choices} empty={empty} />;
  const selectScenario = (id: string) => {
    setScenario(id); setSolution(''); setWorld('current');
  };

  return <>
    <section className="report-type-grid" aria-label="Report types">
      {Object.entries(reportTypes).map(([id, title]) => <button key={id} className="panel" aria-pressed={type === id}
        onClick={() => { setType(id as ReportType); setFilter(unfiltered); }}>
        <FileText size={17} /> {title}</button>)}
    </section>
    <section className="panel detail report-controls">
      <h2>Report configuration</h2>
      <div className="filter-row">
        <label>Scenario from<input type="date" value={since} onChange={e => { setSince(e.target.value); selectScenario(''); }} /></label>
        <label>Scenario through<input type="date" value={until} onChange={e => { setUntil(e.target.value); selectScenario(''); }} /></label>
        <Selector name="Scenario" value={selectedScenario?.id ?? ''} set={selectScenario} empty="Choose a scenario"
          choices={scenarioChoices.map(s => [s.id, s.name + ' · ' + date(s.created_at)])} />
        <Selector name="Optimization solution" value={run?.id ?? ''} set={id => { setSolution(id); setWorld('current'); }}
          empty="Choose a saved solution" choices={selectedScenario?.runs.map(s => [s.id,
            `${strategyLabels[s.strategy]} · ${s.recovery} · ${date(s.created_at)} · ${s.id.slice(-6)}`]) ?? []} />
        {scopedWorld.has(type) && <Selector name="Report world" value={reportWorld} set={setWorld}
          choices={([['current', 'Current World'],
            ...(selectedScenario?.simulated ? [['problem', 'Problem World']] : []),
            ...(run && run.recovery !== 'unavailable' ? [['optimized', 'Optimized World']] : [])]) as [string, string][]} />}
      </div>
      {!scenarioChoices.length && <p>No scenarios in this campus and date range. Current World reports are available.</p>}
      {selectedScenario && !selectedScenario.runs.length && <p>This scenario has no saved optimization runs.</p>}
      {type === 'timetable' && <div className="filter-row">
        {filterField('Department', 'department', metadata.departments.map(d => [d.id, d.name]))}
        {filterField('Cohort', 'cohort', metadata.cohorts.map(c => [c.id, c.name]))}
        {filterField('Faculty', 'faculty', metadata.faculty.map(f => [f.id, f.name]))}
        {filterField('Classroom', 'room', layout.rooms.map(r => [r.id, r.room_code]))}
        {filterField('Day', 'day', days.map(d => [d, d]))}
        {filterField('Period', 'period', Array.from({ length: 6 }, (_, i) => [String(i + 1), String(i + 1)]))}
      </div>}
      {(type === 'timetable' || type === 'resources') && <div className="filter-row">
        {filterField('Building', 'building', layout.buildings.map(b => [b.id, b.name]))}
      </div>}
      {type === 'movement' && <div className="filter-row">
        {filterField('Movement cohort', 'cohort', metadata.cohorts.map(c => [c.id, c.name]))}
        {filterField('Transition day', 'day', days.map(d => [d, d]))}
      </div>}
    </section>
    <Preview key={JSON.stringify([type, selectedScenario?.id, run?.id, reportWorld, filter])} type={type} campus={campus}
      scenario={selectedScenario?.id} solution={run?.id} worldKey={reportWorld} filter={filter} {...context} />
  </>;
}

function Preview({ type, campus, scenario, solution, worldKey, filter, metadata, layout, summary }: {
  type: ReportType; campus: string; scenario?: string; solution?: string; worldKey: string; filter: Filter;
  metadata: History; layout: Layout; summary: Summary;
}) {
  const [requestNumber, setRequest] = useState(0);
  const [data, setData] = useState<{
    snapshot: Snapshot; world?: World; timetable?: Timetable; movement?: MovementResponse; generatedAt: Date;
  } | { decision: DecisionExplanation; generatedAt: Date }>();
  const [error, setError] = useState('');
  const [csvTable, setCsvTable] = useState('0');
  useEffect(() => {
    if (!requestNumber) return;
    const controller = new AbortController();
    const signal = controller.signal;
    const query = new URLSearchParams();
    if (scenario) query.set('scenario_id', scenario);
    if (solution) query.set('solution_id', solution);
    void (async () => {
      if (type === 'decisions' && scenario && solution) {
        const decision = await api.decisions(campus, scenario, solution, signal);
        if (!signal.aborted) setData({ decision, generatedAt: new Date() });
        return;
      }
      const snapshot = await request<Snapshot>(`/campus/${campus}/reports/snapshot?${query}`, undefined, signal);
      const world = (worldKey === 'optimized' ? snapshot.solution?.optimized_world : worldKey === 'problem'
        ? snapshot.problem : snapshot.current) ?? undefined;
      const timetableId = type === 'timetable' ? world?.id
        : type === 'impact' || type === 'executive' ? snapshot.current.id : undefined;
      const [timetable, movement] = await Promise.all([
        timetableId ? api.timetable(timetableId, signal) : undefined,
        type === 'movement' && world ? api.movement(world.id, filter.cohort, filter.day, signal) : undefined,
      ]);
      if (!signal.aborted) setData({ snapshot, world, timetable, movement, generatedAt: new Date() });
    })().catch(e => { if (!signal.aborted) setError(errorText(e)); });
    return () => controller.abort();
  }, [requestNumber, campus, scenario, solution, type, worldKey, filter]);
  const worldData = data && 'snapshot' in data ? data : undefined;
  const report = data && ('decision' in data ? buildDecisionReport(data.decision)
    : buildReport(type, { ...data, metadata, layout, summary, filter }));
  const needsSolution = type === 'decisions' && (!scenario || !solution);
  const exportable = report ? (report.tables.length ? report.tables : report.facts.length
    ? [{ title: 'Summary', headings: ['Measure', 'Value'], rows: report.facts }] : []) : [];
  const selectedTable = exportable[+csvTable];
  const filename = [summary.name, type, scopedWorld.has(type) ? worldData?.world?.id : scenario, solution, selectedTable?.title]
    .filter(Boolean).join('-');
  return <>
    <div className="report-actions">
      <button className="primary" disabled={needsSolution || (!!requestNumber && !report && !error)} onClick={() => {
        setData(undefined); setError(''); setCsvTable('0'); setRequest(requestNumber + 1);
      }}>Generate report</button>
      <button className="secondary" disabled={!report} onClick={() => window.print()}><Printer size={16} /> Print / Save as PDF</button>
      {exportable.length > 1 && <Selector name="CSV table" value={csvTable} set={setCsvTable}
        choices={exportable.map((group, i) => [String(i), group.title])} />}
      <button className="secondary" disabled={!selectedTable || !selectedTable.rows.length} onClick={() => {
        if (selectedTable) downloadCsv(filename, selectedTable.headings, selectedTable.rows);
      }}><Download size={16} /> Download CSV</button>
    </div>
    {!data && !error && <p role="status">{needsSolution ? 'Choose a scenario and saved optimization solution.'
      : requestNumber ? 'Generating report from saved campus data…' : 'Generate a preview for the selected filters.'}</p>}
    {error && <p role="alert" className="notice">{error}</p>}
    {report && data && <article className="report-document panel detail" data-report={type} aria-label="Report preview">
      <header className="report-document-header"><div className="eyebrow">PARALLEL WORLD · SYNORA</div>
        <h2>{reportTypes[type]}</h2>
        <p><strong>{summary.name}</strong> · {metadata.institution ?? 'Institution unspecified'}</p>
        <p>Generated {date(data.generatedAt)}</p>
        {scenario && <p>Scenario {'decision' in data ? data.decision.scenario : data.snapshot.scenario?.name} · {scenario}</p>}
        {solution && <p>Solution {solution}</p>}
        {scopedWorld.has(type) && <p>{worldKey[0].toUpperCase() + worldKey.slice(1)} World · {worldData?.world?.id}</p>}
        {Object.values(filter).some(Boolean) && <p>Filters · {Object.entries(filter).filter(([, value]) => value)
          .map(([key, value]) => `${key} ${layout.buildings.find(b => b.id === value)?.name ??
            layout.rooms.find(r => r.id === value)?.room_code ??
            metadata.departments.find(d => d.id === value)?.name ?? metadata.cohorts.find(c => c.id === value)?.name ??
            metadata.faculty.find(f => f.id === value)?.name ?? value}`).join(' · ')}</p>}
      </header>
      {!!report.facts.length && <dl className="report-facts">{report.facts.map(([name, value]) =>
        <div key={name}><dt>{name}</dt><dd className={name === 'Recovery status' || name === 'Independent verification' ? 'report-status' : undefined}>{typeof value === 'number' ? display.format(value) : value ?? '—'}</dd></div>)}</dl>}
      {!!report.notes.length && <section className="report-notes"><h3>Findings and scope</h3>
        <ul>{report.notes.map((note, i) => <li key={i}>{note}</li>)}</ul></section>}
      {report.charts.map(chart => <section className="report-chart" key={chart.title}><h3>{chart.title}</h3>
        {chart.values.map(([name, value]) => <div className="report-bar" key={name}><span>{name}</span>
          <meter aria-label={name + ' ' + chart.title} min={0} max={chart.max || 1} value={value ?? 0} />
          <strong>{value == null ? '—' : display.format(value) + chart.unit}</strong></div>)}</section>)}
      {report.tables.map(group => <section className="report-table" key={group.title}><h3>{group.title}</h3>
        {!group.rows.length ? <p>No matching records.</p> : <div className="table-scroll"><table>
          <thead><tr>{group.headings.map(heading => <th scope="col" key={heading}>{heading}</th>)}</tr></thead>
          <tbody>{group.rows.map((row, i) => <tr key={i}>{row.map((cell, j) =>
            <td key={j}>{typeof cell === 'number' ? display.format(cell) : cell ?? '—'}</td>)}</tr>)}</tbody>
        </table></div>}</section>)}
    </article>}
  </>;
}
