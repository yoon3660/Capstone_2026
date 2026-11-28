"""휴게소 대기시간 등지느러미 — 엔진 끈 것(MNL) · 2단계 · 4단계를 나란히.

    python scripts/plot_ridge3d.py
    python scripts/plot_ridge3d.py --out docs/figures/ridge3d.html

`plot_map3d.py` 의 바닥(#88 한국 외곽선 · 코리도 중심선 · 카메라)을 그대로 쓰고,
그 위에 **휴게소마다 대기시간만큼 솟은 기둥**을 세워 **꼭짓점을 한 줄로 잇는다.**
쏠림이 있으면 한두 곳만 치솟고, 잘 퍼지면 등성이가 낮고 고르다 — 스피노사우르스의
등 지느러미처럼 한눈에 갈린다.

## 높이는 **역별 p95 대기**다

역마다 그 날 충전한 차들의 `wait_min` 중 95 백분위를 잡고, 시드 10개의 평균을 쓴다.

    왜 평균이 아닌가   역 하나의 평균은 한산한 새벽이 섞여 꼭짓점을 깎는다
    왜 최댓값이 아닌가 **설은 인내 상한 120분에 포화된다** — 역 여러 곳의 최댓값이
                       똑같이 120에 붙어 세 엔진의 꼭대기가 구분이 안 된다
    왜 p95 인가        "늦게 도착한 운전자가 실제로 겪는 값" 이고, config 가
                       *"평균보다 P95·최악 휴게소로 말하는 게 낫다"* 고 적어 둔 기준이다

## ⚠ y축은 **명절마다 다르다**

    추석 (EV 15% · 22.18°C)   축 상단  80분    역별 p95 최대 69.4분
    설   (EV 10% · −5.0°C)    축 상단 120분    역별 p95 최대 117.8분

설이 추석보다 EV 가 적은데도 더 막힌다 — −5°C 에서 `cold_factor` 0.610 이라 충전이
1.64배 느리기 때문이다. 같은 축에 놓으면 추석 등성이가 눌려 안 보여서 갈랐다.
**그래서 두 명절의 높이를 서로 견주면 안 된다.** 화면에 축 상단을 박아 둔다.

설에서 인내 상한(120분)에 닿은 역은 꼭짓점에 **납작한 모자**를 씌운다 — 거기서는
"얼마나 더 나쁜지" 를 이 그림이 말하지 못한다는 표시다.

## 교통량 띠는 **다른 축**이다

코리도 통과 교통량(`through.csv` × 일 교통량)을 중심선 반대쪽에 회녹색 띠로 깐다.
대기시간과 **단위가 다르므로 축을 공유하지 않는다** — 띠의 최대 높이를 등성이 축의
22%로 눌러 두고, 시야를 가리지 않게 반대편에 둔다. 모양만 보는 맥락이지 값을 읽는
그림이 아니다.

## 설계 규칙 (`plot_map3d.py` 와 같다)

- **뷰어는 엔진을 모른다.** `evdt.engine` 을 임포트하지 않는다 (#87)
- **빌드 단계를 만들지 않는다.** deck.gl 을 CDN 으로 쓰고 데이터를 HTML 에 박는다
- 세 칸은 **같은 시야**를 쓴다. 하나를 돌리면 셋이 같이 돈다 — 안 그러면 비교가 아니다
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from _bootstrap import ROOT  # noqa: E402,F401
from plot_map3d import (  # noqa: E402
    DECK_VERSION,
    camera,
    korea_outline,
    load_centerline,
    offset_path,
    station_to_centerline,
)

from evdt.paths import PROJECT_ROOT, RUNS_DIR, default_db_path  # noqa: E402

#: 무대 둘. `floor` 는 MNL 바닥(시드 디렉터리), `run` 은 사다리 run_id 틀.
#: `y_max_min` 은 **화면에 적는 축 상단**이다 — 안 적으면 두 명절이 같은 축인 줄 안다
CASES = {
    "chuseok": {
        "label": "추석 2026-09-25 상행",
        "sub": "EV 15% · 22.18°C",
        "floor": "chuseok_congested_floor/theta0p05_w1p0",
        "run": "chuseok_2026_up_congested__{stage}__p100__s{seed:04d}",
        "corridor": "gyeongbu_up",
        "y_max_min": 80.0,
        "through": "data/processed/issue146_chuseok/2026-09-25/UP/through.csv",
        "volume": "data/processed/issue146_chuseok/2026-09-25/UP/volume.csv",
    },
    "seollal": {
        "label": "설 2026 상행",
        "sub": "EV 10% · −5.0°C",
        "floor": "seollal_up_adoption_v4/floor_theta0p05_w1p0",
        "run": "seollal_2026_up_adoption__{stage}__p100__s{seed:04d}",
        "corridor": "gyeongbu_up",
        "y_max_min": 120.0,
        "through": "data/processed/through_gyeongbu_up_seollal.csv",
        "volume": "data/processed/volume_gyeongbu_up_seollal.csv",
    },
}

#: 엔진 세 칸. 설명은 화면에 그대로 나간다
STAGES = (
    ("MNL", "엔진 없음", "운전자가 각자 고른다 (바닥)"),
    ("S2", "2단계 엔진", "예보를 보고 안내한다"),
    ("S4", "4단계 엔진", "경로 중 재질의 + 재배정"),
)

SEEDS = tuple(range(1, 11))

#: 축 상단이 이 높이(m)가 된다. 코리도 415km 의 **27%** — 줌이 달라져도 비율이 같다.
#: 추석 축(80분)에서 10분이 14km 라 멀리서도 보인다 (요청 조건). 90km 로 했더니
#: 비스듬히 보는 각(pitch 56)에서 눌려 10분 칸이 눈에 안 띄어 올렸다
RIDGE_MAX_M = 112_000.0

#: 기둥 반지름(m). 16곳이 415km 에 퍼져 있어 가늘면 멀리서 사라진다
RIB_RADIUS_M = 3_200.0

#: 등성이를 중심선에서 이만큼 옆으로 민다(m). 0 이면 도로선에 겹쳐 밑동이 안 보인다
RIDGE_SEP_M = 3_000.0

#: 교통량 띠는 **반대쪽**에 둔다 — 등성이를 가리면 안 된다. 26km 로 했더니 기둥
#: 밑동에 붙어 "등성이의 바닥선" 처럼 보여서 멀리 뺐다
TRAFFIC_SEP_M = -52_000.0

#: 교통량 띠의 최대 높이 = 등성이 축의 이 비율. **축이 다르다는 것을 크기로 말한다**
TRAFFIC_MAX_FRAC = 0.22

#: 눈금을 놓을 대기시간(분). 높이를 읽을 수 있게 코리도를 따라 가는 실을 깐다
REF_MIN = (10.0, 30.0, 60.0, 90.0)

#: 인내 상한(분). 역별 최댓값이 여기 닿으면 "더 나쁜 것을 못 센다" 는 표시를 한다
PATIENCE_CAP_MIN = 119.0


def charge_events(case: dict, stage: str, seed: int, runs_dir: Path) -> pd.DataFrame | None:
    """한 시드의 충전 이벤트. **MNL 바닥은 다른 곳에 다른 이름으로 있다.**

    세 단계를 같은 파일 종류에서 읽는 것이 중요하다 — 바닥만 스냅샷에서 읽으면
    통계 정의가 달라져 비교가 아니게 된다.
    """

    if stage == "MNL":
        path = PROJECT_ROOT / "runs/mnl_world" / case["floor"] / f"seed{seed}" / "MNL.parquet"
    else:
        path = runs_dir / case["run"].format(stage=stage, seed=seed) / "charge_event.parquet"
    return pd.read_parquet(path) if path.is_file() else None


def ridge(case: dict, stage: str, runs_dir: Path) -> tuple[list[dict], int]:
    """휴게소별 p95 대기(시드 평균)와, 몇 개 시드를 읽었는지.

    시드마다 p95 를 잡고 **그 다음에** 평균한다. 시드를 다 합쳐 한 번에 p95 를 잡으면
    시드 하나의 사고가 전체 꼭짓점을 끌어올린다.
    """

    p95: list[pd.Series] = []
    hit_cap: list[pd.Series] = []
    visits: list[pd.Series] = []
    for seed in SEEDS:
        ev = charge_events(case, stage, seed, runs_dir)
        if ev is None:
            continue
        g = ev.groupby("station_id").wait_min
        p95.append(g.quantile(0.95))
        hit_cap.append((g.max() >= PATIENCE_CAP_MIN).astype(float))
        visits.append(g.size())
    if not p95:
        raise SystemExit(f"\n[중단] {case['label']} {stage}: run 이 하나도 없다")

    mean_p95 = pd.concat(p95, axis=1).mean(axis=1)
    mean_cap = pd.concat(hit_cap, axis=1).mean(axis=1)
    mean_n = pd.concat(visits, axis=1).mean(axis=1)
    return [{"id": str(sid), "p95": float(mean_p95[sid]),
             "cap": float(mean_cap.get(sid, 0.0)), "visits": float(mean_n.get(sid, 0.0))}
            for sid in mean_p95.index], len(p95)


def station_geometry(corridor: str, db: Path, cl: pd.DataFrame) -> dict[str, dict]:
    """휴게소 id → 이름·위경도·중심선 위 자리. 등성이는 중심선 옆으로 밀어서 깐다."""

    with sqlite3.connect(db) as conn:
        df = pd.read_sql(
            "SELECT station_id, name, offset_km, lat, lon FROM station WHERE corridor_id = ?",
            conn, params=(corridor,))
    shifted = offset_path(cl, RIDGE_SEP_M)
    out = {}
    for r in df.itertuples():
        centre = station_to_centerline(float(r.offset_km), corridor)
        i = int((cl["offset_km"] - centre).abs().idxmin())
        out[str(r.station_id)] = {
            "name": str(r.name), "offset_km": float(r.offset_km),
            "lon": float(shifted[i][0]), "lat": float(shifted[i][1]),
        }
    return out


def traffic(case: dict, cl: pd.DataFrame) -> dict:
    """코리도 통과 교통량(대) 을 중심선 자리마다. 모양만 보는 맥락이다."""

    through = PROJECT_ROOT / case["through"]
    volume = PROJECT_ROOT / case["volume"]
    if not through.is_file() or not volume.is_file():
        return {"path": [], "max_veh": 0.0}

    share = pd.read_csv(through).sort_values("offset_km")
    total = float(pd.read_csv(volume)["volume_veh"].sum())
    band = offset_path(cl, TRAFFIC_SEP_M)

    centre = [station_to_centerline(float(o), case["corridor"])
              for o in share["offset_km"]]
    veh = (share["share"].to_numpy(dtype=float) * total)
    out = []
    for c, v in zip(centre, veh, strict=True):
        i = int((cl["offset_km"] - c).abs().idxmin())
        out.append([round(band[i][0], 5), round(band[i][1], 5), float(v)])
    return {"path": out, "max_veh": float(veh.max()) if len(veh) else 0.0}


def build(runs_dir: Path, db: Path) -> dict:
    cl = load_centerline(PROJECT_ROOT)
    outline = korea_outline()
    cam = camera(cl)

    cases = {}
    for key, case in CASES.items():
        geo = station_geometry(case["corridor"], db, cl)
        stages = {}
        n_seeds = 0
        for stage, _, _ in STAGES:
            rows, n_seeds = ridge(case, stage, runs_dir)
            merged = []
            for r in rows:
                g = geo.get(r["id"])
                if g is None:            # DB 에 없는 역은 그릴 자리가 없다
                    continue
                merged.append({**r, **g})
            merged.sort(key=lambda d: d["offset_km"])
            stages[stage] = merged
        cases[key] = {
            "label": case["label"], "sub": case["sub"],
            "yMaxMin": case["y_max_min"], "seeds": n_seeds,
            "stages": stages, "traffic": traffic(case, cl),
        }

    return {
        "outline": outline,
        "road": [[round(x, 5), round(y, 5)] for x, y in
                 zip(cl["lon"], cl["lat"], strict=True)],
        "camera": cam,
        "cases": cases,
        "stages": [{"id": s, "title": t, "note": n} for s, t, n in STAGES],
        "ridgeMaxM": RIDGE_MAX_M,
        "ribRadiusM": RIB_RADIUS_M,
        "trafficMaxFrac": TRAFFIC_MAX_FRAC,
        "refMin": list(REF_MIN),
        "capMin": PATIENCE_CAP_MIN,
    }


HTML = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"/>
<title>휴게소 대기시간 등지느러미 — 엔진 비교</title>
<script src="https://unpkg.com/deck.gl@__DECK__/dist.min.js"></script>
<style>
  html,body{margin:0;height:100%;background:#13161c;overflow:hidden;
    font:13px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic",sans-serif;
    color:#e8e6e1}
  #wrap{display:flex;flex-direction:column;height:100%}
  #bar{display:flex;align-items:baseline;gap:18px;padding:12px 18px 10px;
    border-bottom:1px solid #262b36}
  #bar h1{margin:0;font-size:15px;font-weight:600;letter-spacing:-.01em}
  #bar .sub{color:#8d93a1;font-size:12px}
  #bar .spacer{flex:1}
  .btn{border:1px solid #333a49;border-radius:5px;padding:5px 12px;cursor:pointer;
    background:#1b1f28;color:#aeb4c2;font-size:12px}
  .btn[aria-pressed="true"]{background:#2f3647;color:#fff;border-color:#49566f}
  #panels{flex:1;display:flex;min-height:0}
  .panel{flex:1;position:relative;border-right:1px solid #262b36}
  .panel:last-child{border-right:0}
  .cap{position:absolute;left:14px;top:12px;z-index:2;pointer-events:none}
  .cap b{display:block;font-size:14px;font-weight:600}
  .cap span{color:#8d93a1;font-size:11.5px}
  .stat{position:absolute;left:14px;bottom:12px;z-index:2;pointer-events:none;
    font-variant-numeric:tabular-nums}
  .stat .big{font-size:21px;font-weight:600;letter-spacing:-.02em}
  .stat .unit{font-size:12px;color:#8d93a1;font-weight:400}
  .stat .sm{color:#8d93a1;font-size:11.5px}
  #foot{display:flex;gap:22px;align-items:center;padding:9px 18px;
    border-top:1px solid #262b36;color:#8d93a1;font-size:11.5px;flex-wrap:wrap}
  .k{display:inline-block;width:11px;height:11px;border-radius:2px;
    vertical-align:-1px;margin-right:5px}
  .tip{position:absolute;z-index:5;pointer-events:none;display:none;
    background:rgba(10,12,16,.94);border:1px solid #333a49;border-radius:6px;
    padding:7px 10px;font-size:12px;white-space:nowrap}
</style></head><body>
<div id="wrap">
  <div id="bar">
    <h1>휴게소 대기시간 등지느러미</h1>
    <span class="sub" id="caseSub"></span>
    <span class="spacer"></span>
    <span class="sub">축 상단 <b id="axisTop"></b> · 시드 <span id="nSeed"></span>개 평균</span>
    <button class="btn" id="bChuseok" aria-pressed="true">추석</button>
    <button class="btn" id="bSeollal" aria-pressed="false">설</button>
  </div>
  <div id="panels"></div>
  <div id="foot">
    <span><span class="k" style="background:rgb(232,126,86)"></span>대기시간 등성이 — 역별 p95</span>
    <span><span class="k" style="background:rgb(104,166,142)"></span>통과 교통량 (<b>다른 축</b>, 모양만)</span>
    <span><span class="k" style="background:rgb(74,84,104)"></span>10 · 30 · 60 · 90분 눈금</span>
    <span id="capNote"></span>
    <span class="spacer"></span>
    <span>한 칸을 끌면 셋이 같이 움직인다</span>
  </div>
</div>
<script>
const D = __DATA__;
const {DeckGL, PathLayer, ColumnLayer, TextLayer, WebMercatorViewport} = deck;

let caseKey = 'chuseok';
const decks = {};

/* 분 → 높이(m). **명절마다 축 상단이 다르다** — 그래서 caseKey 를 거쳐 읽는다 */
function hgt(min){ return min / D.cases[caseKey].yMaxMin * D.ridgeMaxM; }

/* 화면이 열릴 때 제 창 크기로 코리도를 담는다. 줌을 박으면 노트북마다 다르게 보인다 */
function initView(el){
  const c = D.camera, b = c.bounds;
  let f = {longitude:(b[0][0]+b[1][0])/2, latitude:(b[0][1]+b[1][1])/2, zoom:6};
  try{
    /* 아래쪽을 넉넉히 비워 둔다 — 기울여 보면 **등성이가 위로 자라** 윗공간을
       먹는다. 사방 같은 여백을 주면 꼭대기가 잘리거나 아래가 텅 빈다 */
    f = new WebMercatorViewport({width:el.clientWidth||600, height:el.clientHeight||600})
          .fitBounds(b, {padding:{top:120, bottom:16, left:58, right:58}});
  }catch(e){}
  /* 비스듬히 멀리서 보는 새 눈 — 등성이가 서로 가리지 않게 눕힌다.
     pitch 62 · zoom−0.62 는 등성이가 위쪽 1/3 에 몰렸고, −0.12 는 코리도 양끝이
     칸 밖으로 잘렸다. 그 사이에서 멈춘다 */
  return {longitude:f.longitude, latitude:f.latitude, zoom:f.zoom - 0.34,
          pitch:52, bearing:c.bearing};
}

/* 이름을 붙일 역 고르기. 높은 순으로 보되 **가까이 붙은 역은 하나만** —
   16곳이 415km 에 몰려 있어 다 적으면 "죽암입장거봉포도" 처럼 겹쳐 읽히지 않는다 */
const LABEL_MAX = 5, LABEL_MIN_GAP_KM = 28;
function labelled(rows){
  const out = [];
  for(const r of [...rows].sort((a,b) => b.p95 - a.p95)){
    if(out.length >= LABEL_MAX) break;
    if(r.p95 < D.cases[caseKey].yMaxMin * 0.18) break;
    if(out.some(o => Math.abs(o.offset_km - r.offset_km) < LABEL_MIN_GAP_KM)) continue;
    out.push(r);
  }
  return out;
}

function median(xs){
  const v = [...xs].sort((a,b) => a-b), n = v.length, h = n >> 1;
  return n % 2 ? v[h] : (v[h-1] + v[h]) / 2;   /* 짝수면 가운데 둘의 평균 — numpy 와 맞춘다 */
}

function refLayers(){
  const C = D.cases[caseKey];
  return D.refMin.filter(m => m <= C.yMaxMin).map(m => new PathLayer({
    id:'ref'+m, data:[{path:D.road.map(p => [p[0], p[1], hgt(m)])}],
    getPath:d=>d.path, getColor:[74,84,104,150], widthMinPixels:1, getWidth:1,
  }));
}

function ridgeLayers(stage, tip){
  const C = D.cases[caseKey], rows = C.stages[stage];
  const top = rows.map(r => [r.lon, r.lat, hgt(r.p95)]);
  const capped = rows.filter(r => r.cap >= 0.5);
  const t = C.traffic;
  const tScale = t.max_veh ? (D.ridgeMaxM * D.trafficMaxFrac / t.max_veh) : 0;

  return [
    ...(D.outline.length ? [new PathLayer({id:'kr', data:D.outline.map(p=>({path:p})),
        getPath:d=>d.path, getColor:[58,65,80,190], widthMinPixels:1, getWidth:1})] : []),
    new PathLayer({id:'road', data:[{path:D.road}], getPath:d=>d.path,
      getColor:[96,106,126,210], widthMinPixels:1.4, getWidth:2}),

    /* 교통량 띠 — 반대편에 낮게. 축이 다르다는 것을 크기로 말한다 */
    ...(t.path.length ? [new PathLayer({id:'traf',
        data:[{path:t.path.map(p => [p[0], p[1], p[2]*tScale])}],
        getPath:d=>d.path, getColor:[104,166,142,165],
        widthMinPixels:2, getWidth:3})] : []),

    ...refLayers(),

    /* 갈비뼈 — 휴게소마다 대기시간만큼 솟는다 */
    new ColumnLayer({
      id:'rib_'+stage, data:rows, diskResolution:14, radius:D.ribRadiusM,
      extruded:true, pickable:true,
      getPosition:d=>[d.lon, d.lat],
      getElevation:d=>hgt(d.p95),
      getFillColor:d=>[232,126,86, d.p95 <= 0.2 ? 70 : 205],
      onHover:info => {
        if(!info.object){ tip.style.display='none'; return; }
        const o = info.object;
        tip.style.display='block';
        tip.style.left = (info.x + 12) + 'px';
        tip.style.top  = (info.y + 12) + 'px';
        tip.innerHTML = '<b>' + o.name + '</b><br/>p95 대기 <b>'
          + o.p95.toFixed(1) + '분</b><br/>' + o.offset_km.toFixed(0) + 'km 지점 · 충전 '
          + Math.round(o.visits) + '대'
          + (o.cap >= 0.5 ? '<br/><span style="color:#d8b24a">인내 상한에 닿음</span>' : '');
      },
    }),

    /* 꼭짓점을 이은 한 줄 — 이게 등지느러미다 */
    new PathLayer({id:'crest_'+stage, data:[{path:top}], getPath:d=>d.path,
      getColor:[246,166,120,255], widthMinPixels:2.4, getWidth:3}),

    /* 인내 상한에 닿은 역은 납작한 모자 — 여기서는 더 나쁜 것을 못 센다 */
    ...(capped.length ? [new ColumnLayer({id:'cap_'+stage, data:capped,
        diskResolution:14, radius:D.ribRadiusM*1.75, extruded:false,
        getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
        getFillColor:[216,178,74,225]})] : []),

    new TextLayer({id:'lab_'+stage, data:labelled(rows),
      getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
      getText:d=>d.name.replace('휴게소',''),
      getSize:11, getColor:[232,230,225,225], getPixelOffset:[0,-13],
      fontFamily:'"Malgun Gothic",sans-serif', characterSet:'auto',
      getTextAnchor:'middle', getAlignmentBaseline:'bottom'}),
  ];
}

/* 한 칸을 끌면 셋이 같이 — 시야가 다르면 비교가 아니다 */
function sync(from, vs){
  for(const k in decks) if(k !== from) decks[k].deck.setProps({viewState:vs});
}

function buildPanels(){
  const host = document.getElementById('panels');
  host.innerHTML = '';
  D.stages.forEach(s => {
    const panel = document.createElement('div');
    panel.className = 'panel';
    panel.innerHTML =
      '<div class="cap"><b>' + s.title + '</b><span>' + s.note + '</span></div>' +
      '<div class="stat" id="st_' + s.id + '"></div>' +
      '<div class="tip" id="tip_' + s.id + '"></div>' +
      '<canvas id="cv_' + s.id + '"></canvas>';
    host.appendChild(panel);
  });
  D.stages.forEach(s => {
    const panel = document.getElementById('cv_' + s.id).parentElement;
    const tip = document.getElementById('tip_' + s.id);
    const vs = initView(panel);
    decks[s.id] = {deck: new DeckGL({
      canvas:'cv_' + s.id, initialViewState:vs, controller:true,
      parameters:{clearColor:[0.075,0.086,0.11,1]},
      layers: ridgeLayers(s.id, tip),
      onViewStateChange: ({viewState}) => { sync(s.id, viewState); return viewState; },
    }), tip};
  });
}

function render(){
  const C = D.cases[caseKey];
  document.getElementById('caseSub').textContent = C.label + ' · ' + C.sub;
  document.getElementById('axisTop').textContent = C.yMaxMin.toFixed(0) + '분';
  document.getElementById('nSeed').textContent = C.seeds;
  document.getElementById('bChuseok').setAttribute('aria-pressed', caseKey==='chuseok');
  document.getElementById('bSeollal').setAttribute('aria-pressed', caseKey==='seollal');

  let nCap = 0;
  D.stages.forEach(s => {
    const rows = C.stages[s.id];
    const peak = Math.max(...rows.map(r => r.p95));
    const med  = median(rows.map(r => r.p95));
    const cap  = rows.filter(r => r.cap >= 0.5).length;
    nCap += cap;
    document.getElementById('st_' + s.id).innerHTML =
      '<div class="big">' + peak.toFixed(1) + '<span class="unit">분 · 가장 높은 역</span></div>' +
      '<div class="sm">중앙 역 ' + med.toFixed(1) + '분'
      + (cap ? ' · 상한에 닿은 역 ' + cap + '곳' : '') + '</div>';
    if(decks[s.id]) decks[s.id].deck.setProps({layers: ridgeLayers(s.id, decks[s.id].tip)});
  });
  document.getElementById('capNote').innerHTML = nCap
    ? '<span class="k" style="background:rgb(216,178,74)"></span>인내 상한 '
      + D.capMin.toFixed(0) + '분에 닿음 — 더 나쁜 것은 못 센다'
    : '';
}

buildPanels();
render();
document.getElementById('bChuseok').onclick = () => { caseKey='chuseok'; render(); };
document.getElementById('bSeollal').onclick = () => { caseKey='seollal'; render(); };
addEventListener('resize', () => { buildPanels(); render(); });
</script></body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="docs/figures/ridge3d.html")
    ap.add_argument("--runs-dir", type=Path, default=None)
    ap.add_argument("--db", type=Path, default=None)
    args = ap.parse_args()

    runs_dir = args.runs_dir or RUNS_DIR
    db = args.db or default_db_path()
    if not db.is_file():
        raise SystemExit(f"\n[중단] DB 가 없다: {db}")

    data = build(runs_dir, db)
    html = (HTML.replace("__DECK__", DECK_VERSION)
                .replace("__DATA__", json.dumps(data, ensure_ascii=False,
                                                separators=(",", ":"))))
    out = Path(args.out)
    if not out.is_absolute():
        out = PROJECT_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    print(f"  {out}  ({out.stat().st_size / 1024:.0f} KB)")
    for c in data["cases"].values():
        print(f"\n  {c['label']} · {c['sub']}  — 축 상단 {c['yMaxMin']:.0f}분 "
              f"· 시드 {c['seeds']}개")
        for stage, title, _ in STAGES:
            rows = c["stages"][stage]
            vals = np.array([r["p95"] for r in rows], float)
            cap = sum(1 for r in rows if r["cap"] >= 0.5)
            worst = max(rows, key=lambda r: r["p95"])
            print(f"    {title:<10} 가장 높은 역 {vals.max():6.1f}분 ({worst['name']}) "
                  f"· 중앙 {np.median(vals):5.1f}분"
                  + (f" · 상한에 닿은 역 {cap}곳" if cap else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
