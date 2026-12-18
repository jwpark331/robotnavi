"""보고서 v3 사진 그림 — 화면 캡처(../그림/)를 확대 크롭 + 주석.

원본 프레임은 리눅스 노트북(capture/)에만 있어 이 PC 의 캡처 jpg/png 에서 잘라 쓴다.
계단 가장자리 윤곽은 손으로 그리지 않고 Gazebo 계단 회색(194,190,173)을 색으로 찾아 그린다.
RViz 색 뜻은 확인되지 않았으므로(그림/README ⚠️) 영역 이름은 비교로 알 수 있는 것만 붙인다.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, *[".."] * 7, ".claude", "skills", "engineering-report-kr", "scripts"))
import fig_style  # noqa: E402

fig_style.apply()
SRC = os.path.join(HERE, "..", "그림")
OUT = os.path.join(HERE, "fig")
STAIR = np.array([194, 190, 173])
PINK, TEAL, DARK = "#C2185B", "#00897B", "#222222"
BOX = dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85)


def load(name):
    return Image.open(os.path.join(SRC, name)).convert("RGB")


def crop(im, box, scale=2, rviz=False):
    c = im.crop(box)
    c = c.resize((c.width * scale, c.height * scale), Image.NEAREST if rviz else Image.LANCZOS)
    if not rviz:
        c = c.filter(ImageFilter.UnsharpMask(radius=2, percent=110, threshold=2))
    return c


def stair_outline(ax, img, scale=1, color=PINK):
    a = np.asarray(img).astype(int)
    m = (np.abs(a - STAIR).max(axis=2) < 14).astype(float)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3 * scale))) / 255
    ax.contour(m, levels=[0.5], colors=color, linewidths=1.3, linestyles="--")


def bare(ax):
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True), s.set_color("#999999"), s.set_linewidth(0.6)


def note(ax, xy, text, txy, color=DARK):
    ax.annotate(text, xy=xy, xytext=txy, fontsize=7.5, color=color, ha="center", bbox=BOX,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=0.9, shrinkB=4))


def outcome(ax, text, color):
    ax.text(0.02, 0.03, text, transform=ax.transAxes, fontsize=8, color="white", weight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc=color, ec="none", alpha=0.92))


# ------------------------------------------------------------------ 비교 2종
def compare(fname, out, rows, rv_box, gz_box):
    """rows: [(행 제목, y0, 로봇(RViz 원좌표), 로봇(Gazebo 원좌표), 결과 문구, 색, RViz 주석 목록)]"""
    im = load(fname)
    fig, axs = plt.subplots(len(rows), 2, figsize=(6.3, 6.6),
                            gridspec_kw=dict(wspace=0.03, hspace=0.12))
    for r, (title, y0, rob_rv, rob_gz, res, col, rv_notes) in enumerate(rows):
        x0, ya, x1, yb = rv_box
        rv = crop(im, (x0, y0 + ya, x1, y0 + yb), rviz=True)
        gx0, gya, gx1, gyb = gz_box
        gz = crop(im, (gx0, y0 + gya, gx1, y0 + gyb))
        a, b = axs[r]
        a.imshow(rv), b.imshow(gz)
        bare(a), bare(b)
        rx, ry = 2 * (rob_rv[0] - x0), 2 * (rob_rv[1] - y0 - ya)
        a.add_patch(Circle((rx, ry), 46, fill=False, ec=TEAL, lw=1.6))
        ty = ry - 230 if ry > 330 else ry + 250   # 위가 좁으면 아래에 단다
        note(a, (rx - 30, ry + (-36 if ty < ry else 36)), "로봇이 믿는 자기 위치\n(초록 = AMCL 입자)", (rx - 40, ty), TEAL)
        for (px, py), txt, (tx, ty) in rv_notes:
            note(a, (2 * (px - x0), 2 * (py - y0 - ya)), txt, (2 * (tx - x0), 2 * (ty - y0 - ya)), PINK)
        gxr, gyr = 2 * (rob_gz[0] - gx0), 2 * (rob_gz[1] - y0 - gya)
        b.add_patch(Circle((gxr, gyr), 52, fill=False, ec=TEAL, lw=1.6))
        stair_outline(b, gz, scale=2)
        note(b, (gxr + 10, gyr + 40), "로봇", (gxr - 150, gyr + 220), TEAL)
        sx, sy = 2 * (1030 - gx0), 2 * (440 - gya)   # 계단 가운데 (패널 안 좌표, 두 패널 공통)
        b.text(sx, sy, "계단", fontsize=8, color=PINK, ha="center", weight="bold", bbox=BOX)
        outcome(b, res, col)
        a.set_title(title, loc="left", fontsize=8.5, weight="bold", pad=3)
        b.set_title("Gazebo, 실제 (점선 = 계단 가장자리)", loc="left", fontsize=8, pad=3, color="#555555")
        if r == 0:
            a.text(0.0, 1.13, "RViz, 로봇이 믿는 비용지도", transform=a.transAxes, fontsize=8, color="#555555")
    fig_style.save(fig, os.path.join(OUT, out))


# 선이 두 칸 어긋남 (시드 620, C3) — 그림/README 의 회차 값
compare(
    "비교_선이 두 칸 틀림_①대②.jpg", "p_line_shift.png",
    [("(a) ① 현장 표준", 122, (265, 500), (895, 505),
      "IR 긴급 정지 · 가장자리 최소 0.167 m", PINK,
      [((470, 620), "운영자 금지구역\n(0.52 m 어긋나게 그림)", (420, 710))]),
     ("(b) ② 카메라 기억", 1056, (255, 1440), (895, 1437),
      "가장자리 0.28 m 앞에서 멈춤", TEAL,
      [((300, 1560), "카메라 기억이 막은 영역\n(금지구역보다 바깥까지)", (380, 1640))])],
    rv_box=(60, 180, 540, 620), gz_box=(720, 240, 1200, 680))

# 계단을 등지고 물러나기 (시드 601, C3)
compare(
    "비교_등지고 물러나기_③대②.jpg", "p_backup.png",
    [("(a) ③ 기억 없는 카메라", 122, (250, 615), (900, 500),
      "중심이 가장자리를 넘음 (-0.016 m)", PINK, []),
     ("(b) ② 카메라 기억", 1056, (255, 1440), (895, 1432),
      "가장자리 0.307 m 앞에서 멈춤", TEAL, [])],
    rv_box=(60, 250, 540, 690), gz_box=(720, 240, 1200, 680))


# ------------------------------------------------------------------ 추락 3컷 (시드 602, C0)
im = load("한칸_사람_추락_602.png")
W = 660
cuts = [(0, (245, 370), "10.8 s", "사람을 피해 모서리 쪽으로 돈다"),
        (684, (331, 250), "12.0 s", "오른쪽 60° IR 긴급 정지.\n오른쪽 바퀴는 이미 계단 위"),
        (1368, (367, 245), "19.5 s", "복구 회전 중 넘어짐")]
fig, axs = plt.subplots(1, 3, figsize=(6.3, 3.1), gridspec_kw=dict(wspace=0.04))
for ax, (ox, (rx, ry), t, txt) in zip(axs, cuts):
    box = (ox + 120, 0, ox + 560, 470)
    c = crop(im, box)
    ax.imshow(c), bare(ax)
    stair_outline(ax, c, scale=2)
    cx, cy = 2 * (rx - 120), 2 * ry
    ax.add_patch(Circle((cx, cy), 115, fill=False, ec=TEAL, lw=1.4))
    ax.text(10, 30, t, fontsize=9, weight="bold", va="top", bbox=BOX)
    ax.text(0.5, -0.04, txt, transform=ax.transAxes, fontsize=7.5, ha="center", va="top")
    ax.text(2 * (540 - 120), 2 * 450, "계단", fontsize=8, color=PINK, ha="right", weight="bold", bbox=BOX)
note(axs[1], (2 * (331 - 120) + 80, 2 * 250 + 70), "점선을 넘은 바퀴", (2 * (331 - 120) - 60, 2 * 250 + 330), PINK)
for k, (px, py) in ((1, (301, 45)), (2, (332, 30))):
    note(axs[k], (2 * (px - 120), 2 * py + 30), "사람", (2 * (px - 120) - 170, 2 * py + 120), DARK)
fig_style.save(fig, os.path.join(OUT, "p_fall602.png"))


# ------------------------------------------------------------------ 월드 1
im = load("world1_위에서.jpg")
c = crop(im, (0, 0, 720, 600))
fig, ax = plt.subplots(figsize=(4.6, 3.85))
ax.imshow(c), bare(ax)
stair_outline(ax, c, scale=2)
ax.text(2 * 490, 2 * 95, "계단", fontsize=8, color=PINK, ha="center", weight="bold", bbox=BOX)
ax.text(2 * 585, 2 * 470, "계단", fontsize=8, color=PINK, ha="center", weight="bold", bbox=BOX)
note(ax, (2 * 395, 2 * 470), "로봇", (2 * 300, 2 * 500), TEAL)
fig_style.save(fig, os.path.join(OUT, "p_world1.png"))
print("ok")
