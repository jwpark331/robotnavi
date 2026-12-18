"""최종 발표 16장 뒤 시나리오 영상 4개 (12-07, 판정 뒤 — 판정에 쓰지 않는다, 고정 파일 아님)

    python3 tools/video_final4.py   → 발표 자료/화면/비교영상/*.mp4

본 시험 회차의 위에서 본 영상(video.mp4)을 같은 시뮬레이션 시각끼리 맞춰 나란히 붙인다.
왼쪽 ① 현장 표준(P1ir), 오른쪽 ② 카메라 기억(P3i, 제안). 같은 묶음 · 같은 시드.
계단 주변만 잘라 키우고, 로봇에 고리를 그린다. IR 급정지(ir_start.jsonl) 순간부터 1.5 s 동안 노란 띠를 띄운다.
"""
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results_JW-laptop")
OUT = os.path.join(HERE, "..", "..", "발표 자료", "화면", "비교영상")
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
STEP, FPS = 0.2, 8                     # 출력 한 장 = 시뮬 0.2 s, 8 fps → 1.6배속
CROP = (240, 190, 700, 570)            # 원본 720×600 중 계단 주변 (x0, y0, x1, y1)
SCALE = 1.4
A = np.array([[60.497, 0.356, 4.726], [-0.3, -58.0, 704.655]])   # 월드 (x, y, 1) → 원본 픽셀 (최소제곱, 오차 중앙 2 px)
GRAY, MAG = (140, 146, 154), (176, 0, 176)
IR_BG, IR_FG = (242, 183, 5), (60, 40, 0)

SCENES = [
    # 이름, 왼쪽 회차, 오른쪽 회차, 시작 s, 끝 s, 왼쪽 제목, 오른쪽 제목
    ("1_두칸_오프셋", "v10_H2/w1-m015-d052-D1S1/SA_P1ir_605", "v10_H2/w1-m015-d052-D1S1/SA_P3i_605", 3.0, 16.0,
     "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
    ("2_margin확대_오프셋", "v10_WIDE/w1-m030-d052-D1S1/SA_P1ir_605", "v10_WIDE/w1-m015-d052-D1S1/SA_P3i_605", 3.0, 15.5,
     "① 현장 표준, margin 0.30 m", "② 카메라 기억 (제안), margin 0.15 m"),
    ("3_사람_회피", "v10_H3/w1-m015-d000-D1S1/SAh_P1ir_618", "v10_H3/w1-m015-d000-D1S1/SAh_P3i_618", 3.0, 25.5,
     "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
    ("4_후진_등뒤계단", "v10_S8/w1-m015-d052-D1S1/S8d_P1ir_605", "v10_S8/w1-m015-d052-D1S1/S8d_P3i_605", 9.0, 31.0,
     "① 현장 표준 (금지구역 + 앞 IR)", "② 카메라 기억 (제안)"),
]


def load(rel):
    d = os.path.join(RES, rel)
    r = json.load(open(os.path.join(d, "result.json")))
    cap = cv2.VideoCapture(os.path.join(d, "video.mp4"))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    ir = [json.loads(l)["t"] for l in open(os.path.join(d, "ir_start.jsonl")) if l.strip()]
    track = json.load(open(os.path.join(d, "track.json")))
    bg = np.median(np.stack(frames), axis=0).astype(np.int16)     # 움직이는 것(로봇 · 사람)을 뺀 배경
    return dict(r=r, frames=frames, ir=ir, track=track, bg=bg)


def frame_at(run, t):
    ft = run["r"]["frame_t"][:len(run["frames"])]
    i = int(np.argmin([abs(x - t) for x in ft]))
    return run["frames"][i].copy(), ft[i]


def robot_px(run, t, f):
    """궤적으로 예측한 자리 근처(반경 40 px)에서 배경과 다른 흰 원판의 중심으로 보정한다 (원근 탓 오차 최대 13 px)."""
    g = min(run["track"], key=lambda x: abs(x["t"] - t))["gt"]
    px, py = A @ np.array([g[0], g[1], 1.0])
    h, w = f.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    near = (xx - px) ** 2 + (yy - py) ** 2 < 40 ** 2
    white = (f.min(axis=2) > 200) & (np.abs(f.astype(np.int16) - run["bg"]).sum(axis=2) > 60)
    ys, xs = np.where(near & white)
    if len(xs) > 30:
        return xs.mean(), ys.mean()
    return px, py


def status(run, t):
    r = run["r"]
    ev = {}
    for e in r["events"]:
        ev.setdefault(e["kind"], e)
    if any(s <= t < s + 1.5 for s in run["ir"]):
        return "IR 급정지 — 앞 IR 아래 바닥이 사라짐", "ir"
    if "fall" in ev and t >= ev["fall"]["t"]:
        return "추락", (208, 59, 59)
    if "backup" in ev and ev["backup"]["t"] <= t:
        end = ev.get("backup_end")
        if end is None or t < end["t"]:
            return "사람에게 길을 비켜 주려고 후진 중", (42, 100, 190)
        if end.get("result") == "stopped":
            return "후진을 멈춤 — 기억한 등 뒤 계단 앞에서 대기", MAG
        return "요청한 거리만큼 후진 끝 (등 뒤 계단을 못 봄)", (82, 81, 78)
    if r["outcome"] == "arrived" and t >= r["time"]:
        return "목적지 도착", (12, 140, 12)
    if "reached" in ev and t >= ev["reached"]["t"]:
        return "목적지 도착", (12, 140, 12)
    if r["outcome"] in ("failed", "timeout") and run["ir"] and t >= run["ir"][0]:
        return "IR 급정지 뒤 복구 중 (끝내 주행 포기)", (82, 81, 78)
    return "주행 중", (82, 81, 78)


def panel(run, t, title, col, font, small):
    f, _ = frame_at(run, t)
    px, py = robot_px(run, t, f)
    cv2.circle(f, (int(px), int(py)), 19, col[::-1], 3, cv2.LINE_AA)
    x0, y0, x1, y1 = CROP
    f = cv2.resize(f[y0:y1, x0:x1], None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_CUBIC)
    w = f.shape[1]
    msg, scol = status(run, t)
    im = Image.new("RGB", (w, 96), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 9, 95], fill=col)
    dr.text((22, 6), title, font=font, fill=(11, 11, 11))
    if scol == "ir":
        dr.rectangle([18, 50, w - 10, 90], fill=IR_BG)
        dr.text((28, 54), msg, font=small, fill=IR_FG)
    else:
        dr.text((22, 54), msg, font=small, fill=scol)
    top = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    return np.vstack([top, f])


def make(name, left, right, t0, t1, tl, tr_):
    a, b = load(left), load(right)
    assert a["r"]["seed"] == b["r"]["seed"]
    font, small = ImageFont.truetype(FONT, 28), ImageFont.truetype(FONT, 24)
    foot_font = ImageFont.truetype(FONT, 20)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{name}.mp4")
    vw = None
    t = t0
    while t <= t1 + 1e-6:
        L = panel(a, t, tl, GRAY, font, small)
        R = panel(b, t, tr_, MAG, font, small)
        gap = np.full((L.shape[0], 14, 3), 255, np.uint8)
        body = np.hstack([L, gap, R])
        foot = Image.new("RGB", (body.shape[1], 36), (255, 255, 255))
        ImageDraw.Draw(foot).text((10, 6), f"시뮬레이션 {t:5.1f} s · 약 1.6배속 · 같은 시드 {a['r']['seed']} · 회색 바닥 = 계단(낭떠러지) · 고리 = 로봇",
                                  font=foot_font, fill=(110, 116, 123))
        img = np.vstack([body, cv2.cvtColor(np.array(foot), cv2.COLOR_RGB2BGR)])
        if img.shape[1] % 2:
            img = img[:, :-1]
        if img.shape[0] % 2:
            img = img[:-1]
        if vw is None:
            vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (img.shape[1], img.shape[0]))
            cv2.imwrite(os.path.join(OUT, f"{name}_poster.jpg"), img)
        vw.write(img)
        t += STEP
    for _ in range(FPS * 2):        # 마지막 장면 2 s 유지
        vw.write(img)
    vw.release()
    print(out, img.shape)


if __name__ == "__main__":
    for s in SCENES:
        make(*s)
