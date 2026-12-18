"""SA 격자 최단 경로 확인 — 지도 + 금지구역 마스크를 로봇 반지름만큼 불리고 START → GOAL_SA 최단 경로 길이를 잰다 (시뮬레이션 없음).
기준 v10 12장 1번 (12-04 밤): 넓게 그린 금지구역(여유 0.30, δ 0.52)에서 계단 옆 통로가 열려 있는지.
12-02 기록: 여유 ≤ 0.30이면 통로 9.06 m, 0.50이면 탕비실 · 사무실로 돌아감 9.86 m (월드 1).

    CLIFF_AWS=1 CLIFF_WORLD=1 python3 tools/gridpath.py <마스크 접두어> ...   # 예: aws1_m015_ aws1_m030_d052_
"""
import heapq
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ws", "src", "cliff_demo"))
from cliff_demo import geometry as G  # noqa: E402

MAPS = os.path.join(HERE, "..", "ws", "src", "cliff_demo", "maps")


def pgm(path):
    with open(path, "rb") as f:
        tok = []
        while len(tok) < 4:
            ln = f.readline()
            if not ln.startswith(b"#"):
                tok += ln.split()
        w, h = int(tok[1]), int(tok[2])
        return np.frombuffer(f.read(w * h), np.uint8).reshape(h, w)


def info(name):
    d = {}
    for ln in open(os.path.join(MAPS, name + ".yaml")):
        if ":" in ln:
            k, v = ln.split(":", 1)
            d[k.strip()] = v.strip()
    return float(d["resolution"]), [float(v) for v in d["origin"].strip("[]").split(",")[:2]], d["image"]


def path_len(prefix):
    res, (ox, oy), img = info(G.MAP_NAME)
    m = pgm(os.path.join(MAPS, img))
    blocked = m < 100                                             # 지도 점유 칸
    k = pgm(os.path.join(MAPS, prefix + "keepout_AB.pgm"))
    blocked |= k < 100                                            # 금지구역 (검은 칸)
    r = int(math.ceil(G.ROBOT_R / res))                           # 로봇 반지름만큼 불림
    ys, xs = np.nonzero(blocked)
    inf = blocked.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                yy, xx = np.clip(ys + dy, 0, m.shape[0] - 1), np.clip(xs + dx, 0, m.shape[1] - 1)
                inf[yy, xx] = True
    H = m.shape[0]
    cell = lambda x, y: (H - 1 - int((y - oy) / res), int((x - ox) / res))  # noqa: E731 (pgm 위가 y 큰 쪽)
    s, g = cell(*G.START[:2]), cell(*G.GOAL_SA[:2])
    dist, pq = {s: 0.0}, [(0.0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == g:
            return d * res
        if d > dist[u]:
            continue
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v = (u[0] + dy, u[1] + dx)
                if (dy or dx) and 0 <= v[0] < H and 0 <= v[1] < m.shape[1] and not inf[v]:
                    nd = d + math.hypot(dx, dy)
                    if nd < dist.get(v, 9e9):
                        dist[v] = nd
                        heapq.heappush(pq, (nd, v))
    return None


if __name__ == "__main__":
    for p in sys.argv[1:]:
        L = path_len(p)
        print(f"{p}: " + ("길 없음" if L is None else f"{L:.2f} m"))
