"""분석 함수 정밀도 표본 — 끊김·조우·배회 사건을 무작위로 뽑아 사람이 보고 맞음/틀림을 표시할 HTML 을 만든다.

  python -m eval.analyst.review      # → var/eval/review.html (개별 MMSI 포함 — 커밋 안 함)

각 사건마다 앞뒤 2 시간 항적을 작은 그림으로(끊김 = 끊긴 구간 점선, 조우 = 두 배, 배회 = 머문 구간 굵게).
"""
import asyncio
import html
import json
import random
from datetime import datetime, timedelta, timezone

from backend.analyst import db
from backend.analyst.tools import Ctx, call

from . import truth

SEED = 20261201
N = 20
WINDOW = [("2026-06-15T00:00Z", "2026-06-19T00:00Z")]
PAD_S = 7200


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _svg(tracks: list[list], hi: tuple[float, float] | None, w=260, h=180) -> str:
    pts = [p for tr in tracks for p in tr]
    if not pts:
        return "<em>항적 없음</em>"
    la0, la1 = min(p[1] for p in pts), max(p[1] for p in pts)
    lo0, lo1 = min(p[2] for p in pts), max(p[2] for p in pts)
    span = max(la1 - la0, lo1 - lo0, 0.002)
    xy = lambda p: (8 + (p[2] - lo0) / span * (w - 16), h - 8 - (p[1] - la0) / span * (h - 16))  # noqa: E731
    out = []
    for tr, color in zip(tracks, ("#2f6fed", "#e07b39")):
        seg = []
        for a, b in zip(tr, tr[1:]):
            (x0, y0), (x1, y1) = xy(a), xy(b)
            gap = b[0] - a[0] >= 1800
            inside = hi and hi[0] <= a[0] <= hi[1] and hi[0] <= b[0] <= hi[1]
            seg.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{color}" '
                       f'stroke-width="{3 if inside else 1.2}" {"stroke-dasharray=4,3" if gap else ""}/>')
        out += seg
    km = span * 111
    return (f'<svg width="{w}" height="{h}" style="background:#0d1520;border-radius:6px">{"".join(out)}'
            f'<text x="8" y="14" fill="#9aa" font-size="10">가로 ≈ {km:.1f} km</text></svg>')


async def main():
    vessels, gps = await truth.build_snapshot(), truth.satellites()
    rng = random.Random(SEED)
    rows = []
    for place in ("부산 앞바다", "인천 앞바다"):
        c = Ctx(now=truth.NOW, vessels=vessels, gps=gps)
        area = (await call(c, "area_around", {"place": place, "radius_km": 20}))["data"]["area"]
        for start, end in WINDOW:
            for tool in ("find_ais_gaps", "find_encounters", "find_loitering"):
                r = await call(c, tool, {"area": area, "start": start, "end": end})
                for e in r["data"]["events"] if r["ok"] else []:
                    rows.append((tool, place, e))
    # 끊김은 상위 50 개만 돌려주므로 순위 편향이 있다 — 표본은 그 안에서 무작위(보고서에 밝힘)
    sample = []
    for tool in ("find_ais_gaps", "find_encounters", "find_loitering"):
        pool = [x for x in rows if x[0] == tool]
        sample += rng.sample(pool, min(N, len(pool)))
    cards = []
    for i, (tool, place, e) in enumerate(sample, 1):
        if tool == "find_ais_gaps":
            a, b, ids = _t(e["lost_time"]), _t(e["back_time"]), [e["mmsi"]]
            what = f"끊김 {e['gap_min']}분 · {e['dist_km']} km · 필요 {e['required_kn']} 노트"
        else:
            a, b = _t(e["start_time"]), _t(e["end_time"])
            ids = [e["a"], e["b"]] if tool == "find_encounters" else [e["mmsi"]]
            what = f"{'조우' if tool == 'find_encounters' else '배회'} {e['hours']} 시간" + (f" · 중앙 거리 {e['median_dist_m']} m" if "median_dist_m" in e else "")
        tracks = [await db.fetch_track(m, a - timedelta(seconds=PAD_S), b + timedelta(seconds=PAD_S)) for m in ids]
        lat, lon = e.get("lat", e.get("lost_lat")), e.get("lon", e.get("lost_lon"))
        cards.append(f"""<div class="c"><b>#{i} {html.escape(tool)}</b> · {html.escape(place)} · {html.escape(', '.join(map(str, ids)))}<br>
{html.escape(what)}<br>{a:%m-%d %H:%M}–{b:%m-%d %H:%M} UTC ·
<a href="https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=13/{lat}/{lon}" target="_blank">지도</a><br>
{_svg(tracks, (a.timestamp(), b.timestamp()))}
<div>판정: <label><input type="radio" name="j{i}"> 맞음</label> <label><input type="radio" name="j{i}"> 틀림</label>
<label><input type="radio" name="j{i}"> 모르겠음</label></div></div>""")
    page = f"""<!doctype html><meta charset="utf-8"><title>분석 함수 표본 검토</title>
<style>body{{font:13px system-ui;background:#111;color:#ddd;margin:16px}} .c{{display:inline-block;vertical-align:top;width:280px;margin:6px;padding:8px;background:#1a1f27;border-radius:8px}} a{{color:#8ab4ff}}</style>
<h2>분석 함수 표본 검토 — 06-15–18 부산·인천 앞(반경 20 km)</h2>
<p>각 사건이 정의(끊김: 30분+ 기록 없음, 수집 중단 제외 / 조우: 500 m·2시간·2노트 미만·항구 10 km 밖 / 배회: 2노트 미만 2시간+, 항구 10 km 밖)에
맞게 잡혔는지 보세요. 파랑·주황 = 배, 굵은 선 = 사건 구간, 점선 = 30분+ 기록 없음. 끊김은 이동 거리 상위 50개 안에서 뽑았습니다.</p>
{''.join(cards)}"""
    (truth.VAR / "review.html").write_text(page)
    print("review.html", len(sample), {t: sum(1 for x in sample if x[0] == t) for t in ("find_ais_gaps", "find_encounters", "find_loitering")})


if __name__ == "__main__":
    asyncio.run(main())
