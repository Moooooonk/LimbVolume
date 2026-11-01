import { test } from 'node:test';
import assert from 'node:assert/strict';
import { number, signed, dateTime, siteName, sideName, methodName } from '../src/format.js';
import { detailMessage } from '../src/api.js';

test('numbers are compact and legible', () => { assert.equal(number(1000), '1,000'); assert.equal(number(2.125), '2.13'); assert.equal(number(NaN), '—'); assert.equal(number(null), '—'); assert.equal(number(''), '—'); assert.equal(signed(10), '+10'); assert.equal(signed(-10), '-10'); assert.equal(signed(0), '0'); });
test('invalid dates have a readable fallback', () => assert.equal(dateTime('invalid'), '날짜 확인 필요'));
test('domain labels remain explicit', () => { assert.equal(siteName('test_object'), '시험 형상'); assert.equal(sideName('left'), '왼쪽'); assert.equal(methodName('ai'), 'AI 복원'); assert.equal(methodName('future_method'), 'future_method'); });
test('API error details accept FastAPI validation responses', () => { assert.equal(detailMessage('bad mesh'), 'bad mesh'); assert.equal(detailMessage([{ msg: 'missing JSON' }]), 'missing JSON'); assert.equal(detailMessage({ message: 'bad ROI' }), 'bad ROI'); });
