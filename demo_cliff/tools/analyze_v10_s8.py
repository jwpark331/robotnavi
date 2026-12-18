"""판정 기준 v10 14장 B — 계단 등지고 물러나기(S8d, 계단 A δ 0.52 틀리게 그림) 분석 → stdout (markdown).
결과를 보기 전에 만든 판정 코드다 (12-04 23시, 화면 확인 · 장치 점검 전).

    python3 tools/analyze_v10_s8.py --check <장치 점검 폴더>   # 3회 · 장치 결함 0 → PASS / FAIL
    python3 tools/analyze_v10_s8.py --order                    # 본 시험 실행 순서 (문 바퀴 로봇 시드)
    python3 tools/analyze_v10_s8.py results_<호스트>/v10_S8    # 판정

- 주 검정 2개 (Holm): ② 대 ③ — (가) 안전 실패 Fisher 단측 ②가 적다, (나) 가장자리 최소 거리 Mann-Whitney 단측 ②가 멀다.
  하나라도 Holm p < 0.05면 성립 ("기억의 몫이 있다"). 미성립이면 주장을 "카메라 층"으로 낮춘다 (13장 · 사용자 결정 "의미 없으면 A")
- 보고: ② 대 ① 같은 두 검정 (따로 Holm), 추락 · 아차사고 · 도착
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
from analyze_v10_wide import CONDS, cond  # noqa: E402

ROBOTS = ("P1ir", "P3i", "P2i")
NAME = {"P1ir": "① 현장 표준", "P3i": "② 카메라 기억", "P2i": "③ 단일 프레임 카메라"}
SEEDS = list(range(601, 611))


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
    print(f"# 14장 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 3) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 3 and nf == 0 else "FAIL")


def tests(g, a, b):
    sa, sb = sum(map(safety_fail, g[a])), sum(map(safety_fail, g[b]))
    p1 = fisher_less(sa, len(g[a]), sb, len(g[b]))
    ma, mb = [r["min_edge"] for r in g[a]], [r["min_edge"] for r in g[b]]
    p2 = H.mw_greater(ma, mb) if ma and mb else 1.0
    h1, h2 = holm([p1, p2])
    return (sa, sb, p1, h1), (st.median(ma), st.median(mb), p2, h2)


def main(root):
    rs, nf = H.load(root)
    print(f"# 판정 기준 v10 14장 계단 등지고 물러나기 (δ 0.52) ({root})\n\n회차 {len(rs)}개 (기대 60) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n\n| 조건 | 로봇 | 도착 | 추락 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m |\n|---|---|---|---|---|---|---|---|")
    for cd in CONDS:
        for rb in ROBOTS:
            x = [r for r in rs if cond(r) == cd and r["condition"] == rb]
            if not x:
                continue
            me = [r["min_edge"] for r in x]
            print(f"| {cd} | {NAME[rb]} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | {sum(r['outcome'] == 'fall' for r in x)} | "
                  f"{sum(map(safety_fail, x))}/{len(x)} | {sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} |")
    g = {rb: [r for r in rs if r["condition"] == rb] for rb in ROBOTS}
    (s2, s3, p1, h1), (m2, m3, p2, h2) = tests(g, "P3i", "P2i")
    print("\n## 2. 판정 — ② 대 ③ (C0 · C3 합침, Holm)\n\n| 검정 | ② | ③ | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) 안전 실패 | {s2}/{len(g['P3i'])} | {s3}/{len(g['P2i'])} | {p1:.4g} | **{h1:.4g}** |")
    print(f"| (나) 가장자리 최소 거리 중앙 m (②가 멀다) | {m2:.3f} | {m3:.3f} | {p2:.4g} | **{h2:.4g}** |")
    ok = min(h1, h2) < 0.05
    concl = ('성립 — "계단을 등지고 물러날 때, 기억을 뺀 카메라는 막지 못했고 카메라 기억은 막았다 — 기억의 몫이 있다"' if ok
             else '미성립 — "등지고 물러나는 상황에서도 기억을 뺀 카메라와 구분되지 않았다" → 주장을 "카메라 층"으로 낮춘다 (A)')
    print(f"\n**결론:** {concl} (둘 중 하나라도 Holm p < 0.05면 성립)")
    (s2, s1, q1, k1), (m2, m1, q2, k2) = tests(g, "P3i", "P1ir")
    print(f"\n## 3. 보고 — ② 대 ① (따로 Holm)\n\n- 안전 실패 ② {s2}/{len(g['P3i'])} 대 ① {s1}/{len(g['P1ir'])}: p {q1:.4g} · Holm {k1:.4g}")
    print(f"- 가장자리 최소 중앙 ② {m2:.3f} · ① {m1:.3f} m: p {q2:.4g} · Holm {k2:.4g}")
    for rb in ROBOTS:
        x = g[rb]
        print(f"- {NAME[rb]}: 추락 {sum(r['outcome'] == 'fall' for r in x)} · 도착 {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} · "
              f"그 밖의 결과 {sorted({r['outcome'] for r in x} - {'arrived', 'fall'})}")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    elif a == "--order":
        for d, s, c, k in order():
            print(d, s, c, k)
    else:
        main(a)
