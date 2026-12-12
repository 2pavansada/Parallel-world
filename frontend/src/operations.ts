import type { Layout, Timetable, World } from './api';

export function buildingDepartmentName(departments: Layout['departments'] | undefined, departmentId?: string | null): string {
  return departments?.find(department => department.id === departmentId)?.name ?? 'Department not available';
}

export function assignmentChanges(current?: World, optimized?: World) {
  if (!current || !optimized) return [];
  const baseline = new Map(current.assignments.map((assignment) => [assignment.session_id, assignment]));
  return optimized.assignments.flatMap((after) => {
    const before = baseline.get(after.session_id);
    if (!before || (before.status === after.status && before.slot_id === after.slot_id &&
      before.room_id === after.room_id && before.faculty_id === after.faculty_id)) return [];
    return [{ before, after }];
  });
}

export function affectedRecovery(problem?: World, optimized?: World) {
  if (!problem?.affected_session_ids.length || !optimized) return null;
  const scheduled = new Set(optimized.assignments.filter((item) => item.status === 'scheduled').map((item) => item.session_id));
  const total = problem.affected_session_ids.length;
  const recovered = problem.affected_session_ids.filter((id) => scheduled.has(id)).length;
  return { total, recovered, percentage: 100 * recovered / total };
}

export function calendarPlacement(row: Timetable['rows'][number], slots: Timetable['time_slots']) {
  const start = slots.find((slot) => slot.id === row.assignment.slot_id);
  if (!start) return null;
  const lastPeriod = start.period + row.session.duration_periods - 1;
  const end = slots.find((slot) => slot.day === start.day && slot.period === lastPeriod);
  return end ? { day: start.day, start: start.start_time, end: end.end_time, period: start.period, lastPeriod } : null;
}

export function sessionState(world: World | undefined, id: string) {
  if (world?.unresolved_session_ids.includes(id)) return 'Unresolved';
  if (world?.affected_session_ids.includes(id)) return world.world_type === 'optimized' ? 'Recovered' : 'Affected';
  return null;
}
