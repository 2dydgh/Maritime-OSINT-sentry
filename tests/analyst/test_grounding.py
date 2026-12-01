"""근거 검사 — backend/analyst/grounding.py"""
from datetime import datetime, timezone

from backend.analyst.grounding import ungrounded
from backend.analyst.tools import Ctx


def ctx_with(data):
    c = Ctx(now=datetime(2026, 6, 18, tzinfo=timezone.utc), vessels=[], gps=[])
    c.results["r1"] = {"tool": "find_ais_gaps", "args": {}, "ok": True, "data": data}
    return c


GAP = {"total": 1, "events": [{"mmsi": "440111111", "gap_min": 192, "required_kn": 41.3, "dist_km": 23.37,
                               "lost_time": "2026-06-17T23:09Z"}]}


def test_grounding_mmsi_exact():
    c = ctx_with(GAP)
    assert ungrounded("440111111 이 끊겼어요 [r1]", c, "") == []
    assert ungrounded("440111112 이 끊겼어요", c, "") == ["440111112"]


def test_grounding_units_and_rounding():
    c = ctx_with(GAP)
    assert ungrounded("끊김 3시간 12분, 필요 속력 41노트, 23.4 km 이동", c, "") == []
    assert ungrounded("필요 속력 55노트", c, "") == ["55노트"]


def test_grounding_times_utc_or_kst():
    c = ctx_with(GAP)
    assert ungrounded("2026-06-17 23:09 UTC 에 끊김", c, "") == []
    assert ungrounded("6월 18일 08:09(KST)에 끊김", c, "") == []          # +9시간
    assert ungrounded("2026-06-17 20:00 에 끊김", c, "") == ["2026-06-17 20:00"]


def test_grounding_question_numbers_and_constants():
    c = ctx_with(GAP)
    assert ungrounded("지난 3일, 500 m 안에서 2노트 미만으로 1건", c, "부산 앞바다 지난 3일") == []


def test_thousands_separator_is_one_number():
    # 평가 스모크: "1,574 건" 을 "574건" 으로 읽어 근거 없음으로 잘못 잡았다
    c = ctx_with({"total": 1574, "events": []})
    assert ungrounded("전체 1,574 건이에요", c, "") == []
    assert ungrounded("전체 1,999 건", c, "") == ["1999건"]
