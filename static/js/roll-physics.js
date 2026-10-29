// ── 횡요 시뮬레이터 물리 보조식 ──
// 장면(roll-viewer)·판정(RollRisk)·상세 공진 분석이 같은 식을 쓰게 한 곳에 모은다.
(function (root) {
  'use strict';

  var G = 9.81;
  var MAX_ROLL_DEG = 35;   // 위험 기준 25° 가 실제로 나올 수 있게(전복 연출은 별도)

  // 조우주기 — 배가 파도를 만나는 주기. relAngleDeg = 파향 − 선수방위(0° = 뒤따르는 파, 180° = 마주 오는 파).
  function encounterPeriod(waveT, speedKt, relAngleDeg) {
    if (!waveT || waveT <= 0) return 0;
    var U = (speedKt || 0) * 0.5144;
    var mu = (relAngleDeg || 0) * Math.PI / 180;
    var denom = 1 - (2 * Math.PI * U * Math.cos(mu)) / (G * waveT);
    if (Math.abs(denom) < 0.02) return Infinity;   // 파도와 같은 속도로 함께 감
    return Math.abs(waveT / denom);
  }

  function usable(x) { return typeof x === 'number' && isFinite(x) && x > 0; }

  // 공진 증폭 — 조우주기가 고유 횡요주기에 가까울수록 흔들림이 쌓인다(판정 기준과 같은 경계).
  function resonanceMultiplier(naturalT, encounterT) {
    if (!usable(naturalT) || !usable(encounterT)) return 1.0;
    var d = Math.abs(encounterT - naturalT);
    if (d < 1.0) return 3.5;
    if (d < 2.5) return 1.8;
    return 1.0;
  }

  function clampRoll(deg) { return Math.max(-MAX_ROLL_DEG, Math.min(MAX_ROLL_DEG, deg)); }

  var api = {
    MAX_ROLL_DEG: MAX_ROLL_DEG,
    encounterPeriod: encounterPeriod,
    resonanceMultiplier: resonanceMultiplier,
    clampRoll: clampRoll
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;            // node:test
  } else {
    root.RollPhysics = api;          // browser global
  }
})(typeof window !== 'undefined' ? window : globalThis);
