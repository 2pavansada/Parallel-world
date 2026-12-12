import assert from 'node:assert/strict';
import test from 'node:test';
import { affectedRecovery, assignmentChanges, buildingDepartmentName, calendarPlacement, sessionState } from '../src/operations.ts';

const booked = { session_id: 'lab', status: 'scheduled', slot_id: 'monday-1', room_id: 'r', faculty_id: 'f' };
const moved = { ...booked, slot_id: 'monday-3' };

test('recovery uses affected sessions as its denominator and respects unavailable worlds', () => {
  assert.equal(affectedRecovery({ affected_session_ids: [] }, { assignments: [moved] }), null);
  assert.equal(affectedRecovery({ affected_session_ids: ['lab'] }), null);
  assert.deepEqual(affectedRecovery({ affected_session_ids: ['lab', 'lecture'] }, { assignments: [moved] }),
    { total: 2, recovered: 1, percentage: 50 });
});

test('comparison includes moved and unresolved assignments and preserves source data', () => {
  const current = { assignments: Object.freeze([Object.freeze(booked)]) };
  assert.deepEqual(assignmentChanges(current, { assignments: [moved] }), [{ before: booked, after: moved }]);
  assert.equal(current.assignments[0].slot_id, 'monday-1');
  assert.deepEqual(assignmentChanges(current, current), []);
  const unresolved = { session_id: 'lab', status: 'unscheduled' };
  assert.deepEqual(assignmentChanges(current, { assignments: [unresolved] }), [{ before: booked, after: unresolved }]);
});

test('a multi-period lab uses the end of its last period and remains a single assignment', () => {
  const slots = [
    { id: 'monday-1', day: 'monday', period: 1, start_time: '09:00', end_time: '10:00' },
    { id: 'monday-2', day: 'monday', period: 2, start_time: '10:00', end_time: '11:00' },
  ];
  const row = { assignment: booked, session: { duration_periods: 2 } };
  assert.deepEqual(calendarPlacement(row, slots), { day: 'monday', start: '09:00', end: '11:00', period: 1, lastPeriod: 2 });
  assert.equal(calendarPlacement({ ...row, assignment: { slot_id: null } }, slots), null);
});

test('unresolved status takes precedence over historic impact', () => {
  const world = { world_type: 'optimized', affected_session_ids: ['lab', 'lecture'], unresolved_session_ids: ['lecture'] };
  assert.equal(sessionState(world, 'lab'), 'Recovered');
  assert.equal(sessionState(world, 'lecture'), 'Unresolved');
  assert.equal(sessionState(world, 'other'), null);
});

test('inspector resolves departments from the selected campus and handles missing metadata', () => {
  const departments = (name) => [{ id: 'engineering', code: 'ENG', name }];
  assert.equal(buildingDepartmentName(departments('Civil Engineering'), 'engineering'), 'Civil Engineering');
  assert.equal(buildingDepartmentName(departments('Robotics Engineering'), 'engineering'), 'Robotics Engineering');
  assert.equal(buildingDepartmentName(departments('Civil Engineering'), 'unknown'), 'Department not available');
  assert.equal(buildingDepartmentName(undefined, null), 'Department not available');
});
