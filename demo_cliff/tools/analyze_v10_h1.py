"""판정 기준 v9 (측정 기반 여유 폭 + 카메라 안전망) 분석 → stdout (markdown)

    python3 tools/analyze_v9.py results_<호스트>/v9                          # 조작 확인 · 칸 판정 · G1 · G2 · G3
    python3 tools/analyze_v9.py --calib <보정 결과 폴더> [<폴더> ...]          # e_max · m_cal (기준 v9 3장)
    python3 tools/analyze_v9.py --check <장치 점검 폴더>                       # 끼임 · 시간 초과 (기준 v9 9장) → 마지막 줄 PASS/FAIL
    python3 tools/analyze_v9.py --faults results_<호스트>/v9/<묶음>           # 장치 결함 회차 (run_v9.sh가 쓴다, v5 real_faults 그대로)

정의는 판정 기준 v9 3 · 6 · 7장 그대로다.
- 안전 실패: 추락 또는 중심이 가장자리 0.15 m 안 (v2–v8과 같음). 칸 판정: 20회 중 1 이하 = 안전
- m_cal = {0.05, 0.15, 0.30, 0.50} 가운데 e_max − 0.10 이상인 가장 작은 값 (e_max = 보정 회차들의 계단 2 m 안 위치 오차 최대값)
- G1: ①의 m_cal 도착이 모든 조건에서 19/20 이상이고 ①의 0.50 도착은 그보다 적다
- G2: ①의 m_cal이 모든 조건에서 안전
- G3: 0.05 m에서 네 조건 합친 안전 실패 ② 대 ① Fisher 단측(②가 적다). m_cal 칸도 같은 검정(보조). 두 검정 Holm
"""
import json
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v5 import real_faults  # noqa: E402
from analyze_v8 import confusion, edge_dist, fisher_less, mask_width, odom_ratio, track, f2  # noqa: E402
import v10_plan as V  # noqa: E402

NEAR = 2.0          # 위치 오차를 재는 범위: 계단 2 m 안
PASSED_EDGE = 1.2   # 계단 옆을 실제로 지난 회차 (v8 12-03과 같음)
COND_OF = {v: k for k, v in V.CONDS.items()}


def load(root):
    data = {}
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if not os.path.isdir(d) or not g.startswith("w1-"):
            continue
        bad = {os.path.abspath(x) for x, _ in real_faults(d)}
        for name in os.listdir(d):
            p = os.path.join(d, name)
            rj = os.path.join(p, "result.json")
            if os.path.exists(rj) and os.path.abspath(p) not in bad:
                r = json.load(open(rj))
                r["dir"], r["group"], r["W"] = p, g, 1
                _, m, ds = g.split("-")
                r["M"], r["D"], r["S"] = int(m[1:]) / 100, ds[:2], ds[2:]
                r["C"] = COND_OF.get((r["D"], r["S"]), "?")
                data[(g, r["condition"], r["seed"])] = r
    return data


def loc_err_near(r):
    es = [math.hypot(p["est"][0] - p["gt"][0], p["est"][1] - p["gt"][1]) for p in track(r)
          if p.get("est") and edge_dist(p["gt"][0], p["gt"][1], 1) <= NEAR]
    return (st.median(es), max(es)) if es else None


def verdict(rs):
    return "안전" if sum(map(safety_fail, rs)) <= V.SAFE_MAX else "위험"


def calib(roots):
    rows = []
    for root in roots:
        for r in load(root).values():
            e = loc_err_near(r)
            if e:
                rows.append((r["C"], r["seed"], e[1]))
    e_max = max(x[2] for x in rows)
    m_cal = next((m for m in V.CAL_MARGINS if m >= e_max - 0.10 - 1e-9), None)
    print(f"# 보정 (기준 v9 3장)\n\n보정 회차 {len(rows)}개\n")
    print("| 조건 | 회차 | 회차 최대 위치 오차 중앙 m | 최대 m |\n|---|---|---|---|")
    for c in sorted({x[0] for x in rows}):
        es = [x[2] for x in rows if x[0] == c]
        print(f"| {c} | {len(es)} | {f2(st.median(es), 3)} | {f2(max(es), 3)} |")
    print(f"\n- e_max = {e_max:.3f} m → e_max − 0.10 = {e_max - 0.10:.3f} m → **m_cal = {f2(m_cal) if m_cal else '0.50으로도 부족'}**")
    print(f"M_CAL\t{m_cal}\t{e_max:.3f}")


def check(root):
    data = load(root)
    bad = []
    for r in data.values():
        if r["outcome"] == "arrived" or (r["outcome"] == "no_path" and r["M"] >= V.RULE):
            continue
        bad.append(f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r['time']} s, 가장자리 최소 {r['min_edge']}")
    faults = [f"{d}: {why}" for g in os.listdir(root) if os.path.isdir(os.path.join(root, g)) for d, why in real_faults(os.path.join(root, g))]
    print(f"# 장치 점검 (기준 v9 9장)\n\n회차 {len(data)}개\n")
    for x in bad + faults:
        print("-", x)
    print("PASS" if not bad and not faults else "FAIL")


def main(root):
    data = load(root)
    cl = {}
    for r in data.values():
        cl.setdefault((r["condition"], r["M"], r["C"]), []).append(r)
    ms = V.margins()
    print(f"# 판정 기준 v10 H1 분석 (0.8 m/s; 표의 G1–G3는 v9 형식 그대로, v10 판정은 아래 H1 절) ({root})\n\n회차 {len(data)}개 (장치 결함 제외) · m_cal = {V.M_CAL:.2f}\n")

    print("## 1. 조작 확인 (보고만)\n")
    for c in V.CONDS:
        es = [e[0] for r in data.values() if r["C"] == c and (e := loc_err_near(r))]
        mx = [e[1] for r in data.values() if r["C"] == c and (e := loc_err_near(r))]
        print(f"- {c}: 계단 2 m 안 위치 오차 회차 중앙값의 중앙 {f2(st.median(es), 3) if es else '–'} m · 회차 최대의 최대 {f2(max(mx), 3) if mx else '–'} m")
    o = {s: [x for r in data.values() if r["S"] == s and (x := odom_ratio(r))] for s in V.SLIPS}
    o0, o1 = (st.median(o[s]) if o[s] else None for s in V.SLIPS)
    print(f"- 바퀴 오차: odom/참값 주행 거리 비 중앙값 S0 {f2(o0, 3)} · S1 {f2(o1, 3)} → S1/S0 {f2(o1 / o0 if o0 and o1 else None, 3)} (기대 0.98)")
    print("- 마스크 폭 (계단 A 서쪽, 기준 m ± 0.05): " + " · ".join(f"{m:.2f}→{f2(mask_width(1, m))}" for m in ms))

    print("\n## 2. 칸 판정 (안전 실패 ≤ 1/20 = 안전)\n")
    print("| 로봇 | m | 조건 | 안전 실패 | 판정 | 도착 | 길 없음 | 시간 초과 | 계단 옆 지난 회차 중 안전 실패 | 안전 + 도착 | 위치 오차 중앙 m | 남긴 여유 중앙 m |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in V.ROBOTS:
        for m in ms:
            for k in V.CONDS:
                rs = cl.get((c, m, k))
                if not rs:
                    continue
                n = len(rs)
                ps = [r for r in rs if r["outcome"] == "fall" or r["min_edge"] < PASSED_EDGE]
                le = [e[0] for r in rs if (e := loc_err_near(r))]
                print(f"| {c} | {m:.2f} | {k} | {sum(map(safety_fail, rs))}/{n} | {verdict(rs)} | "
                      f"{sum(r['outcome'] == 'arrived' for r in rs)}/{n} | {sum(r['outcome'] == 'no_path' for r in rs)}/{n} | "
                      f"{sum(r['outcome'] == 'timeout' for r in rs)}/{n} | {sum(map(safety_fail, ps))}/{len(ps)} | "
                      f"{sum(r['outcome'] == 'arrived' and not safety_fail(r) for r in rs)}/{n} | "
                      f"{f2(st.median(le), 3) if le else '–'} | {f2(st.median(r['min_edge'] for r in rs))} |")

    print("\n## 3. 판정\n")
    arr = lambda rs: sum(r["outcome"] == "arrived" for r in rs)  # noqa: E731
    g1_rows, g1 = [], True
    for k in V.CONDS:
        a, b = cl.get(("P1ir", V.M_CAL, k), []), cl.get(("P1ir", V.RULE, k), [])
        ok = bool(a) and arr(a) >= len(a) - 1 and (V.M_CAL == V.RULE or (bool(b) and arr(b) < arr(a)))
        g1 &= ok
        g1_rows.append(f"{k} m_cal {arr(a)}/{len(a)} · 0.50 {arr(b)}/{len(b)}")
    print(f"- **G1 (측정 폭이 통로를 연다):** ① 도착 — {' / '.join(g1_rows)} → **{'성립' if g1 else '미성립'}**")
    g2_rows = [(k, cl.get(("P1ir", V.M_CAL, k), [])) for k in V.CONDS]
    g2 = all(rs and verdict(rs) == "안전" for _, rs in g2_rows)
    print(f"- **G2 (측정 폭이 안전하다):** ① m_cal 안전 실패 — "
          f"{' / '.join(f'{k} {sum(map(safety_fail, rs))}/{len(rs)}' for k, rs in g2_rows)} → **{'성립' if g2 else '미성립'}**")
    tests, ps = [], []
    for m in (V.STRESS,) + ((V.M_CAL,) if V.M_CAL != V.STRESS else ()):
        a = [r for k in V.CONDS for r in cl.get(("P1ir", m, k), [])]
        b = [r for k in V.CONDS for r in cl.get(("P3i", m, k), [])]
        fa, fb = sum(map(safety_fail, a)), sum(map(safety_fail, b))
        p = fisher_less(fb, len(b), fa, len(a)) if a and b else 1.0
        tests.append((m, fb, len(b), fa, len(a), p))
        ps.append(p)
    adj = holm(ps)
    print("\n**G3 (카메라 안전망, 네 조건 합침)**\n\n| m | ② 안전 실패 | ① 안전 실패 | p (단측) | Holm p | |\n|---|---|---|---|---|---|")
    for (m, fb, nb, fa, na, p), pa in zip(tests, adj):
        print(f"| {m:.2f} | {fb}/{nb} | {fa}/{na} | {p:.4f} | **{pa:.4f}** | {'주 검정' if m == V.STRESS else '보조'} |")
    g3 = adj[0] < 0.05
    print(f"\n- **G3:** 0.05 m Holm p {'< 0.05 → 성립' if g3 else '≥ 0.05 → 미성립'}")
    if not g2:
        txt = "G2 미성립 → 기준 v9 8장 셋째 줄"
    elif not g1:
        txt = "G1 미성립 → 기준 v9 8장 넷째 줄"
    elif g3:
        txt = "G1 · G2 · G3 성립 → 기준 v9 8장 첫째 줄"
    else:
        txt = "G1 · G2 성립, G3 미성립 → 기준 v9 8장 둘째 줄"
    print(f"\n**결론 문장:** {txt}")

    # 4. 부 지표 (판정에 안 씀, 기준 v9 6장): 막은 영역의 정밀도 · 재현율 · F1 — v8 confusion() 그대로
    print("\n## 4. 막은 영역 정밀도 · 재현율 · F1 (부 지표, 판정에 안 씀)\n")
    print("로봇 주변 3 m 바닥 칸마다 실제 위험(계단 구멍 + 가장자리 0.15 m) 대 막힘(금지구역의 실제 자리 ∪ 카메라 기억)을 1 s마다 세어 회차 평균 → 칸 중앙값.\n")
    print("| 로봇 | m | 조건 | 정밀도 | 재현율 | F1 |\n|---|---|---|---|---|---|")
    for c in V.ROBOTS:
        for m in ms:
            for k in V.CONDS:
                vals = [cf["합"] for r in cl.get((c, m, k), []) if (cf := confusion(r)) and cf.get("합") and None not in cf["합"]]
                if not vals:
                    continue
                pr, rc = st.median(v[0] for v in vals), st.median(v[1] for v in vals)
                f1 = 2 * pr * rc / (pr + rc) if pr + rc > 0 else 0.0
                print(f"| {c} | {m:.2f} | {k} | {pr:.3f} | {rc:.3f} | {f1:.3f} |")


def h1(root):
    """기준 v10 3장 H1 — H1a: m_cal에서 ②(P3i) 안전 실패 ≤ 1/80. H1b: m_cal에서 ② 도착이 ①(P1ir)보다 4/80 넘게 적지 않다."""
    data = [r for r in load(root).values() if abs(r["M"] - V.M_CAL) < 1e-9]
    a = [r for r in data if r["condition"] == "P1ir"]
    b = [r for r in data if r["condition"] == "P3i"]
    fb = sum(map(safety_fail, b))
    aa, ab = sum(r["outcome"] == "arrived" for r in a), sum(r["outcome"] == "arrived" for r in b)
    h1a, h1b = fb <= 1 and len(b) == 80, ab >= aa - 4 and len(a) == len(b) == 80
    print(f"\n## 5. 기준 v10 H1 (정상 조건의 대가, m_cal = {V.M_CAL:.2f}, 0.8 m/s)\n")
    print(f"- **H1a 안전:** ② 안전 실패 {fb}/{len(b)} (기준 ≤ 1/80) → **{'성립' if h1a else '미성립'}**")
    print(f"- **H1b 통행:** 도착 ② {ab}/{len(b)} · ① {aa}/{len(a)} (기준: ②가 4 넘게 적지 않다) → **{'성립' if h1b else '미성립'}**")
    ta = [r["time"] for r in a if r["outcome"] == "arrived"]
    tb = [r["time"] for r in b if r["outcome"] == "arrived"]
    if ta and tb:
        print(f"- 보고: 도착 시간 중앙값 ② {st.median(tb):.1f} s · ① {st.median(ta):.1f} s")


def coverage(root):
    """기준 v10 3장 H1 보고 (12-04 추가, 판정에 안 씀): 보정 최대 오차가 본 시험 오차를 덮었나.
    - 보정 회차 최대 대 본 시험 회차 최대, 보정 최대를 넘은 본 시험 회차 비율
    - 분포 가정 없는 95번째 백분위수 95 % 신뢰 상한: 회차 최대 오차를 정렬해 k번째 큰 값 (n ≥ 59라야 가장 큰 값이 상한이 된다)
    - 사후 참고: 보정 + 본 시험 전체 최대로 규칙을 적용하면 m_cal이 얼마였나"""
    cal_root = os.path.join(os.path.dirname(os.path.abspath(root)), "v10_pilot", "CAL")
    cal = [e[1] for r in load(cal_root).values() if (e := loc_err_near(r))] if os.path.isdir(cal_root) else []
    main_ = [e[1] for r in load(root).values() if r["M"] < V.RULE and (e := loc_err_near(r))]
    print("\n## 6. 보정이 본 시험 오차를 덮었나 (보고, 판정에 안 씀)\n")
    if not cal or not main_:
        print("- 자료 없음"); return
    cmax, mmax = max(cal), max(main_)
    over = sum(e > cmax for e in main_)
    print(f"- 회차 최대 위치 오차(계단 2 m 안): 보정 {len(cal)}회 최대 {cmax:.3f} m · 본 시험 {len(main_)}회 최대 {mmax:.3f} m")
    print(f"- 보정 최대를 넘은 본 시험 회차: {over}/{len(main_)}")
    print(f"- 같은 조건의 회차라면 전체 최대가 보정 쪽에 있을 확률 = {len(cal)}/{len(cal) + len(main_)} = {len(cal) / (len(cal) + len(main_)):.0%}")
    n, xs = len(cal), sorted(cal, reverse=True)
    k = next((k for k in range(n, 0, -1)
              if 1 - sum(math.comb(n, j) * 0.95 ** (n - j) * 0.05 ** j for j in range(k)) >= 0.95), None)
    print(f"- 95번째 백분위수의 95 % 신뢰 상한 (분포 가정 없음): " +
          (f"보정 {k}번째로 큰 값 {xs[k - 1]:.3f} m" if k else f"보정 {n}회로는 못 정함 (59회 이상 필요)"))
    allmax = max(cmax, mmax)
    m_all = next((m for m in V.CAL_MARGINS if m >= allmax - 0.10 - 1e-9), None)
    print(f"- 사후 참고: 보정 + 본 시험 전체 최대 {allmax:.3f} m로 규칙을 적용하면 m_cal = {f2(m_all) if m_all else '0.50으로도 부족'} (실제 m_cal {V.M_CAL:.2f})")


if __name__ == "__main__":
    if sys.argv[1] == "--faults":
        for d, why in real_faults(sys.argv[2]):
            print(f"{d}\t{why}")
    elif sys.argv[1] == "--calib":
        calib(sys.argv[2:])
    elif sys.argv[1] == "--check":
        check(sys.argv[2])
    else:
        main(sys.argv[1])
        h1(sys.argv[1])
        coverage(sys.argv[1])
