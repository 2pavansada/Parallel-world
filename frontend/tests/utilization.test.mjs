import assert from 'node:assert/strict';
import test from 'node:test';
import { summarize, resourceChange } from '../src/utilization.ts';

test('filtered analytics weight room and seat periods by their own denominators', () => {
  const row = (used, available, students, seats) => ({ occupied_room_periods: used,
    available_room_periods: available, student_periods: students, occupied_seat_periods: seats });
  const total = summarize([row(2, 5, 120, 150), row(1, 1, 50, 50)]);
  assert.equal(total.occupancy, 50);
  assert.equal(total.efficiency, 85);
  assert.equal(total.unused, 30);
  assert.equal(summarize([]).occupancy, null);
  assert.equal(summarize([row(0, 1, 0, 0)]).efficiency, null);
});

function world(value, unused, id = 'one', unresolved = 0) {
  return { campus_id: 'campus', metrics: { unscheduled_sessions: unresolved,
    resources: { student_periods: 60, seat_utilization_percent: value, unused_seat_periods: unused } },
    assignments: [{ session_id: id, status: 'scheduled' }] };
}

test('percentage points, relative efficiency and unused capacity changes are distinct', () => {
  const a = world(60, 40), b = world(75, 20);
  assert.deepEqual(resourceChange(a,b), { points: 15, relative: 25, unused: -20, unusedPercent: -50 });
  assert.equal(resourceChange(world(100, 0), b).unusedPercent, null);
  assert.equal(resourceChange(b, a).relative, -20);
});

test('incomplete, unrelated or missing resource metrics cannot produce gains', () => {
  const a = world(60, 40);
  for (const b of [world(75, 20, 'two'), world(75, 20, 'one', 1), world(null, 0),
    { ...a, campus_id: 'other' }, undefined]) assert.equal(resourceChange(a, b), null);
});
