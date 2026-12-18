"""v10 16장 보고 (판정에 안 씀): 넓게(0.50) 그린 시험의 막은 영역 정밀도 · 재현율 · F1. ②r는 keepout_relax가 푼 칸을 뺀 금지구역으로 센다.

정의는 H1 부 지표(analyze_v8.confusion)와 같다: 로봇 주변 3 m 칸, 위험 = 구멍 + 가장자리 0.15 m, 막힘 = 금지구역의 실제 자리 ∪ 카메라 기억.
푼 칸: relax.jsonl (시뮬 시각 t, 금지구역 마스크 칸 번호 idx) — 그 시각에 가장 가까운 앞선 기록을 쓴다.

    python3 tools/analyze_relax_pr.py results_<호스트>/v10_RELAX
"""
import bisect
import json
import math
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze_v8 as A  # noqa: E402
from explore_pr_shift import load  # noqa: E402

MAPS = os.path.join(HERE, "..", "ws", "src", "cliff_demo", "maps")


def mask_info(name="aws1_m050_keepout_AB_ring"):
    d = {}
    for ln in open(os.path.join(MAPS, name + ".yaml")):
        if ":" in ln:
            k, v = ln.split(":", 1)
            d[k.strip()] = v.strip()
    res = float(d["resolution"])
    ox, oy = [float(v) for v in d["origin"].strip("[]").split(",")[:2]]
    with open(os.path.join(MAPS, d["image"]), "rb") as f:
        tok = []
        while len(tok) < 4:
            ln = f.readline()
            if not ln.startswith(b"#"):
                tok += ln.split()
    return res, ox, oy, int(tok[1]), int(tok[2])


def relax_log(d):
    p = os.path.join(d, "relax.jsonl")
    if not os.path.exists(p):
        return None
    ts, sets = [], []
    for ln in open(p):
        j = json.loads(ln)
        ts.append(j["t"])
        sets.append(set(j["idx"]))
    return ts, sets


def confusion(r, minfo, danger_r=0.15):
    tr = A.track(r)
    if not tr:
        return None
    res, mox, moy, mw, mh = minfo
    rr = np.arange(-A.CM_R, A.CM_R + 1e-9, A.CM_RES)
    DX, DY = np.meshgrid(rr, rr)
    keep = DX ** 2 + DY ** 2 <= A.CM_R ** 2
    DX, DY = DX[keep], DY[keep]
    mem = A.load_memory(r)
    rl = relax_log(r["dir"])
    voids = A.VOIDS[1]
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
            dd = np.hypot(np.maximum.reduce([a0 - X, np.zeros_like(X), X - a1]), np.maximum.reduce([b0 - Y, np.zeros_like(Y), Y - b1]))
            danger |= dd <= danger_r
        ex, ey, eth = p["est"][:3]
        c, s = math.cos(eth - gth), math.sin(eth - gth)
        MX, MY = ex + c * (X - gx) - s * (Y - gy), ey + s * (X - gx) + c * (Y - gy)
        ko = np.zeros(X.shape, bool)
        for a0, b0, a1, b1 in voids.values():
            ko |= (MX >= a0 - m) & (MX <= a1 + m) & (MY >= b0 - m) & (MY <= b1 + m)
        if rl is not None:
            k = bisect.bisect_right(rl[0], r["t0_sim"] + p["t"]) - 1
            if k >= 0 and rl[1][k]:
                ix = np.floor((MX - mox) / res).astype(int)
                iy = np.floor((MY - moy) / res).astype(int)
                idx = iy * mw + ix
                opened = np.fromiter((i in rl[1][k] for i in idx), bool, len(idx))
                ko &= ~opened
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


if __name__ == "__main__":
    root = sys.argv[1]
    runs = load(root)
    minfo = mask_info()
    print(f"# 16장 보고: 막은 영역 정밀도 · 재현율 · F1 (판정에 안 씀) ({root})\n\n②r는 푼 칸을 뺀 금지구역으로 센다. C0 · C3 합침, 회차 평균 → 중앙값.\n")
    print("| 로봇 | 회차 | 정밀도 | 재현율 | F1 |\n|---|---|---|---|---|")
    for c in ("P1ir", "P3i", "P3ir"):
        v = [x for r in runs if r["condition"] == c and (x := confusion(r, minfo))]
        if not v:
            continue
        pr, rc = st.median(a for a, _ in v), st.median(b for _, b in v)
        print(f"| {c} | {len(v)} | {pr:.3f} | {rc:.3f} | {2 * pr * rc / (pr + rc):.3f} |")
