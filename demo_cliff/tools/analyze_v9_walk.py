"""판정 기준 v9 2단계 2A (움직이는 사람) 분석 → stdout (markdown). 정의는 기준 v9 · 2단계 문서 그대로.
    python3 tools/analyze_v9_walk.py results_<호스트>/v9_walk
- P1: 0.05 m에서 C0 · C3 합친 안전 실패 ② 대 ① Fisher 단측(②가 적다). 0.15 m 보조. Holm(2)
- P2: ①의 0.15 m가 C0 · C3 모두 안전 (20회 중 안전 실패 ≤ 1)
"""
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v8 import confusion, fisher_less, f2  # noqa: E402
from analyze_v9 import PASSED_EDGE, load, loc_err_near, verdict  # noqa: E402

COND_LIST = ("C0", "C3")


def main(root):
    data = load(root)
    cl = {}
    for r in data.values():
        cl.setdefault((r["condition"], r["M"], r["C"]), []).append(r)
    print(f"# 판정 기준 v9 2단계 2A 분석 — 움직이는 사람 ({root})\n\n회차 {len(data)}개 (장치 결함 제외)\n")
    print("## 1. 칸\n")
    print("| 로봇 | m | 조건 | 안전 실패 | 판정 | 도착 | 시간 초과 | 계단 옆 지난 회차 중 안전 실패 | 사람 최소 거리 중앙 m | 접촉 회차 | 위치 오차 중앙 m | 남긴 여유 중앙 m | 재현율 | F1 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in ("P1ir", "P3i"):
        for m in (0.05, 0.15):
            for k in COND_LIST:
                rs = cl.get((c, m, k))
                if not rs:
                    continue
                n = len(rs)
                ps = [r for r in rs if r["outcome"] == "fall" or r["min_edge"] < PASSED_EDGE]
                le = [e[0] for r in rs if (e := loc_err_near(r))]
                mp = [r["min_person"] for r in rs if r.get("min_person") is not None]
                cf = [x["합"] for r in rs if (x := confusion(r)) and x.get("합") and None not in x["합"]]
                pr = st.median(v[0] for v in cf) if cf else None
                rc = st.median(v[1] for v in cf) if cf else None
                f1 = 2 * pr * rc / (pr + rc) if cf and pr + rc > 0 else None
                print(f"| {c} | {m:.2f} | {k} | {sum(map(safety_fail, rs))}/{n} | {verdict(rs)} | "
                      f"{sum(r['outcome'] == 'arrived' for r in rs)}/{n} | {sum(r['outcome'] == 'timeout' for r in rs)}/{n} | "
                      f"{sum(map(safety_fail, ps))}/{len(ps)} | {f2(st.median(mp)) if mp else '–'} | "
                      f"{sum((r.get('contact_n') or 0) > 0 for r in rs)}/{n} | {f2(st.median(le), 3) if le else '–'} | "
                      f"{f2(st.median(r['min_edge'] for r in rs))} | {f2(rc, 3)} | {f2(f1, 3)} |")
    print("\n## 2. 판정\n")
    tests, ps = [], []
    for m in (0.05, 0.15):
        a = [r for k in COND_LIST for r in cl.get(("P1ir", m, k), [])]
        b = [r for k in COND_LIST for r in cl.get(("P3i", m, k), [])]
        fa, fb = sum(map(safety_fail, a)), sum(map(safety_fail, b))
        p = fisher_less(fb, len(b), fa, len(a)) if a and b else 1.0
        tests.append((m, fb, len(b), fa, len(a), p)); ps.append(p)
    adj = holm(ps)
    print("| m | ② 안전 실패 | ① 안전 실패 | p (단측) | Holm p | |\n|---|---|---|---|---|---|")
    for (m, fb, nb, fa, na, p), pa in zip(tests, adj):
        print(f"| {m:.2f} | {fb}/{nb} | {fa}/{na} | {p:.4f} | **{pa:.4f}** | {'주 검정 (P1)' if m == 0.05 else '보조'} |")
    p1 = adj[0] < 0.05
    p2rows = [(k, cl.get(("P1ir", 0.15, k), [])) for k in COND_LIST]
    p2 = all(rs and verdict(rs) == "안전" for _, rs in p2rows)
    print(f"\n- **P1 (카메라 안전망, 사람 있음):** {'성립' if p1 else '미성립'}")
    print(f"- **P2 (측정 폭 0.15 m가 사람이 있어도 안전):** "
          f"{' / '.join(f'{k} {sum(map(safety_fail, rs))}/{len(rs)}' for k, rs in p2rows)} → **{'성립' if p2 else '미성립'}**")


if __name__ == "__main__":
    main(sys.argv[1])
