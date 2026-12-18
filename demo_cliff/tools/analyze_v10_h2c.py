"""판정 기준 v10 13장 기억의 몫 — H2 두 칸 틀림(δ 0.52, 여유 0.15)에서 ② 카메라 기억 대 ③ 단일 프레임 카메라 → stdout (markdown).
결과를 보기 전에 만든 판정 코드다 (12-04 23시, 장치 점검 전). ②는 12장 본 시험(v10_WIDE)의 P3i 40회, ③은 v10_H2C 40회.

    python3 tools/analyze_v10_h2c.py --check <장치 점검 폴더>   # 2회 · 장치 결함 0 → PASS / FAIL
    python3 tools/analyze_v10_h2c.py --order                    # 본 시험 실행 순서 (문 바퀴 로봇 시드)
    python3 tools/analyze_v10_h2c.py results_<호스트>           # 판정 (v10_WIDE · v10_H2C를 읽는다)

- 주 검정 2개 (Holm): (가) 아차사고 Fisher 단측 ②가 적다, (나) 가장자리 최소 거리 Mann-Whitney 단측 ②가 멀다. 하나라도 Holm p < 0.05면 성립
- 보고: 안전 실패 · 추락 · 도착 · 도착 시간
"""
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v8 import fisher_less  # noqa: E402
from analyze_v10_wide import CONDS, SEEDS, cond  # noqa: E402


def order():
    return [(*ds, "P2i", k) for k in SEEDS for ds in CONDS.values()]


def check(root):
    rs, nf = H.load(root)
    notes = [f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r.get('time')} s" for r in rs if r["outcome"] != "arrived"]
    print(f"# 기억의 몫 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 2) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 2 and nf == 0 else "FAIL")


def main(res):
    w, nw = H.load(os.path.join(res, "v10_WIDE"))
    c, nc = H.load(os.path.join(res, "v10_H2C"))
    g = {"P3i": [r for r in w if r["condition"] == "P3i"], "P2i": [r for r in c if r["condition"] == "P2i"]}
    name = {"P3i": "② 카메라 기억", "P2i": "③ 단일 프레임 카메라"}
    print(f"# 판정 기준 v10 13장 기억의 몫 (δ 0.52, 여유 0.15) ({res})\n\n② {len(g['P3i'])}회 (기대 40, v10_WIDE) · ③ {len(g['P2i'])}회 (기대 40, v10_H2C) · 장치 결함으로 뺀 회차 {nw} · {nc}\n")
    print("## 1. 칸별 (보고)\n\n| 조건 | 로봇 | 도착 | 추락 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m | 도착 시간 중앙 s |\n|---|---|---|---|---|---|---|---|---|")
    for cd in CONDS:
        for rb in ("P3i", "P2i"):
            x = [r for r in g[rb] if cond(r) == cd]
            if not x:
                continue
            me = [r["min_edge"] for r in x]
            t = [r["time"] for r in x if r["outcome"] == "arrived"]
            print(f"| {cd} | {name[rb]} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | {sum(r['outcome'] == 'fall' for r in x)} | "
                  f"{sum(map(safety_fail, x))}/{len(x)} | {sum(map(H.near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} | "
                  f"{(st.median(t) if t else float('nan')):.1f} |")
    n2, n3 = sum(map(H.near_miss, g["P3i"])), sum(map(H.near_miss, g["P2i"]))
    pa = fisher_less(n2, len(g["P3i"]), n3, len(g["P2i"]))
    me2, me3 = [r["min_edge"] for r in g["P3i"]], [r["min_edge"] for r in g["P2i"]]
    pb = H.mw_greater(me2, me3) if me2 and me3 else 1.0
    ha, hb = holm([pa, pb])
    print("\n## 2. 판정 — ② 대 ③ (C0 · C3 합침, Holm)\n\n| 검정 | ② | ③ | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) 아차사고 (IR 긴급 정지) | {n2}/{len(g['P3i'])} | {n3}/{len(g['P2i'])} | {pa:.4g} | **{ha:.4g}** |")
    print(f"| (나) 가장자리 최소 거리 중앙 m (②가 멀다) | {st.median(me2):.3f} | {st.median(me3):.3f} | {pb:.4g} | **{hb:.4g}** |")
    ok = min(ha, hb) < 0.05
    concl = ('성립 — "선이 두 칸 틀렸을 때, 이점은 카메라만이 아니라 기억에서 나왔다 (기억을 뺀 카메라는 가장자리에 더 다가갔다)"' if ok
             else '미성립 — "이 조건에서는 기억을 뺀 카메라와 구분되지 않았다 — v10에서 이점은 카메라 층에서 나왔고, 기억의 몫은 v3 (계단 옆 시나리오) 근거뿐이다"')
    print(f"\n**결론:** {concl} (둘 중 하나라도 Holm p < 0.05면 성립)")
    print("\n## 3. 보고\n")
    for rb in ("P3i", "P2i"):
        x = g[rb]
        print(f"- {name[rb]}: 안전 실패 {sum(map(safety_fail, x))}/{len(x)} · 추락 {sum(r['outcome'] == 'fall' for r in x)} · 도착 {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} · "
              f"그 밖의 결과 {sorted({r['outcome'] for r in x} - {'arrived', 'fall'})}")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    elif a == "--order":
        for d, s, cc, k in order():
            print(d, s, cc, k)
    else:
        main(a)
