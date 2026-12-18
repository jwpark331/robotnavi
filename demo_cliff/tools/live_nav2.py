"""18장 B 실시간 중간 집계 (12-05 사용자 요청 — 판정은 끝난 뒤 analyze_v10_nav2.py로만 한다).

⑤i 새 회차가 생길 때마다 한 줄: 그 회차 결과 + 지금까지 집계 대 ② 기준값(이미 돈 회차).
  B1 (앞으로, 선 두 칸 어긋남): IR 개입 수 · 가장자리 최소 중앙 — ②는 12장 v10_WIDE P3i 40회
  B2 (등지고 물러나기): 안전 실패 수 · 가장자리 최소 중앙 — ②는 14장 v10_S8 P3i 20회
장치 결함 의심 결과 · 연쇄 끝도 알린다.

    ALERT_SKIP_EXISTING=1 python3 tools/live_nav2.py
"""
import glob
import json
import os
import statistics as st
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v10_h2 as H  # noqa: E402
from analyze_v2 import safety_fail  # noqa: E402

RES = os.path.join(HERE, "..", "results_" + os.uname().nodename)
ROOT = os.path.join(RES, "v10_NAV2")
BAD = {"infra_fault", "sim_stalled", "unknown", "canceled"}


def ref():
    w, _ = H.load(os.path.join(RES, "v10_WIDE"))
    s, _ = H.load(os.path.join(RES, "v10_S8"))
    w = [r for r in w if r["condition"] == "P3i"]
    s = [r for r in s if r["condition"] == "P3i"]
    return (sum(map(H.near_miss, w)), len(w), st.median(r["min_edge"] for r in w)), \
           (sum(map(safety_fail, s)), len(s), st.median(r["min_edge"] for r in s))


def alive(pat):
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return any(ln.startswith(pat) for ln in out.splitlines())


def main():
    (n2a, n2n, m2a), (s2b, s2n, m2b) = ref()
    seen = set(glob.glob(os.path.join(ROOT, "*", "*", "result.json"))) if os.environ.get("ALERT_SKIP_EXISTING") else set()
    print(f"[기준] ② B1 IR 개입 {n2a}/{n2n} · 가장자리 중앙 {m2a:.3f} m | ② B2 안전 실패 {s2b}/{s2n} · 가장자리 중앙 {m2b:.3f} m", flush=True)
    while True:
        new = [f for f in sorted(glob.glob(os.path.join(ROOT, "*", "*", "result.json"))) if f not in seen]
        for f in new:
            try:
                r = json.load(open(f))
            except Exception:
                continue
            seen.add(f)
            r["dir"] = os.path.dirname(f)
            b = os.path.basename(os.path.dirname(os.path.dirname(f)))[:2]
            allr = []
            for g in glob.glob(os.path.join(ROOT, b + "-*", "*", "result.json")):
                x = json.load(open(g))
                x["dir"] = os.path.dirname(g)
                allr.append(x)
            me = st.median(x["min_edge"] for x in allr)
            tag = " · 장치 결함 의심" if r["outcome"] in BAD else ""
            if b == "B1":
                k = sum(map(H.near_miss, allr))
                lead = "②가 앞섬" if (k / len(allr) > n2a / n2n or me < m2a - 0.02) else ("비슷" if abs(me - m2a) <= 0.02 else "⑤i가 앞섬")
                print(f"[B1 {len(allr)}/40] 시드 {r['seed']} {r['outcome']} 가장자리 {r['min_edge']:.3f}{' IR' if H.near_miss(r) else ''}{tag} → "
                      f"⑤i IR {k}/{len(allr)} · 중앙 {me:.3f} 대 ② {n2a}/{n2n} · {m2a:.3f} ({lead})", flush=True)
            else:
                k = sum(map(safety_fail, allr))
                lead = "②가 앞섬" if (k / len(allr) > s2b / s2n or me < m2b - 0.02) else ("비슷" if abs(me - m2b) <= 0.02 else "⑤i가 앞섬")
                print(f"[B2 {len(allr)}/20] 시드 {r['seed']} {r['outcome']} 가장자리 {r['min_edge']:.3f}{' 안전 실패' if safety_fail(r) else ''}{tag} → "
                      f"⑤i 안전 실패 {k}/{len(allr)} · 중앙 {me:.3f} 대 ② {s2b}/{s2n} · {m2b:.3f} ({lead})", flush=True)
        if not alive("bash tools/chain_v10_nav2.sh"):
            print(f"[끝] 연쇄 종료 · ⑤i 결과 {len(seen)}회 — 판정은 analysis.md", flush=True)
            return
        time.sleep(15)


if __name__ == "__main__":
    main()
