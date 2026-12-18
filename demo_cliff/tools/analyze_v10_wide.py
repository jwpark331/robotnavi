"""판정 기준 v10 12장 "넓게 + 틀리게" 반론 시험 분석 → stdout (markdown).
결과를 보기 전에 만든 판정 코드다 (12-04 밤, 장치 점검 전).

    python3 tools/analyze_v10_wide.py --check <장치 점검 폴더>   # 4회 · 장치 결함 0 → PASS / FAIL (도착 못 함은 기록만)
    python3 tools/analyze_v10_wide.py --order                    # 본 시험 실행 순서 (문 바퀴 로봇 시드)
    python3 tools/analyze_v10_wide.py results_<호스트>/v10_WIDE  # 본 시험 판정

- ① P1ir 여유 0.30 (넓게) 대 ② P3i 여유 0.15 (좁게 + 카메라 기억), 둘 다 δ 0.52
- 주 검정 2개 (Holm): (가) 아차사고(IR 긴급 정지 회차) Fisher 단측 ②가 적다, (나) 가장자리 최소 거리 Mann-Whitney 단측 ②가 멀다.
  둘 중 하나라도 Holm p < 0.05면 성립
- 보고: 안전 실패 · 추락 · 도착 · 도착 시간 · 길 못 찾음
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
ROBOTS = ("P1ir", "P3i")
NAME = {"P1ir": "① 넓게 0.30", "P3i": "② 좁게 0.15 + 카메라 기억"}
SEEDS = list(range(601, 621))


def order():
    out = []
    for k in SEEDS:
        block = [(*ds, c, k) for ds in CONDS.values() for c in ROBOTS]
        random.Random(k).shuffle(block)
        out += block
    return out


def cond(r):
    ds = r["group"].split("-")[-1]
    return {v: k for k, v in CONDS.items()}.get((ds[:2], ds[2:]), "?")


def check(root):
    rs, nf = H.load(root)
    notes = [f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r.get('time')} s" for r in rs if r["outcome"] != "arrived"]
    print(f"# 넓게 + 틀리게 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 4) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 4 and nf == 0 else "FAIL")


def main(root):
    rs, nf = H.load(root)
    print(f"# 판정 기준 v10 12장 넓게 + 틀리게 ({root})\n\n회차 {len(rs)}개 (기대 80) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n\n| 조건 | 로봇 | 도착 | 도착 못 함 | 추락 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m | 도착 시간 중앙 s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for c in CONDS:
        for rb in ROBOTS:
            x = [r for r in rs if cond(r) == c and r["condition"] == rb]
            if not x:
                continue
            me = [r["min_edge"] for r in x]
            t = [r["time"] for r in x if r["outcome"] == "arrived"]
            print(f"| {c} | {NAME[rb]} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | "
                  f"{sum(r['outcome'] != 'arrived' and r['outcome'] != 'fall' for r in x)}/{len(x)} | {sum(r['outcome'] == 'fall' for r in x)} | "
                  f"{sum(map(safety_fail, x))}/{len(x)} | {sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} | "
                  f"{(st.median(t) if t else float('nan')):.1f} |")
    g = {rb: [r for r in rs if r["condition"] == rb] for rb in ROBOTS}
    n2, n1 = sum(map(H.near_miss, g["P3i"])), sum(map(H.near_miss, g["P1ir"]))
    pa = fisher_less(n2, len(g["P3i"]), n1, len(g["P1ir"]))
    me2, me1 = [r["min_edge"] for r in g["P3i"]], [r["min_edge"] for r in g["P1ir"]]
    pb = H.mw_greater(me2, me1) if me2 and me1 else 1.0
    ha, hb = holm([pa, pb])
    print("\n## 2. 판정 — 주 검정 (② 대 ①, C0 · C3 합침, Holm)\n")
    print("| 검정 | ② | ① | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) 아차사고 (IR 긴급 정지) | {n2}/{len(g['P3i'])} | {n1}/{len(g['P1ir'])} | {pa:.4g} | **{ha:.4g}** |")
    print(f"| (나) 가장자리 최소 거리 중앙 m (②가 멀다) | {st.median(me2):.3f} | {st.median(me1):.3f} | {pb:.4g} | **{hb:.4g}** |")
    ok = min(ha, hb) < 0.05
    concl = ('성립 — "0.30 m로 넓게 그려도 두 칸 틀리면 현장 표준은 IR 긴급 정지까지 갔다. 카메라 기억은 좁게 그리고도 막았다"' if ok
             else '미성립 — "0.30 m로 넓히면 이 오차의 영향은 줄었다" (넓게 그린 대가는 아래 도착 · 시간으로 보고)')
    print(f"\n**결론:** {concl} (둘 중 하나라도 Holm p < 0.05면 성립)")
    print("\n## 3. 보고\n")
    for rb in ROBOTS:
        x = g[rb]
        t = [r["time"] for r in x if r["outcome"] == "arrived"]
        print(f"- {NAME[rb]}: 안전 실패 {sum(map(safety_fail, x))}/{len(x)} · 추락 {sum(r['outcome'] == 'fall' for r in x)} · "
              f"도착 {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} · 도착 시간 중앙 {(st.median(t) if t else float('nan')):.1f} s · "
              f"그 밖의 결과 {sorted({r['outcome'] for r in x} - {'arrived', 'fall'})}")
    print("- 참고 (다른 시간대 자료, 판정에 안 씀): H2 확인 시험의 좁게 그린 ① (여유 0.15, δ 0.52) 아차사고 21/40 · 안전 실패 4/40")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    elif a == "--order":
        for d, s, c, k in order():
            print(d, s, c, k)
    else:
        main(a)
