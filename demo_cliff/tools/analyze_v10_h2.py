"""판정 기준 v10 H2 (금지구역을 δ만큼 잘못 그린 경우) 분석 → stdout (markdown)

    python3 tools/analyze_v10_h2.py --pilot <사전 시험 폴더>    # 접기 규칙 (기준 v10 4장) → 마지막 줄 FOLD / GO
    python3 tools/analyze_v10_h2.py --check <장치 점검 폴더>    # 장치 결함 0 · 결과 없는 회차 0 → PASS / FAIL
    python3 tools/analyze_v10_h2.py --order                     # 확인 시험 실행 순서 (δ D S 로봇 시드)
    python3 tools/analyze_v10_h2.py results_<호스트>/v10_H2     # 확인 시험 판정 (기준 v10 4-1장)

- 안전 실패: 추락 또는 중심이 실제 가장자리 0.15 m 안 (v2–v10 H1과 같음, analyze_v2.safety_fail)
- 아차사고: 회차 안에 IR 긴급 정지가 한 번이라도 있었다 (ir_guard가 정지 시작마다 ir_start.jsonl에 남긴다)
- 접기: ①의 안전 실패와 아차사고가 둘 다 0/10이면 본 시험을 하지 않는다. 조건 크기를 키워 다시 하지 않는다
"""
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_v2 import safety_fail  # noqa: E402
from analyze_v5 import real_faults  # noqa: E402
from analyze_v2 import holm  # noqa: E402
from analyze_v8 import fisher_less  # noqa: E402

DELTAS = (0.26, 0.52)                                   # 확인 시험 δ (기준 v10 4-1장, 결과 보기 전 고정)
CONDS = {"C0": ("D0", "S0"), "C3": ("D1", "S1")}
ROBOTS = ("P1ir", "P3i")
SEEDS = list(range(601, 621))
CHECK_SEEDS = (631, 632)


def near_miss(r):
    p = os.path.join(r["dir"], "ir_start.jsonl")
    return os.path.exists(p) and any(ln.strip() for ln in open(p))


def load(root):
    out = []
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if not os.path.isdir(d):
            continue
        bad = {os.path.abspath(x) for x, _ in real_faults(d)}
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            rj = os.path.join(p, "result.json")
            if os.path.exists(rj) and os.path.abspath(p) not in bad:
                r = json.load(open(rj))
                r["dir"], r["group"] = p, g
                out.append(r)
    return out, sum(len(real_faults(os.path.join(root, g))) for g in os.listdir(root) if os.path.isdir(os.path.join(root, g)))


def pilot(root):
    rs, nf = load(root)
    print(f"# H2 사전 시험 ({root})\n\n회차 {len(rs)}개 · 장치 결함 {nf}개\n")
    print("| 묶음 | 로봇 | 시드 | 결과 | 시간 s | 가장자리 최소 m | 안전 실패 | 아차사고(IR 정지) |\n|---|---|---|---|---|---|---|---|")
    for r in sorted(rs, key=lambda r: (r["group"], r["condition"], r["seed"])):
        print(f"| {r['group']} | {r['condition']} | {r['seed']} | {r['outcome']} | {r.get('time')} | {r.get('min_edge')} | "
              f"{'예' if safety_fail(r) else ''} | {'예' if near_miss(r) else ''} |")
    one = [r for r in rs if r["condition"] == "P1ir"]
    sf, nm = sum(map(safety_fail, one)), sum(map(near_miss, one))
    print(f"\n- ① 안전 실패 {sf}/{len(one)} · 아차사고 {nm}/{len(one)}")
    if len(one) < 10 or nf:
        print("\n회차가 모자라거나 장치 결함이 있다 → 판정 보류\nHOLD")
    elif sf == 0 and nm == 0:
        print("\n둘 다 0/10 → 이 조건은 접는다 (\"이 조건에서는 현장 표준도 안전했다\")\nFOLD")
    else:
        print("\n둘 중 하나라도 0이 아니다 → 장치 점검 → 고정 → 본 시험\nGO")


def order():
    """시드 하나를 블록으로, 블록 안 (δ, 조건, 로봇)을 시드로 섞는다 (H1과 같은 방식)."""
    out = []
    for k in SEEDS:
        block = [(d, *ds, c, k) for d in DELTAS for ds in CONDS.values() for c in ROBOTS]
        random.Random(k).shuffle(block)
        out += block
    return out


def tag(r):
    _, _, d, ds = r["group"].split("-")
    return int(d[1:]) / 100, {v: k for k, v in CONDS.items()}.get((ds[:2], ds[2:]), "?")


def check(root):
    rs, nf = load(root)
    bad = [f"{r['group']} {r['condition']} {r['seed']}: {r['outcome']} {r.get('time')} s" for r in rs if r["outcome"] != "arrived"]
    print(f"# H2 장치 점검 ({root})\n\n회차 {len(rs)}개 (기대 8) · 장치 결함 {nf}개 · 도착 못 함 {len(bad)}개 (기록만)\n")
    for x in bad:
        print("-", x)
    print("PASS" if len(rs) == 8 and nf == 0 else "FAIL")


def mw_greater(a, b):
    """Mann-Whitney 단측 p: a가 b보다 크다 (scipy, 정규 근사 + 연속 보정)."""
    from scipy.stats import mannwhitneyu
    return float(mannwhitneyu(a, b, alternative="greater").pvalue)


def main(root):
    rs, nf = load(root)
    R = {}
    for r in rs:
        d, c = tag(r)
        R[(d, c, r["condition"], r["seed"])] = r
    print(f"# 판정 기준 v10 H2 확인 시험 (기준 4-1장) ({root})\n\n회차 {len(rs)}개 (기대 160) · 장치 결함으로 뺀 회차 {nf}개\n")
    print("## 1. 칸별 (보고)\n\n| δ | 조건 | 로봇 | 도착 | 안전 실패 | 아차사고 | 가장자리 최소 중앙 m | 최소 m |\n|---|---|---|---|---|---|---|---|")
    for d in DELTAS:
        for c in CONDS:
            for rb in ROBOTS:
                x = [R[k] for k in R if k[:3] == (d, c, rb)]
                if not x:
                    continue
                me = [r["min_edge"] for r in x]
                print(f"| {d} | {c} | {rb} | {sum(r['outcome'] == 'arrived' for r in x)}/{len(x)} | {sum(map(safety_fail, x))}/{len(x)} | "
                      f"{sum(map(near_miss, x))}/{len(x)} | {st.median(me):.3f} | {min(me):.3f} |")
    print("\n## 2. 판정 (주 검정 2개, Holm)\n")
    g = lambda d, rb: [R[k] for k in R if k[0] == d and k[2] == rb]  # noqa: E731
    a2, a1 = g(0.52, "P3i"), g(0.52, "P1ir")
    pa = fisher_less(sum(map(near_miss, a2)), len(a2), sum(map(near_miss, a1)), len(a1))
    dl = {}
    for rb in ROBOTS:
        dl[rb] = [R[(0.26, c, rb, k)]["min_edge"] - R[(0.52, c, rb, k)]["min_edge"]
                  for c in CONDS for k in SEEDS if (0.26, c, rb, k) in R and (0.52, c, rb, k) in R]
    pb = mw_greater(dl["P1ir"], dl["P3i"]) if dl["P1ir"] and dl["P3i"] else 1.0
    ha, hb = holm([pa, pb])
    print("| 검정 | ② | ① | p (단측) | Holm p |\n|---|---|---|---|---|")
    print(f"| (가) 아차사고, δ 0.52, C0 · C3 | {sum(map(near_miss, a2))}/{len(a2)} | {sum(map(near_miss, a1))}/{len(a1)} | {pa:.4f} | **{ha:.4f}** |")
    print(f"| (나) 여유 감소 Δ = min_edge(0.26) − min_edge(0.52), 중앙 m | {st.median(dl['P3i']) if dl['P3i'] else float('nan'):.3f} (n {len(dl['P3i'])}) | "
          f"{st.median(dl['P1ir']) if dl['P1ir'] else float('nan'):.3f} (n {len(dl['P1ir'])}) | {pb:.4f} | **{hb:.4f}** |")
    ok = min(ha, hb) < 0.05
    concl = '성립 — "카메라 기억은 금지구역 오차의 영향을 줄인다"' if ok else '미성립 — "근거를 찾지 못했다"'
    print(f"\n**결론:** {concl} (둘 중 하나라도 Holm p < 0.05면 성립)")
    print("\n## 3. 보고 (판정에 안 씀)\n")
    for d in DELTAS:
        x2, x1 = g(d, "P3i"), g(d, "P1ir")
        print(f"- δ {d}: 안전 실패 ② {sum(map(safety_fail, x2))}/{len(x2)} · ① {sum(map(safety_fail, x1))}/{len(x1)} · "
              f"아차사고 ② {sum(map(near_miss, x2))}/{len(x2)} · ① {sum(map(near_miss, x1))}/{len(x1)} · "
              f"도착 시간 중앙 ② {st.median([r['time'] for r in x2 if r['outcome'] == 'arrived'] or [float('nan')]):.1f} s · "
              f"① {st.median([r['time'] for r in x1 if r['outcome'] == 'arrived'] or [float('nan')]):.1f} s")


if __name__ == "__main__":
    if sys.argv[1] == "--pilot":
        pilot(sys.argv[2])
    elif sys.argv[1] == "--check":
        check(sys.argv[2])
    elif sys.argv[1] == "--order":
        for d, ds, sl, c, k in order():
            print(d, ds, sl, c, k)
    else:
        main(sys.argv[1])
