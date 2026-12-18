"""최종 발표 17–20장 영상, 재촬영판 (12-07) — tools/capture_hf_batch.sh 가 고른 회차의 20 Hz 프레임으로 만든다.

    python3 tools/video_final4_hf.py   → 발표 자료/화면/비교영상_재촬영/*.mp4

왼쪽 ① 현장 표준(P1ir), 오른쪽 ② 카메라 기억(P3i). 본 시험과 같은 설정 · 같은 시드로 다시 돌린 회차라 숫자는 본 시험과 조금 다를 수 있다.
실제 속도(1배속). 로봇에 표시를 그리지 않는다. IR이 전진을 막은 동안(ir.jsonl의 정지 구간, 풀리지 않았으면 끝까지) 노란 띠를 띄운다.
12-07 보완: 바닥에 로봇이 믿는 것을 겹친다 — 노란 선 = 실제 계단 가장자리(VOIDS), 회색 띠 = 운영자가 그린 금지구역(+여유 폭),
자홍 칸 = 카메라 기억이 막은 칸(cliff.jsonl, odom 좌표 → 그 시각 참값 · odom 자세로 월드에 옮김). 위 띠에 가장자리 거리 d(참값),
아래에 두 로봇의 d 시간 그래프(15 cm = 안전 실패 기준).
"""
import math
import glob
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results_JW-laptop", "capture_hf")
OUT = os.path.join(HERE, "..", "..", "발표 자료", "화면", "비교영상_재촬영")
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
STEP, FPS = 0.05, 20                    # 실제 속도
CROP = None                             # 재촬영 카메라가 이미 계단 주변(460×380)만 찍는다
SCALE = 1.4
GRAY, MAG = (140, 146, 154), (176, 0, 176)
IR_BG, IR_FG = (242, 183, 5), (60, 40, 0)
# 월드 1 (AWS) 기하 — geometry.py(VOIDS · OVERHEAD)와 같은 값. 재촬영 카메라는 원래 위 카메라 화면의 (240, 190)–(700, 570) 부분과 같다
VOIDS = {"A": (8.2, 3.0, 11.0, 5.4), "B": (6.6, 9.5, 9.0, 11.2)}
OV = dict(x=5.75, y=6.9, z=24.0, hfov=2 * math.atan(5.75 / 24.0), w=720, h=600)
_F = (OV["w"] / 2) / math.tan(OV["hfov"] / 2)
_CX = OV["x"] + (470 - OV["w"] / 2) * OV["z"] / _F
_CY = OV["y"] - (380 - OV["h"] / 2) * OV["z"] / _F
SHIFT = {"h2": 0.52, "wide": 0.52, "h3": 0.0, "s8": 0.52}
MARGIN = {("wide", "P1ir"): 0.30}          # 나머지는 0.15
YEL = (245, 190, 0)
SAFE = 0.15
MIN_SHOW = 0.6                          # 아주 짧은 정지도 띠는 이만큼은 보이게 (실제 길이는 띠에 적는다)

SCENES = [  # 이름, 장면, 바닥 시나리오, 시드, 시작 s, 왼쪽 제목, 오른쪽 제목
    ("1_두칸_오프셋", "h2", "SA", 605, 3.0, "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
    ("2_margin확대_오프셋", "wide", "SA", 605, 3.0, "① 현장 표준, margin 0.30 m", "② 카메라 기억 (제안), margin 0.15 m"),
    ("3_사람_회피", "h3", "SAh", 618, 3.0, "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
    ("4_후진_등뒤계단", "s8", "S8d", 605, 9.0, "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
]


def load(sc, S, robot, seed):
    tr, *sd = open(os.path.join(RES, sc, f"pick_{robot}.txt")).read().split()
    seed = int(sd[0]) if sd else seed
    d = os.path.join(RES, sc, tr, f"{S}_{robot}_{seed}")
    r = json.load(open(os.path.join(d, "result.json")))
    files = sorted(glob.glob(d + "_hf/*.jpg"))
    ft = [float(os.path.basename(f)[:-4].split("_")[1]) for f in files]
    starts = [json.loads(l)["t"] for l in open(os.path.join(d, "ir_start.jsonl")) if l.strip()]
    ends = {}
    if os.path.exists(os.path.join(d, "ir.jsonl")):
        for l in open(os.path.join(d, "ir.jsonl")):
            if l.strip():
                for a, b, _ in json.loads(l)["stops"]:
                    ends[round(a, 1)] = b
    stops = [(s, ends.get(round(s, 1), 1e9)) for s in starts]
    cells, grid = [], None
    cp = os.path.join(d, "cliff.jsonl")
    if robot == "P3i" and os.path.exists(cp):
        for l in open(cp):
            j = json.loads(l)
            if j.get("meta"):
                grid = (j["ox"], j["oy"], j["res"])
            else:
                cells.append(j)
    track = json.load(open(os.path.join(d, "track.json")))
    # 시계 맞추기: result(time · events) · track은 회차 시작(t0_sim)부터 센 시각, 프레임 · IR · cliff.jsonl은 시뮬레이션 절대 시각
    off = r["t0_sim"]
    r["time"] += off
    for e in r["events"]:
        e["t"] += off
    for p in track:
        p["t"] += off
    dser = [(p["t"], edge_d(p["gt"][0], p["gt"][1])) for p in track]
    print(f"  {robot} {tr}: {r['outcome']} {r['time']} s · 가장자리 최소 {r['min_edge']} m · IR 정지 {stops} · 프레임 {len(files)}")
    return dict(r=r, files=files, ft=ft, stops=stops, cache={}, dir=d, sc=sc, robot=robot, cells=cells, grid=grid,
                track=track, dser=dser)


def px(x, y):
    """월드 바닥 (x, y) → 확대한 화면 픽셀."""
    return (int(round((230 + (x - _CX) * _F / OV["z"]) * SCALE)), int(round((190 - (y - _CY) * _F / OV["z"]) * SCALE)))


def edge_d(x, y):
    """로봇 중심에서 가장 가까운 계단 가장자리까지 [m], 구멍 안이면 음수 (geometry.void_depth의 부호 반대)."""
    best = 1e9
    for x0, y0, x1, y1 in VOIDS.values():
        dx, dy = max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)
        d = math.hypot(dx, dy) if dx or dy else -min(x - x0, x1 - x, y - y0, y1 - y)
        best = min(best, d)
    return best


def at(seq, t, key="t"):
    i = min(range(len(seq)), key=lambda k: abs(seq[k][key] - t))
    return seq[i]


def overlay(f, run, t):
    sc, robot = run["sc"], run["robot"]
    x0, y0, x1, y1 = VOIDS["A"]
    sh, m = SHIFT[sc], MARGIN.get((sc, robot), 0.15)
    kx0, ky1 = x0 + sh - m, y1 - sh + m                 # 그린 금지구역(서 · 북 변만 δ 안쪽) + 여유 폭
    lay = f.copy()
    cv2.rectangle(lay, px(x0, y1), px(x1, y0), (40, 40, 230), -1)     # 빨강: 실제 계단 — 금지구역에 덮이지 않은 부분만 남는다 (지도에는 빈 바닥)
    a, b = px(kx0, ky1), px(x1 + m, y0 - m)
    cv2.rectangle(lay, a, b, (150, 150, 150), -1)
    if run["cells"]:
        e = None
        for c in run["cells"]:
            if c["t"] <= t:
                e = c
        if e and e["lethal"]:
            tr = at(run["track"], e["t"])
            gx, gy, gth = tr["gt"][:3]
            ox_, oy_, oth = tr["odom"]
            dth = gth - oth
            cs, sn = math.cos(dth), math.sin(dth)
            for v in e["lethal"]:
                ix, iy = divmod(v, 1000)
                u = run["grid"][0] + (ix + 0.5) * run["grid"][2] - ox_
                w_ = run["grid"][1] + (iy + 0.5) * run["grid"][2] - oy_
                wx, wy = gx + cs * u - sn * w_, gy + sn * u + cs * w_
                h = run["grid"][2] / 2
                cv2.rectangle(lay, px(wx - h, wy + h), px(wx + h, wy - h), (176, 0, 176), -1)
    f = cv2.addWeighted(lay, 0.45, f, 0.55, 0)
    for k, (vx0, vy0, vx1, vy1) in VOIDS.items():
        cv2.rectangle(f, px(vx0, vy1), px(vx1, vy0), YEL[::-1], 3, cv2.LINE_AA)
    a, b = px(kx0, ky1), px(x1 + m, y0 - m)
    for i in range(a[0], b[0], 16):                     # 점선 테두리
        cv2.line(f, (i, a[1]), (min(i + 8, b[0]), a[1]), (90, 90, 90), 2)
    for j in range(a[1], b[1], 16):
        cv2.line(f, (a[0], j), (a[0], min(j + 8, b[1])), (90, 90, 90), 2)
    return f


def darken_robot(f, run, t):
    """흰 로봇이 흰 바닥에서 안 보여서(12-07 사용자) 로봇만 검게 칠한다 — 후처리. 참값 위치 반경 0.3 m 안의
    무채색 밝은 픽셀(바닥은 노란빛, 계단은 회갈색이라 빠진다) 중 가장 큰 덩어리를 음영을 살려 어둡게."""
    p = at(run["track"], t)["gt"]
    u, v = 230 + (p[0] - _CX) * _F / OV["z"], 190 - (p[1] - _CY) * _F / OV["z"]
    r = int(0.30 * _F / OV["z"])
    h, w = f.shape[:2]
    x0, x1, y0, y1 = max(int(u) - r, 0), min(int(u) + r, w), max(int(v) - r, 0), min(int(v) + r, h)
    if x0 >= x1 or y0 >= y1:
        return f
    pt = f[y0:y1, x0:x1].astype(np.int16)
    mx, mn = pt.max(axis=2), pt.min(axis=2)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    m = ((mx - mn) <= 7) & (mn > 120) & ((xx - u) ** 2 + (yy - v) ** 2 <= r * r)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if n <= 1:
        return f
    m = lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    dark = (25 + (255 - pt) * 0.5).clip(0, 255)
    pt[m] = dark[m]
    f[y0:y1, x0:x1] = pt.astype(np.uint8)
    return f


def frame_at(run, t):
    i = int(np.argmin([abs(x - t) for x in run["ft"]]))
    if i not in run["cache"]:
        run["cache"] = {i: cv2.imread(run["files"][i])}
    return run["cache"][i].copy()


def status(run, t):
    r = run["r"]
    ev = {}
    for e in r["events"]:
        ev.setdefault(e["kind"], e)
    backing = "backup" in ev and ev["backup"]["t"] <= t < ev.get("backup_end", {"t": 1e9})["t"]
    for s, e in run["stops"]:
        if s <= t < max(e, s + MIN_SHOW):
            if backing or ("backup" in ev and s >= ev["backup"]["t"]):
                return f"앞 IR 감지 — 후진은 막지 못함", "ir"
            return "IR 감지 — 전진만 차단, 회전은 계속", "ir"
    if "fall" in ev and t >= ev["fall"]["t"]:
        return "추락", (208, 59, 59)
    if "backup" in ev and ev["backup"]["t"] <= t:
        end = ev.get("backup_end")
        if end is None or t < end["t"]:
            return "사람에게 길을 비켜 주려고 후진 중", (42, 100, 190)
        if end.get("result") == "stopped":
            return "후진을 멈춤 — 기억한 등 뒤 계단 앞에서 대기", MAG
        return "요청한 거리만큼 후진 끝 (등 뒤 계단을 못 봄)", (82, 81, 78)
    if "reached" in ev and t >= ev["reached"]["t"]:
        return "목적지 도착", (12, 140, 12)
    if r["outcome"] == "arrived" and t >= r["time"]:
        return "목적지 도착", (12, 140, 12)
    if r["outcome"] in ("failed", "timeout") and run["stops"] and t >= run["stops"][0][0]:
        return "IR 정지 뒤 복구 중", (82, 81, 78)
    return "주행 중", (82, 81, 78)


def panel(run, t, title, col, font, small):
    f = frame_at(run, t)
    f = darken_robot(f, run, t)
    f = cv2.resize(f, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_CUBIC)
    f = overlay(f, run, t)
    w = f.shape[1]
    dnow = min(run["dser"], key=lambda p: abs(p[0] - t))[1]
    msg, scol = status(run, t)
    im = Image.new("RGB", (w, 96), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 9, 95], fill=col)
    dr.text((22, 6), title, font=font, fill=(11, 11, 11))
    dtxt = f"d {dnow:.2f} m".replace("-", "−")
    dr.text((w - 12 - dr.textlength(dtxt, font=font), 6), dtxt, font=font, fill=(208, 30, 30) if dnow < SAFE else (11, 11, 11))
    if scol == "ir":
        dr.rectangle([18, 50, w - 10, 90], fill=IR_BG)
        dr.text((28, 54), msg, font=small, fill=IR_FG)
    else:
        dr.text((22, 54), msg, font=small, fill=scol)
    return np.vstack([cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR), f])


def graph(a, b, t0, t1, t, W, font):
    """두 로봇의 가장자리 거리 d(t). 지금 시각까지만 그린다."""
    H, top, bot, lft, rgt = 210, 14, 172, 150, W - 20
    im = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    lo, hi = -0.1, 0.8
    Y = lambda v: bot - (min(max(v, lo), hi) - lo) / (hi - lo) * (bot - top)
    X = lambda s: lft + (s - t0) / (t1 - t0) * (rgt - lft)
    dr.rectangle([lft, top, rgt, bot], outline=(220, 222, 226))
    for v, lab, col in ((0.0, "가장자리 0", (60, 60, 60)), (SAFE, "15 cm", (208, 30, 30)), (0.5, "0.5 m", (160, 160, 160))):
        y = Y(v)
        for i in range(lft, rgt, 12):
            dr.line([(i, y), (min(i + 6, rgt), y)], fill=col, width=2 if v == SAFE else 1)
        dr.text((lft - 10 - dr.textlength(lab, font=font), y - 13), lab, font=font, fill=col)
    for run, col in ((a, GRAY), (b, MAG)):
        pts = [(X(s), Y(v)) for s, v in run["dser"] if t0 <= s <= t]
        if len(pts) > 1:
            dr.line(pts, fill=col, width=4)
    dr.line([(X(t), top), (X(t), bot)], fill=(120, 120, 120), width=1)
    dr.text((10, top), "가장자리", font=font, fill=(60, 60, 60))
    dr.text((10, top + 24), "거리 d", font=font, fill=(60, 60, 60))
    return im


def end_time(run):
    r = run["r"]
    t = r["time"]
    for s, e in run["stops"]:
        t = max(t, min(e, s + 3.0) if e < 1e8 else s + 3.0)
    return min(t, run["ft"][-1] if run["ft"] else t)


def make(name, sc, S, seed, t0, tl, trr):
    print(name)
    a, b = load(sc, S, "P1ir", seed), load(sc, S, "P3i", seed)
    if sc == "s8":
        t0 = 9.0
    assert a["r"]["seed"] == b["r"]["seed"], "두 로봇의 시드가 다르다"
    seed = a["r"]["seed"]
    t1 = min(max(end_time(a), end_time(b)) + 1.0, max(a["ft"][-1], b["ft"][-1]))
    font, small, foot_font = ImageFont.truetype(FONT, 28), ImageFont.truetype(FONT, 22), ImageFont.truetype(FONT, 20)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{name}.mp4")
    vw, t, img = None, t0, None
    while t <= t1 + 1e-6:
        L, R = panel(a, t, tl, GRAY, font, small), panel(b, t, trr, MAG, font, small)
        body = np.hstack([L, np.full((L.shape[0], 14, 3), 255, np.uint8), R])
        foot = graph(a, b, t0, t1, t, body.shape[1], foot_font)
        fd = ImageDraw.Draw(foot)
        fd.text((10, foot.height - 30), "노란 선 실제 계단 가장자리 · 회색 그린 금지구역 · 빨강 금지구역 밖 계단(지도엔 빈 바닥) · 자홍 카메라가 막은 칸",
                font=foot_font, fill=(110, 116, 123))
        tt = f"{t:5.2f} s"
        fd.text((foot.width - 24 - fd.textlength(tt, font=foot_font), 16), tt, font=foot_font, fill=(110, 116, 123))
        img = np.vstack([body, cv2.cvtColor(np.asarray(foot), cv2.COLOR_RGB2BGR)])
        img = img[: img.shape[0] // 2 * 2, : img.shape[1] // 2 * 2]
        if vw is None:
            vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (img.shape[1], img.shape[0]))
            cv2.imwrite(os.path.join(OUT, f"{name}_poster.jpg"), img)
        vw.write(img)
        t += STEP
    for _ in range(FPS * 2):
        vw.write(img)
    vw.release()
    print(" ", out, f"{t1 - t0:.1f} s")


if __name__ == "__main__":
    import sys
    for s in SCENES:
        if len(sys.argv) == 1 or s[1] in sys.argv[1:]:
            make(*s)
