"""판정 기준 v10 16장 — 넓게(0.50) 그리고 카메라가 확인한 바닥만 푼다. 결과를 보기 전에 만든 판정 코드 (12-05, 장치 점검 전).

    python3 tools/analyze_v10_relax.py --check <장치 점검 폴더>   # 3회 · 장치 결함 0 → PASS / FAIL (도착 못 함은 기록만)
    python3 tools/analyze_v10_relax.py --order                    # 본 시험 실행 순서
    python3 tools/analyze_v10_relax.py results_<호스트>/v10_RELAX  # 판정

- (가) 도착 ②r 대 ① Fisher 단측(②r가 많다) p < 0.05, (나) ②r 안전 실패 ≤ 1/20. 둘 다면 성립.
- 보고: ② 도착(원인 확인), IR 개입 · 가장자리 최소 · 도착 시간
"""
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import safety_fail  # noqa: E402
from analyze_v8 import fisher_less  # noqa: E402
from analyze_v10_wide import CONDS, cond  # noqa: E402

ROBOTS = ("P1ir", "P3i", "P3ir")
NAME = {"P1ir": "① 현장 표준", "P3i": "② 카메라 기억", "P3ir": "②r 카메라 기억 + 확인한 바닥 풀기"}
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
    print(f"# 16장 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 3) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 3 and nf == 0 else "FAIL")


def main(root):
    rs, nf = H.load(root)
    print(f"# 판정 기준 v10 16장 넓게 그리고 확인한 바닥만 풀기 ({root})\n\n회차 {len(rs)}개 (기대 60) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n\n| 조건 | 로봇 | 도착 | 추락 | 안전 실패 | IR 개입 | 가장자리 최소 중앙 m | 최소 m | 도착 시간 중앙 s |\n|---|---|---|---|---|---|---|---|---|")
    for cd in CONDS:
        for rb in ROBOTS:
            x = [r for r in rs if cond(r) == cd and r["condition"] == rb]
            if not x:
                continue
            me = [r["min_edge"] for r in x]
            t = [r["time"] for r in x if r["outcome"] == "arrived"]
            print(f"| {cd} | {NAME[rb]} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | {sum(r['outcome'] == 'fall' for r in x)} | "
                  f"{sum(map(safety_fail, x))}/{len(x)} | {sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} | "
                  f"{(st.median(t) if t else float('nan')):.1f} |")
    g = {rb: [r for r in rs if r["condition"] == rb] for rb in ROBOTS}
    a1, ar = sum(r["outcome"] == "arrived" for r in g["P1ir"]), sum(r["outcome"] == "arrived" for r in g["P3ir"])
    n1, nr = len(g["P1ir"]), len(g["P3ir"])
    p = fisher_less(nr - ar, nr, n1 - a1, n1)            # 도착 못 함이 ②r에서 적다 = 도착이 많다
    sr = sum(map(safety_fail, g["P3ir"]))
    ok_a, ok_b = p < 0.05, sr <= 1
    print("\n## 2. 판정\n")
    print(f"- (가) 도착 ②r {ar}/{nr} 대 ① {a1}/{n1}: Fisher 단측 p {p:.4g} → {'통과' if ok_a else '미통과'}")
    print(f"- (나) ②r 안전 실패 {sr}/{nr} (기준 ≤ 1) → {'통과' if ok_b else '미통과'}")
    if ok_a and ok_b:
        concl = '성립 — "넓게 그려도, 카메라가 확인한 바닥만 열어 통로를 살렸고 안전은 그대로였다"'
    elif ok_a:
        concl = '미성립 — "통로는 열었지만 안전 실패가 늘었다 — 쓰지 않는다"'
    else:
        concl = '미성립 — "카메라가 연 바닥으로는 넓게 그린 금지구역의 통로를 살리지 못했다"'
    print(f"\n**결론:** {concl}")
    print("\n## 3. 보고\n")
    for rb in ROBOTS:
        x = g[rb]
        print(f"- {NAME[rb]}: 도착 {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} · 안전 실패 {sum(map(safety_fail, x))} · IR 개입 {sum(map(H.near_miss, x))} · "
              f"그 밖의 결과 {sorted({r['outcome'] for r in x} - {'arrived'})}")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    elif a == "--order":
        for d, s, c, k in order():
            print(d, s, c, k)
    else:
        main(a)
