"""휴게소 대기시간 등지느러미 — 엔진 끈 것(MNL) · 2단계 · 4단계를 나란히.

    python scripts/plot_ridge3d.py
    python scripts/plot_ridge3d.py --out docs/figures/ridge3d.html

`plot_map3d.py` 의 바닥(#88 한국 외곽선 · 코리도 중심선)을 그대로 쓰고, 그 위에
**면적그래프를 세워 놓는다.** 가로축은 코리도 415km, 세로축은 대기시간. 쏠림이
있으면 한두 곳만 치솟고, 잘 퍼지면 등성이가 낮고 고르다.

## 보는 각 — 서울이 11시, 부산이 5시

지도를 눕혀 코리도가 화면을 **왼위–오른아래 대각선**으로 가로지르게 둔다. 가로로
눕히면 셋을 나란히 놓았을 때 칸이 좁아 등성이가 뭉개지고, 세로로 세우면 코리도가
짧아 보인다. 대각선이 같은 칸에서 가장 길다.

    화면 각 = 실제 방위 − bearing   (deck.gl 은 bearing 방위가 화면 위를 향한다)
    부산→서울 을 11시(−30°)에 두려면  bearing = 방위 + 30

## 높이는 **역별 p95 대기**다

역마다 그 날 충전한 차들의 `wait_min` 중 95 백분위를 잡고, 시드 10개의 평균을 쓴다.

    왜 평균이 아닌가   역 하나의 평균은 한산한 새벽이 섞여 꼭짓점을 깎는다
    왜 최댓값이 아닌가 **설은 인내 상한 120분에 포화된다** — 역 여러 곳의 최댓값이
                       똑같이 120에 붙어 세 엔진의 꼭대기가 구분이 안 된다
    왜 p95 인가        "늦게 도착한 운전자가 실제로 겪는 값" 이고, config 가
                       *"평균보다 P95·최악 휴게소로 말하는 게 낫다"* 고 적어 둔 기준이다

휴게소 16곳 사이는 **선형보간**한다 — 꼭짓점을 이은 선 아래를 면으로 채우는 것이라,
보간한 자리에 측정값이 있는 척하지 않는다. 양 끝은 0 으로 내려 닫는다 (거기엔 역이
없다).

## ⚠ y축을 **일부러 휘었다** — 눈금 간격을 보면 보인다

    높이 = 축상단높이 × (분 / 축상단분) ^ 0.68

감마 0.68 이라 **낮은 쪽이 늘어난다** — 10분짜리 역이 선형에서는 축의 12%인데 여기서는
24% 가 된다. 멀리서도 "10분은 기다린다" 가 보이게 하려고 그랬다. 대신 **높이의 비가
시간의 비가 아니다**: 두 배 높다고 두 배 기다리는 게 아니다. 10·30·60·90분 눈금실을
깔아 두었으니 **간격이 위로 갈수록 좁아지는 것**이 곧 그 표시다.

## ⚠ y축 상단은 **명절마다 다르다**

    추석 (EV 15% · 22.18°C)   축 상단  80분    역별 p95 최대 69.4분
    설   (EV 10% · −5.0°C)    축 상단 120분    역별 p95 최대 117.8분

설이 추석보다 EV 가 적은데도 더 막힌다 — −5°C 에서 `cold_factor` 0.610 이라 충전이
1.64배 느리기 때문이다. 같은 축에 놓으면 추석 등성이가 눌려 안 보여서 갈랐다.
**그래서 두 명절의 높이를 서로 견주면 안 된다.** 화면에 축 상단을 박아 둔다.

설에서 인내 상한(120분)에 닿은 역은 꼭짓점에 **납작한 모자**를 씌운다 — 거기서는
"얼마나 더 나쁜지" 를 이 그림이 말하지 못한다는 표시다.

## 교통량 벽은 **다른 축**이다

코리도 통과 교통량(`through.csv` × 일 교통량)을 **나란히 선 또 하나의 면**으로 둔다.
대기시간과 단위가 다르므로 축을 공유하지 않는다 — 최대 높이를 등성이 축의 20%로
눌러 두고 반대편에 세워 시야를 가리지 않게 했다. 모양만 보는 맥락이지 값을 읽는
그림이 아니다.

## 설계 규칙 (`plot_map3d.py` 와 같다)

- **뷰어는 엔진을 모른다.** `evdt.engine` 을 임포트하지 않는다 (#87)
- **빌드 단계를 만들지 않는다.** deck.gl 을 CDN 으로 쓰고 데이터를 HTML 에 박는다
- 세 칸은 **같은 시야**를 쓴다. 하나를 돌리면 셋이 같이 돈다 — 안 그러면 비교가 아니다
- 벽은 **얇은 바닥면을 띄워 올린 것**이다. 수직 폴리곤은 바닥 넓이가 0 이라
  deck.gl 이 삼각형으로 못 쪼갠다
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from _bootstrap import ROOT  # noqa: E402,F401
from plot_map3d import (  # noqa: E402
    CORRIDOR_KM,
    DECK_VERSION,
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

#: 축 상단이 이 높이(m)가 된다. 코리도 415km 의 **27%** — 줌이 달라져도 비율이 같다
RIDGE_MAX_M = 112_000.0

#: y축 감마. 1 이면 선형. **1 보다 작으면 낮은 쪽이 늘어난다** — 모듈 문서의 경고 참고
Y_GAMMA = 0.68

#: 벽을 몇 km 마다 쪼개나. 잘게 쪼갤수록 꼭대기 계단이 안 보인다 (415km / 2km = 208칸)
SAMPLE_KM = 2.0

#: 벽 두께의 절반(m). 바닥 넓이가 있어야 deck.gl 이 삼각형으로 쪼갠다
WALL_HALF_M = 1_700.0

#: 등성이 벽을 중심선에서 이만큼 옆으로 민다(m). 0 이면 도로선에 겹쳐 밑동이 안 보인다
RIDGE_SEP_M = 4_000.0

#: 교통량 벽은 **반대쪽에 나란히** 세운다 — 등성이를 가리면 안 된다
TRAFFIC_SEP_M = -42_000.0

#: 교통량 벽의 최대 높이 = 등성이 축의 이 비율. **축이 다르다는 것을 크기로 말한다**
TRAFFIC_MAX_FRAC = 0.20

#: 눈금을 놓을 대기시간(분). 높이를 읽을 수 있게 코리도를 따라 가는 실을 깐다.
#: **간격이 고르지 않은 것이 y축을 휘었다는 표시다**
REF_MIN = (10.0, 30.0, 60.0, 90.0)

#: 인내 상한(분). 역별 최댓값이 여기 닿으면 "더 나쁜 것을 못 센다" 는 표시를 한다
PATIENCE_CAP_MIN = 119.0

#: 양 끝에서 0 으로 내려 닫는 거리(km). 거기엔 역이 없다
TAPER_KM = 14.0

#: 부산→서울 이 화면에서 놓일 시계방향. **9시가 수평**이고 거기서 가장 잘 읽힌다
#: (모듈 문서의 맞바꿈 표 참고).
#:
#: 10 으로 둔다 — 서울 왼위·부산 오른아래라는 대각선은 살리면서 단면도 읽힌다.
#: 11 은 수직에서 30° 밖에 안 떨어져 **높이축과 코리도축이 겹쳐** 구간들이 서로
#: 가린다 (한 덩어리로 뭉친다). `--seoul-clock 11` 로 직접 볼 수 있다
SEOUL_CLOCK = 10.0

#: 카메라 기울기(°). 올릴수록 벽이 높게 서고 코리도는 짧아진다
PITCH_DEG = 62.0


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
    """휴게소 id → 이름·offset·등성이 벽 위의 자리."""

    with sqlite3.connect(db) as conn:
        df = pd.read_sql(
            "SELECT station_id, name, offset_km FROM station WHERE corridor_id = ?",
            conn, params=(corridor,))
    crest = offset_path(cl, RIDGE_SEP_M)
    out = {}
    for r in df.itertuples():
        i = nearest(cl, station_to_centerline(float(r.offset_km), corridor))
        out[str(r.station_id)] = {
            "name": str(r.name), "offset_km": float(r.offset_km),
            "lon": float(crest[i][0]), "lat": float(crest[i][1]),
        }
    return out


def nearest(cl: pd.DataFrame, centre_km: float) -> int:
    return int((cl["offset_km"] - centre_km).abs().idxmin())


def samples() -> np.ndarray:
    """벽을 쪼갤 자리 (휴게소 offset 축, km)."""

    n = int(CORRIDOR_KM // SAMPLE_KM) + 1
    return np.linspace(0.0, CORRIDOR_KM, n)


def shifted_path(cl: pd.DataFrame, metres: float) -> list[list[float]]:
    """코리도를 **통째로 평행이동**한 경로.

    `offset_path` 는 점마다 법선 방향으로 민다. 미는 거리가 도로의 곡률반경보다 크면
    바깥쪽이 **접힌다** — 42km 로 밀었더니 208칸 중 146칸에서 이웃 간격이 2km 가 아니라
    최대 62km 로 튀었다 (화면에서 구겨진 천처럼 보인다). 평행이동은 모양을 그대로 둔다.
    """

    lat0, lon0 = float(cl.iloc[0].lat), float(cl.iloc[0].lon)
    lat1, lon1 = float(cl.iloc[-1].lat), float(cl.iloc[-1].lon)
    mlat = math.radians((lat0 + lat1) / 2)
    dx = (lon1 - lon0) * 111_320.0 * math.cos(mlat)
    dy = (lat1 - lat0) * 110_540.0
    norm = math.hypot(dx, dy) or 1.0
    dlon = (-dy / norm) * metres / (111_320.0 * math.cos(mlat))
    dlat = (dx / norm) * metres / 110_540.0
    return [[lon + dlon, lat + dlat]
            for lon, lat in zip(cl["lon"], cl["lat"], strict=True)]


def wall_edges(cl: pd.DataFrame, corridor: str, sep_m: float, *, rigid: bool) -> dict:
    """벽의 두 밑변. 수직 폴리곤은 바닥 넓이가 0 이라 **얇은 바닥면**으로 만든다.

    `rigid` 면 평행이동한다 — 멀리 떼어 놓는 벽(교통량)은 법선으로 밀면 접힌다.
    등성이 벽은 도로 위에 앉아야 하므로 법선으로 민다 (4km 라 안 접힌다).
    """

    push = shifted_path if rigid else offset_path
    left = push(cl, sep_m - WALL_HALF_M)
    right = push(cl, sep_m + WALL_HALF_M)
    idx = [nearest(cl, station_to_centerline(float(s), corridor)) for s in samples()]
    return {
        "left": [[round(left[i][0], 5), round(left[i][1], 5)] for i in idx],
        "right": [[round(right[i][0], 5), round(right[i][1], 5)] for i in idx],
    }


def crest_line(cl: pd.DataFrame, corridor: str) -> list[list[float]]:
    """벽 꼭대기에 올릴 선의 평면 자리 (높이는 브라우저가 붙인다)."""

    mid = offset_path(cl, RIDGE_SEP_M)
    return [[round(mid[i][0], 5), round(mid[i][1], 5)]
            for i in (nearest(cl, station_to_centerline(float(s), corridor))
                      for s in samples())]


def interpolate(xs: np.ndarray, ys: np.ndarray) -> list[float]:
    """휴게소 사이를 선형보간하고 **양 끝은 0 으로 내려 닫는다** (거기엔 역이 없다)."""

    order = np.argsort(xs)
    xs, ys = xs[order], ys[order]
    xs = np.concatenate(([max(0.0, xs[0] - TAPER_KM)], xs,
                         [min(CORRIDOR_KM, xs[-1] + TAPER_KM)]))
    ys = np.concatenate(([0.0], ys, [0.0]))
    return [round(float(v), 2) for v in np.interp(samples(), xs, ys, left=0.0, right=0.0)]


def traffic(case: dict) -> dict:
    """코리도 통과 교통량(대) 을 벽 자리마다. 모양만 보는 맥락이다."""

    through = PROJECT_ROOT / case["through"]
    volume = PROJECT_ROOT / case["volume"]
    if not through.is_file() or not volume.is_file():
        return {"heights": [], "max_veh": 0.0}

    share = pd.read_csv(through).sort_values("offset_km")
    total = float(pd.read_csv(volume)["volume_veh"].sum())
    veh = share["share"].to_numpy(dtype=float) * total
    at = np.interp(samples(), share["offset_km"].to_numpy(dtype=float), veh,
                   left=0.0, right=0.0)
    top = float(at.max()) or 1.0
    return {"heights": [round(float(v / top), 4) for v in at],
            "max_veh": float(veh.max()) if len(veh) else 0.0}


def camera(cl: pd.DataFrame, seoul_clock: float, pitch: float) -> dict:
    """어느 방향에서 보나. **bearing 은 브라우저가 수치로 푼다.**

    deck.gl 의 `bearing` 방위가 화면 위를 향하므로 실제 방위 θ 는 화면 θ − bearing
    에 보일 것 같지만, **pitch 가 있으면 안 맞는다** — 기울이면 멀어지는 쪽이 눌려서
    방향이 수평 쪽으로 돈다 (bearing 353.7°·pitch 54° 로 11시를 노렸더니 실제로는
    10.5시에 놓였다). 그래서 창 크기와 pitch 를 아는 브라우저가 직접 맞춘다.

    ⚠ **시계방향과 읽히는 정도는 맞바꾸는 관계다.** 벽의 높이는 언제나 화면 위쪽으로
      투영된다. 코리도를 11시(수직에서 30°)에 두면 높이축과 코리도축이 겹쳐 단면이
      서로 가린다. 9시(수평)에 가까울수록 면적그래프로 읽힌다. 같은 칸에서 잰 값:

          목표    pitch 62  코리도 길이   축 높이
          9.5시              584 px      237 px   ← 가장 잘 읽힌다
          10시               483 px      249 px
          11시               352 px      256 px   ← 코리도가 40% 짧아진다
    """

    return {
        "seoulClock": seoul_clock,
        "pitch": pitch,
        "bounds": [[float(cl["lon"].min()), float(cl["lat"].min())],
                   [float(cl["lon"].max()), float(cl["lat"].max())]],
    }


def build(runs_dir: Path, db: Path, seoul_clock: float, pitch: float) -> dict:
    cl = load_centerline(PROJECT_ROOT)
    corridor = next(iter(CASES.values()))["corridor"]

    cases = {}
    for key, case in CASES.items():
        geo = station_geometry(case["corridor"], db, cl)
        stages, n_seeds = {}, 0
        for stage, _, _ in STAGES:
            rows, n_seeds = ridge(case, stage, runs_dir)
            rows = [{**r, **geo[r["id"]]} for r in rows if r["id"] in geo]
            rows.sort(key=lambda d: d["offset_km"])
            stages[stage] = {
                "stations": rows,
                "heights": interpolate(
                    np.array([r["offset_km"] for r in rows], float),
                    np.array([r["p95"] for r in rows], float)),
            }
        cases[key] = {
            "label": case["label"], "sub": case["sub"],
            "yMaxMin": case["y_max_min"], "seeds": n_seeds,
            "stages": stages, "traffic": traffic(case),
        }

    return {
        "outline": korea_outline(),
        "road": [[round(x, 5), round(y, 5)]
                 for x, y in zip(cl["lon"], cl["lat"], strict=True)],
        "camera": camera(cl, seoul_clock, pitch),
        "ridgeWall": wall_edges(cl, corridor, RIDGE_SEP_M, rigid=False),
        "trafficWall": wall_edges(cl, corridor, TRAFFIC_SEP_M, rigid=True),
        "crest": crest_line(cl, corridor),
        "cases": cases,
        "stages": [{"id": s, "title": t, "note": n} for s, t, n in STAGES],
        "ridgeMaxM": RIDGE_MAX_M,
        "gamma": Y_GAMMA,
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
  #foot{display:flex;gap:20px;align-items:center;padding:9px 18px;
    border-top:1px solid #262b36;color:#8d93a1;font-size:11.5px;flex-wrap:wrap}
  #foot .spacer{flex:1}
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
    <span><span class="k" style="background:rgb(226,118,80)"></span>대기시간 — 역별 p95</span>
    <span><span class="k" style="background:rgb(92,150,130)"></span>통과 교통량 (<b>다른 축</b>, 모양만)</span>
    <span><span class="k" style="background:rgb(74,84,104)"></span>10 · 30 · 60 · 90분 눈금</span>
    <span id="capNote"></span>
    <span class="spacer"></span>
    <span>⚠ y축을 휘었다 (γ=<span id="gam"></span>) — 눈금 간격이 위로 갈수록 좁다.
      <b>높이의 비는 시간의 비가 아니다</b></span>
  </div>
</div>
<script>
const D = __DATA__;
const {DeckGL, PathLayer, PolygonLayer, ColumnLayer, ScatterplotLayer, TextLayer,
       WebMercatorViewport} = deck;

let caseKey = 'chuseok';
const decks = {};

/* 분 → 높이(m). **낮은 쪽을 늘린다** (감마 < 1) — 10분짜리 역이 멀리서도 보이게.
   축 상단이 명절마다 다르므로 caseKey 를 거쳐 읽는다 */
function hgt(min){
  const top = D.cases[caseKey].yMaxMin;
  return Math.pow(Math.max(0, min) / top, D.gamma) * D.ridgeMaxM;
}

/* 부산→서울 이 화면에서 몇 시 방향인가 — **재서 안다.** pitch 가 있으면 해석식이
   안 맞는다 (모듈 문서 참고) */
function clockOf(base, bearing, w, h){
  const vp = new WebMercatorViewport({...base, bearing, width:w, height:h});
  const a = vp.project([...D.road[0], 0]);
  const b = vp.project([...D.road[D.road.length-1], 0]);
  return (Math.atan2(b[0]-a[0], -(b[1]-a[1])) * 180/Math.PI + 360) % 360 / 30;
}

/* 목표 시계방향이 나오는 bearing 을 1°씩 훑어 찾고 0.05° 로 좁힌다 */
function solveBearing(base, target, w, h){
  const gap = c => Math.abs(((c - target + 18) % 12) - 6);
  let best = {d: Infinity, b: 0};
  for(let b = 0; b < 360; b += 1){
    const d = gap(clockOf(base, b, w, h));
    if(d < best.d) best = {d, b};
  }
  for(let b = best.b - 1; b <= best.b + 1; b += 0.05){
    const d = gap(clockOf(base, b, w, h));
    if(d < best.d) best = {d, b};
  }
  return best.b;
}

function initView(el){
  const c = D.camera, b = c.bounds;
  const w = el.clientWidth || 600, h = el.clientHeight || 600;
  let f = {longitude:(b[0][0]+b[1][0])/2, latitude:(b[0][1]+b[1][1])/2, zoom:6};
  try{
    /* 위를 넉넉히 비운다 — 기울여 보면 벽이 **위로 자라** 윗공간을 먹는다 */
    f = new WebMercatorViewport({width:w, height:h})
          .fitBounds(b, {padding:{top:104, bottom:20, left:40, right:40}});
  }catch(e){}
  const base = {longitude:f.longitude, latitude:f.latitude, zoom:f.zoom - 0.30,
                pitch:c.pitch, bearing:0};
  return {...base, bearing: solveBearing(base, c.seoulClock, w, h)};
}

/* 벽 한 장. 수직 폴리곤은 바닥 넓이가 0 이라 deck.gl 이 삼각형으로 못 쪼갠다 —
   **얇은 바닥면을 띄워 올린다.** 잘게 쪼개 놓아서 꼭대기 계단이 안 보인다 */
function wall(id, edges, heightsM, color){
  const data = [];
  for(let i = 0; i < heightsM.length - 1; i++){
    const h = (heightsM[i] + heightsM[i+1]) / 2;
    if(h <= 1) continue;
    data.push({p:[edges.left[i], edges.right[i], edges.right[i+1], edges.left[i+1]], h});
  }
  return new PolygonLayer({
    id, data, extruded:true, filled:true, stroked:false, wireframe:false,
    material:false,                       /* 조명을 끈다 — 세 칸의 색이 같아야 한다 */
    getPolygon:d=>d.p, getElevation:d=>d.h, getFillColor:color,
  });
}

/* 이름을 붙일 역 고르기. 가까이 붙은 역은 하나만 — 16곳이 415km 에 몰려 있다 */
const LABEL_MAX = 4, LABEL_MIN_GAP_KM = 32;
function labelled(rows){
  const out = [];
  for(const r of [...rows].sort((a,b) => b.p95 - a.p95)){
    if(out.length >= LABEL_MAX) break;
    if(r.p95 < D.cases[caseKey].yMaxMin * 0.20) break;
    if(out.some(o => Math.abs(o.offset_km - r.offset_km) < LABEL_MIN_GAP_KM)) continue;
    out.push(r);
  }
  return out;
}

function median(xs){
  const v = [...xs].sort((a,b) => a-b), n = v.length, h = n >> 1;
  return n % 2 ? v[h] : (v[h-1] + v[h]) / 2;   /* 짝수면 가운데 둘 — numpy 와 맞춘다 */
}

function layers(stage, tip){
  const C = D.cases[caseKey], S = C.stages[stage];
  const rows = S.stations;
  const peakRow = rows.reduce((a,b) => b.p95 > a.p95 ? b : a);
  const capped = rows.filter(r => r.cap >= 0.5);
  const crest = D.crest.map((p,i) => [p[0], p[1], hgt(S.heights[i])]);
  const tFrac = C.traffic.heights;
  const tMax = D.ridgeMaxM * D.trafficMaxFrac;

  return [
    ...(D.outline.length ? [new PathLayer({id:'kr', data:D.outline.map(p=>({path:p})),
        getPath:d=>d.path, getColor:[56,63,78,180], widthMinPixels:1, getWidth:1})] : []),
    new PathLayer({id:'road', data:[{path:D.road}], getPath:d=>d.path,
      getColor:[92,102,122,200], widthMinPixels:1.3, getWidth:2}),

    /* 교통량 — 나란히 선 또 하나의 면. 축이 다르다는 것을 크기와 색으로 말한다 */
    ...(tFrac.length
        ? [wall('traf_'+stage, D.trafficWall, tFrac.map(v => v * tMax), [92,150,130,150])]
        : []),

    /* 눈금실 — **간격이 고르지 않은 것이 y축을 휘었다는 표시다** */
    ...D.refMin.filter(m => m <= C.yMaxMin).map(m => new PathLayer({
      id:'ref'+m+stage, data:[{path:D.crest.map(p => [p[0], p[1], hgt(m)])}],
      getPath:d=>d.path, getColor:[74,84,104,140], widthMinPixels:1, getWidth:1})),

    /* 등성이 — 꼭짓점을 이은 선 **아래를 면으로** 채운다 */
    wall('ridge_'+stage, D.ridgeWall, S.heights.map(hgt), [226,118,80,215]),

    /* 꼭대기 선 — 면적그래프의 윤곽선 */
    new PathLayer({id:'crest_'+stage, data:[{path:crest}], getPath:d=>d.path,
      getColor:[250,176,132,255], widthMinPixels:2, getWidth:2}),

    /* 가장 높은 역에 점 하나 — 첨부한 그래프의 "최대 N분" 과 같은 자리 */
    new ScatterplotLayer({id:'pk_'+stage, data:[peakRow],
      getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
      getFillColor:[250,196,160,255], getRadius:4, radiusUnits:'pixels',
      radiusMinPixels:4}),
    new TextLayer({id:'pkt_'+stage, data:[peakRow],
      getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
      getText:d=>'최대 ' + d.p95.toFixed(1) + '분',
      getSize:11.5, getColor:[250,214,188,240], getPixelOffset:[0,-26],
      fontFamily:'"Malgun Gothic",sans-serif', characterSet:'auto',
      getTextAnchor:'middle', getAlignmentBaseline:'bottom'}),

    /* 인내 상한에 닿은 역은 납작한 모자 — 여기서는 더 나쁜 것을 못 센다 */
    ...(capped.length ? [new ColumnLayer({id:'cap_'+stage, data:capped,
        diskResolution:14, radius:4200, extruded:false, material:false,
        getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
        getFillColor:[216,178,74,230]})] : []),

    new TextLayer({id:'lab_'+stage, data:labelled(rows),
      getPosition:d=>[d.lon, d.lat, hgt(d.p95)],
      getText:d=>d.name.replace('휴게소',''),
      getSize:11, getColor:[228,226,221,215], getPixelOffset:[0,-12],
      fontFamily:'"Malgun Gothic",sans-serif', characterSet:'auto',
      getTextAnchor:'middle', getAlignmentBaseline:'bottom'}),

    /* 집는 것은 역 자리에 둔 투명 기둥이 맡는다 — 벽을 집으면 조각 번호만 나온다 */
    new ColumnLayer({id:'hit_'+stage, data:rows, diskResolution:8, radius:5200,
      extruded:true, pickable:true, material:false, opacity:0.001,
      getPosition:d=>[d.lon, d.lat], getElevation:d=>hgt(d.p95),
      getFillColor:[255,255,255,8],
      onHover:info => {
        if(!info.object){ tip.style.display='none'; return; }
        const o = info.object;
        tip.style.display='block';
        tip.style.left = (info.x + 12) + 'px';
        tip.style.top  = (info.y + 12) + 'px';
        tip.innerHTML = '<b>' + o.name + '</b><br/>p95 대기 <b>' + o.p95.toFixed(1)
          + '분</b><br/>' + o.offset_km.toFixed(0) + 'km 지점 · 충전 '
          + Math.round(o.visits) + '대'
          + (o.cap >= 0.5 ? '<br/><span style="color:#d8b24a">인내 상한에 닿음</span>' : '');
      }}),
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
    decks[s.id] = {deck: new DeckGL({
      canvas:'cv_' + s.id, initialViewState:initView(panel), controller:true,
      parameters:{clearColor:[0.075,0.086,0.11,1]},
      layers: layers(s.id, tip),
      onViewStateChange: ({viewState}) => { sync(s.id, viewState); return viewState; },
    }), tip};
  });
}

function render(){
  const C = D.cases[caseKey];
  document.getElementById('caseSub').textContent = C.label + ' · ' + C.sub;
  document.getElementById('axisTop').textContent = C.yMaxMin.toFixed(0) + '분';
  document.getElementById('nSeed').textContent = C.seeds;
  document.getElementById('gam').textContent = D.gamma;
  document.getElementById('bChuseok').setAttribute('aria-pressed', caseKey==='chuseok');
  document.getElementById('bSeollal').setAttribute('aria-pressed', caseKey==='seollal');

  let nCap = 0;
  D.stages.forEach(s => {
    const rows = C.stages[s.id].stations;
    const vals = rows.map(r => r.p95);
    const cap = rows.filter(r => r.cap >= 0.5).length;
    nCap += cap;
    document.getElementById('st_' + s.id).innerHTML =
      '<div class="big">' + Math.max(...vals).toFixed(1)
        + '<span class="unit">분 · 가장 높은 역</span></div>'
      + '<div class="sm">역 평균 ' + (vals.reduce((a,b)=>a+b,0)/vals.length).toFixed(1)
        + '분 · 중앙 ' + median(vals).toFixed(1) + '분'
        + (cap ? ' · 상한에 닿은 역 ' + cap + '곳' : '') + '</div>';
    if(decks[s.id]) decks[s.id].deck.setProps({layers: layers(s.id, decks[s.id].tip)});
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
    ap.add_argument("--seoul-clock", type=float, default=SEOUL_CLOCK,
                    help="부산→서울 을 화면 몇 시 방향에 둘지. **9 가 수평이고 "
                         "거기서 단면이 가장 잘 읽힌다** — 11 로 올리면 높이축과 "
                         "코리도축이 겹쳐 서로 가린다 (모듈 문서의 표)")
    ap.add_argument("--pitch", type=float, default=PITCH_DEG,
                    help="카메라 기울기(°). 올릴수록 벽이 높게 서고 코리도는 짧아진다")
    args = ap.parse_args()

    db = args.db or default_db_path()
    if not db.is_file():
        raise SystemExit(f"\n[중단] DB 가 없다: {db}")

    data = build(args.runs_dir or RUNS_DIR, db, args.seoul_clock, args.pitch)
    html = (HTML.replace("__DECK__", DECK_VERSION)
                .replace("__DATA__", json.dumps(data, ensure_ascii=False,
                                                separators=(",", ":"))))
    out = Path(args.out)
    if not out.is_absolute():
        out = PROJECT_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    print(f"  {out}  ({out.stat().st_size / 1024:.0f} KB)")
    print(f"  보는 각 — 서울 {args.seoul_clock:g}시 · 부산 "
          f"{(args.seoul_clock + 6) % 12:g}시 · pitch {args.pitch:g}°"
          f"   (bearing 은 브라우저가 창 크기에 맞춰 푼다)")
    print(f"  y축 감마 {Y_GAMMA} — 10분이 선형 대비 "
          f"{(10/80) ** Y_GAMMA / (10/80):.2f}배 높게 선다 (추석 축 기준)")
    for c in data["cases"].values():
        print(f"\n  {c['label']} · {c['sub']}  — 축 상단 {c['yMaxMin']:.0f}분 "
              f"· 시드 {c['seeds']}개")
        for stage, title, _ in STAGES:
            rows = c["stages"][stage]["stations"]
            vals = np.array([r["p95"] for r in rows], float)
            cap = sum(1 for r in rows if r["cap"] >= 0.5)
            worst = max(rows, key=lambda r: r["p95"])
            print(f"    {title:<10} 가장 높은 역 {vals.max():6.1f}분 ({worst['name']}) "
                  f"· 역 평균 {vals.mean():5.1f}분 · 중앙 {np.median(vals):5.1f}분"
                  + (f" · 상한에 닿은 역 {cap}곳" if cap else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
