import type { components } from './contract';
import { normalizeBuilderReferences } from './builderReferences';
import { base, request, type Layout } from './api';

export type Config = components['schemas']['BuilderConfig'];
export type BuildingInput = components['schemas']['BuildingInput'];
export type RoomInput = components['schemas']['RoomInput'];
type Draft = components['schemas']['BuilderDraft'];
export type SavedCampus = components['schemas']['SavedCampus'];
type Reference = components['schemas']['ReferenceImage'];

export const builder = {
  campuses: () => request<SavedCampus[]>('/builder/campuses'),
  configuration: (id: string) => request<Draft>('/builder/campuses/' + id),
  drafts: () => request<Draft[]>('/builder/drafts'),
  save: (config: Config, id?: string) => request<Draft>(id ? '/builder/drafts/' + id : '/builder/drafts',
    normalizeBuilderReferences(config), undefined, id ? 'PUT' : 'POST'),
  preview: (config: Config) => request<Layout>('/builder/preview', normalizeBuilderReferences(config)),
  generate: (id: string, config: Config) => request<SavedCampus>('/builder/drafts/' + id + '/generate', normalizeBuilderReferences(config)),
  imageUrl: (draft: string, id: string) => base + '/api/builder/drafts/' + draft + '/images/' + id,
  async upload(draft: string, file: File): Promise<Reference> {
    if (file.size > 5 * 1024 * 1024) throw Error('Reference images must be 5 MB or smaller.');
    const response = await fetch(base + '/api/builder/drafts/' + draft + '/images', {
      method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file,
    });
    if (!response.ok) throw Error((await response.json().catch(() => null))?.error?.message ?? 'Image upload failed.');
    return response.json();
  },
};

export function buildingTemplate(code: string, department: string, x: number): BuildingInput {
  const rooms: RoomInput[] = [];
  for (const floor of [1, 2]) {
    for (const [i, kind] of (['lecture', 'lecture', 'lecture', 'lab', 'seminar'] as const).entries()) {
      const roomCode = code + '-' + (floor * 100 + i + 1);
      rooms.push({ code: roomCode, name: 'Room ' + roomCode, kind, floor, capacity: [80, 65, 100, 65, 65][i],
        side: i < 3 ? 'north' : 'south', x: i < 3 ? 2 + i * 10 : 2 + (i - 3) * 15, width: i < 3 ? 9 : 13, depth: 8 });
    }
  }
  return { code, name: code + ' Block', department, x, y: 0, width: 34, depth: 22,
    floors: 2, floor_height: 3.5, corridor_width: 4, color: '#557c8c', photos: [], rooms };
}

export function template(): Config {
  const department = 'TECH';
  const first = { ...buildingTemplate('IN', department, 0), name: 'Innovation Block' };
  const second = { ...buildingTemplate('TE', department, 48), name: 'Technology Block', color: '#4f827a' };
  return { name: 'SYNORA Smart Campus', institution: 'SYNORA', description: '', photos: [],
    departments: [{ code: department, name: 'Technology', faculty: 3 }], buildings: [first, second],
    cohorts: [{ code: 'TECH-Y1', department, home: 'IN', year: 1, size: 63 }],
    requirements: [
      { code: 'TECH-L', subject: 'Computing Fundamentals', cohort: 'TECH-Y1', count: 12, duration: 1, kind: 'lecture', qualified_staff: [1] },
      { code: 'TECH-P', subject: 'Systems Lab', cohort: 'TECH-Y1', count: 2, duration: 2, kind: 'lab', qualified_staff: [2] },
      { code: 'TECH-S', subject: 'Design Seminar', cohort: 'TECH-Y1', count: 1, duration: 1, kind: 'seminar', qualified_staff: [3] },
    ] };
}
