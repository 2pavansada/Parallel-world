import assert from 'node:assert/strict';
import test from 'node:test';
import { normalizeBuilderReferences, renameBuilderReference, updateBuildingFloors } from '../src/builderReferences.ts';

const config = {
  departments: [{ code: 'CSE' }, { code: 'ENG' }],
  buildings: [{ code: 'A', department: ' cse ' }, { code: 'B', department: 'ENG' }],
  cohorts: [{ code: 'CSE-Y1', department: 'cse', home: 'IN' }, { code: 'Y2', department: 'ENG', home: ' b ' }],
  requirements: [{ cohort: ' cse-y1 ' }],
};

test('legacy draft normalization repairs unique case and space matches while retaining dangling references for review', () => {
  const normalized = normalizeBuilderReferences(config);
  assert.equal(normalized.buildings[0].department, 'CSE');
  assert.equal(normalized.cohorts[0].department, 'CSE');
  assert.equal(normalized.cohorts[0].home, 'IN');
  assert.equal(normalized.cohorts[1].home, 'B');
  assert.equal(normalized.requirements[0].cohort, 'CSE-Y1');
  assert.equal(config.cohorts[1].home, ' b ');
  const ambiguous = normalizeBuilderReferences({ ...config, buildings: [{ code: 'B', department: 'ENG' }, { code: 'b', department: 'ENG' }] });
  assert.equal(ambiguous.cohorts[1].home, ' b ');
});

test('renames carry only matching references and reject a case-insensitive collision', () => {
  const withHome = { ...config, cohorts: [{ ...config.cohorts[0], home: ' a ' }, config.cohorts[1]] };
  assert.equal(renameBuilderReference(withHome, 'buildings', 0, 'b'), withHome);
  const renamed = renameBuilderReference(withHome, 'buildings', 0, 'North');
  assert.equal(renamed.cohorts[0].home, 'North');
  assert.equal(renamed.cohorts[1].home, ' b ');
  const department = renameBuilderReference(renamed, 'departments', 0, 'CS');
  assert.equal(department.cohorts[0].department, 'CS');
  assert.equal(department.buildings[0].department, 'CS');
  assert.equal(department.buildings[1].department, 'ENG');
  const cohort = renameBuilderReference(department, 'cohorts', 0, 'CS-Y1');
  assert.equal(cohort.requirements[0].cohort, 'CS-Y1');
});

test('reducing floors or cleaning legacy orphan rooms requires confirmation', () => {
  const ground = { floor: 1, code: 'A-101' };
  const building = { name: 'Building A', floors: 2, rooms: [ground, { floor: 2, code: 'A-201' }],
    floor_corridors: { 1: 4, 2: 5 } };
  assert.equal(updateBuildingFloors(building, 1, () => false), building);
  const reduced = updateBuildingFloors(building, 1, message => {
    assert.match(message, /Remove 1 room/);
    return true;
  });
  assert.deepEqual(reduced.rooms, [ground]);
  assert.deepEqual(reduced.floor_corridors, { 1: 4 });
  assert.equal(reduced.floors, 1);
  assert.deepEqual(updateBuildingFloors({ ...building, floors: 1 }, 1, () => true), reduced);
  assert.equal(updateBuildingFloors(building, 1.5, () => assert.fail('Invalid floor count')), building);
});
