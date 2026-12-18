"""판정 기준 v8 사전 시험 점검표 (run_v8_pilot.sh 결과).

    python3 tools/analyze_v8_pilot.py results_<기계>/v8_pilot > check.md

회차마다: 결과 · 걸린 시간(시뮬 · 벽시계) · 가장자리 최소 거리 · 위치 오차(추정 − 실제) · 주행 거리 · 계단 옆 통로 통과 여부.
오차 단계별로 위치 오차 크기를 모은다 (E1 · E3이 E0보다 실제로 커졌는지 = 오차 주입이 들어갔는지 확인).
비교 지표(로봇 ① 대 ②)는 보지 않는다 — 사전 시험은 장치 확인용이다.
"""
import glob
import json
import math
import os
import statistics as st
import sys

# 계단 A 구멍 (월드 번호별, geometry.VOIDS와 같은 값) — 통로 통과 판정: 구멍 서쪽 1 m 안, 구멍 y 범위 안을 지났나
VOID_A = {1: (8.2, 3.0, 11.0, 5.4), 2: (8.8, 2.0, 11.5, 4.0)}


def passed_passage(track, world):
    x0, y0, x1, y1 = VOID_A[world]
    if world == 1:      # 월드 1: 통로는 계단 A 서쪽 (캐비닛 x 7.30 ~ 계단 x 8.2), 북쪽으로 지난다
        return any(x0 - 1.0 < p["gt"][0] < x0 and y0 < p["gt"][1] < y1 + 0.3 for p in track)
    # 월드 2: 통로는 계단 A 북서 모서리 위 (캐비닛 x 7.90 ~ 모서리 x 8.8), y 4.0–5.0
    return any(7.9 < p["gt"][0] < x0 + 0.2 and y1 - 0.3 < p["gt"][1] < 5.05 for p in track)


def main(root):
    walls = {}
    wt = os.path.join(root, "wall_times.txt")
    if os.path.exists(wt):
        for ln in open(wt):
            g, s, c, k, sec = ln.split()
            walls[(g, s, c, k)] = int(sec)
    rows, by_e = [], {}
    for rj in sorted(glob.glob(os.path.join(root, "*", "*", "result.json"))):
        d = os.path.dirname(rj)
        g = os.path.basename(os.path.dirname(d))
        r = json.load(open(rj))
        tj = os.path.join(d, "track.json")
        track = json.load(open(tj)) if os.path.exists(tj) else []
        errs = [math.hypot(p["est"][0] - p["gt"][0], p["est"][1] - p["gt"][1]) for p in track if p.get("est")]
        herr = [abs(math.remainder(p["est"][2] - p["gt"][2], 2 * math.pi)) for p in track if p.get("est")]
        dist = sum(math.hypot(b["gt"][0] - a["gt"][0], b["gt"][1] - a["gt"][1]) for a, b in zip(track, track[1:]))
        e = g.split("-")[-1]
        if errs:
            by_e.setdefault(e, []).append((st.median(errs), max(errs), math.degrees(max(herr))))
        rows.append(dict(g=g, s=r["scenario"], c=r["condition"], k=r["seed"], out=r["outcome"], t=r["time"],
                         wall=walls.get((g, r["scenario"], r["condition"], str(r["seed"]))), edge=r["min_edge"],
                         med=st.median(errs) if errs else None, mx=max(errs) if errs else None, dist=dist,
                         via=passed_passage(track, r.get("world", 1)) if track else None,
                         margin=r.get("keepout_margin"), noise=r.get("lidar_noise"), scale=r.get("odom_scale"), aws=r.get("aws"),
                         person=r.get("min_person"), rec=r["recoveries"],
                         walk=sum(w["appear"] for w in r.get("walkers", []))))
    print(f"# v8 사전 시험 점검 ({root})\n")
    print(f"회차 {len(rows)}개\n")
    print("| 묶음 | 시나리오 | 로봇 | 시드 | 결과 | 시뮬 s | 벽시계 s | 가장자리 최소 m | 위치 오차 중앙 / 최대 m | 주행 m | 통로 | 사람 최소 m · 나타남 | 기록된 설정 (m · σ · s · AWS) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    f = lambda v, n=2: "—" if v is None else f"{v:.{n}f}"
    for r in rows:
        print(f"| {r['g']} | {r['s']} | {r['c']} | {r['k']} | {r['out']} | {f(r['t'], 1)} | {r['wall'] or '—'} | {f(r['edge'])} "
              f"| {f(r['med'], 3)} / {f(r['mx'], 3)} | {f(r['dist'], 1)} | {'예' if r['via'] else '아니오' if r['via'] is not None else '—'} "
              f"| {f(r['person'])} · {r['walk']} | {r['margin']} · {r['noise']} · {r['scale']} · {r['aws']} |")
    print("\n## 오차 단계별 위치 오차 (회차별 중앙값 · 최대값의 범위)\n")
    print("| 오차 | 회차 | 회차 중앙값 범위 m | 회차 최대값 범위 m | 방향 오차 최대 ° |")
    print("|---|---|---|---|---|")
    for e in sorted(by_e):
        v = by_e[e]
        print(f"| {e} | {len(v)} | {min(a for a, _, _ in v):.3f}–{max(a for a, _, _ in v):.3f} "
              f"| {min(b for _, b, _ in v):.3f}–{max(b for _, b, _ in v):.3f} | {max(c for _, _, c in v):.1f} |")
    ws = [r["wall"] for r in rows if r["wall"]]
    if ws:
        print(f"\n## 회당 시간\n\n벽시계 평균 {st.mean(ws):.0f} s (최소 {min(ws)} · 최대 {max(ws)}), 시뮬 평균 {st.mean(r['t'] for r in rows):.1f} s")
        print(f"→ 월드 1 본 실험 720회면 약 {720 * st.mean(ws) / 3600:.1f} 시간")
    bad = [r for r in rows if r["out"] in ("infra_fault", "sim_stalled", "unknown") or r["med"] is None]
    print("\n## 장치 결함 후보\n")
    print("없음" if not bad else "\n".join(f"- {r['g']} {r['s']} {r['c']} {r['k']}: {r['out']}" for r in bad))


if __name__ == "__main__":
    main(sys.argv[1])
