"""탐색 (12-05, 사후 — 판정에 안 씀): 막은 영역 정밀도 · 재현율 · F1을 '금지구역이 어긋난' 시험에도 적용한다.

H1 부 지표(analyze_v8.confusion)는 금지구역을 참값 계단 자리에 그린 것으로 셌다. H2 · 넓게 시험에서는 금지구역이 계단 A의
서쪽 · 북쪽 변을 δ만큼 안쪽으로 그렸으므로(geometry.drawn_void), 여기서는 ①의 금지구역 칸을 그 '그린 자리'로 센다.
위험 칸 정의는 H1과 같다(구멍 + 가장자리 0.15 m). 참고로 로봇 반지름(0.25 m) 정의도 함께 낸다.

    python3 tools/explore_pr_shift.py results_<호스트>
"""
import json
import math
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v8 as A  # noqa: E402
from analyze_v5 import real_faults  # noqa: E402

COND = {("D0", "S0"): "C0", ("D0", "S1"): "C1", ("D1", "S0"): "C2", ("D1", "S1"): "C3"}


def load(root, prefix="w1-"):
    out = []
    if not os.path.isdir(root):
        return out
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if not os.path.isdir(d) or not g.startswith(prefix):
            continue
        bad = {os.path.abspath(x) for x, _ in real_faults(d)}
        parts = g.split("-")
        m = int(parts[1][1:]) / 100
        delta = int(parts[2][1:]) / 100 if len(parts) == 4 else 0.0
        ds = parts[-1]
        for name in os.listdir(d):
            p = os.path.join(d, name)
            rj = os.path.join(p, "result.json")
            if os.path.exists(rj) and os.path.abspath(p) not in bad:
                r = json.load(open(rj))
                r.update(dir=p, group=g, W=1, M=m, delta=delta, C=COND.get((ds[:2], ds[2:]), "?"))
                out.append(r)
    return out


def confusion(r, danger_r):
    tr = A.track(r)
    if not tr:
        return None
    rr = np.arange(-A.CM_R, A.CM_R + 1e-9, A.CM_RES)
    DX, DY = np.meshgrid(rr, rr)
    keep = DX ** 2 + DY ** 2 <= A.CM_R ** 2
    DX, DY = DX[keep], DY[keep]
    mem = A.load_memory(r)
    voids = A.VOIDS[1]
    drawn = dict(voids)
    x0, y0, x1, y1 = voids["A"]
    drawn["A"] = (x0 + r["delta"], y0, x1, y1 - r["delta"])          # geometry.drawn_void와 같은 어긋남
    m = r["M"]
    acc, next_t = [], 0.0
    for p in tr:
        if p["t"] < next_t or not p.get("est"):
            continue
        next_t = p["t"] + A.CM_DT
        gx, gy, gth = p["gt"][:3]
        X, Y = gx + DX, gy + DY
        danger = np.zeros(X.shape, bool)
        for a0, b0, a1, b1 in voids.values():
            d = np.hypot(np.maximum.reduce([a0 - X, np.zeros_like(X), X - a1]), np.maximum.reduce([b0 - Y, np.zeros_like(Y), Y - b1]))
            danger |= d <= danger_r
        ex, ey, eth = p["est"][:3]
        c, s = math.cos(eth - gth), math.sin(eth - gth)
        MX, MY = ex + c * (X - gx) - s * (Y - gy), ey + s * (X - gx) + c * (Y - gy)
        ko = np.zeros(X.shape, bool)
        for a0, b0, a1, b1 in drawn.values():
            ko |= (MX >= a0 - m) & (MX <= a1 + m) & (MY >= b0 - m) & (MY <= b1 + m)
        cm = np.zeros(X.shape, bool)
        if mem is not None and p.get("odom"):
            grid, meta = mem(r["t0_sim"] + p["t"])
            if grid is not None:
                ox_, oy_, oth = p["odom"][:3]
                c, s = math.cos(oth - gth), math.sin(oth - gth)
                OX, OY = ox_ + c * (X - gx) - s * (Y - gy), oy_ + s * (X - gx) + c * (Y - gy)
                ix = np.floor((OX - meta["ox"]) / meta["res"]).astype(int)
                iy = np.floor((OY - meta["oy"]) / meta["res"]).astype(int)
                ok = (ix >= 0) & (iy >= 0) & (ix < grid.shape[0]) & (iy < grid.shape[1])
                cm[ok] = grid[ix[ok], iy[ok]]
        blk = ko | cm
        tp, fp, fn = int((blk & danger).sum()), int((blk & ~danger).sum()), int((~blk & danger).sum())
        acc.append((tp / (tp + fp) if tp + fp else None, tp / (tp + fn) if tp + fn else None))
    pr = [a for a, _ in acc if a is not None]
    rc = [b for _, b in acc if b is not None]
    return (st.mean(pr), st.mean(rc)) if pr and rc else None


def table(title, runs, danger_r):
    print(f"\n### {title} (위험 = 구멍 + {danger_r:.2f} m)\n\n| 묶음 | 로봇 | 회차 | 정밀도 | 재현율 | F1 |\n|---|---|---|---|---|---|")
    keys = sorted({(r["M"], r["delta"], r["condition"]) for r in runs})
    for m, dl, c in keys:
        v = [x for r in runs if (r["M"], r["delta"], r["condition"]) == (m, dl, c) and (x := confusion(r, danger_r))]
        if not v:
            continue
        pr, rc = st.median(a for a, _ in v), st.median(b for _, b in v)
        f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        print(f"| 여유 {m:.2f} · 어긋남 {dl:.2f} | {c} | {len(v)} | {pr:.3f} | {rc:.3f} | {f1:.3f} |")


if __name__ == "__main__":
    res = sys.argv[1]
    h1 = [r for r in load(os.path.join(res, "v10_H1")) if abs(r["M"] - 0.15) < 1e-9 and r["C"] in ("C0", "C3")]
    h2 = load(os.path.join(res, "v10_H2"))
    wide = load(os.path.join(res, "v10_WIDE"))
    print("# 탐색: 금지구역이 어긋난 시험의 막은 영역 정밀도 · 재현율 · F1 (사후, 판정에 안 씀)\n\nC0 · C3 합침, 회차 평균 → 중앙값. ①의 금지구역은 그린 자리(어긋난 자리)로 센다.")
    for dr in (0.15, 0.25):
        table("정상 (H1, 여유 0.15, C0 · C3)", h1, dr)
        table("금지구역 어긋남 (H2)", h2, dr)
        table("넓게 + 어긋남 (12장)", wide, dr)
