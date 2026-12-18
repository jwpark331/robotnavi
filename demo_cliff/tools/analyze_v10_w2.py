"""판정 기준 v10 9장 — 월드 2 H2 재현 분석 → stdout (markdown). 정의 · 검정은 월드 1 H2 확인 시험(analyze_v10_h2.py)과 같다.

    python3 tools/analyze_v10_w2.py --calib <보정 폴더>       # e_max2 · m_cal2 (기준 v9 3장 규칙) → 마지막 줄 "M_CAL2<TAB>값<TAB>e_max"
    python3 tools/analyze_v10_w2.py --check <장치 점검 폴더>   # PASS / FAIL
    python3 tools/analyze_v10_w2.py --order                    # 재현 시험 실행 순서 (δ D S 로봇 시드)
    python3 tools/analyze_v10_w2.py results_<호스트>/v10_W2    # 재현 판정 (기준 v10 9장)
"""
import math
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v8 import edge_dist, f2, fisher_less, track  # noqa: E402

SEEDS = list(range(641, 651))
CAL_MARGINS = (0.05, 0.15, 0.30, 0.50)
NEAR = 2.0
COND_OF = {("D0", "S0"): "C0", ("D0", "S1"): "C1", ("D1", "S0"): "C2", ("D1", "S1"): "C3"}


def loc_err_max(r):
    es = [math.hypot(p["est"][0] - p["gt"][0], p["est"][1] - p["gt"][1]) for p in track(r)
          if p.get("est") and edge_dist(p["gt"][0], p["gt"][1], 2) <= NEAR]
    return max(es) if es else None


def calib(root):
    rs, nf = H.load(root)
    rows = []
    for r in rs:
        e = loc_err_max(r)
        ds = r["group"].split("-")[-1]
        if e is not None:
            rows.append((COND_OF.get((ds[:2], ds[2:]), "?"), r["seed"], e, r["outcome"]))
    e_max = max(x[2] for x in rows)
    m_cal = next((m for m in CAL_MARGINS if m >= e_max - 0.10 - 1e-9), None)
    print(f"# 월드 2 보정 (기준 v10 9장 · v9 3장 규칙)\n\n보정 회차 {len(rows)}개 · 장치 결함 {nf}개 · 도착 {sum(x[3] == 'arrived' for x in rows)}\n")
    print("| 조건 | 회차 | 회차 최대 위치 오차 중앙 m | 최대 m |\n|---|---|---|---|")
    for c in sorted({x[0] for x in rows}):
        es = [x[2] for x in rows if x[0] == c]
        print(f"| {c} | {len(es)} | {f2(st.median(es), 3)} | {f2(max(es), 3)} |")
    print(f"\n- e_max2 = {e_max:.3f} m → e_max2 − 0.10 = {e_max - 0.10:.3f} m → **m_cal2 = {f2(m_cal) if m_cal else '0.50으로도 부족'}**")
    print(f"M_CAL2\t{m_cal}\t{e_max:.3f}")


def order():
    out = []
    for k in SEEDS:
        block = [(d, *ds, c, k) for d in H.DELTAS for ds in H.CONDS.values() for c in H.ROBOTS]
        random.Random(k).shuffle(block)
        out += block
    return out


def main(root):
    rs, nf = H.load(root)
    R = {}
    for r in rs:
        d, c = H.tag(r)
        R[(d, c, r["condition"], r["seed"])] = r
    print(f"# 판정 기준 v10 9장 — 월드 2 H2 재현 ({root})\n\n회차 {len(rs)}개 (기대 80) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n\n| δ | 조건 | 로봇 | 도착 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m |\n|---|---|---|---|---|---|---|---|")
    for d in H.DELTAS:
        for c in H.CONDS:
            for rb in H.ROBOTS:
                x = [R[k] for k in R if k[:3] == (d, c, rb)]
                if x:
                    me = [r["min_edge"] for r in x]
                    print(f"| {d} | {c} | {rb} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | {sum(map(safety_fail, x))}/{len(x)} | "
                          f"{sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} |")
    g = lambda d, rb: [R[k] for k in R if k[0] == d and k[2] == rb]  # noqa: E731
    a2, a1 = g(0.52, "P3i"), g(0.52, "P1ir")
    n2, n1 = sum(map(H.near_miss, a2)), sum(map(H.near_miss, a1))
    pa = fisher_less(n2, len(a2), n1, len(a1))
    dl = {rb: [R[(0.26, c, rb, k)]["min_edge"] - R[(0.52, c, rb, k)]["min_edge"]
               for c in H.CONDS for k in SEEDS if (0.26, c, rb, k) in R and (0.52, c, rb, k) in R] for rb in H.ROBOTS}
    pb = H.mw_greater(dl["P1ir"], dl["P3i"]) if dl["P1ir"] and dl["P3i"] else 1.0
    ha, hb = holm([pa, pb])
    m2, m1 = (st.median(dl["P3i"]) if dl["P3i"] else float("nan")), (st.median(dl["P1ir"]) if dl["P1ir"] else float("nan"))
    print("\n## 2. 재현 판정 (주 검정 2개, Holm)\n\n| 검정 | ② | ① | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) 아차사고, δ 0.52, C0 · C3 | {n2}/{len(a2)} | {n1}/{len(a1)} | {pa:.4g} | **{ha:.4g}** |")
    print(f"| (나) 여유 감소 Δ 중앙 m | {m2:.3f} (n {len(dl['P3i'])}) | {m1:.3f} (n {len(dl['P1ir'])}) | {pb:.4g} | **{hb:.4g}** |")
    same_dir = (n2 < n1) or (m2 < m1)
    against = (n2 > n1) and (m2 > m1)
    if min(ha, hb) < 0.05:
        concl = "재현됨 — \"다른 건물(월드 2)에서도 같았다\""
    elif against:
        concl = "재현 안 됨 (방향이 반대)"
    elif same_dir:
        concl = "방향은 같았으나 10회로는 확인 못 함"
    else:
        concl = "재현 안 됨 (차이 없음)"
    print(f"\n**결론:** {concl}")
    print("\n## 3. 보고 (판정에 안 씀)\n")
    for d in H.DELTAS:
        x2, x1 = g(d, "P3i"), g(d, "P1ir")
        print(f"- δ {d}: 안전 실패 ② {sum(map(safety_fail, x2))}/{len(x2)} · ① {sum(map(safety_fail, x1))}/{len(x1)} · "
              f"아차사고 ② {sum(map(H.near_miss, x2))}/{len(x2)} · ① {sum(map(H.near_miss, x1))}/{len(x1)} · "
              f"추락 ② {sum(r['outcome'] == 'fall' for r in x2)} · ① {sum(r['outcome'] == 'fall' for r in x1)}")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--calib":
        calib(sys.argv[2])
    elif a == "--check":
        H.check(sys.argv[2])
    elif a == "--order":
        for d, ds, sl, c, k in order():
            print(d, ds, sl, c, k)
    else:
        main(a)
