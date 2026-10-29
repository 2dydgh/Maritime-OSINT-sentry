import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const RP = require('../../static/js/roll-physics.js');

test('encounterPeriod head seas shortens period', () => {
  const te = RP.encounterPeriod(8, 10, 180);     // 마주 오는 파도
  assert.ok(te > 0 && te < 8, String(te));
});

test('encounterPeriod returns Infinity when riding the wave', () => {
  // 뒤따르는 파(0°)에서 배 속도가 파 위상속도(gT/2π ≈ 12.49 m/s ≈ 24.28 kt)와 같으면 발산
  assert.equal(RP.encounterPeriod(8, 9.81 * 8 / (2 * Math.PI) / 0.5144, 0), Infinity);
});

test('encounterPeriod returns 0 without wave period', () => {
  assert.equal(RP.encounterPeriod(0, 10, 90), 0);
  assert.equal(RP.encounterPeriod(null, 10, 90), 0);
});

test('resonanceMultiplier boundaries', () => {
  assert.equal(RP.resonanceMultiplier(10, 10.99), 3.5);
  assert.equal(RP.resonanceMultiplier(10, 11.0), 1.8);
  assert.equal(RP.resonanceMultiplier(10, 12.49), 1.8);
  assert.equal(RP.resonanceMultiplier(10, 12.5), 1.0);
});

test('resonanceMultiplier ignores Infinity and 0', () => {
  for (const te of [Infinity, 0, NaN, -3]) assert.equal(RP.resonanceMultiplier(10, te), 1.0);
  assert.equal(RP.resonanceMultiplier(null, 10), 1.0);
});

test('clampRoll caps at ±35', () => {
  assert.equal(RP.MAX_ROLL_DEG, 35);
  assert.equal(RP.clampRoll(40), 35);
  assert.equal(RP.clampRoll(-50), -35);
  assert.equal(RP.clampRoll(12.5), 12.5);
});
