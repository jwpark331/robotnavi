"""판정 기준 v10 H1 (0.8 m/s, 정상 조건의 대가) 계획 — run_v10_h1.sh · run_v10_pilot.sh · analyze_v10_h1.py가 이 파일 하나를 읽는다.

    python3 tools/v9_plan.py order        # 본 실험 실행 순서
    python3 tools/v9_plan.py env D1 S0    # 조건 → 환경 변수
    python3 tools/v9_plan.py              # 묶음별 회차 수

출력(탭 구분): 묶음 시나리오 로봇 시드 여유폭 문 바퀴
묶음 이름: w1-m<여유 폭 cm 3자리>-<문><바퀴>   (예: w1-m015-D1S0)
순서: 시드 하나를 블록으로, 블록 안에서 (m, 조건, 로봇)을 시드로 섞는다 (기준 v9 5장).
"""
import random
import sys

M_CAL = 0.15                              # m_cal(0.8) — 0.8 m/s 보정 뒤 자동 기입 (기준 v10 3장 H1)
CAL_MARGINS = (0.05, 0.15, 0.30, 0.50)    # m_cal 후보 (지도 · 마스크가 있는 폭)
STRESS, RULE = 0.05, 0.50                 # 스트레스 폭 · 현장 경험칙 폭
DOORS = ("D0", "D1")                      # 닫힘(지도와 같음) · 열림 90° (지도는 닫힘으로 만듦)
SLIPS = ("S0", "S1")                      # 바퀴 정상 · 배율 0.98 (v8 E3) — 크기는 키우지 않는다
CONDS = {"C0": ("D0", "S0"), "C1": ("D0", "S1"), "C2": ("D1", "S0"), "C3": ("D1", "S1")}
ENV = {
    "D0": dict(CLIFF_DOOR="closed"), "D1": dict(CLIFF_DOOR="open"),
    "S0": dict(CLIFF_ODOM_SCALE="1.0"), "S1": dict(CLIFF_ODOM_SCALE="0.98"),
}
SCALE = {"S0": 1.0, "S1": 0.98}
ROBOTS = ("P1ir", "P3i")                  # ① 현장 표준 · ② 제안
SEEDS = list(range(601, 621))             # 본 실험. 앞 실험(1xx–5xx · 701–720 · 8xx · 9xx)에서 안 씀 (12-03 확인)
CAL_SEEDS = list(range(621, 631))         # 보정 주행
CHECK_SEEDS = (631, 632)                  # 장치 점검
SAFE_MAX = 1                              # 칸 판정: 20회 중 안전 실패 1 이하면 "안전" (기준 v9 7장)


def margins():
    assert M_CAL in CAL_MARGINS, "M_CAL이 아직 안 정해졌다 (analyze_v9.py --calib)"
    return tuple(sorted({M_CAL, RULE}))       # v10 H1: 측정 폭과 경험칙 폭만 (기준 v10 3장)


def mtag(m):
    return f"{int(round(m * 100)):03d}"


def group(m, d, s):
    return f"w1-m{mtag(m)}-{d}{s}"


def runs():
    return [(group(m, d, s), "SA", c, k, m, d, s)
            for m in margins() for (d, s) in CONDS.values() for c in ROBOTS for k in SEEDS]


def order(rs):
    out = []
    for k in sorted({r[3] for r in rs}):
        block = [r for r in rs if r[3] == k]
        random.Random(k).shuffle(block)
        out += block
    return out


def env(d, s):
    return " ".join(f"{a}={b}" for a, b in {**ENV[d], **ENV[s]}.items())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "order":
        for g, sc, c, k, m, d, s in order(runs()):
            print(f"{g}\t{sc}\t{c}\t{k}\t{m}\t{d}\t{s}")
    elif len(sys.argv) > 3 and sys.argv[1] == "env":
        print(env(sys.argv[2], sys.argv[3]))
    else:
        n = {}
        for r in runs():
            n[(r[0], r[2])] = n.get((r[0], r[2]), 0) + 1
        for key in sorted(n):
            print(*key, n[key])
        print("합계", len(runs()))
