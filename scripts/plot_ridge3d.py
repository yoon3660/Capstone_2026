"""휴게소 대기시간 등지느러미 — 엔진 끈 것(MNL) · 2단계 · 4단계를 나란히, 하루를 재생.

    python scripts/plot_ridge3d.py
    python scripts/plot_ridge3d.py --seoul-clock 11 --pitch 70

`plot_map3d.py` 의 바닥(#88 한국 외곽선 · 코리도 중심선)을 그대로 쓰고, 그 위에
**면적그래프를 세워 놓는다.** 가로축은 코리도 415km, 세로축은 대기시간. 쏠림이
있으면 한두 곳만 치솟고, 잘 퍼지면 등성이가 낮고 고르다.

## 재생 — 하루가 흐르면 등성이가 꿈틀거린다

30분마다 한 칸씩, 그 시각 **앞뒤 45분 안에 도착한 차들의 p95 대기**를 역마다 잡는다.
새벽에는 납작하다가 한낮에 한두 곳이 치솟고 저녁에 풀리는 것이 보인다. 세 칸이 같은
시계를 쓰므로 **같은 시각끼리** 견준다.

    ⚠ 프레임 값은 **시드 10개를 모아** 잡는다. 창(90분) 안에 역 하나당 차가 몇 대
      안 되어 시드마다 따로 p95 를 잡으면 튄다. 하루 전체 값(정지 화면)은 반대로
      **시드마다 잡고 평균**한다 — 거기서는 시드 하나의 사고를 섞으면 안 된다.
      창 안에 차가 3대 미만이면 0 으로 둔다. p95 가 뜻을 갖지 못한다.

### 속도 — **균등해지는 구간에서 느려진다**

한 칸 460ms 로 간다 (하루 약 25초). 170ms 는 2단계와 4단계를 견줄 틈이 없었다
(2026-11-28). 그 중 **세 엔진이 가장 잘 갈리는 구간만 3배** 느리게 지나간다 —
어느 구간인지는 `slow_window()` 가 **재서** 고른다. 재생줄 아래 띠가 그 구간이고,
"느리게" 를 누르면 전체가 한 번 더 반으로 느려진다.

    추석  14:00~16:30  꼭대기 MNL 72.9→72.8 · S4 52.8→35.2   몸통 29.5→17.8 vs 7.8→3.1
    설    10:30~13:00  꼭대기 MNL 117.2→118.8 · S4 63.3→103.9  몸통 32.0→57.7 vs 13.2→19.8

### ★ 칸과 칸 **사이를 잇는다** — 느리게 할수록 더 끊겨 보였다 (2026-12-03)

칸을 `setTimeout` 으로 460ms 마다 툭 갈아끼웠다. 그래서 **느리게 할수록 나빠졌다** —
칸 수는 그대로인데 한 칸이 길어지니 계단이 더 커지기 때문이다. 얼마나 큰 계단인지
재 보면:

    한 칸 사이 역 하나가 뛰는 폭 (역 × 칸 × 세 엔진 전부에서 가장 큰 것)
      추석  22.1분  (MNL · 12번 칸)   축상단 80분의  28%
      설    32.5분  (MNL · 15번 칸)   축상단 120분의 27%

**축 높이의 4분의 1 이 한 프레임에 꽂혔다.** 평균으로 봐도 칸마다 1.17분(추석) ·
3.28분(설) 씩 뛴다.

이제 `sub`(이 칸 안에서 어디쯤인가, 0~1)를 두고 `values()` 가 이 칸과 다음 칸을
그만큼 섞는다. `setTimeout` 대신 **프레임마다 도는 시계**(`requestAnimationFrame`)로
바꿨고, 칸이 바뀔 때만 글자판까지 고치고(`render`) 그 사이에는 벽만 다시 그린다
(`paint`). 재서 확인한 것 — 가장 느린 경우(균등해지는 구간 + "느리게", 한 칸 2,760ms)
에서 **한 프레임이 뛰는 폭이 0.004분**이고 500프레임에 걸쳐 109개의 서로 다른 높이가
나온다. 146fps · 프레임 간격 p95 9ms.

⚠ **하루의 끝(`to`)에서는 안 잇는다.** 다음 칸이 처음(`from`)이라 이으면 23:30 에서
  00:00 으로 하루가 되감기는 것이 화면에 보인다.

⚠ **고르는 값과 그리는 값을 나눴다.** 최대 역·이름표·모자를 보간된 값으로 고르면
  칸 안에서 순위가 뒤집히며 깜빡인다. 고르는 건 `pick()`(칸의 값), 그리는 건
  `values()`(보간된 값)다. 글자판 숫자도 `pick()` 으로 적는다 — 보간된 값으로 적으면
  숫자가 떨린다.

⚠ **안 움직이는 것의 `data` 는 한 번만 만든다** (`fixed()`). 초당 60번 다시 그리게
  됐는데 전국 외곽선 배열을 그때마다 새로 만들면 deck 이 그걸 매번 GPU 에 올린다.
  명절을 바꿀 때만(축상단이 달라져 눈금실 높이가 바뀐다) 다시 만든다.

## 높이는 **역별 p95 대기**다

    왜 평균이 아닌가   역 하나의 평균은 한산한 새벽이 섞여 꼭짓점을 깎는다
    왜 최댓값이 아닌가 **설은 인내 상한 120분에 포화된다** — 역 여러 곳의 최댓값이
                       똑같이 120에 붙어 세 엔진의 꼭대기가 구분이 안 된다
    왜 p95 인가        "늦게 도착한 운전자가 실제로 겪는 값" 이고, config 가
                       *"평균보다 P95·최악 휴게소로 말하는 게 낫다"* 고 적어 둔 기준이다

휴게소 16곳 사이는 **선형보간**한다 — 꼭짓점을 이은 선 아래를 면으로 채우는 것이라,
보간한 자리에 측정값이 있는 척하지 않는다. 양 끝은 0 으로 내려 닫는다 (거기엔 역이
없다).

## ⚠ y축은 **구간마다 기울기가 다르다** — 눈금 간격을 보면 보인다

감마 한 개로 휘던 것(0.68)을 **꺾은선**으로 바꿨다 — *"1부터 10까지는 한 칸씩 상승하는데
10부터 20까지는 한번에 두 칸씩 올라가게"* (2026-11-28). 축상단 대비 비율로 적으면:

    분 / 축상단      0  →  1/16  →  3/16  →   1
    높이 / 축상단    0  →  0.07  →  0.35  → 1.00
    그 구간의 기울기    1.12     2.24     0.80

**두 번째 구간이 바로 앞 구간의 정확히 2배**다 — 말 그대로 "한 칸씩" 에서 "두 칸씩"
이다. 거기가 세 엔진의 몸통이 갈리는 띠다 (추석 축 80분에서는 5~15분, 설 축 120분
에서는 7.5~22.5분). 마지막 꺾임이 (1, 1) 이라 **축상단을 넘어 화면 밖으로 나가는 벽이
없다**.

    ⚠ **꼭대기를 누르면 안 된다.** 처음에 꼭대기 구간 기울기를 0.32 까지 떨어뜨렸더니
      50~75분이 전부 축의 88~95% 에 뭉쳐 **MNL 72.9분과 S4 52.8분의 높이가 거의 같아
      보였다**. 쏠림을 드러내려던 왜곡이 비교 자체를 지웠다. 셋째 구간부터는 곧게 간다.

10분은 선형에서 축의 12%인데 여기서는 **21%** 다 — *"10분만 기다려도 멀리서 보이게"*
라는 조건을 지킨다. 대신 **높이의 비가 시간의 비가 아니다**: 두 배 높다고 두 배
기다리는 게 아니다. 10·30·60·90분 눈금실을 깔아 두었으니 **간격이 고르지 않은 것**이
곧 그 표시다.

## ⚠ y축 상단은 **명절마다 다르다**

    추석 (EV 15% · 22.18°C)   축 상단  80분    역별 p95 최대 69.4분
    설   (EV 10% · −5.0°C)    축 상단 120분    역별 p95 최대 117.8분

설이 추석보다 EV 가 적은데도 더 막힌다 — −5°C 에서 `cold_factor` 0.610 이라 충전이
1.64배 느리기 때문이다. 같은 축에 놓으면 추석 등성이가 눌려 안 보여서 갈랐다.
**그래서 두 명절의 높이를 서로 견주면 안 된다.** 화면에 축 상단을 박아 둔다.

설에서 인내 상한(120분)에 닿은 역은 꼭짓점에 **납작한 모자**를 씌운다 — 거기서는
"얼마나 더 나쁜지" 를 이 그림이 말하지 못한다는 표시다.

## 보는 각 — 서울 9.5시 · 부산 3.5시

⚠ **시계방향과 읽히는 정도는 맞바꾸는 관계다.** 벽의 높이는 언제나 화면 위쪽으로
투영된다. 코리도를 11시(수직에서 30°)에 두면 높이축과 코리도축이 겹쳐 단면이 서로
가린다. 9시(수평)에 가까울수록 면적그래프로 읽힌다. 1100×900 칸에서 다시 잰 값:

    시계   bearing  코리도 길이   축 높이   부산끝 / 서울끝
    9시     53.7°     610 px     209 px   211 / 204   **1.03배** — 거의 고르다
    9.5시   25.5°     565 px     210 px   198 / 219   1.11배   ← 지금
    10시     4.4°     476 px     211 px   190 / 229   1.21배
    11시   339.6°     356 px     210 px   184 / 236   1.28배

★ 옛 표가 **축 높이가 시계마다 다르다고 적어 놓았는데 (237·249·256px) 틀렸다.**
가운데에서 재면 어느 시계에서나 209~211px 로 같다. 시계가 바꾸는 것은 높이가
아니라 **코리도 길이**와, 아래의 **끝과 끝의 차이**다.

⚠ **같은 값이 어디 있느냐에 따라 다른 높이로 그려진다.** 원근이라 카메라에 가까운
쪽이 커 보인다 — 10시에서는 부산끝 역이 서울끝 역보다 **21% 높게** 그려진다.
역별 높이를 견주라고 만든 그림에서 이건 그냥 두면 안 되는 치우침이다. 9.5시로
내리면 11%, 9시면 3% 다. **눈금실이 그 보정이 아니다** — 눈금실도 같이 기운다.

`bearing` 은 **브라우저가 수치로 푼다** — pitch 가 있으면 해석식이 안 맞는다
(bearing 353.7°·pitch 54° 로 11시를 노렸더니 실제로는 10.5시에 놓였다).

## 여는 카메라 — **지도부터 보이고 그 다음 눕는다**

처음부터 기울여 두면 "여기가 어디인가" 를 말하기 전에 그래프가 되어 버린다. 그래서
열면 **위에서 북쪽을 위로 둔 전국 지도**를 1.4초 들고 있다가, 3.0초에 걸쳐
**왼쪽 아래로 돌면서 눕는다.** 전국을 담을 때 pitch 0 · bearing 0 을 쓰는 건
`plot_map3d.camera()` 의 선택을 그대로 따른 것이다 — 코리도에 맞춘 베어링으로
돌리면 우리나라가 기울어져서 오히려 안 읽힌다.

    0.0 ~ 1.4초   pitch 0 · bearing 0 · 전국 bbox       지도를 읽는다
    1.4 ~ 4.4초   pitch 0→60 · bearing 0→25.5 · 코리도  왼쪽 아래로 돌며 눕는다

⚠ **처음 그리는 한 장이 곧 첫 화면이다.** `initialViewState` 에 마지막 자리를 주면
브라우저가 옆면을 한 장 그린 뒤에야 지도로 밀게 되고, 그 한 장이 사람이 보는 첫
화면이 된다 — 여는 카메라가 **있는 척만 한다.** 처음 낸 두 판이 그랬다. 처음 열 때는
`initialViewState` 자체를 전국 지도로 준다 (`opening`). 재니 세 칸의 첫 그림이 모두
pitch 0 이고 (206·291·371ms) 첫 픽셀이 388ms 다 — **지도가 먼저 있고 그 다음 픽셀이다.**

⚠ **시계도 첫 픽셀에서 시작한다.** 스크립트가 실행되는 순간부터 세면 WebGL 을
올리고 글자판을 굽는 동안 시계만 돈다 — 스크립트 97ms · 첫 픽셀 416ms 로 0.32초를
먼저 까먹었다. 세 칸의 `onAfterRender` 가 한 번씩 들어온 뒤에야 건다 (고치고 재니
시작 399ms · 첫 픽셀 400ms).

★★ **창이 한 번 바뀌는 것만으로 여는 카메라가 통째로 죽었다** (2026-12-02 "그냥
고정된 각도에서 시작해서 끝나"). 로그를 심어 재니 길이 두 개였고, **둘 다 로드 직후
딱 한 번의 `resize` 로 열린다** — 창을 최대화하거나, 글꼴이 앉으면서 세로줄이
생기거나, 숨어 있던 탭이 보이게 되는 것으로 충분하다:

    428ms  flyIntro                     여는 카메라 걸림
    556ms  resize                       창이 한 번 바뀌었다
    559ms  onViewStateChange pitch=0  → cancelIntro (**살아 있던 것을 죽였다**)
    808ms  buildPanels opening=false  → initialViewState 가 마지막 자리
    862ms  onViewStateChange pitch=60   **기울어지는 중간 프레임 0장**

① `onViewStateChange` 는 사람이 끌 때만 들어오는 게 아니다. **deck 이 캔버스 크기를
   다시 잴 때도** 들어온다. 거기서 바로 놓아 주었으니 사람이 손도 대지 않았는데
   놓아 버렸다. 이제 `interactionState` 의 `isDragging·isPanning·isZooming·isRotating`
   중 하나가 켜져 있을 때만 놓아 준다. 여는 카메라가 밀고 있는 중이면 그 시야는
   **버린다** — 안 그러면 pitch 0 짜리 묵은 시야가 다른 칸으로 번진다
② `buildPanels` 가 끝에서 `opening = false` 로 내렸다. **다시 만드는 길도 같은
   함수를 지난다**는 걸 못 봤다. `opening` 은 이제 **끝까지 내려앉았을 때**(`flyIntro`
   의 마지막 프레임)와 **사람이 손을 댔을 때**(`releaseIntro`)만 내린다. 아직 못
   보여 줬으면 다시 만들 때 **다시 건다** — 창을 바꿔도 지도부터 다시 시작한다

  ⚠ 그래서 **"창을 바꾸면 보던 옆면에서 다시 시작한다" 는 여는 카메라가 끝난
    뒤부터다.** 끝나기 전의 resize 는 여는 카메라를 처음부터 다시 돌린다 (못 본
    사람에게 보여 주는 쪽이 먼저다). 끝난 뒤에 되돌리면 사람이 하던 것을 뺏는다.

  ★ 재현하는 법 — 열고 **0.5초쯤에 창 크기를 한 번 바꾼다.** 고치기 전에는 기울기가
    0 → 60 으로 **한 프레임에 튀고**(중간 프레임 0장), 고친 뒤에는 중간 프레임이
    200장 넘게 나온다. 눈으로 보면 "전환이 아예 없다" 와 똑같이 보이므로 **프레임
    수로 재야 한다.**

★ **처음엔 돌 것이 없어서 카메라가 안 움직여 보였다.** 서울 10시로 풀면 bearing 이
4.6° 라, 여는 카메라가 "지도가 그 자리에서 눕기만" 했다 (2026-12-01 "카메라가 왼쪽
아래로 이동하면서"). 9.5시로 내려 **26° 짜리 선회**를 만들었다 — 위 표가 말하듯
축 높이는 어느 시계에서나 같으니 **왼쪽으로 가는 것은 공짜**다.

돌기는 눕기와 **같은 곡선**에 둔다. 둘 다 "카메라가 머리 위를 떠나는 것" 이라서
따로 놀면 어색하다. 그래서 다가가는 동안 지도는 **북쪽을 위로 둔 채 평평하다가**,
눕기 시작할 때 같이 돌아간다.

⚠ 이걸 넣다가 `PITCH_DEG` 가 **62 였는데 화면은 60 이었던 것**을 찾았다. deck 의
`MapController` 가 60 에서 자르는데, `setProps` 로 직접 밀면 안 잘린다 — 그래서
여는 카메라가 끝난 직후만 62 고, 한 번 끌거나 창을 바꾸면 60 으로 돌아갔다.
60 으로 적어 **경로마다 다르던 2°** 를 없앴다 (위 표의 측정값은 그대로다 —
그때도 화면은 60 이었다).

**눕기와 돌기만 18% 늦게 시작한다** (`INTRO_TILT_LAG`) — 옮겨 앉는 동안 지도를 더
오래 평평하게 들고 있으려는 것이다. 중간쯤(t=0.6) 에서 중심은 65% 왔는데 기울기는
32° · bearing 은 13.6° (둘 다 53%) 다.

⚠ **줌은 거의 안 움직인다.** 1500×950 에서 여는 자리 6.283 · 마지막 자리 6.289 다 —
전국을 담은 틀과 코리도+30% 틀이 넓은 칸에서는 비슷하게 맞기 때문이다. 좁고 긴
칸에서는 오히려 조금 **물러난다** (5.81 → 5.55): 누우면 벽이 위로 자라 자리가
더 필요하다. 그러니 이 움직임은 **돌기와 눕기**이지 "다가가기" 가 아니다. 등지느러미가 솟아오르는 건 공짜로 따라온다: 위에서 보면 벽은 바닥
넓이밖에 없어 **안 보인다**.

deck 의 `transitionDuration` 을 안 쓴다. 그건 한 자리로 가는 보간이라 **기울기만
늦추지 못하고**, 세 칸을 같은 프레임에 맞춰 밀어 줄 수도 없다. 끌거나 굴리면 여는
카메라가 **그 자리에서 손을 뗀다** — 안 그러면 사람과 싸운다. `↑ 지도부터` 로 다시 본다.

## 교통량 벽은 **뺐다** (2026-12-02)

통과 교통량을 반대편에 나란히 선 또 하나의 면으로 두었었다. 뺀 이유는 **읽히지
않는데 자리를 먹기 때문**이다: 대기시간과 단위가 달라 축을 공유할 수 없으니 "모양만
보는 맥락" 이라고 적어 두고 세웠는데, 그러면 보는 사람이 두 면의 높이를 견주지
않는다고 믿을 근거가 없다. 게다가 이 그림이 답하는 질문은 **"엔진 세 칸이 어떻게
다른가"** 이고, 교통량은 세 칸에서 **똑같다** — 비교에 쓰이지 않는 면이 화면의
3분의 1을 가져갔다. 교통량은 `scripts/check_traffic.py` 의 자기 그림에 있다.

함께 지운 것: `TRAFFIC_SEP_M` · `TRAFFIC_MAX_FRAC` · `traffic()` · `shifted_path()`
(42km 를 평행이동하려고 만든 것이라 교통량 벽 말고 쓰는 데가 없다) · `wall_edges`
의 `rigid` 인자 · 입력 `through.csv` · `volume.csv`.

## 설계 규칙 (`plot_map3d.py` 와 같다)

- **뷰어는 엔진을 모른다.** `evdt.engine` 을 임포트하지 않는다 (#87)
- **빌드 단계를 만들지 않는다.** deck.gl 을 CDN 으로 쓰고 데이터를 HTML 에 박는다
- 세 칸은 **같은 시야와 같은 시계**를 쓴다. 안 그러면 비교가 아니다
- 벽은 **얇은 바닥면을 띄워 올린 것**이다. 수직 폴리곤은 바닥 넓이가 0 이라
  deck.gl 이 삼각형으로 못 쪼갠다
- 보간은 **브라우저가 한다.** 역 16개 값만 보내면 되는데 208칸을 프레임마다 보내면
  파일이 10배가 된다
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime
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
    },
    "seollal": {
        "label": "설 2026 상행",
        "sub": "EV 10% · −5.0°C",
        "floor": "seollal_up_adoption_v4/floor_theta0p05_w1p0",
        "run": "seollal_2026_up_adoption__{stage}__p100__s{seed:04d}",
        "corridor": "gyeongbu_up",
        "y_max_min": 120.0,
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

#: y축 꺾은선. (분/축상단, 높이/축상단) 을 잇는다. **구간마다 기울기가 다르다** —
#: 두 번째 구간(세 엔진이 갈리는 띠)이 가장 급하고 꼭대기가 가장 완만하다. 모듈 문서 참고.
#: 마지막이 (1, 1) 이라야 **축상단을 넘는 벽이 없다** (화면 밖으로 안 나간다)
Y_STOPS = (
    (0.0000, 0.00),
    (0.0625, 0.07),   # 기울기 1.12
    (0.1875, 0.35),   # 기울기 2.24  ★ 바로 앞 구간의 **정확히 2배**
    (1.0000, 1.00),   # 기울기 0.80  — 여기서부터는 **곧게** 간다
)

#: 벽을 몇 km 마다 쪼개나. 잘게 쪼갤수록 꼭대기 계단이 안 보인다 (415km / 2km = 208칸)
SAMPLE_KM = 2.0

#: 벽 두께의 절반(m). 바닥 넓이가 있어야 deck.gl 이 삼각형으로 쪼갠다
WALL_HALF_M = 1_700.0

#: 등성이 벽을 중심선에서 이만큼 옆으로 민다(m). 0 이면 도로선에 겹쳐 밑동이 안 보인다
RIDGE_SEP_M = 4_000.0

#: 눈금을 놓을 대기시간(분). 높이를 읽을 수 있게 코리도를 따라 가는 실을 깐다.
#: **간격이 고르지 않은 것이 y축을 휘었다는 표시다**
REF_MIN = (10.0, 30.0, 60.0, 90.0)

#: 인내 상한(분). 역별 최댓값이 여기 닿으면 "더 나쁜 것을 못 센다" 는 표시를 한다
PATIENCE_CAP_MIN = 119.0

#: 양 끝에서 0 으로 내려 닫는 거리(km). 거기엔 역이 없다
TAPER_KM = 14.0

#: 재생 — 프레임 간격(분)과, 한 프레임이 모으는 앞뒤 폭(분), 그리고 p95 를 잡는
#: 최소 대수. 창을 좁히면 꿈틀거림이 살지만 p95 가 튄다
FRAME_MIN = 30.0
WINDOW_MIN = 45.0
MIN_CARS = 3

#: 재생 — 한 칸에 머무는 시간(ms)과, '균등해지는 구간' 에서 몇 배 느려지나.
#: 170ms 는 2단계와 4단계를 견줄 틈이 없었다 (2026-11-28)
FRAME_MS = 460
SLOW_MULT = 3.0

#: `slow_window()` 의 손잡이. 모듈 문서가 아니라 **그 함수의 docstring** 에 이유가 있다
SLOW_LIVE_MIN = 0.60      # 세 칸 모두 역의 이 비율 이상이 살아 있어야 '배치' 가 보인다
SLOW_KEEP_FRAC = 0.70     # 최고점의 이 비율 이상인 프레임만 구간에 넣는다
SLOW_MAX_FRAMES = 8       # 구간이 이보다 길면 재생이 기어간다 (8칸 = 4시간)

#: 부산→서울 이 화면에서 놓일 시계방향. **9시가 수평**이고 거기서 가장 잘 읽힌다.
#: 9.5 로 둔다 — 10 이었는데 **카메라가 왼쪽 아래로 내려가는 게 안 보였다.** 10 시는
#: bearing 이 4.6° 라 여는 카메라가 돌 것이 없어 "지도가 눕기만" 했다. 9.5 는 25.6°
#: 라 26° 짜리 선회가 생긴다. **축 높이는 어느 시계에서나 같다** (45px) — 왼쪽으로
#: 가는 건 공짜고 코리도만 20% 길어진다 (2026-12-01, 모듈 문서의 표)
SEOUL_CLOCK = 9.5

#: 카메라 기울기(°). 올릴수록 벽이 높게 서고 코리도는 짧아진다.
#: ⚠ **60 이 천장이다** — deck 의 `MapController` 가 거기서 자른다. 62 로 적어 두면
#: `setProps` 로 밀어 넣을 때만 62 고, 한 번 끌거나 창을 바꾸면 60 으로 돌아가
#: **같은 그림이 경로에 따라 2° 씩 달랐다.** 화면에 있는 값을 적는다 (2026-12-01)
PITCH_DEG = 60.0

#: 담을 범위를 코리도 bbox 에서 전국 bbox 쪽으로 이만큼 넓힌다. 0 이면 코리도만,
#: 1 이면 전국. 0.55 는 우리나라가 다 보이지만 등성이가 작아졌다 — 0.3 이 중간이다
#: (2026-11-28 "조금더 멀리에서, 우리나라 지도가 잘 보이게")
WIDEN_TO_NATION = 0.30

#: 여는 카메라 — **먼저 위에서 전국 지도, 그 다음 눕히면서 코리도 옆면.**
#: 처음부터 기울여 두면 "여기가 어디인가" 를 말하기 전에 그래프가 되어 버린다.
#: 세 숫자는 발표에서 한 호흡에 말할 수 있는 길이로 맞췄다 (합 3.5초)
INTRO_HOLD_MS = 1400     # 전국 지도를 그대로 들고 있는 시간
INTRO_MS = 3000          # 왼쪽 아래로 돌면서 눕는 시간. 2600 은 움직임이 1.6초에
                         # 몰려 급했다 (기울기가 늦게 시작하므로 창은 더 넓어야 한다)

#: 여는 틀을 잴 때 **이보다 점이 적은 링은 뺀다.** 울릉(12점)·백령(10점)이 가로를
#: 6.31° 로 벌려 놓는데 본토+제주는 3.69° 다. 제주가 50점이라 16 이면 제주는 남는다
OUTLINE_MIN_PTS = 16

#: 눕기(와 돌기)만 이만큼 늦게 시작한다 — **옮겨 앉는 동안 지도를 더 오래 평평하게
#: 들고 있는다.** 같이 움직이면 우리나라 모양이 읽히기 전에 납작해진다 (모듈 문서)
INTRO_TILT_LAG = 0.18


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


def frame_times() -> np.ndarray:
    return np.arange(0.0, 1440.0 + FRAME_MIN, FRAME_MIN)


def y_height(frac: float) -> float:
    """축상단 대비 **분**의 비율 → 축상단 대비 **높이**의 비율.

    브라우저의 `hgt()` 와 **같은 꺾은선**이다. 여기서는 화면·로그에 적을 숫자를 내는
    데만 쓴다 — 벽 높이는 브라우저가 매긴다 (프레임마다 208칸을 보내면 파일이 10배다).
    """

    return float(np.interp(min(max(frac, 0.0), 1.0),
                           [s[0] for s in Y_STOPS], [s[1] for s in Y_STOPS]))


def measure(case: dict, stage: str, runs_dir: Path) -> dict:
    """역별 하루 전체 p95 와, 프레임마다의 p95.

    하루 전체는 **시드마다 잡고 평균**한다 (시드 하나의 사고를 섞지 않는다).
    프레임은 반대로 **시드를 모아** 잡는다 — 창 안에 역 하나당 차가 몇 대 안 되어
    시드마다 따로 잡으면 튄다. 둘의 집계 방식이 다르다는 것을 화면에도 적는다.
    """

    evs = []
    day_p95: list[pd.Series] = []
    hit_cap: list[pd.Series] = []
    visits: list[pd.Series] = []
    for seed in SEEDS:
        ev = charge_events(case, stage, seed, runs_dir)
        if ev is None:
            continue
        evs.append(ev[["station_id", "t_arrive_min", "wait_min"]])
        g = ev.groupby("station_id").wait_min
        day_p95.append(g.quantile(0.95))
        hit_cap.append((g.max() >= PATIENCE_CAP_MIN).astype(float))
        visits.append(g.size())
    if not evs:
        raise SystemExit(f"\n[중단] {case['label']} {stage}: run 이 하나도 없다")

    mean_p95 = pd.concat(day_p95, axis=1).mean(axis=1)
    mean_cap = pd.concat(hit_cap, axis=1).mean(axis=1)
    mean_n = pd.concat(visits, axis=1).mean(axis=1)
    ids = list(mean_p95.index)

    pooled = pd.concat(evs, ignore_index=True)
    t = pooled["t_arrive_min"].to_numpy(dtype=float)
    frames = []
    for centre in frame_times():
        window = pooled[(t >= centre - WINDOW_MIN) & (t <= centre + WINDOW_MIN)]
        if window.empty:
            frames.append([0.0] * len(ids))
            continue
        g = window.groupby("station_id").wait_min
        q, n = g.quantile(0.95), g.size()
        frames.append([round(float(q.get(sid, 0.0)), 2)
                       if n.get(sid, 0) >= MIN_CARS else 0.0 for sid in ids])

    return {
        "ids": ids,
        "day": [round(float(mean_p95[sid]), 2) for sid in ids],
        "cap": [round(float(mean_cap.get(sid, 0.0)), 2) for sid in ids],
        "visits": [round(float(mean_n.get(sid, 0.0)), 1) for sid in ids],
        "frames": frames,
        "seeds": len(evs),
    }


def slow_window(stages: dict, y_max: float, lo: int, hi: int) -> list[int]:
    """재생을 늦출 구간 — **눈대중이 아니라 재서 고른다.**

    조건 **둘을 먼저 걸고** 나서 점수를 매긴다. 조건 없이 점수만 매기면 엉뚱한 데가
    뽑힌다 (둘 다 실제로 겪었다, 2026-11-28):

        세 칸 모두 역의 60% 이상이 살아 있다   S2·S4 가 텅 빈 프레임은 '균등' 이 아니라
                                               **'없음'** 이다 — 추석 18:30~23:00 이
                                               그래서 1등으로 뽑혔다
        아무 칸도 인내 상한에 닿지 않았다      거기서는 세 꼭대기가 다 120분에 붙어
                                               **견줄 수가 없다** — 설 13:30 부터가 그렇다

    점수 = 살아있는 역 비율 × (중앙값 차 + 최댓값 차) / 축상단. **몸통이 갈리는 것과
    꼭대기가 눌리는 것을 같이 센다** — 둘 중 하나만 보면 한쪽으로 쏠린다.

    ⚠ **Gini 는 쓰면 안 된다.** 역 16곳 중 대부분이 0인 프레임에서 **거꾸로 올라간다**
      — S4 가 전부 눌러 놓으면 "0 사이에 몇 개만 솟은" 모양이 되어 불평등이 커 보인다.
      처음에 Gini 로 재서 S4 가 가장 균등한 시각을 가장 쏠린 시각으로 읽었다.
    """

    names = list(stages)
    first, last = names[0], names[-1]
    n = len(stages[first]["frames"][lo]) or 1

    scores: dict[int, float] = {}
    for i in range(lo, hi + 1):
        v = {s: np.asarray(stages[s]["frames"][i], dtype=float) for s in names}
        live = {s: float((v[s] > 0).sum()) / n for s in names}
        if min(live.values()) < SLOW_LIVE_MIN:
            continue
        if max(float(a.max()) for a in v.values()) >= PATIENCE_CAP_MIN:
            continue
        gap = ((float(np.median(v[first])) - float(np.median(v[last])))
               + (float(v[first].max()) - float(v[last].max())))
        scores[i] = float(np.mean(list(live.values())) * gap / y_max)

    if not scores or max(scores.values()) <= 0:
        return []
    best = max(scores.values())
    keep = {i for i, s in scores.items() if s >= best * SLOW_KEEP_FRAC}
    peak = max(scores, key=lambda i: scores[i])
    a = b = peak
    while a - 1 in keep and b - a + 1 < SLOW_MAX_FRAMES:
        a -= 1
    while b + 1 in keep and b - a + 1 < SLOW_MAX_FRAMES:
        b += 1
    return [a, b]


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


def wall_edges(cl: pd.DataFrame, corridor: str, sep_m: float) -> dict:
    """벽의 두 밑변. 수직 폴리곤은 바닥 넓이가 0 이라 **얇은 바닥면**으로 만든다.

    점마다 **법선 방향으로** 민다. 미는 거리가 도로의 곡률반경보다 크면 바깥쪽이
    접히는데, 등성이 벽은 4km 라 안 접힌다 (42km 로 떼어 놓던 교통량 벽은 208칸 중
    146칸에서 이웃 간격이 최대 62km 로 튀어 평행이동이 따로 필요했다 — 그 벽을
    2026-12-02 에 뺐고 평행이동도 같이 지웠다).
    """

    left = offset_path(cl, sep_m - WALL_HALF_M)
    right = offset_path(cl, sep_m + WALL_HALF_M)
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


def camera(cl: pd.DataFrame, seoul_clock: float, pitch: float) -> dict:
    """어느 방향에서 보나. **bearing 은 브라우저가 수치로 푼다** (모듈 문서 참고).

    담을 범위는 코리도 bbox 에서 전국 bbox 쪽으로 `WIDEN_TO_NATION` 만큼 넓힌다 —
    코리도만 담으면 "여기가 어디인가" 가 안 보이고, 전국을 담으면 등성이가 점이 된다.

    `nation` 은 **여는 카메라가 담을 틀**이고, 넓히는 데 쓰는 `wide` 와 **다른
    상자다.** 둘의 일이 다르기 때문이다:

    - `wide` 는 "코리도에서 얼마나 물러설까" 라는 **양**이다. 섬까지 다 넣은 채로
      30% 를 먹여 지금의 마지막 자리가 나왔고, 그 자리는 이미 골라 둔 것이다
    - `nation` 은 "우리나라를 담은 틀" 이다. **틀은 담을 것에 맞아야 한다**

    ⚠ 섬을 다 넣으면 틀이 나라보다 훨씬 넓어진다 — 울릉도(130.92°)와 백령도
    (124.61°)가 가로를 **6.31°** 로 벌리는데 본토+제주는 **3.69°** 다. 세로/가로가
    1.06 이 되어 길쭉한 칸에 넣으면 지도가 가운데 조그맣게 뜬다 (2026-12-01
    "전체 지도를 수직 위에서 내려다보는 그림이 아니야"). 그래서 **점이
    `OUTLINE_MIN_PTS` 개 미만인 링은 틀 계산에서 뺀다** — 제주(50점)는 남고 울릉
    (12점)·백령(10점)만 빠져서 세로/가로가 1.81 이 된다. 뺀 섬도 **그려지기는
    한다**, 틀 밖으로 나갈 뿐이다.
    """

    lo = [float(cl["lon"].min()), float(cl["lat"].min())]
    hi = [float(cl["lon"].max()), float(cl["lat"].max())]
    nation = [list(lo), list(hi)]
    rings = korea_outline()
    if rings:
        xs = [x for r in rings for x, _ in r]
        ys = [y for r in rings for _, y in r]
        wide = ([min(lo[0], min(xs)), min(lo[1], min(ys))],
                [max(hi[0], max(xs)), max(hi[1], max(ys))])

        body = [r for r in rings if len(r) >= OUTLINE_MIN_PTS] or rings
        bx = [x for r in body for x, _ in r]
        by = [y for r in body for _, y in r]
        nation = [[min(lo[0], min(bx)), min(lo[1], min(by))],
                  [max(hi[0], max(bx)), max(hi[1], max(by))]]

        lo = [a + (b - a) * WIDEN_TO_NATION for a, b in zip(lo, wide[0], strict=True)]
        hi = [a + (b - a) * WIDEN_TO_NATION for a, b in zip(hi, wide[1], strict=True)]

    return {"seoulClock": seoul_clock, "pitch": pitch,
            "bounds": [lo, hi], "nation": nation}


def build(runs_dir: Path, db: Path, seoul_clock: float, pitch: float) -> dict:
    cl = load_centerline(PROJECT_ROOT)
    corridor = next(iter(CASES.values()))["corridor"]

    cases = {}
    for key, case in CASES.items():
        geo = station_geometry(case["corridor"], db, cl)
        stages, n_seeds = {}, 0
        for stage, _, _ in STAGES:
            m = measure(case, stage, runs_dir)
            n_seeds = m["seeds"]
            keep = [i for i, sid in enumerate(m["ids"]) if sid in geo]
            keep.sort(key=lambda i: geo[m["ids"][i]]["offset_km"])
            stages[stage] = {
                "stations": [{"id": m["ids"][i], "p95": m["day"][i], "cap": m["cap"][i],
                              "visits": m["visits"][i], **geo[m["ids"][i]]} for i in keep],
                "frames": [[f[i] for i in keep] for f in m["frames"]],
            }
        live = [i for i, _ in enumerate(frame_times())
                if any(max(st["frames"][i]) > 0 for st in stages.values())]
        a, b = (live[0], live[-1]) if live else (0, 0)
        cases[key] = {
            "label": case["label"], "sub": case["sub"],
            "yMaxMin": case["y_max_min"], "seeds": n_seeds,
            "stages": stages,
            "from": a, "to": b,
            "slow": slow_window(stages, case["y_max_min"], a, b),
        }

    return {
        "outline": korea_outline(),
        "road": [[round(x, 5), round(y, 5)]
                 for x, y in zip(cl["lon"], cl["lat"], strict=True)],
        "camera": camera(cl, seoul_clock, pitch),
        "ridgeWall": wall_edges(cl, corridor, RIDGE_SEP_M),
        "crest": crest_line(cl, corridor),
        "sampleKm": [round(float(s), 1) for s in samples()],
        "cases": cases,
        "stages": [{"id": s, "title": t, "note": n} for s, t, n in STAGES],
        "times": [int(t) for t in frame_times()],
        "ridgeMaxM": RIDGE_MAX_M,
        "yStops": [list(s) for s in Y_STOPS],
        "frameMs": FRAME_MS,
        "slowMult": SLOW_MULT,
        # 어느 판을 보고 있는지 한눈에 — 옛 파일을 열어 놓고 "그대로인데" 가 되면
        # 서로 다른 것을 보며 이야기하게 된다 (2026-12-01)
        "builtAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "introHoldMs": INTRO_HOLD_MS,
        "introMs": INTRO_MS,
        "introTiltLag": INTRO_TILT_LAG,
        "refMin": list(REF_MIN),
        "capMin": PATIENCE_CAP_MIN,
        "taperKm": TAPER_KM,
        "windowMin": WINDOW_MIN,
        "corridorKm": CORRIDOR_KM,
    }


HTML = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"/>
<title>휴게소 대기시간 등지느러미 — 엔진 비교</title>
<script src="https://unpkg.com/deck.gl@__DECK__/dist.min.js"></script>
<style>
  html,body{margin:0;height:100%;background:#0f1217;overflow:hidden;
    font:13px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic",sans-serif;
    color:#e8e6e1}
  #wrap{display:flex;flex-direction:column;height:100%}
  #bar{display:flex;align-items:baseline;gap:18px;padding:12px 18px 10px;
    border-bottom:1px solid #262b36}
  #bar h1{margin:0;font-size:15px;font-weight:600;letter-spacing:-.01em}
  .sub{color:#8d93a1;font-size:12px}
  .spacer{flex:1}
  .btn{border:1px solid #333a49;border-radius:5px;padding:5px 12px;cursor:pointer;
    background:#1b1f28;color:#aeb4c2;font-size:12px}
  .btn:hover{border-color:#49566f}
  .btn[aria-pressed="true"]{background:#2f3647;color:#fff;border-color:#49566f}
  /* ⚠ deck.gl 은 제 캔버스를 **<body> 밑에** 만들어 붙인다 (인스턴스마다 하나씩).
     그대로 두면 전체 화면 캔버스가 버튼들을 덮어 **클릭이 하나도 안 먹는다**
     (2026-11-28: 재생·추석/설이 전부 죽어 있었다). 캔버스는 칸 안에 가두고,
     머리말·재생줄·꼬리말은 그 위로 올린다 */
  #bar,#play,#notes,#foot{position:relative;z-index:10}
  #panels{flex:1;display:flex;min-height:0;position:relative;z-index:1}
  .panel{flex:1;position:relative;border-right:1px solid #262b36;overflow:hidden}
  .panel:last-child{border-right:0}
  .gl{position:absolute;inset:0}
  .gl canvas{position:absolute;left:0;top:0;width:100%;height:100%}
  .cap{position:absolute;left:14px;top:12px;z-index:2;pointer-events:none}
  .cap b{display:block;font-size:14px;font-weight:600}
  .cap span{color:#8d93a1;font-size:11.5px}
  .stat{position:absolute;left:14px;bottom:12px;z-index:2;pointer-events:none;
    font-variant-numeric:tabular-nums}
  .stat .big{font-size:21px;font-weight:600;letter-spacing:-.02em}
  .stat .unit{font-size:12px;color:#8d93a1;font-weight:400}
  .stat .sm{color:#8d93a1;font-size:11.5px}
  #play{display:flex;align-items:center;gap:14px;padding:8px 18px;
    border-top:1px solid #262b36}
  #clock{font-variant-numeric:tabular-nums;font-size:15px;font-weight:600;
    min-width:58px;letter-spacing:-.01em}
  #scrubWrap{flex:1;position:relative;padding-bottom:7px}
  #scrub{width:100%;margin:0;accent-color:#e2764f;height:3px;display:block}
  /* '균등해지는 구간' 띠. 범위막대의 양 끝은 손잡이 반쪽만큼 들어와 있어 **대략만** 맞다 */
  #slowBand{position:absolute;left:0;right:0;bottom:0;height:3px;pointer-events:none}
  #slowBand i{position:absolute;top:0;bottom:0;background:#6d7f52;border-radius:2px}
  #notes{display:flex;gap:16px;align-items:baseline;padding:0 18px 9px;
    color:#8d93a1;font-size:11.5px}
  #notes b{color:#c6cfb2;font-weight:600}
  #foot{display:flex;gap:20px;align-items:center;padding:8px 18px 10px;
    border-top:1px solid #1d222c;color:#8d93a1;font-size:11.5px;flex-wrap:wrap}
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
    <span class="sub">축 상단 <b id="axisTop"></b> · 시드 <span id="nSeed"></span>개</span>
    <button class="btn" id="bChuseok" aria-pressed="true">추석</button>
    <button class="btn" id="bSeollal" aria-pressed="false">설</button>
  </div>
  <div id="panels"></div>
  <div id="play">
    <button class="btn" id="bPlay">▶ 재생</button>
    <span id="clock">하루</span>
    <div id="scrubWrap">
      <input id="scrub" type="range" min="0" max="1" step="1" value="0"/>
      <div id="slowBand"><i id="slowBar"></i></div>
    </div>
    <button class="btn" id="bHalf" aria-pressed="false">느리게</button>
    <button class="btn" id="bWhole" aria-pressed="true">하루 전체</button>
    <button class="btn" id="bIntro"
      title="위에서 전국 지도를 보이고, 카메라를 눕히면서 옆면으로 내려앉는다">↑ 지도부터</button>
  </div>
  <div id="notes">
    <span id="slowNote"></span>
    <span class="spacer"></span>
    <span id="winNote"></span>
  </div>
  <div id="foot">
    <span id="hueKey"></span>
    <span><span class="k" style="background:rgb(72,81,95)"></span>10 · 30 · 60 · 90분 눈금</span>
    <span id="capNote"></span>
    <span class="spacer"></span>
    <span id="built"></span>
    <span>⚠ y축은 <b>구간마다 기울기가 다르다</b> — 축의 <span id="slope"></span> ·
      <b>높이의 비는 시간의 비가 아니다</b></span>
  </div>
</div>
<script>
const D = __DATA__;
const {DeckGL, PathLayer, PolygonLayer, ColumnLayer, ScatterplotLayer, TextLayer,
       WebMercatorViewport} = deck;

/* 엔진마다 **제 색**을 쓴다. 발표 슬라이드의 파랑·주황·초록과 같은 짝이되,
   검은 바탕이라 한 단씩 진하게 간다 (검증된 1·2·3번 자리 — 셋을 **서로 모든 짝**
   으로 재서 색각이상에서도 갈라지는 것을 확인했다. ⚠ 초록을 슬라이드의 풀색
   그대로 쓰면 주황과 적록에서 ΔE 3.2 로 무너진다 — 그래서 청록이다).
   `wall` 은 면, `crest` 는 윤곽선, `peak` 는 최대 지점의 점. */
const HUE = {
  MNL: {wall:[ 51,140,237,215], crest:[142,195,248,255], peak:[190,222,252,255]},
  S2:  {wall:[231,102, 36,215], crest:[245,160,103,255], peak:[250,199,160,255]},
  S4:  {wall:[  0,168,136,215], crest:[ 79,217,187,255], peak:[150,235,214,255]},
};
const rgb = c => 'rgb(' + c[0] + ',' + c[1] + ',' + c[2] + ')';

let caseKey = 'chuseok';
let frame = -1;             /* -1 이면 하루 전체 (정지 화면) */
/* 이 칸 안에서 **어디쯤 와 있나** (0~1). 칸을 툭 갈아끼우는 대신 그 사이를 잇는다 */
let sub = 0;
let timer = null;
let running = false;
let halfSpeed = false;      /* "느리게" 를 누르면 전체가 한 번 더 반으로 */
const decks = {};

/* 분 → 높이(m). **구간마다 기울기가 다른 꺾은선**을 탄다 (모듈 문서의 표).
   마지막 꺾임이 (1,1) 이라 **축상단을 넘는 벽이 없다** — 화면 밖으로 안 나간다 */
function hgt(min){
  const x = Math.max(0, min) / D.cases[caseKey].yMaxMin, S = D.yStops;
  if(x >= 1) return D.ridgeMaxM;
  let i = 0;
  while(i < S.length - 2 && S[i+1][0] < x) i++;
  const t = (x - S[i][0]) / ((S[i+1][0] - S[i][0]) || 1);
  return (S[i][1] + (S[i+1][1] - S[i][1]) * t) * D.ridgeMaxM;
}

/* 이 프레임이 '균등해지는 구간' 안인가 — 거기서만 느려진다 (`slow_window()` 가 골랐다) */
function inSlow(i){
  const w = D.cases[caseKey].slow;
  return w.length === 2 && i >= w[0] && i <= w[1];
}

function dwell(i){
  return D.frameMs * (inSlow(i) ? D.slowMult : 1) * (halfSpeed ? 2 : 1);
}

function hhmm(t){
  return String(Math.floor(t/60)).padStart(2,'0') + ':' + String(t%60).padStart(2,'0');
}

/* 역 16개 값 → 벽 208칸 높이. **보간은 브라우저가 한다** — 프레임마다 208칸을
   보내면 파일이 10배가 된다. 양 끝은 0 으로 내려 닫는다 (거기엔 역이 없다) */
function interp(stations, vals){
  const xs = [Math.max(0, stations[0].offset_km - D.taperKm)];
  const ys = [0];
  stations.forEach((s,i) => { xs.push(s.offset_km); ys.push(vals[i]); });
  xs.push(Math.min(D.corridorKm, stations[stations.length-1].offset_km + D.taperKm));
  ys.push(0);
  let j = 0;
  return D.sampleKm.map(x => {
    if(x <= xs[0] || x >= xs[xs.length-1]) return 0;
    while(j < xs.length-2 && xs[j+1] < x) j++;
    while(j > 0 && xs[j] > x) j--;
    const t = (x - xs[j]) / ((xs[j+1] - xs[j]) || 1);
    return ys[j] + (ys[j+1] - ys[j]) * t;
  });
}

/* 지금 **칸**의 역별 값. **고르는 일은 이걸로 한다** — 최대 역과 이름표를 보간된
   값으로 고르면 칸 안에서 순위가 뒤집히며 깜빡인다 */
function pick(stage){
  const S = D.cases[caseKey].stages[stage];
  return frame < 0 ? S.stations.map(s => s.p95) : S.frames[frame];
}

/* 지금 **화면**의 역별 값 — 이 칸과 다음 칸 사이를 `sub` 만큼 잇는다.
   ★ 칸을 460ms 마다 툭 갈아끼우면 **느리게 볼수록 더 끊겨 보인다** (2026-12-03
     "좀 툭툭 끊기는 듯하게 보여서"). 느리게 가 머무는 시간을 늘리니 계단이
     오히려 커졌다 — 칸 수는 그대로고 한 칸이 길어지기 때문이다.
   ⚠ 하루의 끝(`to`)에서는 **안 잇는다.** 다음 칸이 처음(`from`)이라 이으면
     23:30 → 00:00 으로 하루가 되감기는 게 화면에 보인다 */
function values(stage){
  const a = pick(stage);
  if(frame < 0 || sub <= 0 || frame >= D.cases[caseKey].to) return a;
  const b = D.cases[caseKey].stages[stage].frames[frame + 1];
  return b ? a.map((v,i) => v + (b[i] - v) * sub) : a;
}

/* 부산→서울 이 화면에서 몇 시 방향인가 — **재서 안다.** pitch 가 있으면 해석식이
   안 맞는다 (모듈 문서 참고) */
function clockOf(base, bearing, w, h){
  const vp = new WebMercatorViewport({...base, bearing, width:w, height:h});
  const a = vp.project([...D.road[0], 0]);
  const b = vp.project([...D.road[D.road.length-1], 0]);
  return (Math.atan2(b[0]-a[0], -(b[1]-a[1])) * 180/Math.PI + 360) % 360 / 30;
}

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

function fit(el, b, pad){
  const w = el.clientWidth || 600, h = el.clientHeight || 600;
  try{
    return new WebMercatorViewport({width:w, height:h}).fitBounds(b, {padding:pad});
  }catch(e){
    return {longitude:(b[0][0]+b[1][0])/2, latitude:(b[0][1]+b[1][1])/2, zoom:6};
  }
}

/* 카메라가 **마지막에 앉는 자리** — 코리도 옆면 */
function finalView(el){
  const c = D.camera;
  const w = el.clientWidth || 600, h = el.clientHeight || 600;
  /* 위를 넉넉히 비운다 — 기울여 보면 벽이 **위로 자라** 윗공간을 먹는다 */
  const f = fit(el, c.bounds, {top:92, bottom:18, left:34, right:34});
  const base = {longitude:f.longitude, latitude:f.latitude, zoom:f.zoom - 0.18,
                pitch:c.pitch, bearing:0};
  return {...base, bearing: solveBearing(base, c.seoulClock, w, h)};
}

/* 카메라가 **여는 자리** — 위에서 북쪽을 위로 둔 전국 지도. 여기서는 벽이 바닥
   넓이밖에 없어 안 보인다. 눕는 동안 등지느러미가 솟아오르는 게 그래서 공짜다.
   테두리는 **칸 크기에 비례해서** 비운다 — 칸이 셋이라 좁은 창에서는 26px 이
   폭의 1/4 를 먹어 지도가 더 작아졌다 */
function nationView(el){
  const w = el.clientWidth || 600, h = el.clientHeight || 600;
  const f = fit(el, D.camera.nation, Math.max(8, Math.round(Math.min(w, h) * 0.05)));
  return {longitude:f.longitude, latitude:f.latitude, zoom:f.zoom,
          pitch:0, bearing:0};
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

/* `sel` 로 **고르고** `show` 높이에 **그린다.** 둘을 나눈 이유는 칸 사이를 이으면서
   생겼다 — 보간된 값으로 고르면 순위가 칸 안에서 뒤집혀 이름표가 깜빡인다 */
const LABEL_MAX = 4, LABEL_MIN_GAP_KM = 32;
function labelled(rows, sel, show){
  const out = [];
  const idx = rows.map((r,i) => i).sort((a,b) => sel[b] - sel[a]);
  for(const i of idx){
    if(out.length >= LABEL_MAX) break;
    if(sel[i] < D.cases[caseKey].yMaxMin * 0.20) break;
    if(out.some(o => Math.abs(o.r.offset_km - rows[i].offset_km) < LABEL_MIN_GAP_KM)) continue;
    out.push({r:rows[i], v:show[i]});
  }
  return out;
}

function median(xs){
  const v = [...xs].sort((a,b) => a-b), n = v.length, h = n >> 1;
  return n % 2 ? v[h] : (v[h-1] + v[h]) / 2;   /* 짝수면 가운데 둘 — numpy 와 맞춘다 */
}

/* ⚠ **안 움직이는 것의 `data` 는 한 번만 만든다.** 이으면서 초당 60번 다시 그리게
   됐는데, 여기서 `D.outline.map(...)` 를 그때마다 새로 만들면 배열이 매번 새 것이라
   deck 이 **전국 외곽선을 초당 60번 GPU 에 올린다.** 같은 배열을 돌려주면 건너뛴다.
   명절을 바꾸면 축상단이 바뀌어 눈금실 높이가 달라지므로 그때만 다시 만든다 */
let fixedData = null, fixedKey = '';
function fixed(){
  if(fixedData && fixedKey === caseKey) return fixedData;
  fixedKey = caseKey;
  fixedData = {
    kr: D.outline.map(p => ({path:p})),
    road: [{path: D.road}],
    refs: D.refMin.filter(m => m <= D.cases[caseKey].yMaxMin)
            .map(m => ({min:m, data:[{path: D.crest.map(p => [p[0], p[1], hgt(m)])}]})),
  };
  return fixedData;
}

function layers(stage, tip){
  const C = D.cases[caseKey], rows = C.stages[stage].stations, F = fixed();
  const pv = pick(stage);            /* 고르는 값 — 칸 안에서 안 바뀐다 */
  const vals = values(stage);        /* 그리는 값 — 칸 사이를 잇는다 */
  const heights = interp(rows, vals).map(hgt);
  const crest = D.crest.map((p,i) => [p[0], p[1], heights[i]]);
  const pk = pv.indexOf(Math.max(...pv));
  const capped = rows.filter((r,i) => r.cap >= 0.5 && pv[i] > 0);
  const H = HUE[stage] || HUE.MNL;

  return [
    ...(D.outline.length ? [new PathLayer({id:'kr', data:F.kr,
        getPath:d=>d.path, getColor:[80,90,108,220], widthMinPixels:1.2, getWidth:1})] : []),
    new PathLayer({id:'road', data:F.road, getPath:d=>d.path,
      getColor:[113,128,154,230], widthMinPixels:1.6, getWidth:2}),

    /* 눈금실 — **간격이 고르지 않은 것이 y축을 휘었다는 표시다** */
    ...F.refs.map(r => new PathLayer({
      id:'ref'+r.min+stage, data:r.data,
      getPath:d=>d.path, getColor:[72,81,95,180], widthMinPixels:1, getWidth:1})),

    /* 등성이 — 꼭짓점을 이은 선 **아래를 면으로** 채운다 */
    wall('ridge_'+stage, D.ridgeWall, heights, H.wall),

    new PathLayer({id:'crest_'+stage, data:[{path:crest}], getPath:d=>d.path,
      getColor:H.crest, widthMinPixels:2.2, getWidth:2}),

    ...(pv[pk] > 0 ? [
      new ScatterplotLayer({id:'pk_'+stage, data:[{r:rows[pk], v:vals[pk]}],
        getPosition:d=>[d.r.lon, d.r.lat, hgt(d.v)],
        getFillColor:H.peak, getRadius:4.5, radiusUnits:'pixels',
        radiusMinPixels:4}),
      new TextLayer({id:'pkt_'+stage, data:[{r:rows[pk], v:vals[pk]}],
        getPosition:d=>[d.r.lon, d.r.lat, hgt(d.v)],
        getText:d=>'최대 ' + d.v.toFixed(1) + '분',
        getSize:11.5, getColor:[250,214,188,240], getPixelOffset:[0,-26],
        fontFamily:'"Malgun Gothic",sans-serif', characterSet:'auto',
        getTextAnchor:'middle', getAlignmentBaseline:'bottom'})] : []),

    /* 인내 상한에 닿은 역은 납작한 모자 — 여기서는 더 나쁜 것을 못 센다 */
    ...(capped.length ? [new ColumnLayer({id:'cap_'+stage, data:capped,
        diskResolution:14, radius:4200, extruded:false, material:false,
        getPosition:d=>[d.lon, d.lat, hgt(vals[rows.indexOf(d)])],
        getFillColor:[230,227,221,235]})] : []),

    new TextLayer({id:'lab_'+stage, data:labelled(rows, pv, vals),
      getPosition:d=>[d.r.lon, d.r.lat, hgt(d.v)],
      getText:d=>d.r.name.replace('휴게소',''),
      getSize:11, getColor:[228,226,221,215], getPixelOffset:[0,-12],
      fontFamily:'"Malgun Gothic",sans-serif', characterSet:'auto',
      getTextAnchor:'middle', getAlignmentBaseline:'bottom'}),

    /* 집는 것은 역 자리에 둔 투명 기둥이 맡는다 — 벽을 집으면 조각 번호만 나온다 */
    new ColumnLayer({id:'hit_'+stage, data:rows.map((r,i) => ({...r, v:vals[i]})),
      diskResolution:8, radius:5200, extruded:true, pickable:true, material:false,
      opacity:0.001, getPosition:d=>[d.lon, d.lat], getElevation:d=>hgt(d.v),
      getFillColor:[255,255,255,8],
      onHover:info => {
        if(!info.object){ tip.style.display='none'; return; }
        const o = info.object;
        tip.style.display='block';
        tip.style.left = (info.x + 12) + 'px';
        tip.style.top  = (info.y + 12) + 'px';
        tip.innerHTML = '<b>' + o.name + '</b><br/>p95 대기 <b>' + o.v.toFixed(1)
          + '분</b><br/>' + o.offset_km.toFixed(0) + 'km 지점'
          + (frame < 0 ? ' · 하루 충전 ' + Math.round(o.visits) + '대'
                       : ' · ' + hhmm(D.times[frame]) + ' 앞뒤 ' + D.windowMin + '분')
          + (o.cap >= 0.5 ? '<br/><span style="color:#d8b24a">인내 상한에 닿음</span>' : '');
      }}),
  ];
}

function sync(from, vs){
  for(const k in decks) if(k !== from) decks[k].deck.setProps({viewState:vs});
}

/* ── 여는 카메라 ─────────────────────────────────────────────────────────
   **지도부터 보이고 그 다음 눕는다.** 처음부터 기울여 두면 "여기가 어디인가" 를
   말하기 전에 그래프가 되어 버린다 (2026-12-01).
   deck 의 `transitionDuration` 을 안 쓴다 — 그건 한 자리로 가는 보간이라 기울기만
   늦추지 못하고, 세 칸을 한 프레임에 맞춰 밀어 줄 수도 없다.                      */

/* 가다 서다 없이 들고 놓는다 (cubic in-out) */
const ease = t => t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;

/* 두 자리 사이. bearing 은 **짧은 쪽으로** 돈다 (0° → 340° 는 20° 만 돌면 된다 —
   창 비율에 걸려 값이 달라지므로 식으로 둔다).
   돌기와 눕기는 **같은 곡선(`tp`)에 둔다** — 둘 다 "카메라가 머리 위를 떠나는
   것" 이라 따로 놀면 어색하다. 다가가기(중심·줌)만 `t` 로 먼저 간다 */
function between(a, b, t, tp){
  const d = ((b.bearing - a.bearing + 540) % 360) - 180;
  const m = (k, u) => a[k] + (b[k] - a[k]) * u;
  return {longitude:m('longitude', t), latitude:m('latitude', t), zoom:m('zoom', t),
          bearing:a.bearing + d * tp, pitch:m('pitch', tp)};
}

let intro = null;

function cancelIntro(){
  if(intro){ cancelAnimationFrame(intro); intro = null; }
}

/* ⚠ 여는 카메라는 **세 칸이 처음 그려진 뒤에** 건다. 스크립트가 실행되는 순간부터
   세면 WebGL 을 올리고 글자판을 굽는 동안 시계만 돌아서, 사람이 처음 보는 화면이
   이미 누워 있다 — 여기서 재도 스크립트 97ms · 첫 픽셀 416ms 로 0.32초를 먼저
   까먹었고, 느린 기기에서는 지도 구간이 통째로 사라진다
   (2026-12-01 "처음에 지도가 안보여") */
let drawn = 0, onFirstDraw = null;

/* **여는 카메라를 아직 보여 주지 못했다.** 끝까지 내려앉았거나 사람이 손을 댔을 때만
   내린다 — ⚠ **창 크기가 바뀌었다고 내리면 안 된다.** 내렸더니 로드 직후의 resize
   한 번에 여는 카메라가 통째로 날아갔다 (2026-12-02, 모듈 문서 "한 번에 죽는다") */
let opening = true;

/* 사람이 손을 댔다 — **놓아 주고 다시 걸지 않는다** */
function releaseIntro(){
  cancelIntro();
  onFirstDraw = null;
  opening = false;
}

function drewOnce(id){
  if(!decks[id] || decks[id].drew) return;
  decks[id].drew = 1;
  if(++drawn < D.stages.length || !onFirstDraw) return;
  const f = onFirstDraw;
  onFirstDraw = null;
  requestAnimationFrame(() => requestAnimationFrame(f));   /* 한 장 더 넘기고 */
}

function flyIntro(){
  cancelIntro();
  const el = document.querySelector('.gl');
  if(!el) return;
  const a = nationView(el), b = finalView(el), t0 = performance.now();
  const g = D.introTiltLag;
  sync(null, a);
  const step = now => {
    const e = now - t0 - D.introHoldMs;
    if(e <= 0){ intro = requestAnimationFrame(step); return; }   /* 아직 들고 있다 */
    const t = Math.min(1, e / D.introMs);
    sync(null, between(a, b, ease(t), ease(Math.max(0, t - g) / (1 - g))));
    if(t < 1){ intro = requestAnimationFrame(step); return; }
    intro = null;
    opening = false;        /* **끝까지 내려앉은 뒤에** 내린다 */
  };
  intro = requestAnimationFrame(step);
}

function buildPanels(){
  /* ⚠ 먼저 **옛 deck 을 닫는다.** 안 닫고 innerHTML 을 비우면 캔버스만 사라지고
     인스턴스는 살아서, 창 크기가 바뀔 때마다 <body> 밑에 캔버스가 쌓인다 */
  cancelIntro();          /* 아니면 없어진 deck 에 시야를 밀어 넣는다 */
  drawn = 0;
  for(const k in decks){ try{ decks[k].deck.finalize(); }catch(e){} delete decks[k]; }

  const host = document.getElementById('panels');
  host.innerHTML = '';
  D.stages.forEach(s => {
    const panel = document.createElement('div');
    panel.className = 'panel';
    panel.innerHTML =
      '<div class="gl" id="gl_' + s.id + '"></div>' +
      '<div class="cap"><b><span class="k" style="background:' +
        rgb((HUE[s.id] || HUE.MNL).crest) + '"></span>' + s.title + '</b>' +
        '<span>' + s.note + '</span></div>' +
      '<div class="stat" id="st_' + s.id + '"></div>' +
      '<div class="tip" id="tip_' + s.id + '"></div>';
    host.appendChild(panel);
  });
  D.stages.forEach(s => {
    const host2 = document.getElementById('gl_' + s.id);
    const tip = document.getElementById('tip_' + s.id);
    decks[s.id] = {deck: new DeckGL({
      /* `parent`/`container` 둘 다 준다 — 판올림마다 이름이 달랐다. 이걸 안 주면
         deck 이 <body> 에 전체 화면 캔버스를 붙여 UI 를 덮는다 */
      parent: host2, container: host2,
      /* ⚠ **처음 그리는 한 장이 곧 첫 화면이다.** 여기에 마지막 자리를 주면
         브라우저가 옆면을 한 장 그린 뒤에야 내가 지도로 밀게 되고, 느린 기기에서는
         그 한 장이 사람이 보는 첫 화면이 된다 — 여는 카메라가 있는 척만 하는 셈이다
         (2026-12-01 "여전히 첫 화면이 ... 그림이 아니야") */
      initialViewState: (opening ? nationView : finalView)(host2), controller:true,
      parameters:{clearColor:[0.059,0.071,0.090,1]},
      layers: layers(s.id, tip),
      /* 손을 대면 여는 카메라를 **놓아 준다** — 안 그러면 사람과 싸운다.
         ⚠ **사람이 댄 것만** 센다. 여기는 deck 이 캔버스 크기를 다시 잴 때도
         들어오는데, 그걸 손댄 것으로 보고 놓아 주었더니 창이 한 번 바뀌는 것만으로
         여는 카메라가 죽었다 (2026-12-02, 모듈 문서 "한 번에 죽는다") */
      onViewStateChange: ({viewState, interactionState}) => {
        const g = interactionState || {};
        if(g.isDragging || g.isPanning || g.isZooming || g.isRotating) releaseIntro();
        else if(intro) return viewState;    /* 여는 카메라가 밀고 있다 — 비키지 않는다 */
        sync(s.id, viewState);
        return viewState;
      },
      onAfterRender: () => drewOnce(s.id),
    }), tip};
  });
  /* ⚠ 여기서 `opening` 을 내리면 안 된다 — 창 크기가 바뀌어 다시 만들 때도 지나간다.
     **아직 못 보여 줬으면 다시 건다**: 로드 직후 창이 한 번 바뀌는 것만으로 여는
     카메라가 사라지던 길이 이거였다 (2026-12-02) */
  if(opening) onFirstDraw = flyIntro;
}

function render(){
  const C = D.cases[caseKey];
  document.getElementById('caseSub').textContent = C.label + ' · ' + C.sub;
  document.getElementById('axisTop').textContent = C.yMaxMin.toFixed(0) + '분';
  document.getElementById('nSeed').textContent = C.seeds;
  /* 눈금을 축의 몇 %에 두는지 그대로 적는다 — **간격이 고르지 않은 것이 왜곡의 표시다** */
  document.getElementById('slope').textContent = D.refMin
    .filter(m => m <= C.yMaxMin)
    .map(m => m + '분=' + Math.round(100 * hgt(m) / D.ridgeMaxM) + '%').join(' · ');
  document.getElementById('bChuseok').setAttribute('aria-pressed', caseKey==='chuseok');
  document.getElementById('bSeollal').setAttribute('aria-pressed', caseKey==='seollal');
  document.getElementById('bWhole').setAttribute('aria-pressed', frame < 0);
  document.getElementById('bHalf').setAttribute('aria-pressed', halfSpeed);
  document.getElementById('clock').textContent = frame < 0 ? '하루' : hhmm(D.times[frame]);
  document.getElementById('winNote').textContent = frame < 0
    ? '정지 화면은 하루 전체 p95 (시드마다 잡고 평균)'
    : '그 시각 앞뒤 ' + D.windowMin + '분 · 시드 ' + C.seeds + '개를 모아 p95';

  const sc = document.getElementById('scrub');
  sc.min = C.from; sc.max = C.to;
  if(frame >= 0) sc.value = frame;

  /* 느려지는 구간을 재생줄 아래 띠로 보인다. **명절마다 다르다** */
  const w = C.slow, bar = document.getElementById('slowBar');
  if(w.length === 2 && C.to > C.from){
    const a = (w[0] - C.from) / (C.to - C.from), b = (w[1] - C.from) / (C.to - C.from);
    bar.style.display = 'block';
    bar.style.left = (100 * a) + '%';
    bar.style.width = Math.max(0.8, 100 * (b - a)) + '%';
  }else{
    bar.style.display = 'none';
  }
  document.getElementById('slowNote').innerHTML = w.length === 2
    ? '<span class="k" style="background:#6d7f52"></span>'
      + hhmm(D.times[w[0]]) + '~' + hhmm(D.times[w[1]])
      + ' — <b>세 엔진이 가장 잘 갈리는 구간</b>이라 ' + D.slowMult + '배 느리게'
      + (halfSpeed ? ' · 전체 2배 느리게' : '')
      + (frame >= 0 && inSlow(frame) ? ' <b>← 지금 여기</b>' : '')
    : '';

  let nCap = 0;
  D.stages.forEach(s => {
    /* 글자판은 **칸의 값**으로 적는다 — 보간된 값으로 적으면 숫자가 떨린다 */
    const rows = C.stages[s.id].stations, vals = pick(s.id);
    const cap = rows.filter((r,i) => r.cap >= 0.5 && vals[i] > 0).length;
    nCap += cap;
    document.getElementById('st_' + s.id).innerHTML =
      '<div class="big">' + Math.max(...vals).toFixed(1)
        + '<span class="unit">분 · 가장 높은 역</span></div>'
      + '<div class="sm">역 평균 ' + (vals.reduce((a,b)=>a+b,0)/vals.length).toFixed(1)
        + '분 · 중앙 ' + median(vals).toFixed(1) + '분'
        + (cap ? ' · 상한에 닿은 역 ' + cap + '곳' : '') + '</div>';
  });
  paint();
  document.getElementById('capNote').innerHTML = nCap
    ? '<span class="k" style="background:rgb(230,227,221)"></span>인내 상한 '
      + D.capMin.toFixed(0) + '분에 닿음 — 더 나쁜 것은 못 센다'
    : '';
}

/* **벽만** 다시 그린다 — 칸과 칸 사이에는 글자판이 바뀔 것이 없다 */
function paint(){
  for(const s of D.stages)
    if(decks[s.id]) decks[s.id].deck.setProps({layers: layers(s.id, decks[s.id].tip)});
}

function stop(){
  if(timer){ cancelAnimationFrame(timer); timer = null; }
  sub = 0;
  paint();                  /* 멈추면 **칸의 값으로 돌아간다** — 어중간한 데서 안 선다 */
  running = false;
  document.getElementById('bPlay').textContent = '▶ 재생';
  document.getElementById('bPlay').setAttribute('aria-pressed', false);
}

/* `setTimeout` 으로 칸을 갈아끼우다가 **프레임마다 도는 시계**로 바꿨다 (2026-12-03).
   칸마다 머무는 시간이 다른 건 그대로다 (균등해지는 구간에서 3배 느려진다) —
   달라진 건 **그 사이를 잇는다**는 것이다. `sub` 가 0→1 로 가고 `values()` 가 그만큼
   섞는다. 칸이 바뀔 때만 `render()` 로 글자판까지 고치고, 그 사이에는 `paint()` 로
   벽만 다시 그린다 */
let frameStart = 0;

function tick(now){
  const d = dwell(frame);
  if(now - frameStart >= d){
    const C = D.cases[caseKey];
    frameStart += d;
    /* 탭이 숨어 있었으면 몇 초가 통째로 밀린다 — 밀린 만큼 쫓아가지 않고 **지금부터**
       다시 센다. 안 그러면 돌아왔을 때 하루가 주르륵 지나간다 */
    if(now - frameStart > d) frameStart = now;
    frame = frame >= C.to ? C.from : frame + 1;
    sub = 0;
    render();
  }else{
    sub = (now - frameStart) / d;
    paint();
  }
  timer = requestAnimationFrame(tick);
}

function play(){
  const C = D.cases[caseKey];
  if(frame < 0 || frame >= C.to) frame = C.from;
  running = true;
  sub = 0;
  document.getElementById('bPlay').textContent = '❚❚ 멈춤';
  document.getElementById('bPlay').setAttribute('aria-pressed', true);
  render();
  frameStart = performance.now();
  timer = requestAnimationFrame(tick);
}

document.getElementById('built').textContent = '만든 때 ' + D.builtAt;
document.getElementById('hueKey').innerHTML =
  '대기시간 — 역별 p95 · ' + D.stages.map(s =>
    '<span class="k" style="background:' + rgb((HUE[s.id] || HUE.MNL).crest) + '"></span>'
    + s.title).join(' ');

buildPanels();                  /* 처음 열면 **지도부터** — `buildPanels` 가 건다 */
render();
document.getElementById('bIntro').onclick = () => flyIntro();
document.getElementById('bPlay').onclick = () => running ? stop() : play();
document.getElementById('bWhole').onclick = () => { stop(); frame = -1; render(); };
document.getElementById('bHalf').onclick = () => { halfSpeed = !halfSpeed; render(); };
document.getElementById('scrub').oninput = e => {
  stop(); frame = +e.target.value; render();
};
/* 명절을 바꾸면 **구간도 바뀐다** — 재생 중이면 그 자리에서 다음 칸부터 새 속도로 */
document.getElementById('bChuseok').onclick = () => { caseKey='chuseok'; render(); };
document.getElementById('bSeollal').onclick = () => { caseKey='seollal'; render(); };
addEventListener('keydown', e => {
  if(e.code === 'Space'){ e.preventDefault(); running ? stop() : play(); }
});
/* 창 크기가 바뀌면 보는 각을 다시 풀어야 한다 (bearing 이 창 비율에 걸린다).
   끌면 수십 번 들어오므로 **묶어서 한 번만** 다시 만든다 */
let resizeTimer = null;
addEventListener('resize', () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => { buildPanels(); render(); }, 250);
});
</script></body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="docs/figures/ridge3d.html")
    ap.add_argument("--runs-dir", type=Path, default=None)
    ap.add_argument("--db", type=Path, default=None)
    ap.add_argument("--seoul-clock", type=float, default=SEOUL_CLOCK,
                    help="부산→서울 을 화면 몇 시 방향에 둘지. **9 가 수평이고 거기서 "
                         "단면이 가장 잘 읽힌다** — 11 로 올리면 높이축과 코리도축이 "
                         "겹쳐 서로 가린다 (모듈 문서의 표)")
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
    print(f"  여는 카메라 — 전국 지도 {INTRO_HOLD_MS / 1000:g}초 → "
          f"{INTRO_MS / 1000:g}초에 걸쳐 왼쪽 아래로 돌며 눕는다 "
          f"(**첫 픽셀이 그려진 뒤에** 시작한다)   만든 때 {data['builtAt']}")
    slopes = [(y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(Y_STOPS, Y_STOPS[1:], strict=False)]
    print("  y축 꺾은선 — 구간 기울기 "
          + " · ".join(f"{s:.2f}" for s in slopes)
          + f"  (가장 급한 구간이 꼭대기보다 {max(slopes) / min(slopes):.1f}배)")
    for top in (80.0, 120.0):
        at = [f"{m:g}분={100 * y_height(m / top):.0f}%" for m in REF_MIN if m <= top]
        linear = " · ".join(f"{100 * m / top:.0f}%" for m in REF_MIN if m <= top)
        print(f"    축상단 {top:.0f}분:  " + " · ".join(at) + f"   (선형이면 {linear})")
    for c in data["cases"].values():
        span = f"{data['times'][c['from']] // 60:02d}시 ~ {data['times'][c['to']] // 60:02d}시"
        slow = (f"{data['times'][c['slow'][0]] // 60:02d}:"
                f"{data['times'][c['slow'][0]] % 60:02d} ~ "
                f"{data['times'][c['slow'][1]] // 60:02d}:"
                f"{data['times'][c['slow'][1]] % 60:02d}"
                f" ({c['slow'][1] - c['slow'][0] + 1}칸, {SLOW_MULT:g}배 느리게)"
                if c["slow"] else "없다 — 조건을 넘긴 프레임이 없다")
        print(f"\n  {c['label']} · {c['sub']}  — 축 상단 {c['yMaxMin']:.0f}분 "
              f"· 시드 {c['seeds']}개 · 재생 {span} ({c['to'] - c['from'] + 1}프레임 "
              f"· 한 칸 {FRAME_MS}ms)")
        print(f"    균등해지는 구간  {slow}")
        for stage, title, _ in STAGES:
            st = c["stages"][stage]
            day = np.array([r["p95"] for r in st["stations"]], float)
            peak = max((max(f), i) for i, f in enumerate(st["frames"]))
            worst = max(st["stations"], key=lambda r: r["p95"])
            print(f"    {title:<10} 하루 p95 최대 {day.max():6.1f}분 ({worst['name']})"
                  f" · 중앙 {np.median(day):5.1f}분"
                  f"   재생 중 최고 {peak[0]:6.1f}분 @ {data['times'][peak[1]] // 60:02d}:"
                  f"{data['times'][peak[1]] % 60:02d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
