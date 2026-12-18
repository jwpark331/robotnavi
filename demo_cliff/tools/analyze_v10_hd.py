"""판정 기준 v10 19장 (한 칸 어긋남 + 사람) — H3 판정 코드를 두 로봇으로 줄인 것. 원래 설명:
판정 기준 v10 H3 (사람을 피하다 가장자리로 밀림 — HuNavSim 사람 6명) 분석 → stdout (markdown). 기준 v10 3장 H3 · 4 · 4-2 · 5장.
결과를 보기 전에 만든 판정 코드다 (12-04 17:45, 본 시험 시작 전).

    python3 tools/analyze_v10_h3.py --check <장치 점검 폴더>   # 장치 결함 0 · 결과 없는 회차 0 → PASS / FAIL (시간 초과 · 주행 포기는 기록만)
    python3 tools/analyze_v10_h3.py --order                    # 본 시험 실행 순서 (문 바퀴 로봇 시드)
    python3 tools/analyze_v10_h3.py results_<호스트>/v10_H3    # 본 시험 판정

- 안전 실패: 추락 또는 중심이 실제 가장자리 0.15 m 안. 아차사고: 회차 안에 IR 긴급 정지가 한 번이라도 (analyze_v10_h2와 같음)
- 시간 초과 · 주행 포기(사람에게 막힘)는 결과로 센다 — 회차에서 빼지 않는다
- 주 검정 2개 (H3 끼리 Holm): C0 · C3 합친 ② 대 ① (40 대 40), Fisher 정확 검정 단측(②가 적다) — (가) 안전 실패, (나) 아차사고.
  둘 중 하나라도 Holm p < 0.05면 성립
- 보조 (따로 Holm): ② 대 ③ 같은 두 검정. 보고: 가장 가까이 간 거리 Mann-Whitney 단측(②가 멀다), 도착 · 시간 초과 · 사람과의 최소 거리 · 접촉
"""
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v8 import fisher_less  # noqa: E402

CONDS = {"C0": ("D0", "S0"), "C3": ("D1", "S1")}
ROBOTS = ("P1ir", "P3i")          # ① 현장 표준 · ② 카메라 기억 · ③ 단일 프레임 카메라
NAME = {"P1ir": "①", "P3i": "②", "P2i": "③"}
SEEDS = list(range(601, 621))


def order():
    out = []
    for k in SEEDS:
        block = [(*ds, c, k) for ds in CONDS.values() for c in ROBOTS]
        random.Random(k).shuffle(block)
        out += block
    return out


def check(root):
    rs, nf = H.load(root)
    notes = [f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r.get('time')} s" for r in rs if r["outcome"] != "arrived"]
    print(f"# H3 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 2) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 2 and nf == 0 else "FAIL")


def main(root):
    rs, nf = H.load(root)
    R = {}
    for r in rs:
        _, c = H.tag(r)
        R[(c, r["condition"], r["seed"])] = r
    print(f"# 판정 기준 v10 19장 한 칸 어긋남 + 사람 본 시험 ({root})\n\n회차 {len(rs)}개 (기대 80) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n")
    print("| 조건 | 로봇 | 도착 | 시간 초과 · 주행 포기 | 추락 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m | 사람과 최소 거리 중앙 m | 접촉 회차 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for c in CONDS:
        for rb in ROBOTS:
            x = [R[k] for k in R if k[:2] == (c, rb)]
            if not x:
                continue
            me = [r["min_edge"] for r in x]
            mp = [r["min_person"] for r in x if r.get("min_person") is not None]
            print(f"| {c} | {NAME[rb]} {rb} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | "
                  f"{sum(r['outcome'] in ('timeout', 'failed') for r in x)}/{len(x)} | {sum(r['outcome'] == 'fall' for r in x)} | "
                  f"{sum(map(safety_fail, x))}/{len(x)} | {sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} | "
                  f"{(st.median(mp) if mp else float('nan')):.2f} | {sum(1 for r in x if r.get('contact_n'))} |")
    g = {rb: [R[k] for k in R if k[1] == rb] for rb in ROBOTS}

    def tests(a, b):
        sa, sb = sum(map(safety_fail, g[a])), sum(map(safety_fail, g[b]))
        na, nb = sum(map(H.near_miss, g[a])), sum(map(H.near_miss, g[b]))
        p1 = fisher_less(sa, len(g[a]), sb, len(g[b]))
        p2 = fisher_less(na, len(g[a]), nb, len(g[b]))
        h1, h2 = holm([p1, p2])
        return (sa, sb, p1, h1), (na, nb, p2, h2)

    print("\n## 2. 판정 — 카메라 기억 대 현장 표준 (C0 · C3 합침, Holm)\n")
    n2, n1 = sum(map(H.near_miss, g["P3i"])), sum(map(H.near_miss, g["P1ir"]))
    pa = fisher_less(n2, len(g["P3i"]), n1, len(g["P1ir"]))
    me2, me1 = [r["min_edge"] for r in g["P3i"]], [r["min_edge"] for r in g["P1ir"]]
    pb = H.mw_greater(me2, me1) if me2 and me1 else 1.0
    ha, hb = holm([pa, pb])
    print("| 검정 | 카메라 기억 | 현장 표준 | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) IR 개입 | {n2}/{len(g['P3i'])} | {n1}/{len(g['P1ir'])} | {pa:.4g} | **{ha:.4g}** |")
    print(f"| (나) 가장자리 최소 중앙 m | {st.median(me2):.3f} | {st.median(me1):.3f} | {pb:.4g} | **{hb:.4g}** |")
    ok = min(ha, hb) < 0.05
    print("\n**결론:** " + ("성립 — 현실 크기 오차(한 칸)도 사람과 겹치면 현장 표준은 마지막 방어선 쪽으로 더 갔고 카메라 기억은 여유를 지켰다" if ok
          else "미성립 — 한 칸 어긋남에 사람이 겹쳐도 차이는 보이지 않았다, 현실 크기 오차에서는 현장 표준도 버텼다"))
    for rb in ROBOTS:
        x = g[rb]
        t = [r["time"] for r in x if r["outcome"] == "arrived"]
        print(f"- {NAME[rb]} {rb}: 안전 실패 {sum(map(safety_fail, x))} · 추락 {sum(r['outcome'] == 'fall' for r in x)} · 도착 {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} · "
              f"도착 시간 중앙 {(st.median(t) if t else float('nan')):.1f} s")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    elif a == "--order":
        for d, s, c, k in order():
            print(d, s, c, k)
    else:
        main(a)
