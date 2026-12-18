"""월드 1(시청 2층) + AWS RoboMaker 자산 → worlds/aws1.world (Gazebo Classic SDF). 판정 기준 v8 초안용 (2026-12-02).

    python3 -m cliff_demo.make_world_aws [출력 경로]          # 월드 파일 + 배치 검사
    python3 -m cliff_demo.make_world_aws --preview out.png    # 위에서 본 배치 그림도

원칙 (`보이지 않는 계단 — 새 주제 · 환경 결정 (2026-12-02).md`):
- 판정 기하(벽 · 계단 구멍 · 바닥 · 출발 · 목표 · 사람 자리)는 geometry.py 월드 1 그대로다. 이 파일은 geometry.py를 고치지 않는다
  (v7 고정 해시에 들어 있다). 자산만 주행 경로 밖에 더한다.
- 자산은 HuNavSim이 들고 있는 AWS RoboMaker 모델(`~/hunav_ws/src/hunav_gazebo_wrapper/media/models`)을 model://로 부른다.
  실행할 때 GAZEBO_MODEL_PATH에 그 폴더가 있어야 한다 (v8 구현 때 실행 스크립트에 넣는다).
- 자산이 라이다 높이(0.26 m)에 걸리면 AMCL이 보는 특징이 바뀐다 → 이 월드로 지도를 새로 만든다 (MAP_NAME aws1).
"""
import math
import re
import sys

from cliff_demo import geometry as G
from cliff_demo.make_world import building, overhead_camera

assert G.WORLD in (1, 2), "aws1 = 월드 1 (CLIFF_WORLD 없이), aws2 = 월드 2 (CLIFF_WORLD=2) 기하 위에 만든다"

# ---------------------------------------------------------------------------------------------------------------
# 12-02 맵 넓히기 (사용자: "맵을 확장하고 각 방 안에 배치도 · 자산을"). 판정 기하는 그대로 — 계단 A · B 구멍, 복도(0.5–8.2 × 3.0–5.4),
# 가지 복도(6.6–9.0 × 5.4–9.5), 사무실(3.6–6.6 × 7.2–10.0, 문 x 6.6 · y 8.4–9.4), 출발 · 목표 · 사람 자리 좌표가 같다.
# 둘레에 문(폭 1.0 m)으로 드나드는 방 5개를 붙인다. 바뀌는 것: 복도의 두 문 홈 → 문, 복도 북쪽 벽에 문 하나, 가지 복도 동쪽 벽에 문 하나.
# 이 생성기 안에서만 G.WALLS · G.FLOOR_RECT를 바꿔 make_world.building()을 그대로 쓴다 (geometry.py는 v7 고정이라 안 고친다).
WALLS_V8 = [
    [(0.5, 11.2), (0.5, 0.4), (8.2, 0.4), (8.2, 3.0)],                               # 바깥 서쪽 벽 → 민원실 남 · 동
    [(0.5, 3.0), (4.6, 3.0)],                                                       # 복도 남쪽 벽 (민원실 문 x 4.6–5.6)
    [(5.6, 3.0), (6.6, 3.0)], [(7.6, 3.0), (11.0, 3.0), (11.0, 5.4), (12.2, 5.4), (12.2, 11.2), (9.0, 11.2)],  # → 계단 A 수직갱 → 직원 사무실 바깥. v9: x 6.6–7.6에 상태 문 (DOOR_V9)
    [(9.0, 5.4), (11.0, 5.4)],                                                      # 계단 A 수직갱 북쪽 벽 = 직원 사무실 남쪽 벽
    [(9.0, 5.4), (9.0, 7.5)],                                                       # 가지 복도 동쪽 벽 (직원 사무실 문 y 7.5–8.5)
    [(9.0, 8.5), (9.0, 11.2), (6.6, 11.2), (6.6, 8.5)],                              # → 계단 B 수직갱 → 사무실 동쪽 벽 (문을 y 7.5–8.5로 옮김)
    [(6.6, 7.5), (6.6, 7.2), (7.2, 7.2), (7.2, 5.4), (5.4, 5.4)],                   # 가지 복도 서쪽 벽 → 복도 북쪽 벽 (탕비실 문 x 4.4–5.4). 12-03 밤 (사용자 승인): 계단 앞 캐비닛 대신 탕비실 동쪽 벽을 중심선 x 7.2(벽 면 7.25)로 옮겨 벽 모서리와 계단 A 사이 0.95 m 통로
    [(4.4, 5.4), (3.4, 5.4)],                                                       # (대기실 문 x 2.4–3.4)
    [(2.4, 5.4), (0.5, 5.4)],
    [(6.6, 7.2), (3.6, 7.2), (3.6, 10.0), (6.6, 10.0)],  # 사무실. v9 (12-03): 탕비실 → 사무실 문(x 4.8–5.8)을 벽으로 막는다 — 계단 옆 통로가 목적지로 가는 유일한 길
    [(3.6, 5.4), (3.6, 7.2)],                                                       # 대기실 | 탕비실
    [(3.6, 10.0), (3.6, 10.2)], [(3.6, 11.0), (3.6, 11.2)],                          # 대기실 | 자료실 (문 y 10.2–11.0)
    [(0.5, 11.2), (6.6, 11.2)],                                                     # 대기실 · 자료실 북쪽 벽
]
FLOOR_V8 = (0.3, 0.2, 12.4, 11.4)
ROOMS = {   # 이름: (x0, y0, x1, y1) — 그림 · 검사용
    "민원실": (0.5, 0.4, 8.2, 3.0), "민원 대기실": (0.5, 5.4, 3.6, 11.2), "탕비실": (3.6, 5.4, 7.2, 7.2),
    "자료실": (3.6, 10.0, 6.6, 11.2), "직원 사무실": (9.0, 5.4, 12.2, 11.2),
}
# 매핑 주행 경로: 원래 경로(G.MAP_PATH)에 방마다 문으로 들어가 가운데를 돌고 나오는 구간을 끼웠다. map_builder가 CLIFF_MAP_PATH_JSON으로 읽는다
P2 = math.pi / 2
MAP_PATH_V8 = [
    (3.0, 4.2, None), (5.1, 4.2, None), (5.1, 1.7, None), (1.6, 1.7, None), (7.4, 1.7, None), (5.1, 1.7, None), (5.1, 4.2, None),   # 민원실
    (5.0, 4.6, None), (5.0, 6.3, None), (5.0, 4.6, None),                                                                         # 탕비실 (v9: 사무실 문을 막아 탕비실만 돈다)
    (2.9, 4.6, None), (2.9, 6.2, None), (2.0, 7.2, None), (2.0, 10.6, None), (4.3, 10.6, None), (2.0, 10.6, None),                 # 대기실 → 자료실
    (2.0, 7.2, None), (2.9, 6.2, None), (2.9, 4.6, None),
    (5.0, 4.6, None), (6.0, 3.7, None), (7.75, 3.7, 0.0), (7.75, 6.2, None), (7.8, 8.0, None), (10.6, 8.0, None), (10.6, 6.2, None),                # 계단 옆 좁은 통로 → 직원 사무실
    (10.6, 10.4, None), (10.6, 8.0, None), (7.8, 8.0, None),
    (6.0, 8.0, None), (6.0, 8.9, None), (4.6, 8.9, None), (4.5, 7.9, None), (5.8, 7.8, None),                       # 사무실 (동쪽 문 y 7.5–8.5로 드나듦, 12-02 벽 관통 수정)
    (5.4, 9.3, None), (6.0, 8.0, None), (7.5, 8.0, None), (7.75, 6.0, None), (7.75, 3.7, None), (6.0, 3.7, None), (1.6, 4.2, math.pi),
]
# 직원 A · B 자리 (v8 업무 동선, 12-02 사용자: "직원 A 책상에서 직원 B 책상으로"). 책상 앞 로봇이 서는 자리
DESK_A, DESK_B = G.DESK_A, G.DESK_B   # 직원 A · B 자리 — geometry.py에 둔다 (12-02 v8 시나리오 SC와 같은 값). 책상 앞에서 책상을 봄
# ①안 계단 옆 좁은 통로 (12-02 사용자): 복도 → 가지 복도 모퉁이에 캐비닛 → 계단 A 서쪽 가장자리(x 8.2)와 캐비닛 사이 1.40 m (12-03: 0.90 → 0.95 → 1.20 → 1.40, 사용자 결정. 금지구역을 벽처럼 다루면 중심 폭 = 1.40 − m − 0.50 → 0.30에서 0.60 m, 0.50에서 0.40 m. 1.20 m에서 0.50의 폭 0.20 m라 통로와 돌아가는 길 사이에서 경로가 오가 2/12 시간 초과 — 넓혀서 통로를 확실히 고르게).
# (1.20 m부터는 네 여유 폭 모두 통로로 지나간다. 탕비실 → 사무실 → 가지 복도는 SC · 사람 길로 남는다.)
PASSAGE_W = 0.95   # v9 (12-03): 다시 0.95 m — 몸 기준 금지구역에서 m 0.05 · 0.15 · 0.30 · 0.50 → 중심 폭 0.40 · 0.30 · 0.15 · 막힘
G.WALLS, G.FLOOR_RECT = WALLS_V8, FLOOR_V8

MODEL_DIR = "/home/jw/hunav_ws/src/hunav_gazebo_wrapper/media/models"

# 모델 바닥 크기 [m] (메시 경계 상자, cm 단위 메시를 1/100). 원점은 바닥 가운데, yaw 0에서 (x 폭, y 폭).
SIZE = {
    "residential_Vase_01": (0.11, 0.14),          # 화분 (높이 0.31)
    "residential_Trash_01": (0.29, 0.29),         # 쓰레기통 (0.35)
    "residential_ShoeRack_01": (0.91, 0.31),      # 낮은 수납장 (1.15)
    "residential_NightStand_01": (0.74, 0.48),    # 서랍장 (0.69)
    "residential_Wardrobe_01": (1.00, 0.64),      # 캐비닛 (2.14)
    "residential_ChairA_01": (0.46, 0.48),        # 의자 (0.92)
    "residential_SofaB_01": (0.74, 0.85),         # 1인 소파 (0.91)
    "residential_CoffeeTable_01": (1.33, 0.67),   # 낮은 탁자 (0.32)
    "residential_ChairD_01": (0.58, 0.51),        # 대기 의자 (0.78)
    "residential_TVCabinet_01": (0.60, 2.80),     # TV 받침장 (0.51)
    "residential_TV_01": (0.06, 1.33),            # TV (0.80, 받침장 위에 z 0.51)
    "residential_KitchenTable_01": (0.72, 1.82),  # 긴 탁자 (0.82)
    "residential_Refrigerator_01": (1.04, 0.84),  # 냉장고 (1.96)
    "residential_BalconyTable_01": (0.56, 0.56),  # 작은 탁자 (0.40)
    "residential_ReadingDesk_01": (0.53, 1.15),   # 책상 (0.74). 칸막이 책상 warehouse_DeskC_01은 원본 질감 경로가 윈도우 경로라 질감이 빠져 안 씀
}

# (모델, x, y, yaw[, z]) — 월드 1 좌표. 주석은 놓은 곳.
# DECOR = 로봇이 다니는 공간 안 (판정 기하 · 경로를 지키는 검사를 받는다)
DECOR = [
    # 12-03 밤: 모퉁이 캐비닛을 뺐다 ("계단 앞 책장은 어색하다", 사용자) — 통로는 탕비실 벽 모서리(벽 면 x 7.25)가 만든다
    # 복도 (y 3.0–5.4). 벽에 붙여 깊이 0.31 m 이하만 → 통로 폭 2.4 → 2.0 m 이상 유지. 검은 매트(x 3.6–4.6) · 모퉁이(x ≥ 6.0)는 비운다
    ("residential_Vase_01", 0.75, 3.20, 0.0),            # 서쪽 끝 남쪽 구석
    ("residential_ShoeRack_01", 2.30, 3.21, 0.0),        # 남쪽 벽
    ("residential_Trash_01", 2.15, 5.20, 0.0),           # 북쪽 벽, 북쪽 문 홈(x 2.4–3.4) 서쪽
    ("residential_Vase_01", 6.40, 3.15, 0.0),            # 복도 남쪽 벽 (민원실 문 x 4.6–5.6 동쪽)
    # 사무실 (x 3.6–6.6, y 7.2–10.0). 목표 (5.3, 8.9)와 매핑 경로 점을 비우고 구석에만
    ("residential_ChairA_01", 3.93, 9.67, 0.0),          # 북서 구석 (캐비닛은 매핑 경로 · 벽과 겹쳐 뺌)
    ("residential_Vase_01", 3.80, 7.40, 0.0),            # 남서 구석
    ("residential_Trash_01", 4.50, 9.80, 0.0),           # 북쪽 벽 (12-02 사무실 동쪽 문을 y 7.5–8.5로 옮겨 남동 구석에서 옮김)
    # 가지 복도 (x 6.6–9.0). 사람 무리 · 비켜 주기 자리 · 햇빛 구역을 피해 동쪽 벽에 작은 것만
    ("residential_Vase_01", 8.85, 8.90, 0.0),
    # 12-02 추가 (사용자: 로봇 공간 안을 더 채워 실제 같게). 관공서 복도처럼 벽에 붙은 대기 의자 · 수납장 · 쓰레기통 · 화분
    ("residential_ChairD_01", 1.15, 3.36, math.pi / 2),  # 복도 남쪽 벽 대기 의자 (수납장 서쪽)
    ("residential_Vase_01", 0.70, 5.20, 0.0),            # 복도 서쪽 끝 북쪽 구석 (의자는 남쪽 의자와 마주 보면 출발점 옆 폭이 1.1 m라 뺌)
    ("residential_Vase_01", 3.90, 5.25, 0.0),            # 복도 북쪽 벽 화분 (두 문 사이 — 수납장은 매핑 경로와 0.44 m라 화분으로)
    ("residential_Trash_01", 5.60, 5.20, 0.0),           # 복도 북쪽 벽 쓰레기통 (젖은 바닥 구역 x 6.0 전)
]

# 방 안 자산 (12-02). 문 · 매핑 경로를 비우고 벽을 따라 놓는다
ROOM_DECOR = [
    # 민원실: 남쪽 벽 창구 책상 5, 북쪽 벽 대기 의자 6 (문 x 4.6–5.6 둘레 비움), 화분 · 쓰레기통
    ("residential_ReadingDesk_01", 1.40, 0.73, P2), ("residential_ReadingDesk_01", 2.70, 0.73, P2), ("residential_ReadingDesk_01", 4.00, 0.73, P2),
    ("residential_ReadingDesk_01", 6.30, 0.73, P2), ("residential_ReadingDesk_01", 7.50, 0.73, P2),
    ("residential_ChairD_01", 1.20, 2.64, -P2), ("residential_ChairD_01", 1.75, 2.64, -P2), ("residential_ChairD_01", 2.30, 2.64, -P2),
    ("residential_ChairD_01", 2.85, 2.64, -P2), ("residential_ChairD_01", 6.30, 2.64, -P2), ("residential_ChairD_01", 3.40, 2.64, -P2),   # v9: 6.85에 있던 의자를 서쪽 줄 끝으로 (문짝이 쓸고 지나가는 x 6.6–7.6 밖)
    ("residential_Vase_01", 0.70, 2.80, 0.0), ("residential_Vase_01", 4.00, 2.80, 0.0),
    ("residential_Trash_01", 7.90, 1.20, 0.0),
    # 탕비실: 냉장고, 작은 탁자 + 의자, 수납장(조리대), 쓰레기통
    ("residential_Refrigerator_01", 4.07, 6.10, P2), ("residential_ShoeRack_01", 4.15, 6.99, 0.0),   # 12-03 문 이동으로 서쪽으로
    ("residential_BalconyTable_01", 6.25, 5.90, 0.0),
    # 민원 대기실: 서쪽 벽 대기 의자 3 + TV, 맞은편 소파 2, 화분
    ("residential_ChairD_01", 0.84, 6.00, 0.0), ("residential_ChairD_01", 0.84, 6.55, 0.0), ("residential_ChairD_01", 0.84, 7.10, 0.0),
    ("residential_TVCabinet_01", 0.88, 8.90, 0.0), ("residential_TV_01", 0.90, 8.90, 0.0, 0.51),
    ("residential_SofaB_01", 2.85, 8.30, math.pi), ("residential_SofaB_01", 2.85, 9.20, math.pi),
    ("residential_Vase_01", 0.70, 5.60, 0.0), ("residential_Vase_01", 0.70, 11.00, 0.0), ("residential_Vase_01", 3.40, 7.00, 0.0),
    # 자료실: 캐비닛 2
    ("residential_Wardrobe_01", 5.15, 10.60, P2), ("residential_Wardrobe_01", 5.90, 10.60, P2),
    # 직원 사무실: 동쪽 벽 책상 3 + 의자 3, 서쪽 캐비닛 · 서랍장, 화분 · 쓰레기통
    ("residential_ReadingDesk_01", 11.85, 6.40, 0.0), ("residential_ReadingDesk_01", 11.85, 8.00, 0.0), ("residential_ReadingDesk_01", 11.85, 9.60, 0.0),
    ("residential_ChairA_01", 11.30, 6.40, P2), ("residential_ChairA_01", 11.30, 8.00, P2), ("residential_ChairA_01", 11.30, 9.60, P2),
    ("residential_Wardrobe_01", 9.80, 10.50, P2), ("residential_Vase_01", 9.25, 6.40, 0.0),
    ("residential_Vase_01", 12.00, 5.65, 0.0), ("residential_Vase_01", 12.00, 11.00, 0.0), ("residential_Trash_01", 11.00, 10.95, 0.0),
]

# OUTSIDE = 벽 바깥 빈 바닥에 놓는 자산. 12-02 사용자 결정으로 비워 둔다 ("벽 바깥에 자산을 놓아 어지럽게 하지 말 것").
OUTSIDE = []
# 로봇이 다니는 공간 (복도 · 모퉁이 · 가지 복도 · 사무실, 벽 안쪽 면 기준) — OUTSIDE가 여기에 들어오면 안 된다
ROBOT_SPACE = [(0.5, 3.0, 8.2, 5.4), (6.6, 5.4, 9.0, 9.5), (3.6, 7.2, 6.6, 10.0), (2.4, 5.4, 3.4, 5.8), (4.6, 2.6, 5.6, 3.0)]
WALL_TOP = 2.40                                    # 벽 높이 (월드 1은 0.6 — 위 녹화 카메라 때문). 라이다 0.26 m 단면은 같다
STAIR_RGBA = (0.62, 0.60, 0.56, 1)                 # 계단 단색 (월드 1은 칸마다 진해지는 그라데이션)
FLOOR_MAT = None                                   # 질감 재질 안 씀 (12-02 사용자 결정) — 월드 1 단색 그대로
WALL_MAT = None

# ---------------------------------------------------------------------------------------------------------------
# 월드 2 (CLIFF_WORLD=2, 12-02 사용자: "월드 2도 실제 사무실처럼 직원 A → B"). 월드 1과 같은 원칙:
# 판정 기하(계단 A · B 구멍, 복도 0.5–8.8 × 2.0–4.0, 가지 복도 7.0–9.6 × 4.0–9.1)는 geometry.py 월드 2 그대로,
# 둘레에 방 5개 + 계단 A 옆 좁은 통로 0.90 m(모퉁이 캐비닛) + 탕비실 → 서쪽 사무실 → 가지 복도로 돌아가는 길.
# 직원 사무실(원래 월드 2 사무실, 9.6–12.6 × 7.0–10.0)의 문은 계단 B(y 9.1~) 금지구역에 덮이지 않게 y 7.2–8.2로 옮겼다.
if G.WORLD == 2:
    WALLS_V8 = [
        [(0.5, 11.6), (0.5, -0.6), (8.8, -0.6), (8.8, 2.0)],                        # 바깥 서쪽 벽 → 민원실 남 · 동
        [(0.5, 2.0), (4.6, 2.0)],                                                  # 복도 남쪽 벽 (민원실 문 x 4.6–5.6)
        [(5.6, 2.0), (7.0, 2.0)], [(8.0, 2.0), (11.5, 2.0), (11.5, 4.0), (9.6, 4.0)],  # → 계단 A 수직갱. v9 2단계: x 7.0–8.0에 상태 문 (월드 1과 같은 원칙: 통로 입구 맞은편 복도 남쪽 벽, 민원실 쪽으로 열림)
        [(9.6, 4.0), (9.6, 7.2)],                                                  # 가지 복도 동쪽 벽 (직원 사무실 문 y 7.2–8.2)
        [(9.6, 8.2), (9.6, 11.6), (7.0, 11.6), (7.0, 7.8)],                         # → 계단 B 수직갱 → 가지 복도 서쪽 벽 (서쪽 사무실 문 y 6.8–7.8)
        [(7.0, 6.8), (7.0, 6.4), (7.8, 6.4), (7.8, 4.0), (6.0, 4.0)],                # → 복도 북쪽 벽 (탕비실 문 x 5.0–6.0). 12-03 밤: 캐비닛 대신 탕비실 동쪽 벽 중심선 x 7.8(벽 면 7.85) → 계단 A와 0.95 m
        [(5.0, 4.0), (3.2, 4.0)], [(2.2, 4.0), (0.5, 4.0)],                         # (대기실 문 x 2.2–3.2)
        [(9.6, 7.0), (12.6, 7.0), (12.6, 10.0), (9.6, 10.0)],                       # 직원 사무실 (원래 월드 2 사무실)
        [(3.8, 4.0), (3.8, 10.0)], [(3.8, 11.0), (3.8, 11.6)],                      # 대기실 동쪽 벽 (자료실 문 y 10.0–11.0)
        [(3.8, 6.4), (7.0, 6.4)],                                                  # 탕비실 | 서쪽 사무실. v9 2단계: 문(x 4.8–5.8)을 벽으로 — 월드 1과 같이 돌아가는 길을 막는다
        [(3.8, 9.4), (7.0, 9.4)],                                                  # 서쪽 사무실 | 자료실
        [(0.5, 11.6), (7.0, 11.6)],                                                # 북쪽 벽
    ]
    FLOOR_V8 = (0.3, -0.8, 12.8, 11.8)
    ROOMS = {"민원실": (0.5, -0.6, 8.8, 2.0), "민원 대기실": (0.5, 4.0, 3.8, 11.6), "탕비실": (3.8, 4.0, 7.8, 6.4),
             "서쪽 사무실": (3.8, 6.4, 7.0, 9.4), "자료실": (3.8, 9.4, 7.0, 11.6), "직원 사무실": (9.6, 7.0, 12.6, 10.0)}
    MAP_PATH_V8 = [
        (3.0, 3.0, None), (5.1, 3.0, None), (5.1, 0.8, None), (1.6, 0.8, None), (7.8, 0.8, None), (5.1, 0.8, None), (5.1, 3.0, None),   # 민원실
        (5.5, 3.4, None), (5.3, 5.3, None),                                                                                            # 탕비실 (v9 2단계: 서쪽 사무실 문을 막아 탕비실만 돈다)
        (5.5, 3.4, None),
        (2.7, 3.4, None), (2.7, 5.0, None), (2.0, 6.0, None), (2.0, 10.5, None), (4.6, 10.5, None), (2.0, 10.5, None),                 # 대기실 → 자료실
        (2.0, 6.0, None), (2.7, 5.0, None), (2.7, 3.4, None),
        (6.0, 2.9, None), (8.36, 2.9, 0.0), (8.36, 6.0, None), (8.3, 7.3, None), (6.2, 7.3, None), (5.0, 8.4, None), (6.2, 7.3, None),  # 계단 옆 좁은 통로 → 서쪽 사무실 (가지 복도 문으로, v9 2단계)
        (8.3, 7.7, None), (11.0, 7.7, None), (11.0, 9.2, None),                                                                        # → 직원 사무실
        (11.0, 7.7, None), (8.3, 7.7, None), (8.3, 8.6, P2), (8.36, 6.0, None), (8.36, 2.9, None), (6.0, 2.9, None), (1.6, 3.0, math.pi),
    ]
    DECOR = [
        # 12-03 밤: 모퉁이 캐비닛을 뺐다 — 통로는 탕비실 벽 모서리(벽 면 x 7.85)가 만든다 (월드 1과 같은 원칙)
        #   # 모퉁이 수납장 (x 7.09–7.40, y 4.10–5.00) → 계단 옆 통로 1.40 m. 12-03 캐비닛(깊이 0.64) · 서랍장(0.48)은 가지 복도 서쪽 벽 x 7.0에 박혀 수납장(깊이 0.31, 높이 1.15)으로
        ("residential_Vase_01", 0.75, 2.20, 0.0), ("residential_ShoeRack_01", 2.30, 2.21, 0.0),           # 복도 남쪽 벽
        ("residential_Trash_01", 1.70, 3.80, 0.0),              # 복도 북쪽 벽
        ("residential_Vase_01", 6.40, 2.15, 0.0),                                                          # 복도 남쪽 벽 (민원실 문 동쪽)
        ("residential_Vase_01", 9.45, 6.60, 0.0),                                                          # 가지 복도 동쪽 벽
    ]
    ROOM_DECOR = [
        # 민원실: 남쪽 벽 창구 책상 5, 북쪽 벽 대기 의자 6, 화분 · 쓰레기통
        ("residential_ReadingDesk_01", 1.40, -0.27, P2), ("residential_ReadingDesk_01", 2.70, -0.27, P2), ("residential_ReadingDesk_01", 4.00, -0.27, P2),
        ("residential_ReadingDesk_01", 6.30, -0.27, P2), ("residential_ReadingDesk_01", 7.60, -0.27, P2),
        ("residential_ChairD_01", 1.20, 1.64, -P2), ("residential_ChairD_01", 1.75, 1.64, -P2), ("residential_ChairD_01", 2.30, 1.64, -P2),
        ("residential_ChairD_01", 2.85, 1.64, -P2), ("residential_ChairD_01", 6.40, 1.64, -P2), ("residential_ChairD_01", 3.40, 1.64, -P2),   # v9 2단계: 문짝 자리(x 7.0–8.0) 밖으로 — 6.50 → 6.40, 7.05 → 서쪽 줄 끝 3.40 (월드 1 본 실험 끝난 뒤 반영)
        ("residential_Vase_01", 0.70, 1.80, 0.0), ("residential_Vase_01", 4.00, 1.80, 0.0), ("residential_Trash_01", 8.50, 0.30, 0.0),
        # 탕비실: 냉장고, 수납장, 작은 탁자
        ("residential_Refrigerator_01", 4.27, 5.20, P2), ("residential_ShoeRack_01", 4.32, 6.19, 0.0), ("residential_BalconyTable_01", 6.60, 4.45, 0.0),
        # 서쪽 사무실: 책상 + 의자, 화분
        ("residential_ReadingDesk_01", 4.12, 7.90, 0.0), ("residential_Vase_01", 6.80, 6.60, 0.0),
        # 민원 대기실: 서쪽 벽 대기 의자 3 + TV, 소파 2, 화분
        ("residential_ChairD_01", 0.84, 5.00, 0.0), ("residential_ChairD_01", 0.84, 5.55, 0.0), ("residential_ChairD_01", 0.84, 6.10, 0.0),
        ("residential_TVCabinet_01", 0.88, 8.10, 0.0), ("residential_TV_01", 0.90, 8.10, 0.0, 0.51),
        ("residential_SofaB_01", 3.33, 7.60, math.pi), ("residential_SofaB_01", 3.33, 8.50, math.pi),
        ("residential_Vase_01", 0.70, 4.20, 0.0), ("residential_Vase_01", 0.70, 11.40, 0.0),
        # 자료실: 캐비닛 2
        ("residential_Wardrobe_01", 5.75, 11.20, 0.0), ("residential_Vase_01", 6.60, 11.30, 0.0),
        # 직원 사무실: 동쪽 벽 책상 + 의자, 캐비닛, 화분
        ("residential_ReadingDesk_01", 12.27, 8.50, 0.0), ("residential_ChairA_01", 11.72, 8.50, P2),
        ("residential_Trash_01", 10.30, 9.75, 0.0), ("residential_Vase_01", 12.40, 7.20, 0.0), ("residential_Trash_01", 12.35, 9.75, 0.0),
    ]
    G.WALLS, G.FLOOR_RECT = WALLS_V8, FLOOR_V8

CLEAR_PATH = 0.45      # 매핑 경로 · 출발 · 목표에서 자산 가장자리까지 최소 [m] (로봇 반경 0.25 + 0.20)
CLEAR_PERSON = 0.35    # 사람 자리(흔들림 포함)에서
CLEAR_VOID = 0.30      # 계단 구멍에서 (가장자리 둘레를 가리지 않게)


# 12-02 (v8 본 실험 첫 시도 뒤): 화분(Vase_01)은 뺀다. 높이는 0.31 m지만 위가 가늘어 라이다(0.26 m)에 안 잡혀 지도 · 비용지도에 없고,
# 금지구역을 벽처럼 다루자 돌아가는 길(탕비실 문 앞 3.90, 5.25)에서 로봇이 부딪혀 140 s 갇혔다. 계단과 무관한 실패라 두 월드 모두에서 뺀다.
DECOR = [d for d in DECOR if d[0] != "residential_Vase_01"]
ROOM_DECOR = [d for d in ROOM_DECOR if d[0] != "residential_Vase_01"]


def footprint(name, x, y, yaw):
    sx, sy = SIZE[name]
    c, s = math.cos(yaw), math.sin(yaw)
    return [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]


def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))


def _poly_point_dist(poly, p):
    """볼록 사각형과 점의 거리 (안이면 0)."""
    xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
    inside = all(((poly[(i + 1) % 4][0] - poly[i][0]) * (p[1] - poly[i][1]) - (poly[(i + 1) % 4][1] - poly[i][1]) * (p[0] - poly[i][0])) >= 0
                 for i in range(4))
    if inside:
        return 0.0
    return min(_seg_dist(p, poly[i], poly[(i + 1) % 4]) for i in range(4))


def _poly_seg_dist(poly, a, b):
    """사각형과 선분의 거리 (근사: 양 끝 · 꼭짓점 기준 + 선분 위 10 cm 표본)."""
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1) + 1)
    pts = [(a[0] + (b[0] - a[0]) * i / (n - 1), a[1] + (b[1] - a[1]) * i / (n - 1)) for i in range(n)]
    return min(_poly_point_dist(poly, p) for p in pts)


def _rect_poly(r):
    x0, y0, x1, y1 = r[:4]
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def check():
    """배치 검사. 문제 목록을 돌려준다 (비면 통과)."""
    bad = []
    # v8 전용 월드 (12-02 ①안 뒤): 예전 시나리오(사람 무리 · 비켜 주기 · 검은 매트 · 햇빛 · 젖은 바닥 · 예전 매핑 경로)는 이 월드에서 안 돈다 → v8 경로 · 자리만 본다
    paths = [[(x, y) for x, y, _ in MAP_PATH_V8]]
    points = {"출발": G.START[:2], "계단 옆 목적지": G.STAIRSIDE[:2], "직원 A 자리": DESK_A[:2], "직원 B 자리": DESK_B[:2],
              "SA 목표": G.GOAL_SA[:2], "SB 목적지 (0.60 m)": G.STAIRSIDE_V8[:2]}   # 예전 사무실 목표(G.GOAL)는 v8에서 안 씀
    people = []
    patches = {}
    floor_items = []
    for i, (name, x, y, yaw, *z) in enumerate(DECOR + ROOM_DECOR):
        poly = footprint(name, x, y, yaw)
        tag = f"#{i} {name} ({x}, {y})"
        if not z or z[0] == 0:    # 바닥에 놓는 것끼리 겹침 (TV는 받침장 위)
            for j, q in floor_items:
                if any(_poly_point_dist(q, c) == 0 for c in poly) or any(_poly_point_dist(poly, c) == 0 for c in q):
                    bad.append(f"{tag}: #{j}와 겹침")
            floor_items.append((i, poly))
        d = min(_poly_seg_dist(poly, a, b) for path in paths for a, b in zip(path[:-1], path[1:]))
        if d < CLEAR_PATH:
            bad.append(f"{tag}: 매핑 경로까지 {d:.2f} m < {CLEAR_PATH}")
        for k, p in points.items():
            d = _poly_point_dist(poly, p) - G.ROBOT_R
            if d < CLEAR_PATH - G.ROBOT_R:
                bad.append(f"{tag}: {k}에 놓인 로봇까지 {d:.2f} m")
        for p, r in people:
            d = _poly_point_dist(poly, p) - r
            if d < CLEAR_PERSON:
                bad.append(f"{tag}: 사람 자리 {p}까지 {d:.2f} m < {CLEAR_PERSON}")
        for k, v in G.VOIDS.items():
            vp = _rect_poly(v)
            d = min(min(_poly_point_dist(vp, q) for q in poly), min(_poly_point_dist(poly, q) for q in vp))
            if d < CLEAR_VOID:
                bad.append(f"{tag}: 계단 {k}까지 {d:.2f} m < {CLEAR_VOID}")
        for k, r in patches.items():
            if any(G.in_rect(qx, qy, r) for qx, qy in poly) or G.in_rect(x, y, r):
                bad.append(f"{tag}: {k} 위에 놓임 (그 실험 구역을 가림)")
        # 벽을 뚫지 않는가: 꼭짓점이 벽 선분에서 두께 절반보다 가까우면 벽 안
        for line in G.WALLS:
            for a, b in zip(line[:-1], line[1:]):
                d = min(_seg_dist(q, a, b) for q in poly)
                if d < G.WALL_T / 2 - 1e-6:
                    bad.append(f"{tag}: 벽 {a}–{b}에 박힘 ({d:.3f} m)")
        if not all(G.in_rect(qx, qy, G.FLOOR_RECT) for qx, qy in poly):
            bad.append(f"{tag}: 바닥 밖")
    # 벽 바깥 자산: 로봇 공간 · 계단 구멍과 겹치지 않고, 벽에 박히지 않고, 바닥 안 (서로 겹침도 본다)
    polys = []
    for i, (name, x, y, yaw, *_) in enumerate(OUTSIDE):
        poly = footprint(name, x, y, yaw)
        tag = f"바깥#{i} {name} ({x}, {y})"
        for r in ROBOT_SPACE:
            if any(G.in_rect(qx, qy, r, pad=-0.05) for qx, qy in poly) or G.in_rect(x, y, r):
                bad.append(f"{tag}: 로봇이 다니는 공간 {r} 안")
        for k, v in G.VOIDS.items():
            if any(G.in_rect(qx, qy, v[:4], pad=0.05) for qx, qy in poly):
                bad.append(f"{tag}: 계단 {k}와 겹침")
        for line in G.WALLS:
            for a, b in zip(line[:-1], line[1:]):
                if min(_seg_dist(q, a, b) for q in poly) < G.WALL_T / 2 - 1e-6 or _poly_seg_dist(poly, a, b) < G.WALL_T / 2 - 1e-6:
                    bad.append(f"{tag}: 벽 {a}–{b}에 박힘")
        if not all(G.in_rect(qx, qy, G.FLOOR_RECT) for qx, qy in poly):
            bad.append(f"{tag}: 바닥 밖")
        if len(_) == 0 or _[0] == 0:    # 바닥에 놓는 것끼리만 겹침 검사 (TV는 받침장 위)
            for j, q in polys:
                if any(_poly_point_dist(q, c) == 0 for c in poly) or any(_poly_point_dist(poly, c) == 0 for c in q):
                    bad.append(f"{tag}: 바깥#{j}와 겹침")
            polys.append((i, poly))
    # 매핑 경로가 벽을 지나가지 않는가 (12-02: 문을 옮기고 경로를 안 고쳐 로봇이 벽에 막힌 일 뒤 추가). 로봇 반지름 + 벽 두께 절반보다 가까우면 막힘
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05) + 1)
            pts = [(a[0] + (b[0] - a[0]) * i / (n - 1), a[1] + (b[1] - a[1]) * i / (n - 1)) for i in range(n)]
            for line in G.WALLS:
                for c, e in zip(line[:-1], line[1:]):
                    d = min(_seg_dist(q, c, e) for q in pts)
                    if d < G.ROBOT_R + G.WALL_T / 2:
                        bad.append(f"매핑 경로 {a}→{b}: 벽 {c}–{e}까지 {d:.2f} m")
    return bad


def includes():
    out = []
    for tag, items in (("decor", DECOR), ("room", ROOM_DECOR), ("outside", OUTSIDE)):
        for i, (name, x, y, yaw, *z) in enumerate(items):
            out.append(f'<include><uri>model://aws_robomaker_{name}</uri><name>{tag}{i}_{name}</name>'
                       f'<static>true</static><pose>{x:.3f} {y:.3f} {z[0] if z else 0:.3f} 0 0 {yaw:.5f}</pose></include>')
    return "\n  ".join(out)


# v9 (12-03 사용자, 후보 1): 계단 A 옆 통로 입구 맞은편 복도 남쪽 벽(x 6.6–7.6, y 3.0)에 민원실 문. 경첩은 서쪽(x 6.6), 민원실(남쪽)으로 열린다.
# 지도는 닫힘 월드(awsW.world)로 만들고, 주행은 닫힘 · 열림(awsW_dooropen.world, 90°) 두 조건 — 지도와 현장이 달라 AMCL이 흔들리는 원인.
DOOR_V9 = dict(hinge={1: (6.6, 3.0), 2: (7.0, 2.0)}[G.WORLD], width=1.0, thick=0.04, height=2.0)   # 월드 2 (v9 2단계): x 7.0–8.0, y 2.0


def door_model(open_):
    if DOOR_V9 is None:
        return ""
    (hx, hy), w, t, h = DOOR_V9["hinge"], DOOR_V9["width"] - 0.04, DOOR_V9["thick"], DOOR_V9["height"]
    if open_:      # 남쪽으로 90°: 경첩에서 y가 줄어드는 방향, 벽 두께 절반만큼 띄움
        cx, cy, yaw = hx + 0.05 + t / 2, hy - 0.05 - w / 2, math.pi / 2
    else:          # 닫힘: 틈 가운데
        cx, cy, yaw = hx + 0.02 + w / 2, hy, 0.0
    return (f'<model name="door_v9"><static>true</static><pose>{cx:.3f} {cy:.3f} {h / 2:.3f} 0 0 {yaw:.5f}</pose>'
            f'<link name="l"><collision name="c"><geometry><box><size>{w:.3f} {t:.3f} {h:.3f}</size></box></geometry></collision>'
            f'<visual name="v"><geometry><box><size>{w:.3f} {t:.3f} {h:.3f}</size></box></geometry>'
            f'<material><ambient>0.55 0.42 0.30 1</ambient><diffuse>0.55 0.42 0.30 1</diffuse></material></visual></link></model>')


def _script(name):
    return f'<material><script><uri>file://media/materials/scripts/gazebo.material</uri><name>{name}</name></script></material>'


def styled_building():
    """make_world.building() 결과를 화면만 바꾼다: 계단 단색, 벽 WALL_TOP까지 (재질은 WALL_MAT · FLOOR_MAT이 있을 때만).
    충돌 형상은 벽 높이만 바뀌고(라이다 0.26 m 단면은 같음), 계단 · 바닥 · 구멍 기하는 그대로다."""
    s = building()
    z0, z1 = G.WALL_Z
    old_cz, old_h = (z0 + z1) / 2, z1 - z0
    new_cz, new_h = (z0 + WALL_TOP) / 2, WALL_TOP - z0
    def wall(m):
        t = m.group(0)
        t = t.replace(f" {old_cz:.4f} 0 0 ", f" {new_cz:.4f} 0 0 ", 1)
        t = re.sub(r"(<size>[\d.]+ [\d.]+ )" + re.escape(f"{old_h:.4f}") + "</size>", lambda k: k.group(1) + f"{new_h:.4f}</size>", t)
        return re.sub(r"<material>.*?</material>", _script(WALL_MAT), t) if WALL_MAT else t
    s = re.sub(r'<link name="wall\d+">.*?</link>', wall, s)
    r, g, b, a = STAIR_RGBA
    col = f"<material><ambient>{r} {g} {b} {a}</ambient><diffuse>{r} {g} {b} {a}</diffuse><specular>0.05 0.05 0.05 1</specular></material>"
    s = re.sub(r'(<link name="stair[A-Z]\d+">.*?)<material>.*?</material>', lambda m: m.group(1) + col, s)
    if FLOOR_MAT:
        s = re.sub(r'(<link name="slab\d+">.*?)<material>.*?</material>', lambda m: m.group(1) + _script(FLOOR_MAT), s)
    return s


def world(door_open=False):
    # make_world.world()와 같은 틀 (물리 · 조명 · 아래층 · 건물 · 기록 카메라 · 상태 플러그인) + 자산 include
    return f"""<?xml version="1.0"?>
<sdf version="1.6">
<world name="city_hall">
  <physics type="ode"><max_step_size>0.002</max_step_size><real_time_update_rate>500</real_time_update_rate>
    <real_time_factor>1</real_time_factor></physics>
  <scene><ambient>0.45 0.45 0.45 1</ambient><background>0.75 0.78 0.82 1</background><shadows>false</shadows></scene>
  <gui><camera name="user_camera"><pose>5.75 0.8 13.5 0 1.12 1.5708</pose></camera></gui>
  <light name="sun" type="directional"><cast_shadows>false</cast_shadows><pose>0 0 20 0 0 0</pose>
    <diffuse>0.85 0.85 0.85 1</diffuse><specular>0.1 0.1 0.1 1</specular><direction>-0.3 0.2 -1</direction></light>
  <model name="lower_floor"><static>true</static><pose>5.75 6.9 {G.LOWER_Z - 0.05} 0 0 0</pose>
    <link name="l"><collision name="c"><geometry><box><size>30 30 0.1</size></box></geometry></collision>
      <visual name="v"><geometry><box><size>30 30 0.1</size></box></geometry>
        <material><ambient>0.3 0.3 0.32 1</ambient><diffuse>0.3 0.3 0.32 1</diffuse></material></visual></link></model>
  {styled_building()}
  {includes()}
  {door_model(door_open)}
  {overhead_camera()}
  <plugin name="gazebo_ros_state" filename="libgazebo_ros_state.so">
    <ros><namespace>/</namespace></ros><update_rate>20.0</update_rate>
  </plugin>
</world>
</sdf>
"""


def preview(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as fm
    fm.fontManager.addfont("/usr/share/fonts/truetype/nanum/NanumSquareB.ttf"); plt.rcParams["font.family"] = "NanumSquare"
    fig, ax = plt.subplots(figsize=(11, 10))
    for line in G.WALLS:
        ax.plot(*zip(*line), color="0.3", lw=3)
    for k, v in G.VOIDS.items():
        ax.add_patch(plt.Polygon(_rect_poly(v), color="tab:red", alpha=0.35)); ax.text(v[0] + 0.1, v[1] + 0.1, f"계단 {k}")
    for k, r, c in (("검은 매트", G.DARK_MAT, "k"), ("햇빛", G.SUN_PATCH, "gold"), ("젖은 바닥", G.WET_PATCH, "tab:blue")):
        ax.add_patch(plt.Polygon(_rect_poly(r), color=c, alpha=0.12)); ax.text(r[0] + 0.05, r[3] - 0.25, k, fontsize=7)
    ax.plot([p[0] for p in G.MAP_PATH], [p[1] for p in G.MAP_PATH], "--", color="tab:green", lw=1, label="매핑 경로")
    for k, p in (("출발", G.START), ("목표", G.GOAL), ("계단 옆 목적지", G.STAIRSIDE)):
        ax.add_patch(plt.Circle(p[:2], G.ROBOT_R, color="tab:green", alpha=0.4)); ax.text(p[0] + 0.3, p[1], k, fontsize=8)
    for grp in G.GROUPS.values():
        for p in grp:
            ax.add_patch(plt.Circle(p, G.PERSON_R + G.GROUP_JITTER, color="tab:purple", alpha=0.25))
    for k, r in ROOMS.items():
        ax.text((r[0] + r[2]) / 2, r[3] - 0.3, k, fontsize=9, ha="center", color="tab:blue")
    ax.plot([p[0] for p in MAP_PATH_V8], [p[1] for p in MAP_PATH_V8], ":", color="tab:olive", lw=1, label="매핑 경로 (방 포함)")
    for items, c in ((DECOR, "tab:brown"), (ROOM_DECOR, "tab:orange"), (OUTSIDE, "tab:gray")):
        for name, x, y, yaw, *_ in items:
            ax.add_patch(plt.Polygon(footprint(name, x, y, yaw), color=c, alpha=0.8))
            ax.text(x, y + 0.2, name.split("_")[1], fontsize=6, ha="center")
    ax.set_aspect("equal"); ax.set_xlim(0, 13.0); ax.set_ylim(-0.8 if G.WORLD == 2 else 0, 11.8); ax.grid(alpha=0.3); ax.legend(loc="upper left", fontsize=8)
    ax.set_title(f"aws{G.WORLD} 월드 배치 (월드 {G.WORLD} 판정 기하 + 방 5개, 갈색 = 복도 · 사무실 자산, 주황 = 방 자산)")
    fig.tight_layout(); fig.savefig(path, dpi=110)


if __name__ == "__main__":
    args = sys.argv[1:]
    prev = None
    if "--preview" in args:
        i = args.index("--preview"); prev = args[i + 1]; del args[i:i + 2]
    problems = check()
    for p in problems:
        print("배치 문제:", p)
    if problems:
        sys.exit(1)
    out = args[0] if args else f"worlds/aws{G.WORLD}.world"
    with open(out, "w") as f:
        f.write(world())
    import json
    with open(out.rsplit(".", 1)[0] + "_map_path.json", "w") as f:
        json.dump(MAP_PATH_V8, f)
    print(out, f"자산: 복도 · 사무실 {len(DECOR)}개 + 방 {len(ROOM_DECOR)}개, 배치 검사 통과 · 매핑 경로 {len(MAP_PATH_V8)}점")
    if DOOR_V9 is not None:      # v9: 같은 월드에 문만 열린 판
        out2 = out.rsplit(".", 1)[0] + "_dooropen.world"
        with open(out2, "w") as f:
            f.write(world(door_open=True))
        print(out2, "(문 열림, 지도는 닫힘 월드로 만든다)")
    if prev:
        preview(prev); print(prev)
