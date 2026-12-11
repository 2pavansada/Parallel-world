import type { Metrics, World } from './api';

type Usage = NonNullable<Metrics['resources']>['rooms'][string];

export function summarize(rows: Usage[]) {
  let occupied = 0, available = 0, students = 0, seats = 0;
  for (const row of rows) {
    occupied += row.occupied_room_periods;
    available += row.available_room_periods;
    students += row.student_periods;
    seats += row.occupied_seat_periods;
  }
  return { occupied, available, students, seats, unused: seats - students,
    occupancy: available ? 100 * occupied / available : null,
    efficiency: seats ? 100 * students / seats : null };
}

export function resourceChange(current?: World, optimized?: World) {
  const a = current?.metrics.resources;
  const b = optimized?.metrics.resources;
  if (!current || !optimized || current.campus_id !== optimized.campus_id ||
      a?.seat_utilization_percent == null || b?.seat_utilization_percent == null ||
      current.metrics.unscheduled_sessions || optimized.metrics.unscheduled_sessions ||
      a.student_periods !== b.student_periods) return null;
  const ids = new Set(current.assignments.map(row => row.session_id));
  if (ids.size !== optimized.assignments.length ||
      optimized.assignments.some(row => !ids.has(row.session_id))) return null;
  const points = b.seat_utilization_percent - a.seat_utilization_percent;
  const unused = b.unused_seat_periods - a.unused_seat_periods;
  return { points, unused,
    relative: a.seat_utilization_percent ? 100 * points / a.seat_utilization_percent : null,
    unusedPercent: a.unused_seat_periods ? 100 * unused / a.unused_seat_periods : null };
}
