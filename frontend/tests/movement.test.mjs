import assert from 'node:assert/strict';
import test from 'node:test';
import { markerAt, routeOnFloor, walkingComparison, walkingDifference } from '../src/movement.ts';

const path = [
  { node: { x: 0, y: 0, elevation: 0, building_id: 'a', floor_number: 1 }, distance_from_origin_m: 0 },
  { node: { x: 10, y: 0, elevation: 0, building_id: 'a', floor_number: 1 }, distance_from_origin_m: 10 },
  { node: { x: 10, y: 0, elevation: 5, building_id: 'a', floor_number: 2 }, distance_from_origin_m: 15 },
];

test('marker follows graph distance and interpolates stair elevation', () => {
  assert.equal(markerAt([], 0), null);
  assert.deepEqual(markerAt(path, .8), { x: 10, y: 0, elevation: 2 });
  assert.equal(markerAt(path, 1).elevation, 5);
});

test('walking percentages require a nonzero baseline and matching coverage', () => {
  const world = (value, ids = ['a', 'b']) => ({
    metrics: { estimated_walking_distance_m: value },
    assignments: ids.map(session_id => ({ session_id, status: 'scheduled' })),
  });
  assert.deepEqual(walkingComparison(world(400), world(300)), { change: -100, percentage: 25 });
  assert.deepEqual(walkingComparison(world(0), world(20)), { change: 20, percentage: null });
  assert.equal(walkingComparison(world(400), world(10, ['a'])), null);
  assert.equal(walkingComparison(world(null), world(20)), null);
});

test('floor isolation removes edges outside the selected floor', () => {
  assert.equal(routeOnFloor(path).length, 2);
  assert.deepEqual(routeOnFloor(path, 'a', 1), [[path[0].node, path[1].node]]);
  assert.deepEqual(routeOnFloor(path, 'a', 2), []);
});

test('walking differences require complete estimates and identical scheduled session IDs', () => {
  const world = (id, distance) => ({
    metrics: { estimated_walking_distance_m: distance },
    assignments: [{ status: 'scheduled', session_id: id }],
  });
  assert.equal(walkingDifference(world('a', 100), world('b', 80)), null);
  assert.equal(walkingDifference(world('a', 100), world('a', null)), null);
  assert.equal(walkingDifference(world('a', 100), world('a', 125)), 25);
});
