"""행동 분석 순수 함수 — backend/analyst/analytics.py (합성 항적, 경계값)"""
from backend.analyst.analytics import encounters, gaps, loitering, track_summary

D_LAT_PER_M = 1 / 111_320


def line(t0, minutes, lat, lon, kn=1.0, step_s=60, dlat_m=0.0):
    """t0 부터 minutes 분 동안 1분 간격 점, 매 점 북쪽으로 dlat_m 씩"""
    return [(t0 + i * step_s, lat + i * dlat_m * D_LAT_PER_M, lon, kn) for i in range(int(minutes * 60 / step_s) + 1)]


SEA = (35.0, 129.3)          # 항구에서 먼 바다
PORTS = [(35.10, 129.04)]    # 부산항 근처 한 점


def test_gap_threshold():
    a = [(0, 35, 129, 10), (29 * 60, 35, 129.01, 10)]
    b = [(0, 35, 129, 10), (31 * 60, 35, 129.01, 10)]
    assert gaps({"A": a}) == [] and len(gaps({"B": b})) == 1


def test_gap_marks_implausible_jump():
    [g] = gaps({"A": [(0, 35.0, 129.0, 10), (1800, 35.54, 129.0, 10)]})     # 30분 동안 60 km = 32.4 해리 → 64.8 노트
    assert g["mmsi"] == "A" and g["gap_min"] == 30 and 60 < g["required_kn"] < 70 and g["implausible"]
    [ok] = gaps({"A": [(0, 35.0, 129.0, 10), (3600, 35.15, 129.0, 10)]})    # 1시간 16.7 km = 9 노트
    assert not ok["implausible"]


def _pair(minutes, sep_m=400, kn=1.5, t0=0):
    lat, lon = SEA
    return line(t0, minutes, lat, lon, kn), line(t0, minutes, lat + sep_m * D_LAT_PER_M, lon, kn)


def test_encounter_needs_two_hours_close_and_slow():
    a, b = _pair(119)
    assert encounters({"A": a, "B": b}, PORTS) == []
    a, b = _pair(121)
    [e] = encounters({"A": a, "B": b}, PORTS)
    assert {e["a"], e["b"]} == {"A", "B"} and e["hours"] >= 2 and 350 < e["median_dist_m"] < 450
    a, b = _pair(150, sep_m=700)
    assert encounters({"A": a, "B": b}, PORTS) == []          # 500 m 밖
    a, b = _pair(150, kn=3)
    assert encounters({"A": a, "B": b}, PORTS) == []          # 2 노트 이상


def test_encounter_excluded_near_port():
    lat, lon = PORTS[0][0] + 0.03, PORTS[0][1]                # 항구 3.3 km
    a, b = line(0, 150, lat, lon), line(0, 150, lat + 300 * D_LAT_PER_M, lon)
    assert encounters({"A": a, "B": b}, PORTS) == []


def test_encounters_same_pair_within_4h_merged():
    a1, b1 = _pair(130)
    a2, b2 = _pair(130, t0=130 * 60 + 3600)                   # 1시간 떨어져 다시
    [e] = encounters({"A": a1 + a2, "B": b1 + b2}, PORTS)
    assert e["hours"] > 5


def test_loitering_single_vessel():
    lat, lon = SEA
    slow = line(0, 180, lat, lon, kn=1.0)
    fast = line(181 * 60, 30, lat, lon, kn=8.0, dlat_m=250)
    [l] = loitering({"A": slow + fast}, PORTS)
    assert l["mmsi"] == "A" and 2.9 < l["hours"] <= 3.0
    assert loitering({"A": line(0, 100, lat, lon)}, PORTS) == []   # 1시간 40분


def test_track_summary_downsamples_to_200():
    pts = line(0, 600, 35.0, 129.0, kn=10, dlat_m=300)           # 601 점, 10시간
    s = track_summary(pts)
    assert s["n"] == 601 and len(s["points"]) <= 200 and s["points"][-1] == pts[-1]
    assert s["median_interval_s"] == 60 and s["max_kn"] == 10 and 175 < s["dist_km"] < 185 and s["gaps"] == 0
