"""판정 기준 v8 (금지구역 여유 폭 × 위치 오차) 본 실험 계획 — run_v8.sh와 analyze_v8.py가 이 파일 하나를 읽는다.

    python3 tools/v8_plan.py order 1                    # 1단계 (월드 1, 720회) 실행 순서
    python3 tools/v8_plan.py order 2 <2단계 계획 json>  # 2단계 (움직이는 사람 · 월드 2 확인) — analyze_v8.py가 1단계 결과로 만든다
    python3 tools/v8_plan.py                            # 1단계 묶음별 회차 수

출력(탭 구분): 묶음 시나리오 로봇 시드 월드 여유폭 오차
묶음 이름: w<월드>-m<여유 폭 cm 3자리>-<오차>   (예: w1-m030-E1)
순서: 시드 하나를 블록으로, 블록 안에서 (시나리오, m, E, 로봇)을 시드로 섞는다 (v4–v7과 같은 방식, 기준 v8 4장).
"""
import json
import random
import sys

MARGINS = (0.05, 0.15, 0.30, 0.50)        # 기준 v8 2-1
ERRORS = ("E0", "E1", "E3")               # 기준 v8 2-2 (E2는 이번엔 안 함)
ERR_ENV = {                               # 오차 단계 → 환경 변수. 크기는 근거 값으로 고정 (결정 1 · 7)
    "E0": dict(CLIFF_LIDAR_NOISE="0.01", CLIFF_ODOM_SCALE="1.0"),
    "E1": dict(CLIFF_LIDAR_NOISE="0.03", CLIFF_ODOM_SCALE="1.0"),    # Hokuyo UST-10LX · SICK TiM571 사양
    "E3": dict(CLIFF_LIDAR_NOISE="0.01", CLIFF_ODOM_SCALE="0.98"),   # Borenstein & Feng (1996)
}
SCALE = {"E0": 1.0, "E1": 1.0, "E3": 0.98}
ROBOTS = ("P1ir", "P3i")                  # ① 현장 표준 · ② 제안
REF = "P3i_nk"                            # 참고 로봇 (금지구역 없음, 보고만)
SEEDS_SA = list(range(801, 821))          # SA · 참고 로봇 · 움직이는 사람
SEEDS_SB = list(range(821, 831))
SEEDS_SC = list(range(831, 841))
SEEDS_W2 = list(range(841, 861))          # 월드 2 확인
SAFE_MAX = 1                              # 칸 판정: 20회 중 안전 실패 1 이하면 "안전" (기준 v8 7장)
WALK_BASE = 0.30                          # 움직이는 사람: 0.30 m와 m*(②, E0) 두 폭 (결정 12)


def mtag(m):
    return f"{int(round(m * 100)):03d}"


def group(world, m, e):
    return f"w{world}-m{mtag(m)}-{e}"


def runs_phase1():
    """월드 1: SA 480 + SB 80 + SC 80 + 참고 로봇 80 = 720회."""
    rs = []
    for m in MARGINS:
        for e in ERRORS:
            rs += [(group(1, m, e), "SA", c, k, 1, m, e) for c in ROBOTS for k in SEEDS_SA]
        rs += [(group(1, m, "E0"), "SB", c, k, 1, m, "E0") for c in ROBOTS for k in SEEDS_SB]
        rs += [(group(1, m, "E0"), "SC", c, k, 1, m, "E0") for c in ROBOTS for k in SEEDS_SC]
        rs += [(group(1, m, "E0"), "SA", REF, k, 1, m, "E0") for k in SEEDS_SA]
    return rs


def runs_phase2(plan):
    """plan = {"walk_margins": [m, ...], "w2_cells": [[E, m], ...]} (analyze_v8.py --phase2가 1단계 결과로 쓴다)."""
    rs = []
    for m in plan["walk_margins"]:
        rs += [(group(1, m, "E0"), "SAw", c, k, 1, m, "E0") for c in ROBOTS for k in SEEDS_SA]
    for e, m in plan["w2_cells"]:
        rs += [(group(2, m, e), "SA", c, k, 2, m, e) for c in ROBOTS for k in SEEDS_W2]
    return rs


def order(rs):
    seeds = sorted({r[3] for r in rs})
    out = []
    for k in seeds:
        block = [r for r in rs if r[3] == k]
        random.Random(k).shuffle(block)
        out += block
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "order":
        rs = runs_phase1() if sys.argv[2] == "1" else runs_phase2(json.load(open(sys.argv[3])))
        for g, s, c, k, w, m, e in order(rs):
            print(f"{g}\t{s}\t{c}\t{k}\t{w}\t{m}\t{e}")
    else:
        rs = runs_phase1()
        n = {}
        for r in rs:
            n[(r[0], r[1], r[2])] = n.get((r[0], r[1], r[2]), 0) + 1
        for key in sorted(n):
            print(*key, n[key])
        print("1단계 합계", len(rs))
