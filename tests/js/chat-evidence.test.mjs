import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const E = require('../../static/js/chat-evidence.js');

test('chipify turns [rN] into evidence buttons and marks ungrounded', () => {
  const h = E.chipify('<p>끊김 3시간 [r3], 440999999(근거 없음)</p>', { r3: { lat: 35, lon: 129 } });
  assert.match(h, /<button[^>]*class="chat-ev"[^>]*data-rid="r3"[^>]*>r3<\/button>/);
  assert.match(h, /<mark class="chat-ungrounded"[^>]*>440999999 근거 없음<\/mark>/);
});

test('chipify leaves unknown rids as plain text (no dead buttons)', () => {
  assert.equal(E.chipify('<p>[r9]</p>', {}), '<p><span class="chat-ev-plain">r9</span></p>');
});

test('stepsSummary', () => {
  assert.equal(E.stepsSummary([{ ok: true }, { ok: false }, { ok: true }], { ms: 14230 }), '도구 3회 · 14.2초 · 실패 1');
  assert.equal(E.stepsSummary([], { ms: 900 }), '도구 없이 · 0.9초');
});

test('safeSource escapes raw HTML from the model before markdown (no fake buttons)', () => {
  // 실화면에서 모델이 <button> 을 답에 써서 누를 수 없는 가짜 요청 버튼이 그려졌다
  assert.equal(E.safeSource('카드 <button>UniTower 요청</button> **굵게** > 인용'),
               '카드 &lt;button>UniTower 요청&lt;/button> **굵게** > 인용');
});
