import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compareMeasurements, csvCell, comparisonCsv } from '../src/compare.js';

const record = (id = 'a', value = 1000) => ({ measurement_id: id, object_id: 'same-object', body_site: 'test_object', side: 'not_applicable', roi: { id: 'same-roi', axis: '+Y', lower_mm: 0, upper_mm: 100 }, coordinate_system: { name: 'roi-local', handedness: 'right', up_axis: '+Y' }, volume: { value, unit: 'mL' }, mesh: { unit: 'mm' } });

test('same ROI: 1000 mL to 1100 mL gives 100 mL and 10%', () => {
  assert.deepEqual(compareMeasurements(record(), record('b', 1100)), { baseline_id: 'a', current_id: 'b', baseline_ml: 1000, current_ml: 1100, delta_ml: 100, percent_change: 10 });
});
test('decrease remains negative', () => assert.equal(compareMeasurements(record(), record('b', 800)).percent_change, -20));
for (const field of ['object_id', 'body_site', 'side']) test(`different ${field} is rejected`, () => { const next = record('b'); next[field] = 'other'; assert.throws(() => compareMeasurements(record(), next)); });
for (const field of ['id', 'axis', 'lower_mm', 'upper_mm']) test(`different ROI ${field} is rejected`, () => { const next = record('b'); next.roi[field] = 'other'; assert.throws(() => compareMeasurements(record(), next)); });
test('different coordinate system is rejected', () => { const next = record('b'); next.coordinate_system.handedness = 'left'; assert.throws(() => compareMeasurements(record(), next)); });
test('missing or invalid identity and ROI fields are rejected', () => { for (const field of ['measurement_id', 'object_id', 'body_site', 'side', 'roi', 'coordinate_system']) { const left = record(), right = record('b'); delete left[field]; delete right[field]; assert.throws(() => compareMeasurements(left, right)); } const next = record('b'); next.roi.upper_mm = 0; assert.throws(() => compareMeasurements(record(), next)); });
test('zero, negative and non-finite volumes are rejected', () => { for (const value of [0, -1, NaN, Infinity]) { assert.throws(() => compareMeasurements(record('a', value), record('b'))); assert.throws(() => compareMeasurements(record(), record('b', value))); } });
test('unit mismatch is rejected', () => { const next = record('b'); next.volume.unit = 'mm3'; assert.throws(() => compareMeasurements(record(), next)); next.volume.unit = 'mL'; next.mesh.unit = 'm'; assert.throws(() => compareMeasurements(record(), next)); });
test('CSV escapes quote, comma and newline', () => { assert.equal(csvCell('a,"b"\nc'), '"a,""b""\nc"'); assert.equal(csvCell('plain'), 'plain'); });
test('CSV guards formula-like identifiers but keeps numeric negative values', () => { assert.equal(csvCell('=2+2'), "'=2+2"); assert.equal(csvCell('+malicious'), "'+malicious"); assert.equal(csvCell('  =2+2'), "'  =2+2"); assert.equal(csvCell(-20), '-20'); });
test('CSV uses UTF-8 BOM, header and CRLF', () => { const csv = comparisonCsv(compareMeasurements(record(), record('b', 1100))); assert.ok(csv.startsWith('\uFEFFbaseline_id,current_id,')); assert.ok(csv.endsWith('a,b,1000,1100,100,10\r\n')); });
