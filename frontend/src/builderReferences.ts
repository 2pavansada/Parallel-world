import type { BuildingInput, Config } from './builder';

type ReferenceKind = 'departments' | 'buildings' | 'cohorts';
const key = (value: string) => value.trim().toLowerCase();

function resolve(reference: string, records: { code: string }[]): string {
  const matches = records.filter(record => key(record.code) === key(reference));
  return matches.length === 1 ? matches[0].code : reference;
}

// Recover legacy casing or whitespace only when it identifies one existing record.
export function normalizeBuilderReferences(config: Config): Config {
  const departments = config.departments.map(item => ({ ...item, code: item.code.trim() }));
  const buildings = config.buildings.map(item => ({ ...item, code: item.code.trim(), department: resolve(item.department, departments) }));
  const cohorts = config.cohorts.map(item => ({
    ...item, code: item.code.trim(), department: resolve(item.department, departments), home: resolve(item.home, buildings),
  }));
  return { ...config, departments, buildings, cohorts,
    requirements: config.requirements.map(item => ({ ...item, cohort: resolve(item.cohort, cohorts) })) };
}

export function renameBuilderReference(config: Config, kind: ReferenceKind, index: number, code: string): Config {
  const records = config[kind];
  const previous = records[index].code;
  if (records.some((item, i) => i !== index && key(item.code) === key(code))) return config;
  const unambiguous = records.filter(item => key(item.code) === key(previous)).length === 1;
  const update = (reference: string) =>
    reference === previous || (unambiguous && key(reference) === key(previous)) ? code : reference;
  if (kind === 'buildings') return {
    ...config,
    buildings: config.buildings.map((item, i) => i === index ? { ...item, code } : item),
    cohorts: config.cohorts.map(item => ({ ...item, home: update(item.home) })),
  };
  if (kind === 'departments') return {
    ...config,
    departments: config.departments.map((item, i) => i === index ? { ...item, code } : item),
    buildings: config.buildings.map(item => ({ ...item, department: update(item.department) })),
    cohorts: config.cohorts.map(item => ({ ...item, department: update(item.department) })),
  };
  return {
    ...config,
    cohorts: config.cohorts.map((item, i) => i === index ? { ...item, code } : item),
    requirements: config.requirements.map(item => ({ ...item, cohort: update(item.cohort) })),
  };
}

export function updateBuildingFloors(building: BuildingInput, floors: number, confirm: (message: string) => boolean): BuildingInput {
  if (!Number.isInteger(floors) || floors < 1 || floors > 6) return building;
  const rooms = building.rooms.filter(room => room.floor <= floors);
  const removedRooms = building.rooms.length - rooms.length;
  const corridors = Object.entries(building.floor_corridors ?? {});
  const remaining = corridors.filter(([number]) => Number(number) <= floors);
  const removedCorridors = corridors.length - remaining.length;
  if ((removedRooms || removedCorridors) && !confirm(
    `Remove ${removedRooms} room(s) and ${removedCorridors} corridor setting(s) above floor ${floors} in ${building.name}? Save the draft to persist this change.`,
  )) return building;
  return { ...building, floors, rooms, floor_corridors: Object.fromEntries(remaining) };
}
