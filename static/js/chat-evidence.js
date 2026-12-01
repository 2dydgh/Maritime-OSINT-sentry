// ── 분석 에이전트 답의 근거 표시 — 순수 함수(브라우저·node:test 공용) ──
// [r3] → 근거 칩(누르면 그 결과 위치로 지도 이동), "값(근거 없음)" → 경고 표시, 단계 기록 한 줄 요약.
(function (root) {
  'use strict';

  function chipify(html, evidence) {
    evidence = evidence || {};
    return String(html)
      .replace(/\[(r\d+)\]/g, function (_, rid) {
        return evidence[rid]
          ? '<button type="button" class="chat-ev" data-rid="' + rid + '" title="근거 위치 보기">' + rid + '</button>'
          : '<span class="chat-ev-plain">' + rid + '</span>';
      })
      .replace(/([^\s<>()]+)\(근거 없음\)/g, function (_, v) {
        return '<mark class="chat-ungrounded" title="도구 결과에서 확인되지 않은 값">' + v + ' 근거 없음</mark>';
      });
  }

  // 모델이 쓴 HTML 을 마크다운 전에 무력화 — '<' 만 바꾸면 태그가 안 된다('>' 는 인용 문법이라 둔다)
  function safeSource(text) {
    return String(text || '').replace(/</g, '&lt;');
  }

  function stepsSummary(steps, stats) {
    steps = steps || [];
    var sec = ((stats && stats.ms) || 0) / 1000;
    var fail = steps.filter(function (s) { return !s.ok; }).length;
    return (steps.length ? '도구 ' + steps.length + '회' : '도구 없이') + ' · ' + sec.toFixed(1) + '초' +
      (fail ? ' · 실패 ' + fail : '');
  }

  var api = { chipify: chipify, safeSource: safeSource, stepsSummary: stepsSummary };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else {
    root.ChatEvidence = api;
  }
})(typeof window !== 'undefined' ? window : this);
