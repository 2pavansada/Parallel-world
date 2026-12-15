import { useEffect, useState, type ReactNode } from 'react';
import { builder, buildingTemplate, template, type Config, type RoomInput } from './builder';
import { normalizeBuilderReferences, renameBuilderReference, updateBuildingFloors } from './builderReferences';
import { Twin } from './Twin';
import { campusAvailability } from './restrictions';
import type { Layout } from './api';

const steps = ['Campus information', 'Buildings', 'Floors', 'Rooms', 'Academics', 'Preview and generate'];
const kinds = ['lecture', 'lab', 'seminar'] as const;

function Field({ label, value, change, options }: {
  label: string; value: string | number; change: (value: string) => void; options?: readonly string[];
}) {
  const missing = options != null && !options.includes(String(value));
  return <label>{label}{options
    ? <select aria-label={label} value={missing ? '' : value} aria-invalid={missing || undefined} onChange={e => change(e.target.value)}>
        {missing && <option value="" disabled>{value ? `Select ${label.toLowerCase()} (previous: ${value})` : `Select ${label.toLowerCase()}`}</option>}
        {options.map(option => <option key={option} value={option}>{option}</option>)}
      </select>
    : <input type={label === 'Building color' ? 'color' : typeof value === 'number' ? 'number' : 'text'}
      step="any" value={value} onChange={e => change(e.target.value)} />}</label>;
}

const setAt = <T,>(items: T[], index: number, value: T) => items.map((item, i) => i === index ? value : item);

export function CampusBuilder({ activate }: { activate: (id: string) => void }) {
  const [config, setConfig] = useState(template);
  const [step, setStep] = useState(0);
  const [index, setIndex] = useState(0);
  const [floor, setFloor] = useState(1);
  const [draft, setDraft] = useState<string>();
  const [drafts, setDrafts] = useState<Awaited<ReturnType<typeof builder.drafts>>>([]);
  const [saved, setSaved] = useState<Awaited<ReturnType<typeof builder.campuses>>>([]);
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [geometry, setGeometry] = useState<Layout>();
  const [selected, select] = useState('');
  const [mode, setMode] = useState<'2D' | '3D'>('2D');
  const [isolated, setIsolated] = useState(false);
  const [previewFloor, setPreviewFloor] = useState(1);
  const [suggestion, setSuggestion] = useState<{index: number; color: string}>();
  const building = config.buildings[index];
  const fields = (content: ReactNode, key?: number) => <div key={key} className="filter-row builder-fields">{content}</div>;
  const change = (next: Config) => { setConfig(next); setGeometry(undefined); setNotice(''); };
  const amend = (patch: Partial<Config>) => change({ ...config, ...patch });
  const updateBuilding = (patch: Partial<Config['buildings'][number]>) =>
    amend({ buildings: setAt(config.buildings, index, { ...building, ...patch }) });

  function identifierField(label: string, kind: 'departments' | 'buildings' | 'cohorts', recordIndex: number) {
    const value = config[kind][recordIndex].code;
    return <label>{label}<input key={value} defaultValue={value} maxLength={32} onBlur={event => {
      const code = event.currentTarget.value.trim();
      if (code === value) {
        event.currentTarget.value = value;
        return;
      }
      const next = renameBuilderReference(config, kind, recordIndex, code);
      if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$/.test(code) || next === config) {
        event.currentTarget.value = value;
        setError(`${label} must be unique and use 1–32 letters, digits, hyphens, or underscores, starting with a letter or digit.`);
        return;
      }
      setError('');
      change(next);
    }} /></label>;
  }

  function setBuildingFloors(count: number) {
    const next = updateBuildingFloors(building, count, message => window.confirm(message));
    if (next !== building) {
      updateBuilding(next);
      setFloor(Math.min(floor, next.floors));
      setPreviewFloor(Math.min(previewFloor, next.floors));
    }
    return next.floors;
  }

  useEffect(() => {
    void builder.drafts().then(setDrafts).catch(() => {});
    void builder.campuses().then(setSaved).catch(() => {});
  }, []);

  async function action(label: string, run: () => Promise<void>) {
    setError(''); setNotice(''); setBusy(label);
    try { await run(); }
    catch (error) { setError(error instanceof Error ? error.message : 'Campus Builder request failed.'); }
    finally { setBusy(''); }
  }

  function load(config: Config, id?: string) {
    change(normalizeBuilderReferences(config)); setDraft(id); setStep(0); setIndex(0); setFloor(1); setSuggestion(undefined); setError('');
  }

  async function save(next: Config) {
    const row = await builder.save(next, draft);
    setDraft(row.id);
    setDrafts(items => [row, ...items.filter(item => item.id !== row.id)]);
    return row.id;
  }

  function photos(ids: string[], update: (ids: string[]) => Config, scope: number) {
    const upload = (file?: File, replace?: number) => {
      if (!file || busy) return;
      void action('Uploading reference image', async () => {
        const id = draft ?? await save(config);
        const ref = await builder.upload(id, file);
        const next = update(replace == null ? [...ids, ref.id] : setAt(ids, replace, ref.id));
        change(next);
        const row = await builder.save(next, id);
        setDrafts(items => [row, ...items.filter(item => item.id !== row.id)]);
        if (scope >= 0) setSuggestion({ index: scope, color: ref.color });
      });
    };
    const accept = 'image/jpeg,image/png,image/webp';
    return <section className="builder-photos"><h3>{scope < 0 ? 'Campus reference photographs' : 'Building reference photographs'}</h3>
      <p>Optional references for procedural modeling. JPG, PNG or WebP up to 5 MB.</p>
      <div className="builder-images">{ids.map((id, i) => <div key={id}>
        {draft && <img src={builder.imageUrl(draft, id)} alt={'Reference ' + (i + 1)} />}
        <label>Replace image {i + 1}<input type="file" accept={accept} onChange={e => upload(e.target.files?.[0], i)} /></label>
        <button className="chip" onClick={() => change(update(ids.filter((_, j) => i !== j)))}>Remove image</button>
      </div>)}</div>
      {ids.length < 4 && <label className="builder-drop" onDragOver={e => e.preventDefault()} onDrop={e => {
        e.preventDefault(); upload(e.dataTransfer.files[0]);
      }}>Drop an image here or choose a file<input type="file" accept={accept} onChange={e => upload(e.target.files?.[0])} /></label>}
      {scope >= 0 && suggestion?.index === scope && <button className="secondary" onClick={() => {
        updateBuilding({ color: suggestion.color }); setSuggestion(undefined);
      }}>Use suggested color {suggestion.color}</button>}
    </section>;
  }

  const rooms = config.buildings.flatMap(b => b.rooms);
  const updateRoom = (i: number, patch: Partial<RoomInput>) =>
    updateBuilding({ rooms: setAt(building.rooms, i, { ...building.rooms[i], ...patch }) });
  const buildingPicker = <label>Building<select aria-label="Building" value={index} onChange={e => { setIndex(+e.target.value); setFloor(1); }}>
    {config.buildings.map((b, i) => <option key={i} value={i}>{b.name}</option>)}</select></label>;
  const floorPicker = <label>Floor<select aria-label="Floor" value={floor} onChange={e => setFloor(+e.target.value)}>
    {Array.from({ length: Math.min(6, building?.floors ?? 0) }, (_, i) => <option key={i}>{i + 1}</option>)}</select></label>;
  const stats = [
    ['Buildings', config.buildings.length], ['Floors', config.buildings.reduce((sum, b) => sum + b.floors, 0)],
    ['Rooms', rooms.length], ['Seats', rooms.reduce((sum, r) => sum + r.capacity, 0)],
    ['Students', config.cohorts.reduce((sum, c) => sum + c.size, 0)],
    ['Faculty', config.departments.reduce((sum, d) => sum + d.faculty, 0)],
    ['Weekly sessions', config.requirements.reduce((sum, r) => sum + r.count, 0)],
  ];

  return <section className="builder panel detail">
    <fieldset disabled={!!busy}>
      <div className="builder-actions">
        <button className="secondary" onClick={() => load(template())}>New configuration</button>
        <label>Saved drafts<select value={drafts.some(d => d.id === draft) ? draft : ''} onChange={e => {
          const row = drafts.find(d => d.id === e.target.value);
          if (row) load(row.config as Config, row.id);
        }}><option value="">Select a draft</option>{drafts.map(d => <option value={d.id} key={d.id}>{String(d.config.name ?? 'Untitled')} · {d.id.slice(0, 5)}</option>)}</select></label>
        <label>Saved campus configurations<select value="" onChange={e => {
          const id = e.target.value;
          if (id) void action('Loading saved configuration', async () => {
            const row = await builder.configuration(id);
            load(row.config as Config, row.id);
          });
        }}><option value="">Open configuration</option>{saved.filter(c => c.custom).map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <button className="secondary" onClick={() => void action('Saving draft', async () => {
          await save(config); setNotice('Draft saved.');
        })}>Save draft</button>
      </div>
      <nav className="builder-steps" aria-label="Campus Builder stages">{steps.map((label, i) =>
        <button className="secondary" key={label} aria-current={step === i ? 'step' : undefined} onClick={() => setStep(i)}>{i + 1}. {label}</button>)}</nav>
      <div className="builder-stats">{stats.map(([label, value]) => <span key={label}><b>{value}</b> {label}</span>)}</div>
      <h2>{steps[step]}</h2>
      {step === 0 && <>
        {fields(<><Field label="Campus name" value={config.name} change={name => amend({ name })} />
          <Field label="Institution name" value={config.institution} change={institution => amend({ institution })} /></>)}
        <label className="builder-description">Campus description<textarea value={config.description} onChange={e => amend({ description: e.target.value })}/></label>
        {photos(config.photos ?? [], next => ({ ...config, photos: next }), -1)}
      </>}
      {step === 1 && <>
        {fields(<>{buildingPicker}<button className="secondary" disabled={config.buildings.length >= 8} onClick={() => {
          const code = 'B' + Date.now().toString(36);
          const x = Math.min(500, Math.max(...config.buildings.map(b => b.x + b.width)) + 10);
          amend({ buildings: [...config.buildings, buildingTemplate(code, config.departments[0].code, x)] });
          setIndex(config.buildings.length);
        }}>Add building</button></>)}
        {building && <div className="builder-card">
          {fields(<>{identifierField('Building identifier', 'buildings', index)}
            <Field label="Building name" value={building.name} change={name => updateBuilding({ name })} />
            <Field label="Department" value={building.department} options={config.departments.map(d => d.code)} change={department => updateBuilding({ department })} />
            {(['width', 'depth', 'x', 'y', 'floor_height'] as const).map(key => <Field key={key} label={key.replace('_', ' ')}
              value={building[key]} change={value => updateBuilding({ [key]: +value })} />)}
            <label>floors<input key={`${index}-${building.floors}`} type="number" min={1} max={6} step={1} defaultValue={building.floors}
              onBlur={event => {
                const count = event.currentTarget.valueAsNumber;
                if (count !== building.floors) event.currentTarget.value = String(setBuildingFloors(count));
              }} /></label>
            {(building.rooms.some(room => room.floor > building.floors) ||
              Object.keys(building.floor_corridors ?? {}).some(number => +number > building.floors)) &&
              <button className="secondary" onClick={() => setBuildingFloors(building.floors)}>Remove rooms and settings on missing floors</button>}
            <Field label="Building color" value={building.color ?? '#557c8c'} change={color => updateBuilding({ color })} /></>)}
          {photos(building.photos ?? [], next => ({ ...config, buildings: setAt(config.buildings, index, { ...building, photos: next }) }), index)}
          <button className="secondary" disabled={config.buildings.length < 2} onClick={() => {
            amend({ buildings: config.buildings.filter((_, i) => i !== index) }); setIndex(0); setFloor(1);
          }}>Remove building</button>
        </div>}
      </>}
      {(step === 2 || step === 3) && building && <>
        {fields(<>{buildingPicker}{floorPicker}{step === 2 && <Field label="Central corridor width" value={building.floor_corridors?.[floor] ?? building.corridor_width ?? 4}
          change={value => updateBuilding({ floor_corridors: { ...building.floor_corridors, [floor]: +value } })} />}</>)}
        {step === 2 && <p>Rooms face a central corridor. A stair and entrance connect the floors at the west end.</p>}
        {step === 2 && <button className="secondary" onClick={() => void action('Validating floor plan', async () => {
          const layout = await builder.preview(config); setGeometry(layout);
          select(layout.buildings[index].id); setIsolated(true); setPreviewFloor(floor); setMode('2D');
        })}>Preview floor plan</button>}
        <div className="builder-room-list">{building.rooms.map((room, i) => room.floor !== floor ? null : <div className="builder-card" key={i}>
          {step === 2 ? <span>{room.code} · {room.name} · {room.capacity} seats</span> :
            fields(<>{(['code','name','capacity','floor','x','width','depth'] as const).map(key => <Field key={key}
              label={key} value={room[key]} change={value => updateRoom(i, { [key]: typeof room[key] === 'number' ? +value : value })} />)}
              <Field label="Room type" value={room.kind} options={kinds} change={kind => updateRoom(i, { kind: kind as RoomInput['kind'] })} />
              <Field label="Corridor side" value={room.side} options={['north','south']} change={side => updateRoom(i, { side })} /></>)}
          <button className="chip" onClick={() => updateBuilding({ rooms: building.rooms.filter((_, j) => i !== j) })}>Remove {room.code}</button>
        </div>)}</div>
        <button className="secondary" onClick={() => {
          const code = building.code + '-' + Date.now().toString(36);
          updateBuilding({ rooms: [...building.rooms, { code, name: 'New classroom', kind: 'lecture', capacity: 65,
            floor, side: 'north', x: 2, width: 8, depth: 6 }] }); setStep(3);
        }}>Add classroom</button>
      </>}
      {(step === 0 || step === 4) && <>
        <h3>Departments and staffing</h3>
        {config.departments.map((d, i) => fields(<div key={i} className="builder-row">
          {identifierField('Department code', 'departments', i)}
          <Field label="Department name" value={d.name} change={name => amend({ departments: setAt(config.departments, i, { ...d, name }) })} />
          <Field label="Faculty count" value={d.faculty} change={value => amend({ departments: setAt(config.departments, i, { ...d, faculty: +value }) })} />
          <button className="chip" disabled={config.departments.length < 2} onClick={() => amend({ departments: config.departments.filter((_, j) => i !== j) })}>Remove department</button>
        </div>, i))}
        <button className="secondary" onClick={() => amend({ departments: [...config.departments, { code: 'D' + Date.now().toString(36), name: 'New department', faculty: 2 }] })}>Add department</button>
      </>}
      {step === 4 && <>
        <h3>Cohorts</h3>
        {config.cohorts.map((c, i) => {
          const patch = (part: Partial<typeof c>) => amend({ cohorts: setAt(config.cohorts, i, { ...c, ...part }) });
          return <div key={i}>{fields(<>
            {identifierField('Cohort code', 'cohorts', i)}
            <Field label="Department" value={c.department} options={config.departments.map(d => d.code)} change={department => patch({ department })} />
            <Field label="Home building" value={c.home} options={config.buildings.map(b => b.code)} change={home => patch({ home })} />
            <Field label="Academic year" value={c.year} change={v => patch({ year: +v })} />
            <Field label="Students" value={c.size} change={v => patch({ size: +v })} />
            <button className="chip" disabled={config.cohorts.length < 2} onClick={() => amend({ cohorts: config.cohorts.filter((_, j) => j !== i) })}>Remove cohort</button>
          </>)}</div>;
        })}
        <button className="secondary" onClick={() => amend({ cohorts: [...config.cohorts, { code: 'C' + Date.now().toString(36),
          department: config.departments[0].code, home: config.buildings[0].code, size: 63, year: 1 }] })}>Add cohort</button>
        <h3>Weekly subject requirements</h3><p>Qualified faculty are numbered within the cohort's department.</p>
        {config.requirements.map((r, i) => {
          const patch = (part: Partial<typeof r>) => amend({ requirements: setAt(config.requirements, i, { ...r, ...part }) });
          return <div className="builder-card" key={i}>{fields(<>
            <Field label="Subject code" value={r.code} change={code => patch({ code })} />
            <Field label="Subject name" value={r.subject} change={subject => patch({ subject })} />
            <Field label="Cohort" value={r.cohort} options={config.cohorts.map(c => c.code)} change={cohort => patch({ cohort })} />
            <Field label="Room type" value={r.kind} options={kinds} change={kind => patch({ kind: kind as RoomInput['kind'] })} />
            <Field label="Sessions per week" value={r.count} change={v => patch({ count: +v })} />
            <Field label="Consecutive periods" value={r.duration} change={v => patch({ duration: +v })} />
            <label>Qualified faculty numbers<input key={r.code + r.qualified_staff.join(',')} defaultValue={r.qualified_staff.join(', ')}
              onBlur={event => patch({ qualified_staff: event.target.value.split(',').map(Number) })} /></label>
            <button className="chip" disabled={config.requirements.length < 2} onClick={() => amend({ requirements: config.requirements.filter((_, j) => j !== i) })}>Remove requirement</button>
          </>)}</div>;
        })}
        <button className="secondary" onClick={() => amend({ requirements: [...config.requirements, { code: 'S' + Date.now().toString(36),
          subject: 'New subject', kind: 'lecture', cohort: config.cohorts[0].code, count: 1, duration: 1, qualified_staff: [1] }] })}>Add subject requirement</button>
      </>}
      {step === 5 && <><p>{config.name} · {config.institution}</p>
        <button className="secondary" onClick={() => void action('Validating configuration', async () => {
          const layout = await builder.preview(config); setGeometry(layout); select(layout.buildings[0].id); setIsolated(false);
          setNotice('Configuration and geometry validated. Timetable feasibility is checked during generation.');
        })}>Validate and preview</button>
        <button className="primary" disabled={!geometry} onClick={() => void action('Scheduling and verifying campus', async () => {
          const id = await save(config); const campus = await builder.generate(id, config); activate(campus.id);
        })}>Generate Campus</button>
      </>}
      {geometry && (step === 2 || step === 5) && <div className="builder-preview">
        <div className="builder-actions">
          {(['2D','3D'] as const).map(view => <button className="chip" key={view} aria-pressed={mode === view} onClick={() => setMode(view)}>{view} preview</button>)}
          <button className="chip" aria-pressed={isolated} onClick={() => setIsolated(!isolated)}>Isolate floor</button>
          {isolated && <label>Preview floor<select value={previewFloor} onChange={e => setPreviewFloor(+e.target.value)}>
            {geometry.floors.filter(f => f.building_id === selected).map(f => <option key={f.floor_number}>{f.floor_number}</option>)}</select></label>}
        </div>
        <div className="viewport"><Twin key={geometry.campus_id} layout={geometry} selected={selected}
          onSelect={id => { select(id); setPreviewFloor(1); }} onSelectRoom={() => {}}
          availability={campusAvailability(geometry, undefined, '')} mode={mode} reset={0} floor={previewFloor}
          isolated={isolated} world="current" /></div>
      </div>}
      <div className="builder-actions">
        <button className="secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>Back</button>
        <button className="secondary" disabled={step === 5} onClick={() => setStep(step + 1)}>Continue</button>
      </div>
    </fieldset>
    {busy && <p role="status" className="activity">{busy}…</p>}
    {notice && <p role="status">{notice}</p>}
    {error && <p role="alert" className="notice">{error}</p>}
  </section>;
}
