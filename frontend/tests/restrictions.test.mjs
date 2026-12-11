import assert from 'node:assert/strict';
import test from 'node:test';
import { campusAvailability } from '../src/restrictions.ts';

const layout = {
  buildings: [{ id: 'a', floors: 2 }, { id: 'b', floors: 1 }],
  rooms: [
    { id: 'a101', building_id: 'a', floor_number: 1 },
    { id: 'a102', building_id: 'a', floor_number: 1 },
    { id: 'a201', building_id: 'a', floor_number: 2 },
    { id: 'b101', building_id: 'b', floor_number: 1 },
  ],
};
const closed = (id, slot_id = 'monday-1') => ({ resource_type: 'room', resource_id: id, slot_id, unavailable: true });
const world = (resource_effects, world_type = 'problem') => ({ resource_effects, world_type });

test('one closed room leaves the building and floor partially available', () => {
  const status = campusAvailability(layout, world([closed('a101')]), 'monday-1');
  assert.equal(status.rooms.get('a101'), 'unavailable');
  assert.equal(status.rooms.get('a102'), 'available');
  assert.equal(status.floors.get('a').get(1), 'partial');
  assert.equal(status.floors.get('a').get(2), 'available');
  assert.equal(status.buildings.get('a'), 'partial');
  assert.equal(status.buildings.get('b'), 'available');
});

test('a full floor closure is red at floor scope and amber at building scope', () => {
  const restricted = campusAvailability(layout, world([closed('a101'), closed('a102')]), 'monday-1');
  assert.equal(restricted.floors.get('a').get(1), 'unavailable');
  assert.equal(restricted.buildings.get('a'), 'partial');
  const shut = campusAvailability(layout, world([closed('a101'), closed('a102'), closed('a201')]), 'monday-1');
  assert.equal(shut.buildings.get('a'), 'unavailable');
});

test('room closures respect both day and period and keep the baseline available', () => {
  const effects = Object.freeze([closed('a101'), closed('a201', 'tuesday-1')]);
  assert.equal(campusAvailability(layout, world(effects), 'monday-2').buildings.get('a'), 'available');
  assert.equal(campusAvailability(layout, world(effects), 'tuesday-1').rooms.get('a101'), 'available');
  assert.equal(campusAvailability(layout, world(effects, 'current'), 'monday-1').rooms.get('a101'), 'available');
  const before = campusAvailability(layout, world(effects), 'monday-1');
  const after = campusAvailability(layout, world(effects, 'optimized'), 'monday-1');
  assert.deepEqual(before, after);
});

test('capacity limits are amber while usable, red at zero, and faculty absences leave geography available', () => {
  const limit = (id, capacity_limit) => ({ ...closed(id), unavailable: false, capacity_limit });
  const effects = [limit('a101', 20), limit('a102', 0), { ...closed('b101'), resource_type: 'faculty' }];
  const status = campusAvailability(layout, world(effects), 'monday-1');
  assert.equal(status.rooms.get('a101'), 'partial');
  assert.equal(status.rooms.get('a102'), 'unavailable');
  assert.equal(status.buildings.get('b'), 'available');
  assert.equal(status.effects.get('a101').capacity_limit, 20);
});
