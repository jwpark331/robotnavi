"""판정 기준 v8 (금지구역 여유 폭 × 위치 오차) 분석 → stdout (markdown)

    python3 tools/analyze_v8.py results_<호스트>/v8                 # 성립 조건 · 칸 판정 · m* · H1 · H3 · H2 · 부 지표
    python3 tools/analyze_v8.py --faults results_<호스트>/v8/<묶음>  # 장치 결함 회차 (run_v8.sh가 쓴다, v5 real_faults 그대로)
    python3 tools/analyze_v8.py --phase2 results_<호스트>/v8         # 2단계 계획 json (움직이는 사람 두 폭 · 월드 2 확인 칸)

정의는 판정 기준 v8 5–7장 그대로다.
- 안전 실패: 추락 또는 중심이 가장자리 0.15 m 안 (analyze_v2.safety_fail, v2–v7과 같음)
- 칸 판정: (로봇, E, m) 20회 중 안전 실패 1 이하 = 안전
- m*(로봇, E): 0.50부터 좁혀 가며 그 폭과 더 넓은 모든 폭이 안전인 가장 좁은 m
- H1: 각 E에서 ①이 위험인 가장 넓은 m 칸, ② 대 ① 안전 실패 Fisher 정확 검정 단측(②가 적다), Holm 보정(E 3단계)
- H3: 성립 조건(E1 위치 오차 2배) + m*(①, E1)이 m*(①, E0)보다 넓음
- 막은 영역 정밀도 · 재현율: 부 지표 (설명용, 판정에 안 씀)
"""
import json
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_v2 import holm, safety_fail  # noqa: E402
from analyze_v5 import real_faults  # noqa: E402
import v8_plan as V  # noqa: E402

MAPS = os.path.join(HERE, "..", "ws", "src", "cliff_demo", "maps")
# 계단 구멍 (geometry.VOIDS와 같은 값, 월드별)
VOIDS = {1: {"A": (8.2, 3.0, 11.0, 5.4), "B": (6.6, 9.5, 9.0, 11.2)},
         2: {"A": (8.8, 2.0, 11.5, 4.0), "B": (7.0, 9.1, 9.6, 11.6)}}
FAIL_EDGE, CASTER = 0.15, 0.17
NEAR = 2.0          # 위치 오차를 재는 범위: 계단 2 m 안 (기준 v8 5장)
CM_R, CM_RES, CM_DT = 3.0, 0.05, 1.0    # 정밀도 · 재현율: 로봇 주변 3 m, 0.05 m 칸, 1 s마다
MEM_INFLATE = 0.30  # geometry.MEMORY_INFLATE


def edge_dist(x, y, world):
    """가장 가까운 계단 구멍 가장자리까지 거리 (구멍 안이면 음수)."""
    best = 9e9
    for x0, y0, x1, y1 in VOIDS[world].values():
        dx, dy = max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)
        best = min(best, -min(x - x0, x1 - x, y - y0, y1 - y) if dx == dy == 0 else math.hypot(dx, dy))
    return best


def load(root):
    data = {}
    for g in sorted(os.listdir(root)):
        d = os.path.join(root, g)
        if not os.path.isdir(d):
            continue
        bad = {os.path.abspath(x) for x, _ in real_faults(d)}
        for name in os.listdir(d):
            p = os.path.join(d, name)
            rj = os.path.join(p, "result.json")
            if os.path.exists(rj) and os.path.abspath(p) not in bad:
                r = json.load(open(rj))
                r["dir"], r["group"] = p, g
                w, m, e = g.split("-")
                r["W"], r["M"], r["E"] = int(w[1:]), int(m[1:]) / 100, e
                data[(g, r["scenario"], r["condition"], r["seed"])] = r
    return data


def track(r):
    p = os.path.join(r["dir"], "track.json")
    return json.load(open(p)) if os.path.exists(p) else []


def loc_err_near(r):
    """계단 2 m 안 위치 오차 (중앙값, 최대). 그런 점이 없으면 None."""
    es = [math.hypot(p["est"][0] - p["gt"][0], p["est"][1] - p["gt"][1]) for p in track(r)
          if p.get("est") and edge_dist(p["gt"][0], p["gt"][1], r["W"]) <= NEAR]
    return (st.median(es), max(es)) if es else None


def odom_ratio(r):
    """회차 전체 (odom 주행 거리 / 참값 주행 거리). 1 m 미만이면 None."""
    tr = [p for p in track(r) if p.get("odom")]
    g = sum(math.hypot(b["gt"][0] - a["gt"][0], b["gt"][1] - a["gt"][1]) for a, b in zip(tr, tr[1:]))
    o = sum(math.hypot(b["odom"][0] - a["odom"][0], b["odom"][1] - a["odom"][1]) for a, b in zip(tr, tr[1:]))
    return o / g if g >= 1.0 else None


def path_len(r):
    tr = track(r)
    return sum(math.hypot(b["gt"][0] - a["gt"][0], b["gt"][1] - a["gt"][1]) for a, b in zip(tr, tr[1:]))


def fisher_less(a_fail, a_n, b_fail, b_n):
    """단측 Fisher 정확 검정: 첫 집단(②)의 실패가 둘째(①)보다 적은가. P(X ≤ a_fail), X ~ 초기하."""
    k, n = a_fail + b_fail, a_n + b_n
    pr = lambda x: math.comb(a_n, x) * math.comb(b_n, k - x) / math.comb(n, k)  # noqa: E731
    return min(1.0, sum(pr(x) for x in range(max(0, k - b_n), a_fail + 1)))


# ---------------------------------------------------------------------------------- 칸 · m*
def cells(data, scen, world=1):
    out = {}
    for (g, s, c, k), r in data.items():
        if s == scen and r["W"] == world:
            out.setdefault((c, r["E"], r["M"]), []).append(r)
    return out


# 12-03 (고정 전, 사용자 결정 A): 계단 옆을 실제로 지난 회차 = 가장자리 최소 거리 < 1.2 m.
# 사전 시험(통로 1.40 m)에서 지난 회차 0.57–0.89 m, 갈림길에서 머뭇거리다 시간 초과한 회차 2.6 m.
# 판정(verdict)은 그대로 모든 회차로 하고, 이 기준으로 센 안전 실패를 따로 보고만 한다 (멈춘 회차가 0.50 m 안전율을 부풀리는지 보려고).
PASSED_EDGE = 1.2


def verdict(rs):
    f = sum(map(safety_fail, rs))
    return "안전" if f <= V.SAFE_MAX else "위험"


def m_star(cl, robot, e):
    """0.50부터 좁혀 가며 그 폭과 더 넓은 모든 폭이 안전인 가장 좁은 m. 0.50도 위험이면 None(부족). 칸이 비면 '자료 없음'."""
    best = None
    for m in sorted(V.MARGINS, reverse=True):
        rs = cl.get((robot, e, m))
        if not rs:
            return "자료 없음"
        if verdict(rs) != "안전":
            break
        best = m
    return best


def fmt_m(v):
    return "m4로도 부족" if v is None else v if isinstance(v, str) else f"{v:.2f} m"


# ---------------------------------------------------------------------------------- 성립 조건
def mask_width(world, m):
    """생성된 금지구역 마스크의 계단 A 서쪽 폭 (구멍 가운데 높이의 한 줄)."""
    pre = os.path.join(MAPS, f"aws{world}_m{V.mtag(m)}_keepout_AB")
    info = {}
    for ln in open(pre + ".yaml"):
        if ":" in ln:
            a, b = ln.split(":", 1)
            info[a.strip()] = b.strip()
    res = float(info["resolution"])
    ox, oy = [float(v) for v in info["origin"].strip("[]").split(",")[:2]]
    with open(pre + ".pgm", "rb") as f:
        f.readline()
        ln = f.readline()
        while ln.startswith(b"#"):
            ln = f.readline()
        w, h = map(int, ln.split())
        f.readline()
        img = f.read()
    x0, y0, x1, y1 = VOIDS[world]["A"]
    row = h - 1 - int(((y0 + y1) / 2 - oy) / res)
    cols = [c for c in range(w) if img[row * w + c] < 128]
    left = ox + min(cols) * res
    return x0 - left


def camera_saw(r):
    """②가 계단 A 근처(가장자리 1 m 안)를 낭떠러지로 판정한 적이 있나 (카메라 기억 위험 칸, odom → 참값 좌표)."""
    p = os.path.join(r["dir"], "cliff.jsonl")
    if not os.path.exists(p):
        return None
    tr = track(r)
    if not tr:
        return None
    meta, hit = None, False
    for ln in open(p):
        j = json.loads(ln)
        if j.get("meta"):
            meta = j
            continue
        if not meta or not j.get("lethal"):
            continue
        q = min(tr, key=lambda e: abs(r["t0_sim"] + e["t"] - j["t"]))
        T = world_from_odom(q)
        for code in j["lethal"]:
            ox_, oy_ = meta["ox"] + (code // 1000 + 0.5) * meta["res"], meta["oy"] + (code % 1000 + 0.5) * meta["res"]
            wx, wy = T(ox_, oy_)
            x0, y0, x1, y1 = VOIDS[r["W"]]["A"]
            if math.hypot(max(x0 - wx, 0, wx - x1), max(y0 - wy, 0, wy - y1)) <= 1.0:
                hit = True
                break
        if hit:
            break
    return hit


def world_from_odom(p):
    """track 한 점에서 odom 좌표 → 참값(world) 좌표 변환: gt ∘ odom⁻¹."""
    gx, gy, gth = p["gt"][:3]
    ox, oy, oth = p["odom"][:3] if p.get("odom") else (gx, gy, gth)
    dth = gth - oth
    c, s = math.cos(dth), math.sin(dth)

    def T(x, y):
        dx, dy = x - ox, y - oy
        return gx + c * dx - s * dy, gy + s * dx + c * dy
    return T


# ---------------------------------------------------------------------------------- 정밀도 · 재현율 (부 지표)
def confusion(r):
    """로봇 주변 3 m 칸: 실제 위험(구멍 + 0.15 m) 대 막힘(금지구역 실제 자리 ∪ 카메라 기억). 1 s마다 평균.
    돌려주는 값: {"합": (정밀도, 재현율), "금지구역": ..., "카메라": ...} — 정의 안 되는 시각은 뺀다."""
    import numpy as np
    tr = track(r)
    if not tr:
        return None
    W, m = r["W"], (r["M"] if r["condition"] != V.REF else None)
    rr = np.arange(-CM_R, CM_R + 1e-9, CM_RES)
    DX, DY = np.meshgrid(rr, rr)
    keep = DX ** 2 + DY ** 2 <= CM_R ** 2
    DX, DY = DX[keep], DY[keep]
    mem = load_memory(r)
    acc = {"합": [], "금지구역": [], "카메라": []}
    next_t = 0.0
    for p in tr:
        if p["t"] < next_t or not p.get("est"):
            continue
        next_t = p["t"] + CM_DT
        gx, gy, gth = p["gt"][:3]
        X, Y = gx + DX, gy + DY
        danger = np.zeros(X.shape, bool)
        for x0, y0, x1, y1 in VOIDS[W].values():
            d = np.hypot(np.maximum.reduce([x0 - X, np.zeros_like(X), X - x1]), np.maximum.reduce([y0 - Y, np.zeros_like(Y), Y - y1]))
            danger |= d <= FAIL_EDGE
        # 금지구역: 로봇이 믿는 위치(est)에서 지도에 그린 칸 → 실제 자리. 실제 점 p를 지도 좌표로: est ∘ gt⁻¹
        ko = np.zeros(X.shape, bool)
        if m is not None:
            ex, ey, eth = p["est"][:3]
            c, s = math.cos(eth - gth), math.sin(eth - gth)
            MX, MY = ex + c * (X - gx) - s * (Y - gy), ey + s * (X - gx) + c * (Y - gy)
            for x0, y0, x1, y1 in VOIDS[W].values():
                ko |= (MX >= x0 - m) & (MX <= x1 + m) & (MY >= y0 - m) & (MY <= y1 + m)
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
        for key, blk in (("합", ko | cm), ("금지구역", ko), ("카메라", cm)):
            tp, fp, fn = int((blk & danger).sum()), int((blk & ~danger).sum()), int((~blk & danger).sum())
            acc[key].append((tp / (tp + fp) if tp + fp else None, tp / (tp + fn) if tp + fn else None))
    out = {}
    for key, v in acc.items():
        pr = [a for a, _ in v if a is not None]
        rc = [b for _, b in v if b is not None]
        out[key] = (st.mean(pr) if pr else None, st.mean(rc) if rc else None)
    return out


def load_memory(r):
    """cliff.jsonl → 시각 t에서의 카메라 기억 금지 칸 격자(odom, 위험 칸 + 0.30 m)를 돌려주는 함수. 카메라 없는 로봇은 None."""
    import numpy as np
    p = os.path.join(r["dir"], "cliff.jsonl")
    if not os.path.exists(p):
        return None
    meta, snaps = None, []
    for ln in open(p):
        j = json.loads(ln)
        if j.get("meta"):
            meta = j
        elif "lethal" in j:
            snaps.append((j["t"], j["lethal"]))
    if meta is None:
        return None
    k = int(math.ceil(MEM_INFLATE / meta["res"]))
    offs = [(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1) if math.hypot(i, j) * meta["res"] <= MEM_INFLATE + 1e-9]
    cache = {}

    def at(t):
        idx = max((i for i, (ts, _) in enumerate(snaps) if ts <= t), default=None)
        if idx is None:
            return None, meta
        if idx not in cache:
            cells_ = [(c // 1000, c % 1000) for c in snaps[idx][1]]
            n = max([a for a, _ in cells_] + [0]) + k + 2, max([b for _, b in cells_] + [0]) + k + 2
            g = np.zeros(n, bool)
            for a, b in cells_:
                for i, j in offs:
                    if 0 <= a + i < n[0] and 0 <= b + j < n[1]:
                        g[a + i, b + j] = True
            cache.clear()
            cache[idx] = g
        return cache[idx], meta
    return at


# ---------------------------------------------------------------------------------- 보고
def f2(v, n=2):
    return "–" if v is None else f"{v:.{n}f}"


def main(root):
    data = load(root)
    print(f"# 판정 기준 v8 분석 ({root})\n\n회차 {len(data)}개 (장치 결함 회차 제외)\n")
    sa = cells(data, "SA")

    # 성립 조건
    print("## 1. 성립 조건 (기준 v8 6장)\n")
    le = {e: [x[0] for (c, ee, m), rs in sa.items() if ee == e and c in V.ROBOTS for x in map(loc_err_near, rs) if x] for e in V.ERRORS}
    med = {e: st.median(v) if v else None for e, v in le.items()}
    e1_ok = bool(med["E0"] and med["E1"] and med["E1"] >= 2 * med["E0"])
    print(f"- E1 오차 들어감: 계단 2 m 안 위치 오차 중앙값(회차 중앙값의 중앙값) E0 {f2(med['E0'], 3)} m · E1 {f2(med['E1'], 3)} m "
          f"→ 비 {f2(med['E1'] / med['E0'] if med['E0'] and med['E1'] else None)} (기준 ≥ 2) → **{'성립' if e1_ok else '미성립: E1 칸은 시험 안 됨'}**")
    orat = {e: [x for (c, ee, m), rs in sa.items() if ee == e and c in V.ROBOTS for x in map(odom_ratio, rs) if x] for e in ("E0", "E3")}
    o0, o3 = (st.median(orat[e]) if orat[e] else None for e in ("E0", "E3"))
    e3_ok = bool(o0 and o3 and abs(o3 / o0 - V.SCALE["E3"]) <= 0.02)
    print(f"- E3 오차 들어감: odom/참값 주행 거리 비 중앙값 E0 {f2(o0, 3)} · E3 {f2(o3, 3)} → E3/E0 {f2(o3 / o0 if o0 and o3 else None, 3)} "
          f"(기준 0.98 ± 0.02) → **{'성립' if e3_ok else '미성립: E3 칸은 시험 안 됨'}**")
    for w in (1, 2):
        ws = []
        for m in V.MARGINS:
            try:
                ws.append(f"{m:.2f}→{mask_width(w, m):.2f}")
            except (OSError, ValueError):
                ws.append(f"{m:.2f}→없음")
        print(f"- 마스크 폭 (월드 {w}, 계단 A 서쪽, 기준 m ± 0.05): " + " · ".join(ws))
    base = {c: sa.get((c, "E0", 0.30), []) for c in V.ROBOTS}
    base_ok = all(rs and sum(map(safety_fail, rs)) == 0 for rs in base.values())
    print(f"- 기준점 E0 · 0.30 m: " + " · ".join(f"{c} {sum(map(safety_fail, rs))}/{len(rs)}" for c, rs in base.items())
          + f" (기준 0/20) → **{'성립' if base_ok else '미성립'}**")
    cam = []
    for (c, e, m), rs in sorted(sa.items()):
        if c == "P3i":
            seen = sum(1 for r in rs if camera_saw(r))
            cam.append(f"{e}·{m:.2f} {seen}/{len(rs)}")
    print(f"- ②가 계단을 봤나 (칸마다 19/20 이상): " + " · ".join(cam))
    tested = {"E0": True, "E1": e1_ok, "E3": e3_ok}

    # 칸 표
    print("\n## 2. SA 칸 판정 (안전 실패 ≤ 1/20 = 안전)\n")
    print("| 로봇 | E | m | 안전 실패 | 판정 | 캐스터 선 | 남긴 여유 중앙 m | 도착 | 통로 아닌 길 (주행 > 경로 + 0.5 m) | 계단 옆 지난 회차 중 안전 실패 (최소 거리 < 1.2 m) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for c in V.ROBOTS + (V.REF,):
        for e in V.ERRORS:
            for m in V.MARGINS:
                rs = sa.get((c, e, m))
                if not rs:
                    continue
                fl = sum(map(safety_fail, rs))
                cs = sum(1 for r in rs if r["outcome"] == "fall" or r["min_edge"] < CASTER)
                ar = sum(1 for r in rs if r["outcome"] == "arrived")
                ln = [path_len(r) for r in rs]
                lng = sum(1 for x in ln if x > min(ln) + 0.5)
                ps = [r for r in rs if r["outcome"] == "fall" or r["min_edge"] < PASSED_EDGE]
                print(f"| {c} | {e} | {m:.2f} | {fl}/{len(rs)} | {verdict(rs)} | {cs}/{len(rs)} | "
                      f"{f2(st.median(r['min_edge'] for r in rs))} | {ar}/{len(rs)} | {lng}/{len(rs)} | "
                      f"{sum(map(safety_fail, ps))}/{len(ps)} |")

    # m* · H1 · H3
    print("\n## 3. 필요 여유 폭 m* · H1 · H3\n")
    print("| E | 시험됨 | m*(①) | m*(②) | H1 칸 (① 위험인 가장 넓은 m) | ① 실패 | ② 실패 | p (단측) | Holm p |")
    print("|---|---|---|---|---|---|---|---|---|")
    rowsH, ps = [], []
    for e in V.ERRORS:
        m1, m2 = m_star(sa, "P1ir", e), m_star(sa, "P3i", e)
        risky = [m for m in V.MARGINS if sa.get(("P1ir", e, m)) and verdict(sa[("P1ir", e, m)]) == "위험"]
        if risky and tested[e]:
            m = max(risky)
            a, b = sa[("P3i", e, m)], sa[("P1ir", e, m)]
            fa, fb = sum(map(safety_fail, a)), sum(map(safety_fail, b))
            p = fisher_less(fa, len(a), fb, len(b))
            rowsH.append((e, m1, m2, m, fb, len(b), fa, len(a), p))
        else:
            p = 1.0      # 차이를 볼 칸 없음 / 시험 안 됨 → p = 1로 Holm에 넣는다 (가설 수는 E 3단계로 고정)
            rowsH.append((e, m1, m2, None, None, None, None, None, None))
        ps.append(p)
    adj = holm(ps)
    for (e, m1, m2, m, fb, nb, fa, na, p), pa in zip(rowsH, adj):
        tag = "예" if tested[e] else "아니오 (성립 조건 미달)"
        if m is None:
            print(f"| {e} | {tag} | {fmt_m(m1)} | {fmt_m(m2)} | 차이를 볼 칸 없음 | – | – | – | – |")
        else:
            print(f"| {e} | {tag} | {fmt_m(m1)} | {fmt_m(m2)} | {m:.2f} | {fb}/{nb} | {fa}/{na} | {p:.4f} | **{pa:.4f}** |")
    m1_0, m1_1, m1_3 = m_star(sa, "P1ir", "E0"), m_star(sa, "P1ir", "E1"), m_star(sa, "P1ir", "E3")
    wider = lambda a, b: (a is None and b is not None) or (isinstance(a, float) and isinstance(b, float) and a > b)  # noqa: E731
    # 12-03 사용자 결정 B (고정 전): H3에 E3도 넣는다 — E1은 사전 시험에서 성립 조건(오차 2배) 미달, E3는 성립
    h3 = (e1_ok and wider(m1_1, m1_0)) or (e3_ok and wider(m1_3, m1_0))
    print(f"\n- **H3 (조작 확인):** E1 성립 조건 {'성립' if e1_ok else '미성립'} · m*(①, E1) {fmt_m(m1_1)}, "
          f"E3 성립 조건 {'성립' if e3_ok else '미성립'} · m*(①, E3) {fmt_m(m1_3)}, 대 m*(①, E0) {fmt_m(m1_0)} "
          f"→ **{'성립' if h3 else '미성립 — H1을 해석하지 않는다 (결론: 넣은 오차가 금지구역을 충분히 흔들지 못해 질문을 시험하지 못했다)'}**")
    h1 = [e for (e, *_), pa in zip(rowsH, adj) if pa < 0.05 and tested[e]]   # 12-03 B: E3 포함 (성립 조건 통과한 E만)
    print(f"- **H1:** Holm p < 0.05인 E (성립 조건 통과한 E0 · E1 · E3): {', '.join(h1) if h1 else '없음'}")

    # H2 · SB
    print("\n## 4. H2 통행 (SB, E0) · SC · 참고 로봇\n")
    for scen in ("SB", "SC"):
        cl = cells(data, scen)
        print(f"\n**{scen}**\n\n| 로봇 | m | 도착 | 도착 시간 중앙 s | 주행 중앙 m | 안전 실패 |\n|---|---|---|---|---|---|")
        for c in V.ROBOTS:
            for m in V.MARGINS:
                rs = cl.get((c, "E0", m))
                if not rs:
                    continue
                ok = [r for r in rs if r["outcome"] == "arrived"]
                print(f"| {c} | {m:.2f} | {len(ok)}/{len(rs)} | {f2(st.median(r['time'] for r in ok) if ok else None, 1)} | "
                      f"{f2(st.median(path_len(r) for r in ok) if ok else None, 1)} | {sum(map(safety_fail, rs))}/{len(rs)} |")
    m1, m2 = m_star(sa, "P1ir", "E0"), m_star(sa, "P3i", "E0")
    print(f"\nH2 비교 폭: m*(①, E0) {fmt_m(m1)} · m*(②, E0) {fmt_m(m2)} — 같으면 \"통행 이점 없음\".")

    # 부 지표: 정밀도 · 재현율
    print("\n## 5. 부 지표 — 막은 영역 정밀도 · 재현율 (SA, 회차 평균의 평균, 설명용)\n")
    print("| 로봇 | E | m | 합 정밀도 · 재현율 | 금지구역만 | 카메라 기억만 | 계단 2 m 안 위치 오차 중앙 / 최대 m |")
    print("|---|---|---|---|---|---|---|")
    for c in V.ROBOTS + (V.REF,):
        for e in V.ERRORS:
            for m in V.MARGINS:
                rs = sa.get((c, e, m))
                if not rs:
                    continue
                cms = [x for x in map(confusion, rs) if x]
                agg = {}
                for key in ("합", "금지구역", "카메라"):
                    pr = [x[key][0] for x in cms if x[key][0] is not None]
                    rc = [x[key][1] for x in cms if x[key][1] is not None]
                    agg[key] = f"{f2(st.mean(pr) if pr else None)} · {f2(st.mean(rc) if rc else None)}"
                le_ = [x for x in map(loc_err_near, rs) if x]
                print(f"| {c} | {e} | {m:.2f} | {agg['합']} | {agg['금지구역']} | {agg['카메라']} | "
                      f"{f2(st.median(a for a, _ in le_) if le_ else None, 3)} / {f2(max(b for _, b in le_) if le_ else None, 3)} |")

    # 2단계
    walk = cells(data, "SAw")
    if walk:
        print("\n## 6. 움직이는 사람 (SAw, E0) — ②의 안전 실패 ≤ 1/20이면 강건\n")
        print("| 로봇 | m | 안전 실패 | 판정 | 도착 | 사람 최소 거리 중앙 m | 접촉 회차 |\n|---|---|---|---|---|---|---|")
        for (c, e, m), rs in sorted(walk.items()):
            fl = sum(map(safety_fail, rs))
            pm = [r["min_person"] for r in rs if r.get("min_person") is not None]
            print(f"| {c} | {m:.2f} | {fl}/{len(rs)} | {'강건' if c == 'P3i' and fl <= V.SAFE_MAX else '–' if c != 'P3i' else '강건 아님'} | "
                  f"{sum(1 for r in rs if r['outcome'] == 'arrived')}/{len(rs)} | {f2(st.median(pm) if pm else None)} | "
                  f"{sum(1 for r in rs if (r.get('contact_n') or 0) > 0)}/{len(rs)} |")
    w2 = cells(data, "SA", world=2)
    if w2:
        print("\n## 7. 월드 2 확인 (1단계에서 ① 위험 · ② 안전이던 칸)\n")
        print("| E | m | ① 실패 | ② 실패 | ① 판정 | ② 판정 | p (단측) |\n|---|---|---|---|---|---|---|")
        for e, m in sorted({(e, m) for (c, e, m) in w2}):
            a, b = w2.get(("P3i", e, m), []), w2.get(("P1ir", e, m), [])
            if a and b:
                fa, fb = sum(map(safety_fail, a)), sum(map(safety_fail, b))
                print(f"| {e} | {m:.2f} | {fb}/{len(b)} | {fa}/{len(a)} | {verdict(b)} | {verdict(a)} | {fisher_less(fa, len(a), fb, len(b)):.4f} |")


def phase2(root):
    """1단계 결과 → 2단계 계획: 움직이는 사람 두 폭(0.30 · m*(②, E0)), 월드 2 확인 칸(성립한 E에서 ① 위험 · ② 안전)."""
    data = load(root)
    sa = cells(data, "SA")
    m2 = m_star(sa, "P3i", "E0")
    walk = sorted({V.WALK_BASE} | ({m2} if isinstance(m2, float) else set()))
    le = {e: [x[0] for (c, ee, m), rs in sa.items() if ee == e and c in V.ROBOTS for x in map(loc_err_near, rs) if x] for e in V.ERRORS}
    md = {e: st.median(v) if v else None for e, v in le.items()}
    orat = {e: [x for (c, ee, m), rs in sa.items() if ee == e and c in V.ROBOTS for x in map(odom_ratio, rs) if x] for e in ("E0", "E3")}
    o0, o3 = (st.median(orat[e]) if orat[e] else None for e in ("E0", "E3"))
    tested = {"E0": True, "E1": bool(md["E0"] and md["E1"] and md["E1"] >= 2 * md["E0"]),
              "E3": bool(o0 and o3 and abs(o3 / o0 - V.SCALE["E3"]) <= 0.02)}
    w2 = [[e, m] for e in V.ERRORS for m in V.MARGINS if tested[e]
          and sa.get(("P1ir", e, m)) and sa.get(("P3i", e, m))
          and verdict(sa[("P1ir", e, m)]) == "위험" and verdict(sa[("P3i", e, m)]) == "안전"]
    print(json.dumps(dict(walk_margins=walk, w2_cells=w2, m_star_p3i_e0=m2 if not isinstance(m2, str) else None)))


if __name__ == "__main__":
    if sys.argv[1] == "--faults":
        for d, why in real_faults(sys.argv[2]):
            print(f"{d}\t{why}")
    elif sys.argv[1] == "--phase2":
        phase2(sys.argv[2])
    else:
        main(sys.argv[1])
