"""판정 기준 v10 17장 A: 다시 만든 지도에 예전 금지구역을 그대로 올리면 계단 A 서쪽 · 북쪽 변이 실제보다 얼마나 밀리나.

새 지도 k의 벽 칸(계단 A 둘레 3 m 안)을 기준 지도(maps/aws1.pgm — 본 시험 지도)의 벽 칸에 2D ICP로 맞춰 새 → 기준 변환 T_k를 구한다.
운영자가 기준 지도에 그린 금지구역 선을 새 지도에 같은 좌표로 쓰면, 그 선은 실제 세계에서 T_k⁻¹만큼 옮겨진 자리에 놓인다
(기준 지도 = 세계라고 본다 — 기준 지도는 매핑 때 출발 자리를 세계 좌표에 맞췄다).
서쪽 변 어긋남 = 변 위 점들의 x 이동 (+ = 계단 안쪽 = 발표의 δ와 같은 부호), 북쪽 변 = −y 이동 (+ = 계단 안쪽).

해석 (미리 정함): 한 칸(0.26 m) 이상이 하나라도 → "지도를 다시 만드는 것만으로도 한 칸 어긋남이 생긴다",
모두 0.10 m 아래 → "SLAM 자체는 큰 어긋남을 만들지 않는다", 그 사이는 값 그대로.

    python3 tools/analyze_remap_offset.py results_<호스트>/v10_REMAP
"""
import glob
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = os.path.join(HERE, "..", "ws", "src", "cliff_demo", "maps")
STAIR = (8.2, 3.0, 11.0, 5.4)          # 계단 A (월드 1, analyze_v8.VOIDS와 같음)
R_ROI = 3.0


def load_map(yaml_path):
    d = {}
    for ln in open(yaml_path):
        if ":" in ln:
            k, v = ln.split(":", 1)
            d[k.strip()] = v.strip()
    res = float(d["resolution"])
    ox, oy = [float(v) for v in d["origin"].strip("[]").split(",")[:2]]
    img = d["image"] if os.path.isabs(d["image"]) else os.path.join(os.path.dirname(yaml_path), d["image"])
    with open(img, "rb") as f:
        tok = []
        while len(tok) < 4:
            ln = f.readline()
            if not ln.startswith(b"#"):
                tok += ln.split()
        w, h = int(tok[1]), int(tok[2])
        a = np.frombuffer(f.read(w * h), np.uint8).reshape(h, w)
    ys, xs = np.nonzero(a < 100)
    X = ox + (xs + 0.5) * res
    Y = oy + (h - 1 - ys + 0.5) * res
    return np.stack([X, Y], 1)


def roi(P):
    x0, y0, x1, y1 = STAIR
    dx = np.maximum.reduce([x0 - P[:, 0], np.zeros(len(P)), P[:, 0] - x1])
    dy = np.maximum.reduce([y0 - P[:, 1], np.zeros(len(P)), P[:, 1] - y1])
    return P[np.hypot(dx, dy) <= R_ROI]


def icp(src, dst, iters=60):
    """src를 dst에 맞추는 강체 변환 (R, t): dst ≈ R src + t. 최근접 점, 0.5 m 넘는 짝은 버린다."""
    from scipy.spatial import cKDTree
    tree = cKDTree(dst)
    # 복도 벽이 한 방향이라 최근접 ICP는 그 방향 이동을 덜 찾는다 (시험: 0.20 m → 0.165) → 먼저 넓게 훑는다 (±0.6 m · ±2°)
    best = (9.0, np.eye(2), np.zeros(2))
    for deg in np.arange(-2.0, 2.01, 0.5):
        c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        R0 = np.array([[c, -s_], [s_, c]])
        S0 = src @ R0.T
        for dx in np.arange(-0.6, 0.601, 0.025):
            for dy in np.arange(-0.6, 0.601, 0.025):
                d, _ = tree.query(S0 + (dx, dy), distance_upper_bound=0.5)
                sc = float(np.mean(np.minimum(d, 0.5)))
                if sc < best[0]:
                    best = (sc, R0, np.array([dx, dy]))
    R, t = best[1], best[2]
    for _ in range(iters):
        S = src @ R.T + t
        d, j = tree.query(S)
        ok = d < 0.5
        if ok.sum() < 20:
            break
        a, b = S[ok], dst[j[ok]]
        ma, mb = a.mean(0), b.mean(0)
        U, _, Vt = np.linalg.svd((a - ma).T @ (b - mb))
        dR = Vt.T @ U.T
        if np.linalg.det(dR) < 0:
            Vt[1] *= -1
            dR = Vt.T @ U.T
        R, t = dR @ R, dR @ t + (mb - dR @ ma)
    S = src @ R.T + t
    d, _ = tree.query(S)
    return R, t, float(np.median(d))


def edge_shift(R, t):
    """기준(세계) 좌표로 그린 금지구역 변 점 p를 새 지도에서 같은 좌표로 쓰면, 새 지도의 p는 세계의 T(p) = R p + t 자리다. 이동량 반환."""
    Ri, ti = R, t
    x0, y0, x1, y1 = STAIR
    west = np.stack([np.full(20, x0), np.linspace(y0, y1, 20)], 1)
    north = np.stack([np.linspace(x0, x1, 20), np.full(20, y1)], 1)
    w2, n2 = west @ Ri.T + ti, north @ Ri.T + ti
    return float(np.mean(w2[:, 0] - west[:, 0])), float(np.mean(north[:, 1] - n2[:, 1])), \
        float(np.max(np.abs(w2[:, 0] - west[:, 0]))), float(np.max(np.abs(north[:, 1] - n2[:, 1])))


def main(root):
    ref = roi(load_map(os.path.join(MAPS, "aws1.yaml")))
    print(f"# 판정 기준 v10 17장 A — 지도 다시 만들기 어긋남 ({root})\n\n기준 지도 maps/aws1 · 계단 A 둘레 {R_ROI} m 벽 칸 {len(ref)}개\n")
    print("| 지도 | 바퀴 | 벽 칸 | ICP 잔차 중앙 m | 회전 ° | 서쪽 변 평균 m (+ = 안쪽) | 북쪽 변 평균 m (+ = 안쪽) | 변 최대 |m| |\n|---|---|---|---|---|---|---|---|")
    vals = []
    for y in sorted(glob.glob(os.path.join(root, "map_*.yaml"))):
        k = int(os.path.basename(y)[4:-5])
        P = roi(load_map(y))
        R, t, res = icp(P, ref)
        w, n, wm, nm = edge_shift(R, t)
        vals += [abs(w), abs(n)]
        print(f"| {k} | {'0.98' if k > 3 else '1.0'} | {len(P)} | {res:.3f} | {math.degrees(math.atan2(R[1, 0], R[0, 0])):.2f} | {w:+.3f} | {n:+.3f} | {max(wm, nm):.3f} |")
    if not vals:
        print("\n지도 없음")
        return
    mx = max(vals)
    if mx >= 0.26:
        concl = '"지도를 다시 만드는 것만으로도 한 칸 어긋남이 생긴다"'
    elif mx < 0.10:
        concl = '"SLAM 자체는 큰 어긋남을 만들지 않는다 — 어긋남의 원인은 사람의 그리기 · 위치 추정 쪽이다"'
    else:
        concl = f"값 그대로 (최대 {mx:.3f} m — 한 칸 0.26 m 아래, 0.10 m 위)"
    print(f"\n변 어긋남 최대 {mx:.3f} m · 중앙 {float(np.median(vals)):.3f} m (변 12개)\n\n**해석 (미리 정함):** {concl}")


if __name__ == "__main__":
    main(sys.argv[1])
