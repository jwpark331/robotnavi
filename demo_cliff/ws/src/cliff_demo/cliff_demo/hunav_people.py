"""HuNavSim 사람 (기준 v10 H3, 12-03 밤 사용자: "원통으로는 실제 사람처럼 보행하는지 알 수 없다").

- 걷는 모습과 움직임은 HuNavSim이 맡는다 (애니메이션 사람 · 소셜 포스 모델 · 로봇을 보면 비킴, REGULAR).
- 사람마다 걷는 길은 walkers.py의 통행 그래프에서 시드로 정한다: 출발 지점 + 목적지 3곳, 지점 사이는 그래프 최단 경로
  (HuNavSim은 벽을 돌아가는 길 찾기를 하지 않으므로, 목적지 목록을 벽에 막히지 않는 직선 구간들로 준다). 마지막에 출발 지점으로 돌아와 되풀이한다.
- HuNavSim 사람(actor)은 충돌 형상이 없어 로봇 라이다(CPU ray)에 안 잡힌다 → HuNav 월드 생성기의 use_collision으로
  보이지 않는 원기둥(충돌만, 반지름 = radius, 높이 1.6 m)을 사람마다 만들고 HuNav 플러그인이 사람 위치로 옮긴다 (사용자 결정 12-03 밤: 방법 가).
  깊이 카메라는 사람 모형 자체를 본다.

    python3 -m cliff_demo.hunav_people <seed> <출력 yaml>
"""
import math
import sys

import numpy as np

from cliff_demo import geometry as G
from cliff_demo import walkers as W

N = W.N_WALKERS
DESTS = 3                      # 사람마다 목적지 수
START_FAR = 3.0                # 로봇 출발 자리에서 이만큼 떨어진 지점에서만 출발 [m]
SKINS = 7                      # HuNavSim 외형 0–6 (사람마다 다르게)
# 12-04 사용자: 사람이 문에 끼인다 → 방 · 문 지점(D · T · O)을 빼고 복도 · 계단 앞 모퉁이 · 계단 옆 통로 · 가지 복도만 걷는다.
# (HuNav는 벽 · 바닥이 한 모델인 우리 건물의 벽을 장애물로 못 보므로 좁은 문틀에서 밀리면 걸린다. H3에 필요한 사람은 계단 옆 동선뿐이다)
ROOM = ("D", "T", "O")
# 12-04 스모크: 중간 지점(goal) 도달 반경 0.3 m면 로봇이 서 있는 모퉁이 지점(K1)에 못 닿아 사람들이 그 주변을 맴돌고 로봇과 서로 기다렸다 → 0.6 m. 차선 좌표로 바꾼 뒤(아래)는 모퉁이를 가로질러 줄이 섞이지 않게 0.4 m
NODES = [n for n in W.WAYPOINTS if not n.startswith(ROOM)]


# 12-04 사용자 결정 "구역을 나눠서": 6명이 모두 계단 옆 0.95 m 통로를 오가면 소셜 포스 모델이 좁은 곳에서 마주 와 서로 막혔다 (스모크).
# 사람 수 6명은 그대로, 다니는 구역을 나눈다 — 복도(W · K) 3명 · 가지 복도(B) 2명 · 통로를 지나 두 구역을 오가는 사람 1명. 누가 어느 구역인지는 시드로.
ZONES = {"corridor": ("W", "K"), "branch": ("B",), "cross": ("W", "K", "B", "DP")}
ROLES = ["corridor", "corridor", "corridor", "branch", "branch", "cross"]
# 12-04 사용자 "사람끼리 겹친다": 기본값(사람끼리 힘 5, 반지름 0.3)에서 두 사람이 0.3 m 안으로 겹친 기록이 회차마다 수십–수백 번 → 힘 12 · 반지름 0.35


def zone_nodes(role):
    return [n for n in NODES if n.startswith(ZONES[role])]


def route(a, b, allowed=None):
    """허용된 지점만 쓰는 최단 경로 (a 제외)."""
    allowed = NODES if allowed is None else allowed
    if a == b:
        return []
    dist, prev, todo = {a: 0.0}, {}, {a}
    while todo:
        u = min(todo, key=dist.get)
        todo.remove(u)
        if u == b:
            break
        for v, w in W.ADJ[u].items():
            if v in allowed and dist[u] + w < dist.get(v, 9e9):
                dist[v], prev[v] = dist[u] + w, u
                todo.add(v)
    if b not in prev:
        raise ValueError(f"{a} → {b} 길이 없다 (허용 지점 {allowed})")
    path = [b]
    while path[-1] != a:
        path.append(prev[path[-1]])
    return path[::-1][1:]


# 12-04 사용자 "사람끼리 겹친다": 겹침 대부분이 좁은 가지 복도에서 두 사람이 마주 걸을 때였다 (소셜 포스는 정면에서 비킬 쪽을 못 정해 서로 통과).
# 통행 지점으로 만든 고리는 오가는 줄이 0.4–0.5 m뿐이라 소용없었다 → 우측통행 차선을 좌표로 직접 정한다 (줄 간격 0.7–0.9 m).
# 같은 구역 사람은 같은 방향으로 돈다: 복도 = 남쪽 줄 동쪽으로 · 북쪽 줄 서쪽으로, 가지 복도 = 동쪽 줄 북쪽으로 · 서쪽 줄 남쪽으로,
# 통로를 지나는 사람 = 복도 남쪽 줄 → 통로 → 가지 복도 한 바퀴 → 통로 → 복도 북쪽 줄. 모든 구간이 벽 · 가구 0.3 m, 계단 0.4 m 밖 (walkers._clear, 두 월드 확인).
# 12-04 스모크: 차선이 복도 가운데(로봇 경로) 가까이면 사람과 로봇이 서로 기다리며 멈췄다 → 차선을 벽 쪽으로 (가구 · 벽 0.3 m 밖 유지), 가운데 1.0–1.25 m를 비운다
if G.WORLD == 2:
    S_LANE, N_LANE, X0, PX, PY = 2.5, 3.5, 3.4, 8.33, 4.0     # 복도 남 · 북 줄 y, 서쪽 끝 x, 통로 가운데 x, 통로(계단 북쪽 가장자리) y
    BE, BW, BS, BN = 9.15, 8.30, 5.0, 8.1                        # 가지 복도 동 · 서 줄 x, 남 · 북 끝 y
else:
    S_LANE, N_LANE, X0, PX, PY = 3.5, 4.75, 3.4, 7.72, 5.4
    BE, BW, BS, BN = 8.55, 7.70, 6.3, 8.5
_XS = [X0, 4.2, 5.0, 5.8, PX - 0.6]
RINGS = {"corridor": [(x, S_LANE) for x in _XS] + [(x, N_LANE) for x in _XS[::-1]],
         "branch": [(BE, BS), (BE, BN), (BW, BN), (BW, BS)],
         "cross": [(4.2, S_LANE), (5.8, S_LANE), (PX - 0.6, S_LANE), (PX, PY - 0.7), (PX, PY + 0.3), (BE, BS), (BE, BN), (BW, BN),
                   (BW, BS), (PX, PY + 0.3), (PX, PY - 0.7), (PX - 0.6, N_LANE), (5.8, N_LANE), (4.2, N_LANE)]}


def plan(seed):
    """사람별 (출발 (x, y), [경유 (x, y) ...], 속도, 구역). 경유는 고리를 한 바퀴 돌아 출발 자리로 (cyclic_goals로 되풀이)."""
    roles = list(ROLES)
    np.random.default_rng(seed * 100 + 99).shuffle(roles)
    out = []
    for k in range(N):
        rng = np.random.default_rng(seed * 100 + k)
        role = roles[k]
        ring = RINGS[role]
        idx = [i for i, p in enumerate(ring) if math.hypot(p[0] - G.START[0], p[1] - G.START[1]) >= START_FAR]
        taken = {o[0] for o in out}
        free = [i for i in idx if ring[i] not in taken] or idx
        i0 = free[int(rng.integers(len(free)))]
        speed = float(rng.uniform(*W.SPEED))
        out.append((ring[i0], ring[i0 + 1:] + ring[:i0 + 1], speed, role))
    return out


def yaml_text(seed):
    lines = ["hunav_loader:", "  ros__parameters:", "    map: cliff", "    publish_people: true", "    agents:"]
    ps = plan(seed)
    lines += [f"      - person{k}" for k in range(len(ps))]
    for k, (start, nodes, speed, _role) in enumerate(ps):
        x, y = start
        lines += [f"    person{k}:", f"      id: {k + 1}", f"      skin: {k % SKINS}", "      group_id: -1",
                  f"      max_vel: {speed:.2f}", "      radius: 0.35",
                  "      behavior:", "        type: 1   # REGULAR: 로봇을 보면 비켜 지나간다",
                  "        configuration: 0", "        duration: 40.0", "        once: true", f"        vel: {speed:.2f}",
                  "        dist: 0.0", "        goal_force_factor: 2.0", "        obstacle_force_factor: 10.0",
                  "        social_force_factor: 12.0", "        other_force_factor: 20.0",
                  "      init_pose:", f"        x: {x}", f"        y: {y}", "        z: 1.0", "        h: 0.0",
                  "      goal_radius: 0.4", "      cyclic_goals: true", "      goals:"]
        lines += [f"        - g{i}" for i in range(len(nodes))]
        for i, n in enumerate(nodes):
            gx, gy = n
            lines += [f"      g{i}:", f"        x: {gx}", f"        y: {gy}", "        h: 1.0"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    seed, out = int(sys.argv[1]), sys.argv[2]
    with open(out, "w") as f:
        f.write(yaml_text(seed))
    for k, (s, nodes, v, role) in enumerate(plan(seed)):
        print(f"person{k} [{role}]: {s} → {len(nodes)}곳 고리  ({v:.2f} m/s)")
