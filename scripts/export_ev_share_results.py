"""EV 보급률별 결과를 **데이터 파일로** 내보낸다 (표를 사람이 옮겨 적지 않는다).

    python scripts/export_ev_share_results.py

`scripts/ev_share_stages.py` (평균) 와 `scripts/worst_case_tails.py` (꼬리) 는
사람이 읽는 표를 찍는다. 그 표를 문서로 옮겨 적으면 **옮겨 적는 순간 원본과 갈라진다**
— 실제로 §8-3 문서의 축 높이 표가 그렇게 틀어져 있었다. 그래서 여기서는 같은 두
스크립트의 **계산을 그대로 불러다** CSV 로 내보낸다. 숫자를 다시 정의하지 않는다.

내보내는 것 (`docs/results/ev_share/`):

    ev_share_results.csv   보급률 × 단계 한 줄씩 — 평균과 꼬리를 **한 표에**
    ev_share_steps.csv     사다리 한 칸씩의 짝지은 비교 (평균 · 꼬리 두 잣대)
    ev_share_meta.json     단계·지표의 정의, 무대 설정, ⚠ 읽을 때 조심할 것

## 왜 CSV 를 두 개로 나누나

`results` 는 **상태**(보급률 × 단계가 어땠나)이고 `steps` 는 **차이**(한 칸 올리면
얼마나 나아지나)다. 차이는 **짝지은 시드로만** 말할 수 있어서 (같은 시드끼리 빼야
한다) 평균끼리 뺀 값과 다르다 — 한 표에 섞으면 CI 가 어느 쪽 것인지 모른다.

## ⚠ 줄을 건너 비교하면 안 된다

보급률이 다르면 **바닥(MNL)도 다르다.** 개선율은 `improve_vs_mnl_pct` 처럼 **같은
줄의 바닥 대비**로만 적혀 있다. 절대값(`total_cost_h`)을 보급률 사이에 견주는 것은
"차가 늘어서 비용이 늘었다" 를 다시 말하는 것뿐이다.

## ⚠ 이탈 대수는 두 곳에서 나온다

사다리 CSV 의 `n_escaped` 와 이벤트 parquet 의 이탈 행 수다. 같아야 하므로 **맞는지
보고 다르면 멈춘다** — 다르면 둘 중 하나가 다른 run 을 읽고 있다는 뜻이다.
"""

from __future__ import annotations

import json
from datetime import datetime

import ev_share_stages as avg
import numpy as np
import pandas as pd
import worst_case_tails as tail
from _bootstrap import ROOT  # noqa: F401

#: 바닥 디렉터리로 두 스크립트의 줄을 맞춘다. 라벨은 서로 다르게 적혀 있어서
#: (`3.7% (현재 수준)` vs `3.7% (실측 비율)`) 라벨로 맞추면 조용히 어긋난다
EV_SHARE = {
    "chuseok_ev037_floor": 0.037,
    "chuseok_ev05_floor": 0.05,
    "chuseok_ev10_floor": 0.10,
    "chuseok_congested_floor/theta0p05_w1p0": 0.15,
}

OUT = ROOT / "docs/results/ev_share"

#: 사다리에서 재는 칸. `S0→S4` 는 "최적화 몫", `MNL→S0` 는 "안내 몫" 이다
STEPS = (("MNL", "S0"), ("S0", "S2"), ("S2", "S4"), ("S0", "S4"), ("MNL", "S4"))


def _ci(x: np.ndarray) -> tuple[float, float, float]:
    return avg.paired_ci(x)


def ladder_rows() -> dict[tuple[float, str], dict]:
    """사다리 CSV 에서 보급률 × 단계의 총비용·이탈·대기·병목. 시드별 값도 들고 온다."""

    out: dict[tuple[float, str], dict] = {}
    for _label, ladder, floor in avg.SHARES:
        ev = EV_SHARE[floor]
        path = ROOT / "runs/sweeps" / ladder
        if not path.is_file():
            raise FileNotFoundError(f"사다리 CSV 가 없다: {path}\n먼저 run 을 돌릴 것")
        table, base = pd.read_csv(path), avg.floor_cells(floor)
        seeds = sorted(set(table.seed) & set(base.index))
        out[(ev, "MNL")] = {
            "total_h": base.loc[seeds, "total_h"].to_numpy(float), "seeds": seeds,
        }
        for stage in avg.STAGES:
            g = table[table.stage == stage].set_index("seed")
            if g.empty:
                continue
            s = [x for x in seeds if x in g.index]
            out[(ev, stage)] = {
                "total_h": g.loc[s, "total_h"].to_numpy(float),
                "n_escaped": g.loc[s, "n_escaped"].to_numpy(float),
                "wait_mean_min": g.loc[s, "wait_mean_min"].to_numpy(float),
                "bottleneck_slots": g.loc[s, "bottleneck_slots"].to_numpy(float),
                "seeds": s,
            }
    return out


def tail_rows() -> dict[tuple[float, str], dict[str, np.ndarray]]:
    """이벤트 parquet 에서 보급률 × 단계의 꼬리 지표. 시드별 값."""

    return {(EV_SHARE[floor], stage): m
            for _label, tag, floor in tail.SHARES
            for stage, m in tail.collect(tag, floor).items()}


def check_escapes(lad: dict, tai: dict) -> None:
    """⚠ 이탈 대수가 두 곳에서 같은지. 다르면 서로 다른 run 을 읽고 있다."""

    for key, row in lad.items():
        if "n_escaped" not in row or key not in tai:
            continue
        a, b = row["n_escaped"].mean(), tai[key]["n_escaped"].mean()
        if abs(a - b) > 0.05:
            raise ValueError(
                f"{key}: 이탈 대수가 다르다 — 사다리 CSV {a:.2f}대 vs 이벤트 {b:.2f}대. "
                "둘이 다른 run 을 읽고 있다"
            )


def results_table(lad: dict, tai: dict) -> pd.DataFrame:
    rows = []
    for ev in sorted(set(EV_SHARE.values())):
        base = lad[(ev, "MNL")]["total_h"]
        for stage in tail.STAGES:
            lr, tr = lad.get((ev, stage), {}), tai[(ev, stage)]
            cost = lr.get("total_h")
            imp = (float("nan"),) * 3
            if cost is not None and stage != "MNL":
                imp = _ci(100.0 * (1.0 - cost / base))
            rows.append({
                "ev_share": ev,
                "stage": stage,
                "n_seeds": len(tr["over15"]),
                "total_cost_h": None if cost is None else round(float(cost.mean()), 2),
                "improve_vs_mnl_pct": None if stage == "MNL" else round(imp[0], 3),
                "improve_ci_lo_pct": None if stage == "MNL" else round(imp[1], 3),
                "improve_ci_hi_pct": None if stage == "MNL" else round(imp[2], 3),
                "n_escaped_cars": round(float(tr["n_escaped"].mean()), 2),
                "wait_mean_min": (None if "wait_mean_min" not in lr
                                  else round(float(lr["wait_mean_min"].mean()), 3)),
                "bottleneck_slots": (None if "bottleneck_slots" not in lr
                                     else round(float(lr["bottleneck_slots"].mean()), 2)),
                "over15_cars": round(float(tr["over15"].mean()), 2),
                "over30_cars": round(float(tr["over30"].mean()), 2),
                "over60_cars": round(float(tr["over60"].mean()), 2),
                "penalty_p95_min": round(float(tr["p95"].mean()), 2),
                "worst_station_p95_min": round(float(tr["worst_station"].mean()), 2),
                "stations_p95_over30": round(float(tr["n_bad_stations"].mean()), 2),
                "n_cars_charged": int(tr["n_cars"][0]),
                "n_stations": int(tr["n_stations"][0]),
            })
    return pd.DataFrame(rows)


def steps_table(lad: dict, tai: dict) -> pd.DataFrame:
    """한 칸 올리면 얼마나 나아지나 — **짝지은 시드로** 잰다 (평균끼리 뺀 값이 아니다)."""

    rows = []
    for ev in sorted(set(EV_SHARE.values())):
        base = float(lad[(ev, "MNL")]["total_h"].mean())
        for lo, hi in STEPS:
            if (ev, lo) not in lad or (ev, hi) not in lad:
                continue
            pairs = (
                ("mean_cost_h", lad[(ev, lo)]["total_h"] - lad[(ev, hi)]["total_h"]),
                ("tail_over15_cars", tai[(ev, lo)]["over15"] - tai[(ev, hi)]["over15"]),
            )
            for scale, d in pairs:
                mean, low, high = _ci(d)
                rows.append({
                    "ev_share": ev,
                    "step": f"{lo}->{hi}",
                    "scale": scale,
                    "gain_mean": round(mean, 3),
                    "gain_ci_lo": round(low, 3),
                    "gain_ci_hi": round(high, 3),
                    "seeds_better": int((d > 0).sum()),
                    "n_seeds": int(len(d)),
                    # 구간이 0 을 포함하면 **가를 수 없다** — 방향만 보고 말하면 안 된다
                    "separable": bool(low > 0 or high < 0),
                    # 평균 잣대일 때만: 바닥 대비 몇 %p 인가 (안내 몫 · 최적화 몫)
                    "pct_of_mnl_base": (round(100.0 * mean / base, 3)
                                        if scale == "mean_cost_h" and base else None),
                })
    return pd.DataFrame(rows)


def meta(results: pd.DataFrame) -> dict:
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "stage_setup": {
            "scenario": "추석 2026-09-25 상행 혼잡",
            "config": "config/scenario_chuseok_up_congested.yaml",
            "seeds": list(tail.SEEDS),
            "floor": "각 보급률의 MNL (theta=0.05, wait_weight=1.0, ASC 없음)",
            "floor_meaning": "엔진이 아예 없는 평상시",
            "ev_share_note": "같은 세계에서 --ev-share 만 바꿔 돌렸다 (#123 꼬리표)",
            "observed_ev_share": 0.037,
            "observed_ev_share_source": (
                "#167 환경부 충전이력을 전 운영사로 환산 (상행 원장 44기 / DB 129기). "
                "평시 686건/일 -> 약 2,012건/일, 연휴 피크 930건/일 -> 약 2,727건/일. "
                "모델이 EV 10% 에서 7,436건/일이므로 약 2.7%(평시) ~ 3.7%(연휴 피크)"
            ),
        },
        "stages": {
            "MNL": "엔진 없음. 운전자가 각자 고른다 (바닥)",
            "S0": "화면만 보여 준다 — 지금 어디가 비었는지 안내",
            "S2": "예보를 보고 안내한다",
            "S4": "경로 중 재질의 + 재배정까지 한다 (사다리 꼭대기)",
        },
        "columns": {
            "ev_share": "EV 보급률 (0.037 = 3.7%)",
            "total_cost_h": "총 사회비용, 시간. 체류 + 이탈 비용 + 포기 전 대기 (runner.social_cost_h)",
            "improve_vs_mnl_pct": "**같은 줄의** MNL 바닥 대비 감소율 %. 짝지은 시드 평균",
            "improve_ci_lo_pct / improve_ci_hi_pct": "위의 95% CI",
            "n_escaped_cars": "이탈한 차 대수 (10시드 평균)",
            "wait_mean_min": "대기 평균, 분",
            "bottleneck_slots": "병목 칸 수. ⚠ **그 단계 기준**이지 바닥 기준이 아니다",
            "over15_cars / over30_cars / over60_cars": (
                "그만큼 넘게 기다린 차 대수. 피해(분) = 충전 마친 차는 wait_min 합, "
                "이탈한 차는 escape_cost_min + waited_min. **충전 시간은 빼고 센다** "
                "(에너지가 정해져 있어 엔진이 못 줄인다)"
            ),
            "penalty_p95_min": "위 피해(분) 의 p95",
            "worst_station_p95_min": "역별 p95 대기 중 최댓값, 분",
            "stations_p95_over30": "p95 대기가 30분을 넘는 휴게소 수",
            "gain_mean / gain_ci_lo / gain_ci_hi": (
                "한 칸 올려서 줄어든 양 (양수 = 윗칸이 낫다). **짝지은 시드**로 잰다"
            ),
            "separable": "95% CI 가 0 을 안 품는가. false 면 **가를 수 없다**",
            "pct_of_mnl_base": "평균 잣대일 때, 그 칸이 바닥의 몇 %p 인가",
        },
        "caveats": [
            {
                "id": "no_road_congestion",
                "text": (
                    "도로 정체는 이 무대에 없다. travel_time: fixed 이고 "
                    "(CTM 이 추석 정체 재현 실패 — #160 저속 821칸 중 적중 1칸, Recall 0.0012) "
                    "cruise_speed_kmh 80.0 고정이며, 사회비용 3항에 **주행 지체가 아예 없다**. "
                    "여기 혼잡은 휴게소 충전 대기뿐이다"
                ),
                "do_not_say": "추석 정체를 재현했다",
            },
            {
                "id": "bottleneck_is_per_stage",
                "text": (
                    "bottleneck_slots 가 0 인 것을 '저보급에는 병목이 없다' 로 읽으면 틀린다. "
                    "S0 는 이미 화면으로 흩어 놓은 상태다 — 같은 EV 10% 의 MNL 바닥에는 "
                    "over15_cars 가 269.4대 있다. 저보급의 병목은 **안내만으로 대부분 풀린다**"
                ),
            },
            {
                "id": "mean_vs_tail_disagree",
                "text": (
                    "EV 10% 에서 평균으로는 S2 가 낫고 (848.0h vs 851.5h) 꼬리로는 S4 가 낫다 "
                    "(4.2대 vs 3.4대, separable=true, 6/10 시드). **어느 쪽으로 고를지는 "
                    "목적함수가 아니라 우리가 정한다** — 그래서 둘 다 들어 있다"
                ),
                "do_not_say": "단계가 올라갈수록 좋아진다",
            },
            {
                "id": "rows_are_not_comparable",
                "text": (
                    "보급률이 다르면 바닥도 다르다. total_cost_h 를 줄 사이에 견주면 "
                    "'차가 늘어서 비용이 늘었다' 를 다시 말하는 것뿐이다. "
                    "줄을 건널 때는 improve_vs_mnl_pct 로만 본다"
                ),
            },
            {
                "id": "future_scenarios",
                "text": (
                    "실측 비율은 3.7% 다. 5 · 10 · 15% 는 보급 확대 가정이고 "
                    "**언제 오는지는 보급 정책의 문제라 모형 밖**이다"
                ),
            },
            {
                "id": "s0_turns_waiting_into_quitting",
                "text": (
                    "저보급에서 S0 의 over60_cars 와 n_escaped_cars 가 **정확히 같다** "
                    "(3.7% 5.8=5.8 · 5% 9.3=9.3 · 10% 15.5=15.5) — S0 의 꼬리는 전부 이탈이다. "
                    "모두가 같은 화면을 보고 같은 휴게소로 몰린 결과이고, 예보를 쓰는 S2 가 고친다"
                ),
            },
        ],
        "provenance": {
            "computed_by": [
                "scripts/ev_share_stages.py (평균)",
                "scripts/worst_case_tails.py (꼬리)",
            ],
            "exported_by": "scripts/export_ev_share_results.py",
            "narrative": "docs/ev_share_engine_value.txt (§8-3, 알게 된 과정의 기록)",
            "regenerate": "python scripts/export_ev_share_results.py",
            "needs_runs": (
                "runs/ 는 git 에 안 올라간다. run 이 없으면 먼저 "
                "run_mnl_world.py --floor-only --ev-share ... 와 "
                "run_chuseok_ladder.py --ev-share ... 를 보급률마다 돌린다"
            ),
            "rows": int(len(results)),
        },
    }


def main() -> int:
    lad, tai = ladder_rows(), tail_rows()
    check_escapes(lad, tai)

    OUT.mkdir(parents=True, exist_ok=True)
    results, steps = results_table(lad, tai), steps_table(lad, tai)
    results.to_csv(OUT / "ev_share_results.csv", index=False, encoding="utf-8-sig")
    steps.to_csv(OUT / "ev_share_steps.csv", index=False, encoding="utf-8-sig")
    (OUT / "ev_share_meta.json").write_text(
        json.dumps(meta(results), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"{OUT}")
    print(f"  ev_share_results.csv   {len(results)}행 × {len(results.columns)}열"
          f"   (보급률 {results.ev_share.nunique()} × 단계 {results.stage.nunique()})")
    print(f"  ev_share_steps.csv     {len(steps)}행 × {len(steps.columns)}열"
          f"   (못 가르는 칸 {int((~steps.separable).sum())}개)")
    print("  ev_share_meta.json     단계·지표 정의 + ⚠ 읽을 때 조심할 것 "
          f"{len(meta(results)['caveats'])}개")
    print()
    print("⚠ 이탈 대수를 사다리 CSV 와 이벤트 parquet 양쪽에서 재서 맞는지 보았다 (통과)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
