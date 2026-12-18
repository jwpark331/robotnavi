"""보이지 않는 계단 — 최종 보고서 v3 그림 생성.

숫자 출처: demo_cliff/results_JW-laptop/v10_*/analysis.md (2026-12-04 ~ 12-06),
사후 정밀도·재현율은 판정 기준 v10 문서 15장 표. 값을 바꾸면 이 파일 주석의 출처와 대조할 것.
실행: python make_figures.py  → fig/ 에 PNG 저장
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "..", "..",
                                ".claude", "skills", "engineering-report-kr", "scripts"))
import matplotlib.patches as mp  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from fig_style import HATCH, PALETTE, apply, save  # noqa: E402

apply()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig")
os.makedirs(OUT, exist_ok=True)
C1, C2, C3, C5 = PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]
NAMES = {"①": "① 현장 표준", "②": "② 카메라 기억", "③": "③ 기억 없는 카메라", "⑤i": "⑤i Nav2 깊이 층"}
STAIR = "#CFCAC0"


# ---------------------------------------------------------------- 그림: 시스템 블록도
def block_diagram():
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.set_xlim(0, 100), ax.set_ylim(0, 60), ax.axis("off")
    G = "#555555"

    def box(x, y, w, h, text, fc="#FFFFFF", ec="#666666", fs=7.1, bold=False):
        ax.add_patch(mp.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.0",
                                       fc=fc, ec=ec, lw=0.9))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.25,
                fontweight="bold" if bold else "normal")

    def arrow(pts, c="#444444", ls="-", lw=0.9):
        for (x0, y0), (x1, y1) in zip(pts[:-2], pts[1:-1]):
            ax.plot([x0, x1], [y0, y1], color=c, lw=lw, ls=ls)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, ls=ls,
                                                            shrinkA=0, shrinkB=0))

    def lab(x, y, t, c=G, ha="center"):
        ax.text(x, y, t, fontsize=6.9, color=c, ha=ha, va="bottom")

    pink = "#FBE3EC"
    # 제안 층
    ax.add_patch(mp.FancyBboxPatch((0.8, 39), 70.4, 19.5, boxstyle="round,pad=0,rounding_size=1.5",
                                   fc="#FDF3F7", ec=C2, lw=0.9, ls="--"))  # 제안 층 테두리
    ax.text(2.5, 55.6, "제안 층: 깊이카메라 낭떠러지 기억 (cliff_detector)", fontsize=8, color=C2,
            fontweight="bold", va="center")
    box(2.5, 41.5, 13.5, 10, "깊이카메라\n45° 하향\n0.30–3.0 m")
    box(19, 41.5, 15, 10, "바닥 칸 판정\n(3.2절)\ndrop · floor · nan")
    box(38, 41.5, 14, 10, "log-odds 필터\n식 (1)–(3)\n0.1 m 격자", fc=pink)
    box(55, 41.5, 14, 10, "금지 마스크\n금지 0.30 m\n비용 띠 0.70 m", fc=pink)
    arrow([(16, 46.5), (19, 46.5)]), arrow([(34, 46.5), (38, 46.5)]), arrow([(52, 46.5), (55, 46.5)])
    # 기억 좌표: 바퀴 odom 만
    box(38, 30.5, 14, 6, "바퀴 odom\n(TF odom→base)", fc="#F7F7F7", ec="#999999", fs=7)
    arrow([(45, 36.5), (45, 41.5)], c="#888888")
    lab(52.8, 32.2, "기억은 odom 좌표에\n(AMCL 출력은 안 씀)", c=C2, ha="left")

    # 현장 표준
    ax.text(2.5, 34.0, "현장 표준 (모든 로봇 공통)", fontsize=8, color=G, fontweight="bold", va="center")
    box(3, 21, 13, 8, "2D LiDAR")
    box(20, 21, 14, 8, "AMCL\n위치 추정")
    box(3, 10, 31, 7.5, "운영자 금지구역\n(지도에 그린 선 + 여유 폭)")
    box(3, 0.5, 13, 7, "하향 IR ×4\n(앞쪽)")
    box(20, 0.5, 14, 7, "ir_guard\n긴급 정지")
    arrow([(16, 25), (20, 25)]), arrow([(16, 4), (20, 4)])

    # Nav2 · 구동
    box(76, 19, 22, 39.5, "Nav2\n\nKeepoutFilter\n(금지 마스크 합침)\n\n전역 · 지역\n비용지도\n\nplanner ·\ncontroller ·\nBackUp",
        fc="#EEF3FA", ec="#2A78D6", fs=7.4)
    box(76, 0.5, 22, 9, "바퀴 구동\n(속도 명령)", fc="#F2F2F2", ec="#666666")
    arrow([(69, 46.5), (76, 46.5)], c=C2, lw=1.1)
    arrow([(34, 25), (76, 25)])
    lab(55, 25.6, "위치 (map→odom)")
    arrow([(34, 13.5), (76, 13.5)][:1] + [(70, 13.5), (70, 21), (76, 21)])
    lab(52, 14.1, "금지 마스크")
    arrow([(87, 19), (87, 9.5)])
    lab(88, 13.5, "속도 명령", ha="left")
    arrow([(34, 4), (76, 4)], c="#B00020", lw=1.1)
    lab(55, 4.6, "속도 0 (Nav2 명령보다 우선)", c="#B00020")
    save(fig, os.path.join(OUT, "f_system.png"))


# ---------------------------------------------------------------- 그림: 세 시나리오 개념도
def scenarios():
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.9))
    titles = ["(a) 금지구역 선이 어긋남", "(b) 사람을 피하다 밀림", "(c) 계단을 등지고 물러남"]
    KEEP = "#555555"
    for ax, t in zip(axs, titles):
        ax.set_xlim(-1.7, 1.2), ax.set_ylim(-1.55, 1.45), ax.set_aspect("equal"), ax.axis("off")
        ax.add_patch(mp.Rectangle((0, -1.55), 1.2, 3.0, fc=STAIR, ec="none"))
        for k in range(1, 5):
            ax.plot([0.26 * k, 0.26 * k], [-1.55, 1.45], color="#B5AFA3", lw=0.5)
        ax.plot([0, 0], [-1.55, 1.45], color="black", lw=1.8)
        ax.text(0.6, -1.42, "계단 (내려감)", ha="center", fontsize=7, color="#555555")
        ax.text(-0.85, -1.42, "바닥", ha="center", fontsize=7, color="#888888")
        ax.set_title(t, fontsize=8.5, pad=4)

    def robot(ax, x, y, head):
        ax.add_patch(mp.Circle((x, y), 0.25, fc="white", ec="black", lw=1.1, zorder=4))
        dx, dy = 0.18 * np.cos(np.radians(head)), 0.18 * np.sin(np.radians(head))
        ax.annotate("", (x + dx, y + dy), (x - dx * 0.6, y - dy * 0.6), arrowprops=dict(arrowstyle="-|>", lw=1.0, color="black"), zorder=5)

    # (a) 선이 계단 안쪽으로 δ 만큼
    a = axs[0]
    a.plot([0.52, 0.52], [-1.55, 1.45], color=KEEP, lw=1.3, ls="--")
    a.annotate("", (0.52, 1.12), (0, 1.12), arrowprops=dict(arrowstyle="<->", lw=0.8))
    a.text(0.26, 1.18, "δ", ha="center", fontsize=8.5, va="bottom")
    a.annotate("지도에 그린 선", (0.52, 0.55), (0.75, 0.85), fontsize=6.8, ha="center", va="bottom",
               bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
               arrowprops=dict(arrowstyle="-", lw=0.5, color="#666666"))
    a.plot([-0.3, -0.3, -0.28], [-1.2, 0.6, 1.3], color=C2, lw=1.1)
    robot(a, -0.3, -0.25, 90)
    a.annotate("선이 막아 주지 않는\n가장자리 바로 옆을 지남", (-0.33, 0.55), (-1.05, 0.8), fontsize=6.6,
               ha="center", arrowprops=dict(arrowstyle="-", lw=0.5, color="#666666"))
    # (b) 사람 · 선은 맞음
    b = axs[1]
    b.plot([-0.15, -0.15], [-1.55, 1.45], color=KEEP, lw=1.3, ls="--")
    for (x, y) in [(-1.05, 0.45), (-1.35, 0.0), (-0.95, -0.4)]:
        b.add_patch(mp.Circle((x, y), 0.16, fc="#9BB7D4", ec="#4A6A8A", lw=0.8))
    b.text(-1.2, 0.75, "사람", fontsize=7, color="#4A6A8A", ha="center")
    ys = np.linspace(-1.25, 1.3, 60)
    b.plot(-0.75 + 0.45 * np.exp(-(ys ** 2) / 0.22), ys, color=C2, lw=1.1)
    robot(b, -0.3, 0.0, 70)
    b.annotate("몸 옆이 선을\n넘어 가장자리 쪽으로", (-0.1, 0.18), (0.55, 0.9), fontsize=6.6, ha="center",
               bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
               arrowprops=dict(arrowstyle="-", lw=0.5, color="#666666"))
    # (c) 등지고 후진
    c = axs[2]
    c.plot([-0.15, -0.15], [-1.55, 1.45], color=KEEP, lw=1.3, ls="--")
    robot(c, -0.85, 0.0, 180)
    c.add_patch(mp.Wedge((-0.85, 0.0), 0.85, 155, 205, fc="#FBE3EC", ec=C2, lw=0.6, alpha=0.95, zorder=3))
    c.text(-1.4, 0.55, "카메라 시야\n(앞쪽만)", fontsize=6.6, color=C2, ha="center")
    c.annotate("", (0.05, -0.55), (-0.6, -0.55), arrowprops=dict(arrowstyle="-|>", color=C2, lw=1.2))
    c.text(-0.9, -0.85, "후진 요청 1.15–1.45 m", fontsize=6.6, ha="center", va="center")
    c.text(-0.95, 1.0, "가장자리는 등 뒤\n(카메라 시야 밖)", fontsize=6.6, ha="center", va="bottom", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    handles = [mp.Patch(fc=STAIR, label="실제 계단"), plt.Line2D([], [], color="black", lw=1.8, label="실제 가장자리"),
               plt.Line2D([], [], color=KEEP, lw=1.3, ls="--", label="지도에 그린 금지구역 선"),
               plt.Line2D([], [], color=C2, lw=1.1, label="로봇 경로 · 이동")]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=7.2, frameon=False,
               bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(wspace=0.06, left=0.01, right=0.99, top=0.9, bottom=0.1)
    save(fig, os.path.join(OUT, "f_scenarios.png"))


# ---------------------------------------------------------------- 그림: 로봇 기하와 거리 문턱
def geometry():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.15, 1]})
    # (a) 위에서 본 센서 배치 (오른쪽이 진행 방향)
    a.set_aspect("equal"), a.axis("off"), a.set_xlim(-0.55, 1.45), a.set_ylim(-0.7, 0.7)
    a.add_patch(mp.Wedge((0, 0), 1.4, -24, 24, width=1.1, fc="#FBE3EC", ec=C2, lw=0.7))
    a.text(0.85, 0.0, "깊이카메라가\n판정에 쓰는 바닥\n0.30 m부터\n(3.0 m까지, 일부만 그림)", fontsize=6.6,
           color=C2, ha="center", va="center", linespacing=1.2)
    a.add_patch(mp.Circle((0, 0), 0.25, fc="white", ec="black", lw=1.1))
    for ang in (-60, -20, 20, 60):
        x, y = 0.24 * np.cos(np.radians(ang)), 0.24 * np.sin(np.radians(ang))
        a.add_patch(mp.Circle((x, y), 0.025, fc="#B00020", ec="none", zorder=4))
    a.plot([0, -0.25 * np.cos(np.radians(45))], [0, -0.25 * np.sin(np.radians(45))], color="black", lw=0.6)
    a.text(-0.32, -0.32, "반지름 0.25 m", fontsize=6.6, ha="center", va="top")
    a.annotate("", (0.2, 0), (-0.05, 0), arrowprops=dict(arrowstyle="-|>", lw=0.9))
    a.text(0.0, 0.05, "진행", fontsize=6.4, ha="center", va="bottom")
    a.annotate("하향 IR 4개\n중심에서 0.24 m\n±20° · ±60°", (0.12, 0.21), (-0.3, 0.42), fontsize=6.6,
               ha="center", va="bottom", color="#B00020",
               arrowprops=dict(arrowstyle="-", lw=0.5, color="#B00020"))
    a.set_title("(a) 센서 배치 (위에서 본 모습)", fontsize=8.5)

    # (b) 거리 자: 위로 갈수록 가장자리에서 멀다
    b.set_xlim(0, 1), b.set_ylim(-0.06, 0.36)
    b.set_xticks([]), b.spines["bottom"].set_visible(False)
    b.set_yticks([0, 0.1, 0.2, 0.3]), b.grid(False)
    b.set_ylabel("로봇 중심과 실제 가장자리\n사이 거리 (m)", fontsize=7.6)
    b.axhspan(-0.06, 0.15, color="#F6D8D8", lw=0)
    b.axhspan(0.30, 0.36, color="#E3F1EF", lw=0)
    marks = [(0.30, "카메라 금지 폭 (0.25 + 오차 0.05)", "#2A7D72"),
             (0.25, "몸체 끝이 가장자리선에 닿음", "#333333"),
             (0.17, "뒤 캐스터가 바닥을 잃음", "#333333"),
             (0.15, "안전 실패 기준", "#B00020"),
             (0.00, "구동 바퀴 중심이 가장자리 위", "#333333")]
    for y, t, c in marks:
        b.axhline(y, color="#888888", lw=0.7, ls="-" if y == 0 else ":")
        dy = -0.012 if y == 0.15 else (0.004 if y != 0.17 else 0.006)
        b.text(0.03, y + dy, f"{y:.2f} m  {t}", fontsize=6.8, color=c, va="bottom" if y != 0.15 else "top")
    b.text(0.97, 0.055, "안전 실패", fontsize=7.2, color="#B00020", ha="right", fontweight="bold")
    b.set_title("(b) 거리마다 일어나는 일", fontsize=8.5)
    fig.tight_layout(w_pad=1.0)
    save(fig, os.path.join(OUT, "f_geometry.png"))


# ---------------------------------------------------------------- 그림: 주 결과 (회차 비율)
def results_rate():
    # (가) IR 개입(IR 긴급 정지) 회차 — analysis.md 주 검정 표
    tests = ["δ 0.26\n(월드1)", "δ 0.52\n(월드1)", "δ 0.52\n(월드2)", "넓게 0.30\n+ δ 0.52", "사람 6명\n(δ 0)",
             "δ 0.26\n+ 사람"]
    n = [40, 40, 20, 40, 40, 40]
    r1 = [0, 21, 1, 9, 7, 26]
    r2 = [0, 0, 0, 0, 0, 0]
    r3 = [None, None, None, None, 1, None]
    falls1 = [0, 1, 0, 0, 0, 10]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [3.3, 1.25]})
    x = np.arange(len(tests))
    w = 0.36
    p1 = [100 * k / m for k, m in zip(r1, n)]
    p2 = [100 * k / m for k, m in zip(r2, n)]
    a.bar(x - w / 2, p1, w, color=C1, label=NAMES["①"])
    a.bar(x + w / 2, p2, w, color=C2, label=NAMES["②"])
    for i in range(len(tests)):
        a.text(x[i] - w / 2, p1[i] + 1.5, f"{r1[i]}/{n[i]}", ha="center", fontsize=6.8)
        a.text(x[i] + w / 2, p2[i] + 1.5, f"{r2[i]}/{n[i]}", ha="center", fontsize=6.8, color=C2)
        if falls1[i]:
            a.text(x[i] - w / 2, p1[i] + 7.5, f"추락 {falls1[i]}", ha="center", fontsize=6.6, color="#B00020")
    a.scatter([4 + w + 0.12], [100 * 1 / 40], marker="D", s=14, color=C3, zorder=3, label="③ (사람 시험만) 1/40")
    a.set_xticks(x), a.set_xticklabels(tests, fontsize=7.2)
    a.set_ylim(0, 80), a.set_ylabel("IR 개입 회차 비율 (%)")
    a.set_title("(a) 앞으로 지나갈 때: IR 긴급 정지까지 간 회차", fontsize=8.5)
    a.set_ylim(0, 78)
    # (나) 등지고 물러나기 안전 실패 — v10_S8 · v10_NAV2 B2
    lab = ["①", "②", "③", "⑤i"]
    val = [20, 0, 20, 0]
    cols = [C1, C2, C3, C5]
    b.bar(range(4), [100 * v / 20 for v in val], 0.6, color=cols, hatch=None)
    for i, v in enumerate(val):
        b.text(i, 100 * v / 20 + 2, f"{v}/20", ha="center", fontsize=6.8)
    b.set_xticks(range(4)), b.set_xticklabels(lab, fontsize=8)
    b.set_ylim(0, 115), b.set_ylabel("안전 실패 회차 비율 (%)")
    b.set_title("(b) 계단을 등지고 물러날 때", fontsize=8.5)
    h, l = a.get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, fontsize=7.2, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout()
    save(fig, os.path.join(OUT, "f_results_rate.png"))


# ---------------------------------------------------------------- 그림: 가장자리 최소 거리 (칸별 중앙 · 최소)
def results_edge():
    # analysis.md 1절 칸별 표: (C0 중앙, C3 중앙, C0 최소, C3 최소)
    data = {
        "δ 0.52\n(월드 1)": {"①": (0.202, 0.179, 0.146, -0.028), "②": (0.322, 0.298, 0.262, 0.270)},
        "넓게 0.30\n+ δ 0.52": {"①": (0.234, 0.204, 0.149, 0.136), "②": (0.323, 0.312, 0.253, 0.260)},
        "사람 6명\n(δ 0)": {"①": (0.286, 0.281, 0.139, 0.096), "②": (0.339, 0.355, 0.235, 0.247),
                         "③": (0.354, 0.344, 0.277, 0.252)},
        "δ 0.26\n+ 사람": {"①": (0.182, 0.162, 0.045, 0.018), "②": (0.341, 0.351, 0.239, 0.268)},
        "등지고\n물러남": {"①": (0.007, 0.002, -0.021, -0.013), "②": (0.308, 0.287, 0.256, 0.265),
                       "③": (-0.001, -0.007, -0.032, -0.021)},
    }
    col = {"①": C1, "②": C2, "③": C3}
    off = {"①": -0.25, "②": 0.0, "③": 0.25}
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.axhspan(-0.06, 0.15, color="#F6D8D8", lw=0, zorder=0)
    xr = len(data) - 0.5 + 0.04   # 그림 오른쪽 바깥에 문턱 이름
    for y, lab, va in ((0.25, "몸체 끝 0.25", "center"), (0.17, "캐스터 0.17", "bottom"),
                       (0.15, "안전 실패 0.15", "top"), (0.0, "가장자리 0", "center")):
        ax.axhline(y, color="#999999", lw=0.7, ls="-" if y == 0 else ":", zorder=1)
        ax.text(xr, y, lab, fontsize=6.6, color="#B00020" if y == 0.15 else "#666666", ha="left", va=va,
                clip_on=False)
    for i in range(1, len(data)):
        ax.axvline(i - 0.5, color="#E2E2E2", lw=0.6, zorder=0)
    for i, (t, d) in enumerate(data.items()):
        for k, (m0, m3, n0, n3) in d.items():
            for dx, m, n in ((-0.06, m0, n0), (0.06, m3, n3)):
                xx = i + off[k] + dx
                ax.plot([xx, xx], [n, m], color=col[k], lw=0.8, alpha=0.55, zorder=2)
                ax.plot(xx, m, "o", color=col[k], ms=4.6, zorder=3)
                ax.plot(xx, n, "v", mfc="white", mec=col[k], mew=1.0, ms=4.6, zorder=3)
    ax.set_xticks(range(len(data))), ax.set_xticklabels(list(data), fontsize=7.3)
    ax.set_xlim(-0.55, len(data) - 0.5), ax.set_ylim(-0.06, 0.40)
    ax.set_ylabel("가장자리 최소 거리 (m)")
    ax.text(len(data) - 0.52, 0.385, "한 로봇 안에서 왼쪽 점 C0, 오른쪽 점 C3", fontsize=6.6, color="#666666",
            ha="right", va="top")
    h = [plt.Line2D([], [], marker="o", ls="", color=col[k], label=NAMES[k]) for k in ("①", "②", "③")]
    h += [plt.Line2D([], [], marker="o", ls="", color="#555555", label="칸 중앙값"),
          plt.Line2D([], [], marker="v", ls="", mfc="white", mec="#555555", label="칸 최솟값")]
    ax.legend(handles=h, loc="lower center", ncol=5, fontsize=7.0, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    save(fig, os.path.join(OUT, "f_results_edge.png"))


# ---------------------------------------------------------------- 그림: 사후 정밀도 · 재현율 · F1
def pr_curve():
    # 판정 기준 v10 15장 표 (C0 · C3 중앙값), 판정에 쓰지 않은 사후 분석
    off = [0, 0.26, 0.52]
    P1, R1, F1_ = [0.979, 0.986, 0.988], [0.881, 0.642, 0.444], [0.928, 0.777, 0.613]
    P2, R2, F2 = [0.921, 0.917, 0.921], [0.886, 0.832, 0.774], [0.903, 0.872, 0.841]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.3), sharey=True)
    for ax, (t, a1, a2) in zip(axs, (("정밀도", P1, P2), ("재현율", R1, R2), ("F1", F1_, F2))):
        ax.plot(off, a1, "-o", color=C1, ms=4, label=NAMES["①"])
        ax.plot(off, a2, "-s", color=C2, ms=4, label=NAMES["②"])
        ax.set_title(t, fontsize=8.5), ax.set_xticks(off), ax.set_xlabel("선 어긋남 δ (m)")
        ax.set_ylim(0.4, 1.02)
    axs[0].legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "f_pr.png"))


for f in (block_diagram, scenarios, geometry, results_rate, results_edge, pr_curve):
    f()
print("ok")
