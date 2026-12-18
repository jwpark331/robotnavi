"""판정 기준 v10 18장 B — Nav2 기본 깊이 층(⑤i P2navi) 대 ② 카메라 기억. 결과를 보기 전에 만든 판정 코드 (12-05 오후).

    python3 tools/analyze_v10_nav2.py --check <장치 점검 폴더>   # 2회 · 장치 결함 0 → PASS / FAIL
    python3 tools/analyze_v10_nav2.py results_<호스트>           # 판정 (v10_NAV2 · v10_WIDE · v10_S8을 읽는다)

- B1 앞으로 (선 두 칸 어긋남): (가) 아차사고 Fisher 단측 ②가 적다, (나) 가장자리 최소 MW 단측 ②가 멀다 — Holm, 하나라도 p < 0.05면 "②가 Nav2 깊이 층보다 낫다"
- B2 등지고 물러나기: (가) 안전 실패 Fisher 단측 ②가 적다, (나) 가장자리 최소 MW — Holm, 하나라도 p < 0.05면 "등 뒤 계단은 Nav2 깊이 층보다 기억이 낫다"
- ②: B1은 12장 v10_WIDE의 P3i 40회, B2는 14장 v10_S8의 P3i 20회
"""
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v8 import fisher_less  # noqa: E402


def check(root):
    rs, nf = H.load(root)
    notes = [f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r.get('time')} s" for r in rs if r["outcome"] not in ("arrived", "fall")]
    print(f"# 18장 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 2) · 장치 결함 {nf}개 · 도착 못 함 {len(notes)}개 (기록만)\n")
    for x in notes:
        print("-", x)
    print("PASS" if len(rs) == 2 and nf == 0 else "FAIL")


def block(title, two, five, fail_fn, fail_name, ok_txt, no_txt):
    n2, n5 = sum(map(fail_fn, two)), sum(map(fail_fn, five))
    pa = fisher_less(n2, len(two), n5, len(five))
    m2, m5 = [r["min_edge"] for r in two], [r["min_edge"] for r in five]
    pb = H.mw_greater(m2, m5) if m2 and m5 else 1.0
    ha, hb = holm([pa, pb])
    print(f"\n## {title}\n\n| 검정 | ② | ⑤i | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) {fail_name} | {n2}/{len(two)} | {n5}/{len(five)} | {pa:.4g} | **{ha:.4g}** |")
    print(f"| (나) 가장자리 최소 중앙 m (②가 멀다) | {st.median(m2):.3f} | {st.median(m5):.3f} | {pb:.4g} | **{hb:.4g}** |")
    print(f"\n- 도착 ② {sum(r['outcome'] == 'arrived' for r in two)}/{len(two)} · ⑤i {sum(r['outcome'] == 'arrived' for r in five)}/{len(five)} · "
          f"추락 ② {sum(r['outcome'] == 'fall' for r in two)} · ⑤i {sum(r['outcome'] == 'fall' for r in five)} · "
          f"안전 실패 ② {sum(map(safety_fail, two))} · ⑤i {sum(map(safety_fail, five))} · IR 개입 ② {sum(map(H.near_miss, two))} · ⑤i {sum(map(H.near_miss, five))}")
    print(f"\n**결론:** {'성립 — ' + ok_txt if min(ha, hb) < 0.05 else '미성립 — ' + no_txt}")


def main(res):
    nv, nf = H.load(os.path.join(res, "v10_NAV2"))
    wide, _ = H.load(os.path.join(res, "v10_WIDE"))
    s8, _ = H.load(os.path.join(res, "v10_S8"))
    b1 = [r for r in nv if r["group"].startswith("B1-")]
    b2 = [r for r in nv if r["group"].startswith("B2-")]
    print(f"# 판정 기준 v10 18장 B — Nav2 기본 깊이 층과 비교 ({res})\n\n⑤i B1 {len(b1)}회 (기대 40) · B2 {len(b2)}회 (기대 20) · 장치 결함으로 뺀 회차 {nf}")
    block("B1 앞으로 · 선 두 칸 어긋남 (② = 12장 v10_WIDE의 P3i)", [r for r in wide if r["condition"] == "P3i"], b1, H.near_miss,
          "아차사고 (IR 개입)", '"앞으로 지날 때 ②가 Nav2 깊이 층보다 낫다"', '"앞으로 지날 때는 Nav2 깊이 층으로도 막았다"')
    block("B2 계단 등지고 물러나기 (② = 14장 v10_S8의 P3i)", [r for r in s8 if r["condition"] == "P3i"], b2, safety_fail,
          "안전 실패", '"등 뒤 계단은 Nav2 깊이 층보다 기억이 낫다"', '"등 뒤 계단도 Nav2 깊이 층으로 막았다"')


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--check":
        check(sys.argv[2])
    else:
        main(a)
