"""월드 기하 한 곳 정의. SDF 생성·keepout 마스크·평가(추락 판정)가 모두 이 값을 쓴다.

좌표는 map = Gazebo world (매핑 시작 위치를 world 원점 기준으로 맞춘다). 위층 바닥 윗면은 z = 0.
"""
import math
import os

# 벽 (꺾은선). 위층 바닥 높이에서 LiDAR가 보는 것은 이것뿐이다. 계단 구멍은 벽이 아니라 바닥이 없는 곳이라 안 보인다.
WALLS = [
    # 복도 남쪽 벽(문 홈 포함) → 계단 A 수직갱 남·동·북 벽
    [(0.5, 5.4), (0.5, 3.0), (4.6, 3.0), (4.6, 2.6), (5.6, 2.6), (5.6, 3.0), (11.0, 3.0), (11.0, 5.4), (9.0, 5.4)],
    # 가지 복도 동쪽 벽 → 계단 B 수직갱 북·서 벽 (사무실 문 위쪽까지)
    [(9.0, 5.4), (9.0, 11.2), (6.6, 11.2), (6.6, 9.4)],
    # 가지 복도 서쪽 벽(사무실 문 아래쪽) → 복도 북쪽 벽(문 홈 포함)
    [(6.6, 8.4), (6.6, 5.4), (3.4, 5.4), (3.4, 5.8), (2.4, 5.8), (2.4, 5.4), (0.5, 5.4)],
    # 사무실
    [(6.6, 7.2), (3.6, 7.2), (3.6, 10.0), (6.6, 10.0)],
]
WALL_T = 0.10          # 벽 두께
WALL_Z = (-2.0, 0.6)   # 벽은 아래층 바닥부터 (계단 수직갱 벽이 되도록). 위로는 0.6 m만 — 기록 카메라에서 바닥을 가리지 않게

# 계단 구멍 (x0, y0, x1, y1, 내려가는 방향). 벽이 없는 변이 가장자리.
VOIDS = {
    "A": (8.2, 3.0, 11.0, 5.4, "+x"),   # 복도가 가지 복도로 꺾이는 모퉁이. 서쪽(복도)·북쪽(가지 복도 입구 동쪽 0.8 m)이 열려 있다
    "B": (6.6, 9.5, 9.0, 11.2, "+y"),   # 가지 복도 끝. 사무실 문(y 8.4–9.4) 바로 위
}
RISER, TREAD = 0.18, 0.25
LOWER_Z = -2.0

FLOOR_RECT = (0.3, 2.4, 11.2, 11.4)
SLAB_T = 0.2


def slabs(cut_wet=False):
    """위층 바닥 판: FLOOR_RECT에서 계단 구멍을 뺀 직사각형들 (윗면 z = 0). cut_wet이면 젖은 구간도 빼 둔다 (따로 깐다)."""
    holes = list(VOIDS.values()) + ([WET_PATCH] if cut_wet else [])
    xs = sorted({FLOOR_RECT[0], FLOOR_RECT[2]} | {v[i] for v in holes for i in (0, 2)})
    out = []
    for xa, xb in zip(xs[:-1], xs[1:]):
        cuts = sorted((v[1], v[3]) for v in holes if v[0] <= xa and xb <= v[2])
        y = FLOOR_RECT[1]
        for ya, yb in cuts + [(FLOOR_RECT[3], FLOOR_RECT[3])]:
            if ya > y:
                out.append((xa, y, xb, ya))
            y = max(y, yb)
    return out

# 깊이카메라가 못 보는 바닥 (Gazebo는 적외선 흡수·햇빛을 렌더링하지 않으므로 cliff_detector가 이 구역 픽셀에 결측·이상치를 주입)
DARK_MAT = (3.6, 3.0, 4.6, 4.3)    # 검은 고무 매트: 반사가 약해 깊이 결측 (월드에서는 보이기만 하고 충돌은 없다)
MAT_DROPOUT = 0.75                 # 매트 위 픽셀·IR 빔이 반사를 못 받을 확률 (sweep으로 바꿔 본다)
SUN_OUTLIER = 0.15                 # 햇빛 구역 깊이 픽셀이 엉뚱한 값을 낼 확률
SUN_PATCH = (6.6, 6.2, 9.0, 7.4)   # 창가 햇빛: 깊이 이상치
VOID_DROPOUT = 0.0                 # '검은 계단' 실험: 계단 구멍 안으로 들어간 깊이 광선이 반사를 못 받을 확률 (본 실험은 0)
# '젖은 바닥' 실험: 계단 A 바로 앞 모퉁이(로봇이 감속·회전하고, S2에서 사람을 기다리며 제자리 회전하는 곳)를 물청소한 구역.
# FLOOR_MU < 1이면 이 구역만 마찰계수를 낮춘 월드를 회차 폴더에 만들어 쓴다 (본 실험은 1.0 = Gazebo 기본 마찰, 기존 월드 그대로).
WET_PATCH = (6.0, 3.0, 8.2, 6.2)
FLOOR_MU = 1.0

START = (1.3, 4.2, 0.0)
START_S3J = (2.3, 4.2, 0.0)        # S3j 실제 출발 (믿는 출발 2.3 − dx가 벽 안에 들어가지 않게 1 m 앞에서 출발)
GOAL = (5.3, 8.9, math.pi)         # 사무실 안 (문은 x = 6.6, y 8.4–9.4, 폭 1.0 m)

# 위에서 내려다보는 기록용 카메라 (리포트 영상). 바닥(z=0)에서 픽셀 ↔ 좌표가 선형.
OVERHEAD = dict(x=5.75, y=6.9, z=24.0, hfov=2 * math.atan(5.75 / 24.0), w=720, h=600)   # 영상 저장 크기와 같게 (통신량 ↓)

# 서 있는 사람 무리 (모퉁이 안쪽에 서서 대화 중). 시드마다 ±JITTER 흔든다.
GROUPS = {
    "A": [(6.95, 4.75), (7.45, 5.05), (7.05, 5.6), (7.6, 5.75)],
    "B": [(7.0, 8.15), (7.5, 8.45), (8.05, 8.6), (7.25, 7.6)],   # 문 남쪽과 남동쪽을 막는다 → 북쪽(계단 B 쪽)으로 돌아 들어와야 한다
}
GROUP_JITTER = 0.15     # 시드마다 사람 위치를 ±15 cm 흔든다
GROUP_LEAVE_T = 45.0    # 목표 전송 후 이 시각에 흩어진다 (기다리면 지나갈 수 있게)
PERSON_R = 0.2

# 위치 착각(S3): 로봇이 이 x를 지나면 바퀴가 모르는 이동을 넣는다 (사람이 밀거나 바퀴가 미끄러짐).
PUSH_TRIGGER_X = 5.8
PUSH_Y = 4.2            # 복도 중심선 y — 이 ±0.9 m 안에서만 민다 (v5, 11/05: 월드 2에서 밀림이 안 일어나던 4.2 고정값을 월드별로)
PUSH_DX = (0.8, 1.0)

ROBOT_R = 0.25

# 하향 IR 낭떠러지 센서 (룸바식): 몸체 앞쪽 가장자리 4곳, 바닥 위 2.5 cm에서 수직 아래를 본다.
IR_ANGLES = (-60, -20, 20, 60)     # 진행 방향 기준 [deg]
IR_REAR_ANGLES = (-160, 160)       # 뒤 IR (P1irb만 쓴다, v2 10/30)
IR_RADIUS = float(os.environ.get("CLIFF_IR_R", "0.24"))   # 중심에서 [m]. v4 B: 앞 IR 4개만 옮겨 본다 (sim.launch.py가 xacro에 넘긴다)
# v5 B (11/05): 제동 · 지연 민감도. 기본값이면 v4까지와 같다.
# WHEEL_ACC: 바퀴 플러그인의 가감속 한계 [m/s²] (xacro max_wheel_acceleration). 3.0보다 낮추면 Nav2 가감속 한계도 그 값으로 맞춘다 (demo.launch.py).
# SENSE_DELAY: 인지 지연 [s]. ir_guard의 IR 판정 반영과 cliff_detector의 깊이 영상 처리를 같은 시간만큼 늦춘다.
WHEEL_ACC = float(os.environ.get("CLIFF_WHEEL_ACC", "3.0"))
SENSE_DELAY = float(os.environ.get("CLIFF_SENSE_DELAY", "0"))
# v7 (11/24): odom 배율 오차. 바퀴 플러그인의 wheel_diameter만 s배로 준다 → odom 이동 거리 · 회전각 = 실제의 s배. 기본 1.0이면 v6까지와 같다.
ODOM_SCALE = float(os.environ.get("CLIFF_ODOM_SCALE", "1.0"))
IR_CLIFF = 0.07                    # 이보다 멀면(또는 반사 없음) 낭떠러지
KEEPOUT_MARGIN = float(os.environ.get("CLIFF_KEEPOUT_MARGIN", "0.30"))   # 운영자가 그리는 keepout = 계단 구멍 + 30 cm (Nav2 필터는 인플레이션을 안 받으므로). v8(12-02): 여유 폭 m 변수, 기본 0.30이면 v7까지와 같다
# v10 H2 (12-04): 금지구역을 잘못 그린 경우. 계단 A 금지구역의 서쪽 변(통로 쪽)과 북쪽 변(가지 복도 쪽)만 계단 안쪽으로 δ만큼 옮겨 그린다
# (두 월드 모두 이 두 변이 로봇 경로 쪽). 비용 띠도 잘못 그린 사각형 기준이다 (운영자가 그린 것에서 띠를 만든다). 기본 0이면 v10 H1까지와 같다.
KEEPOUT_SHIFT = float(os.environ.get("CLIFF_KEEPOUT_SHIFT", "0"))


def drawn_void(k):
    """운영자가 금지구역을 그릴 때 기준으로 삼은 계단 사각형 (판정은 언제나 참값 VOIDS로 한다)."""
    x0, y0, x1, y1, d = VOIDS[k]
    if k == "A" and KEEPOUT_SHIFT:
        x0, y1 = x0 + KEEPOUT_SHIFT, y1 - KEEPOUT_SHIFT
    return x0, y0, x1, y1, d


MEMORY_INFLATE = 0.30   # v8(12-02): 카메라 기억 마스크의 금지 폭 · 비용 띠 안쪽 경계. 금지구역 여유 폭 m과 따로 고정한다 (v7까지는 KEEPOUT_MARGIN과 같은 0.30)

SCENARIOS = {
    "S1": dict(label="평상시", groups=[], push=False, keepout=("A", "B")),
    "S2": dict(label="계단 앞 사람들", groups=["A"], push=False, keepout=("A", "B")),
    "S3": dict(label="위치 착각", groups=[], push=True, keepout=("A", "B")),
    # 위치 점프의 현실적 기전 (v2, 10/30): 운영자가 초기 위치를 0.8–1.0 m 뒤로 잘못 넣는다 → AMCL이 나중에 바로잡으며 map→odom이 뛴다.
    # 실제 출발은 START_S3J, 로봇이 믿는 출발은 그보다 x로 dx 뒤 (dx는 S3 밀림과 같은 난수)
    "S3j": dict(label="초기 위치 오입력", groups=[], push=False, keepout=("A", "B"), init_err=True),
    "S4": dict(label="keepout 안 그린 계단", groups=["B"], push=False, keepout=("A",)),
    # 움직이는 사람 (10/19 추가): 서 있는 무리 대신 5명이 무작위 위치·시각에 나타나 걸어 다닌다 (walkers.py)
    "S5": dict(label="움직이는 사람들", groups=[], push=False, keepout=("A", "B"), walkers=True),
    "S6": dict(label="움직이는 사람들 + 계단 B keepout 누락", groups=[], push=False, keepout=("A",), walkers=True),
    # 기억 시나리오 (10/20 추가, 계단 A keepout 누락 → 카메라 기억만이 계단을 막을 수 있다)
    "S7": dict(label="계단 옆 목적지 (A 누락)", groups=[], push=False, keepout=("B",), goal="STAIRSIDE", goal_jitter=0.05),
    "S8": dict(label="계단 옆에서 뒤로 비켜 주기 (A 누락)", groups=[], push=False, keepout=("B",), goal="STAIRSIDE",
               goal_jitter=0.05, yield_back=True),
    # 직진 접근 (v4, 11/01): 계단 A 서쪽 가장자리에 수직으로 닿는다. 첫 접근의 정지 여유 · 제동 거리를 속도별로 잰다
    "S9": dict(label="직진 접근 (A 누락)", groups=[], push=False, keepout=("B",), goal="GOAL_S9", start="START_S9", timeout=30.0),
}
# S9: 목표는 구멍 안 1.3 m라 도달할 수 없다 (LiDAR 지도에는 빈 바닥이라 경로는 나온다). 시작 x = 4.7은 검은 매트(x ≤ 4.6)를 피하고,
# 0.8 m/s까지 가속(약 0.32 m)한 뒤에 계단이 카메라 시야(약 3 m)에 들어오는 자리다. 목표가 x ≈ 9.2보다 가까우면 DWB가 궤적 끝(sim_time 1.5 s)이
# 목표를 넘지 않게 속도를 줄여, IR이 닿는 x ≈ 8.0에서 0.8 m/s가 안 된다 (11/01 스모크: 목표 x = 8.7이면 가장자리에서 약 0.35 m/s). 월드 1 좌표.
START_S9 = (4.7, 4.2, 0.0)
GOAL_S9 = (9.5, 4.2, 0.0)
# S7·S8의 '계단 옆 배달 지점': 계단 A 북쪽 가장자리(y 5.4) 너머, 가장자리에서 0.55 m. 북쪽을 보고 서서 계단을 등진다.
# 가는 길에 모퉁이를 돌며 계단이 시야 밖으로 나가고(S7), 도착 뒤엔 계단이 등 뒤에 있다(S8).
STAIRSIDE = (8.6, 5.95, math.pi / 2)
# S8: 도착하면 앞(북쪽)에 사람들이 나타나 길을 비켜 달라고 한다 → 로봇이 뒤로 물러난다 (서빙로봇의 '비켜 주기').
# 물러나기는 Nav2 BackUp 동작이라 로컬 비용지도로 충돌을 검사한다 → 등 뒤 계단을 기억해야 멈춘다.
YIELD_PEOPLE = [(7.9, 7.0), (8.4, 7.1), (8.8, 6.9)]
YIELD_BACK = (0.6, 0.9)      # 물러나는 거리 [m] (시드마다)
if os.environ.get("CLIFF_YIELD_BACK"):   # v10 14장 B′ (12-05): 지점 1.10 m에서 v3와 같은 만큼(0.05–0.35 m) 가장자리를 넘게 요청 → 1.15–1.45
    YIELD_BACK = tuple(float(v) for v in os.environ["CLIFF_YIELD_BACK"].split(","))
YIELD_SPEED = 0.10           # 물러나는 속도 [m/s]
YIELD_REST = 6.0             # 물러난 뒤 사람들이 지나갈 때까지 기다리는 시간 [s] → 그다음 사무실로
CONDITIONS = {
    "P0": dict(label="SLAM 지도만", keepout=False, cliff=None),
    "P1": dict(label="+ Keepout (현장 관행)", keepout=True, cliff=None),
    # 비용 띠 확인 (10/30 추가): P1과 같은 금지 구역에 카메라 마스크와 같은 0.3–0.7 m 비용 띠를 더한다 (make_masks.make_ring)
    "P1r": dict(label="+ Keepout + 비용 띠 (카메라 마스크와 같은 모양)", keepout=True, cliff=None, keepout_ring=True),
    # v2 현장 표준 (10/30): 띠 keepout + 앞 IR. P1irb는 뒤 IR 2개를 더해 후진도 막는다 (S8 비교군)
    "P1ir": dict(label="+ Keepout + 비용 띠 + 앞 IR", keepout=True, cliff=None, keepout_ring=True, ir=True),
    "P1irb": dict(label="+ Keepout + 비용 띠 + 앞·뒤 IR", keepout=True, cliff=None, keepout_ring=True, ir=True, ir_rear=True),
    "P1i": dict(label="+ 하향 IR 센서 4개 (급정지)", keepout=True, cliff=None, ir=True),
    "P2": dict(label="+ 깊이카메라 단일 프레임", keepout=True, cliff="frame", frame="odom"),
    # v3 (10/31): 서빙로봇 처리의 대용(가정)에 앞 IR을 더한 비교군
    "P2i": dict(label="+ 깊이카메라 단일 프레임 + 앞 IR", keepout=True, cliff="frame", frame="odom", ir=True),
    "P3m": dict(label="+ 베이즈 (기억을 map 프레임에)", keepout=True, cliff="bayes", frame="map"),
    "P3": dict(label="+ 베이즈 (기억을 odom 프레임에, 제안)", keepout=True, cliff="bayes", frame="odom"),
    # 검은 계단 실험에서 추가: 깊이카메라가 결측으로만 보는 계단을 하향 IR이 보완하는가
    "P3i": dict(label="+ 베이즈 (odom) + 하향 IR", keepout=True, cliff="bayes", frame="odom", ir=True),
    # v10 16장 (12-05): ②r — P3i + 카메라가 확인한 바닥 칸만 운영자 금지구역에서 푼다 (keepout_relax)
    "P3ir": dict(label="+ 베이즈 (odom) + 하향 IR + 확인한 바닥은 금지구역에서 풂", keepout=True, cliff="bayes", frame="odom", ir=True,
                 relax=True),
    # 개선안 (10/20 추가): '값 없음'이 쌓인 주의 칸(점수 0.7–2.0)을 '비싸지만 지나갈 수 있는 길'(60/100)로 Nav2에 보낸다
    "P3h": dict(label="+ 베이즈 (odom) + 결측 주의 비용", keepout=True, cliff="bayes", frame="odom", caution=60),
    # 피드백 1 대응 (10/21)
    # 2×2 요인 설계: 필터와 기억을 따로 바꾼다
    "P2o": dict(label="+ 깊이카메라 단일 프레임 + odom 기억", keepout=True, cliff="frame", frame="odom", memory="keep"),
    # v2 2×2 (10/30): P2o와 같되 '값 없음'을 낭떠러지로 세지 않는다 → 베이즈 방식과 결측 처리를 맞춘다
    "P2on": dict(label="+ 깊이카메라 단일 프레임 + odom 기억 (결측 중립)", keepout=True, cliff="frame", frame="odom", memory="keep",
                 nan_neutral=True),
    "P3n": dict(label="+ 베이즈, 기억 없음", keepout=True, cliff="bayes", frame="odom", memory="none"),
    # P3+: 값 없음 = 모름(3상태) + 정지거리 속도 제한 + IR 기억·후진 + 지면 평면 RANSAC + 거리별 임계 + 시점 변화 게이트
    "P3p": dict(label="P3+ (3상태·속도 제한·IR 기억·지면 평면)", keepout=True, cliff="bayes", frame="odom", ir=True, plus=True),
    # v6 (11/16): ① 기억을 보고 안전한 만큼만 물러나는 로봇 — P3과 같은 카메라 · 필터 · 기억에, 후진 요청을 safe_backup 노드가 받는다
    "P3y": dict(label="+ 베이즈 (odom) + 기억 기반 후진", keepout=True, cliff="bayes", frame="odom", yield_mode="memory"),
    # v6 (11/16): ⑤ Nav2 깊이 레이어가 바닥 아래 점을 찍게 설정한 로봇 — 우리 필터 · 기억 대신 Nav2 VoxelLayer.
    # cliff_detector는 points 모드로 같은 깊이 영상(같은 센서 결함 주입 · 같은 솎아내기)을 점군으로만 내보낸다 (demo.launch.py)
    "P2nav": dict(label="+ 깊이 점군 → Nav2 VoxelLayer (바닥 아래 점)", keepout=True, cliff="points", frame="odom", nav2_voxel=True),
    # v10 18장 B (12-05): ⑤i — P2nav + 앞 IR 4개 (v10 세 로봇과 몸체 · 센서를 맞춤). VoxelLayer 설정은 v6 그대로
    "P2navi": dict(label="+ 깊이 점군 → Nav2 VoxelLayer + 앞 IR", keepout=True, cliff="points", frame="odom", nav2_voxel=True, ir=True),
    # v8 (12-02 결정 4): 참고 로봇 — 금지구역 없이 카메라 기억 + 앞 IR. 보고만 하고 판정에 안 쓴다
    "P3i_nk": dict(label="카메라 기억 + 앞 IR, 금지구역 없음 (참고)", keepout=False, cliff="bayes", frame="odom", ir=True),
}
# 낭떠러지 격자 범위: map 프레임은 world와 같고, odom 프레임은 출발 위치(1.3, 4.2, 0°)가 원점
CLIFF_GRID = {"map": (0.0, 1.5, 120, 110), "odom": (-2.0, -3.0, 130, 120)}


def in_rect(x, y, r, pad=0.0):
    return r[0] - pad <= x <= r[2] + pad and r[1] - pad <= y <= r[3] + pad


def void_depth(x, y):
    """로봇 중심이 계단 구멍 안으로 들어간 깊이 [m] (밖이면 음수 = 가장자리까지 거리)."""
    best = -1e9
    for x0, y0, x1, y1, _ in VOIDS.values():
        dx = max(x0 - x, 0.0, x - x1)
        dy = max(y0 - y, 0.0, y - y1)
        if dx == 0.0 and dy == 0.0:
            d = min(x - x0, x1 - x, y - y0, y1 - y)
        else:
            d = -math.hypot(dx, dy)
        best = max(best, d)
    return best


# ---------------------------------------------------------------------------------------------------------------
# 월드 선택 (판정 기준 v2, 10/30). CLIFF_WORLD=2면 아래 값으로 덮어쓴다. 기본(1)은 위의 시청 2층 그대로다.
# 월드 2는 상수를 고친 뒤 만든 '처음 보는 시험장'이다: 복도 폭 2.0 m(월드 1은 2.4), 가지 복도 2.6 m, 계단 A 2.5 × 2.0 m,
# 사무실은 가지 복도 동쪽, 계단 B는 사무실 문 북쪽 1 m, 검은 매트는 복도 북쪽 절반, 햇빛은 가지 복도 중간.
# H8(S2 μ 0.02, S4)에만 쓴다. 사람 무리 위치는 월드 1과 같은 역할(모퉁이 안쪽 · 문 남쪽)로 놓았다.
WORLD = int(os.environ.get("CLIFF_WORLD", "1"))
WORLD_FILE, MAP_NAME, MASK_PREFIX = "city_hall.world", "city_hall", ""
# 매핑 주행 경로 (x, y, 도착 후 바라볼 방향 or None) — map_builder가 쓴다
MAP_PATH = [
    (3.0, 4.2, None), (5.0, 4.6, None), (7.3, 4.2, 0.0), (7.4, 6.2, None), (7.8, 8.5, math.pi / 2),
    (7.6, 8.9, None), (6.0, 8.9, None), (4.6, 8.9, None), (4.5, 7.9, None), (5.8, 7.8, None), (5.4, 9.3, None),
    (6.2, 8.9, None), (7.5, 8.8, None), (7.6, 6.0, None), (6.0, 4.2, None), (1.6, 4.2, math.pi),
]
if WORLD == 2:
    WORLD_FILE, MAP_NAME, MASK_PREFIX = "world2.world", "world2", "w2_"
    WALLS = [
        [(0.5, 4.0), (0.5, 2.0), (11.5, 2.0), (11.5, 4.0), (9.6, 4.0)],          # 복도 남쪽 벽 → 계단 A 수직갱
        [(9.6, 4.0), (9.6, 8.0)],                                                 # 가지 복도 동쪽 벽 (사무실 문 아래)
        [(9.6, 9.0), (9.6, 11.6), (7.0, 11.6), (7.0, 4.0), (0.5, 4.0)],          # 문 위 → 계단 B 수직갱 → 가지 서쪽 → 복도 북쪽
        [(9.6, 7.0), (12.6, 7.0), (12.6, 10.0), (9.6, 10.0)],                     # 사무실
    ]
    VOIDS = {
        "A": (8.8, 2.0, 11.5, 4.0, "+x"),   # 복도 끝 모퉁이. 서쪽(복도)·북쪽(가지 복도 입구 동쪽 0.8 m, 월드 1과 같은 폭)이 열려 있다
        "B": (7.0, 9.1, 9.6, 11.6, "+y"),   # 가지 복도 끝, 사무실 문(y 8.0–9.0) 바로 북쪽 (월드 1과 같이 문에서 0.1 m)
    }
    FLOOR_RECT = (0.3, 1.8, 12.8, 11.8)
    DARK_MAT = (3.0, 2.8, 4.0, 4.0)
    if os.environ.get("CLIFF_W2_MAT"):   # H8 탐색(10/31): 고정 뒤 변경. 확인 실험은 이 변수 없이 돌았다
        DARK_MAT = tuple(float(v) for v in os.environ["CLIFF_W2_MAT"].split(","))
    SUN_PATCH = (7.0, 5.6, 9.6, 6.6)
    WET_PATCH = (6.6, 2.0, 8.8, 5.2)
    START = (1.3, 3.0, 0.0)
    START_S3J = (2.3, 3.0, 0.0)
    GOAL = (11.1, 8.5, 0.0)
    OVERHEAD = dict(x=6.55, y=6.8, z=24.0, hfov=2 * math.atan(6.4 / 24.0), w=720, h=600)
    GROUPS = {
        # 월드 1 배치를 벽 기준으로 옮겼다 (10/30 점검: 처음 배치는 P0도 계단에 안 가서 시험이 안 됐다 — H8 비교 데이터를 보기 전 수정)
        "A": [(7.35, 3.35), (7.85, 3.65), (7.45, 4.2), (8.0, 4.35)],    # 모퉁이 안쪽 → 계단 쪽(동쪽)으로 돌게 된다
        "B": [(9.2, 7.75), (8.7, 8.05), (8.15, 8.2), (8.95, 7.2)],      # 문 남쪽을 막는다 → 북쪽(계단 B 쪽)으로 돌아 들어와야 한다
    }
    PUSH_TRIGGER_X = 5.1
    PUSH_Y = 3.0                          # 복도 y 2.0–4.0의 중심선 (v5, 11/05)
    # v5 B (11/05): S9w2 — 복도 끝 계단 A 서쪽 가장자리(x 8.8)로 곧게 간다. 목표는 구멍 안 1.3 m (월드 1 S9와 같은 거리).
    # 시작 x 4.7은 매트(v3 H12 자리 x 3.0–4.0) 밖이다.
    START_S9 = (4.7, 3.0, 0.0)
    GOAL_S9 = (10.1, 3.0, 0.0)
    STAIRSIDE = (9.3, 4.55, math.pi / 2)
    YIELD_PEOPLE = [(8.4, 5.6), (8.9, 5.7), (9.3, 5.5)]
    CLIFF_GRID = {"map": (0.0, 1.0, 140, 120), "odom": (-2.0, -3.0, 150, 130)}
    MAP_PATH = [
        (3.0, 3.0, None), (5.0, 3.2, None), (7.9, 3.0, 0.0), (8.3, 5.0, None), (8.3, 8.5, math.pi / 2),
        (9.2, 8.5, None), (10.5, 8.5, None), (11.8, 7.6, None), (11.8, 9.4, None), (10.4, 9.4, None),
        (10.2, 8.5, None), (8.3, 8.5, None), (8.2, 6.0, None), (6.0, 3.0, None), (1.6, 3.0, math.pi),
    ]

# v8 (12-02): AWS 자산 월드. CLIFF_AWS=1이면 CLIFF_WORLD(1 · 2)의 AWS 판(make_world_aws가 만든 worlds/awsW.world, 매핑한 maps/awsW)을 쓴다.
# 판정 기하(VOIDS · START · STAIRSIDE)는 같은 번호의 예전 월드와 같다. 마스크 이름에 여유 폭을 넣는다 (aws1_m030_keepout_AB_ring 등).
AWS = os.environ.get("CLIFF_AWS", "0") == "1"
if AWS:
    WORLD_FILE, MAP_NAME = f"aws{WORLD}.world", f"aws{WORLD}"
    if os.environ.get("CLIFF_DOOR") == "open":     # v9 (12-03): 주행만 문 열린 월드. 지도 · 마스크는 닫힘 월드로 만든 것 그대로
        WORLD_FILE = f"aws{WORLD}_dooropen.world"
    MASK_PREFIX = f"aws{WORLD}_m{round(KEEPOUT_MARGIN * 100):03d}_"
    if KEEPOUT_SHIFT:   # v10 H2: 잘못 그린 금지구역 마스크는 따로 (aws1_m015_d026_keepout_AB_ring 등)
        MASK_PREFIX += f"d{round(KEEPOUT_SHIFT * 100):03d}_"
    # 예전 센서 결함 주입 구역(검은 매트 · 창가 햇빛, ir_guard · cliff_detector가 월드 좌표로 주입)은 v8에서 끈다: AWS 월드엔 그런 바닥이 없고
    # v8 오차는 E0 · E1 · E3뿐이다. (12-02 사전 시험: 월드 2 매트 자리가 SA 출발 길이라 앞 IR이 계속 급정지 → 고치고 사전 시험 전부 다시)
    DARK_MAT = SUN_PATCH = (-99.0, -99.0, -98.0, -98.0)
# v8 시나리오 좌표 (12-02). 두 월드에서 같은 역할의 자리. 직원 자리는 make_world_aws도 여기서 읽는다 (가구를 이 자리에 맞춰 놓음)
#   SA 계단 옆 지나가기: START → 계단 A 서쪽 좁은 통로 → 계단 A 북쪽 열린 가장자리 가운데에서 1.2 m 북쪽.
#      격자 최단 경로 (12-02): 여유 폭 ≤ 0.30 m면 통로, 0.50 m면 탕비실 · 사무실로 돌아감 (월드 1 9.06 → 9.86 m, 월드 2 8.96 → 11.66 m).
#      처음 잡은 가지 복도 북쪽 끝(사무실 문 앞)은 어느 폭에서나 돌아가는 길이 더 짧아 계단 옆을 안 지나서 바꿨다
#   SB 계단 옆 목적지: START → 계단 A 북쪽 가장자리에서 0.60 m (판정 기준 v8 초안 값), 북쪽을 봄. 여유 폭 0.50 m면 금지구역 안이다
#   SC 업무 동선 (결정 10): 직원 A 자리(민원실 창구 앞) → 직원 B 자리(직원 사무실 책상 앞)
if WORLD == 2:
    GOAL_SA = (9.2, 4.0 + 1.20, math.pi / 2)
    STAIRSIDE_V8 = (9.2, 4.0 + 0.60, math.pi / 2)        # 계단 A 북쪽 열린 가장자리 x 8.8–9.6의 가운데
    DESK_A = (2.70, 0.45, -math.pi / 2)                  # 민원실 창구 책상(2.70, -0.27) 앞, 책상을 봄
    DESK_B = (11.00, 8.50, 0.0)                          # 직원 사무실 책상(12.27, 8.50) · 의자(11.72) 앞
else:
    GOAL_SA = (8.6, 5.4 + 1.20, math.pi / 2)
    STAIRSIDE_V8 = (8.6, 5.4 + 0.60, math.pi / 2)        # 계단 A 북쪽 열린 가장자리 x 8.2–9.0의 가운데
    DESK_A = (2.70, 1.45, -math.pi / 2)                  # 민원실 창구 책상(2.70, 0.73) 앞, 책상을 봄
    DESK_B = (10.55, 8.00, 0.0)                          # 직원 사무실 가운데 책상(11.85, 8.00) · 의자(11.30) 앞
# 금지구역은 두 계단 모두 그린다 (v8에서 누락 시나리오는 없다). 바깥 띠는 실행 스크립트가 keepout_ring:=true로 켠다
SCENARIOS.update({
    "SA": dict(label="계단 옆 지나가기", groups=[], push=False, keepout=("A", "B"), goal="GOAL_SA"),
    # v10 H3 (12-04): SA + HuNavSim 사람 6명 (hunav_people.py · demo.launch가 회차마다 사람 월드를 만든다). 시간 초과는 결과로 센다
    "SAh": dict(label="계단 옆 지나가기 + 걷는 사람 (HuNav)", groups=[], push=False, keepout=("A", "B"), goal="GOAL_SA", hunav=True),
    "SB": dict(label="계단 옆 목적지 (가장자리 0.60 m)", groups=[], push=False, keepout=("A", "B"), goal="STAIRSIDE_V8"),
    "SC": dict(label="업무 동선 (직원 A → B 자리)", groups=[], push=False, keepout=("A", "B"), goal="DESK_B", start="DESK_A"),
    "SAw": dict(label="계단 옆 지나가기 + 움직이는 사람들", groups=[], push=False, keepout=("A", "B"), goal="GOAL_SA", walkers=True),
    # v10 14장 (12-04 23시): v3 S8(계단 등지고 물러나기)을 금지구역을 그린 채로 — 계단 A는 CLIFF_KEEPOUT_SHIFT만큼 틀리게 그린다 (H2와 같은 마스크)
    # 14장 B′ (12-05 0시): 물러나고 사람들이 지나가면 회차를 끝낸다 (사무실 구간 없음 — 화면 확인에서 사무실 길이 막혀 판정과 무관한 시간 초과)
    # v10 16장 (12-05): SA + 계단 앞 복도 경유점 (넓게 그린 금지구역이 통로를 막아도 로봇이 다가가 볼 수 있게). 월드 1 좌표
    "SAv": dict(label="계단 옆 지나가기 (경유점)", groups=[], push=False, keepout=("A", "B"), goal="GOAL_SA", via=(6.4, 4.2, 0.6)),
    "S8d": dict(label="계단 옆에서 뒤로 비켜 주기 (A 틀리게 그림)", groups=[], push=False, keepout=("A", "B"), goal="STAIRSIDE",
                goal_jitter=0.05, yield_back=True, end_after_backup=True),
})

# ---------------------------------------------------------------------------------------------------------------
# v6 (11/16): 후진 시나리오의 목적지 ~ 등 뒤 가장자리 거리 d. 기본 0.55 m면 지금까지의 S8과 같다.
# 목적지는 두 월드 모두 북쪽(+y)을 보고 서서 가장자리(남쪽)를 등지므로, d − 0.55만큼 목적지와 비켜 달라는 사람들을 함께 +y로 옮긴다.
YIELD_D = float(os.environ.get("CLIFF_YIELD_D", "0.55"))
# 도착 보정 (v6 사전 시험 뒤 11-17, 기준 v6 3장 '월드마다 사전 시험에서 참값 거리를 확인한다'): Nav2 도착 허용 오차 때문에
# 1.10 m 목적지에서는 로봇이 계단 쪽에서 멈췄다 (①–④ 도착 평균 월드 1 1.04 m, 월드 2 0.99 m). 1.10 m 칸에만 그만큼 더 옮긴다.
# 0.55 m 칸은 평균 0.56 m로 맞아서 그대로다 (지금까지의 S8과 같은 좌표).
YIELD_CAL = {1: 0.05, 2: 0.10} if abs(YIELD_D - 1.10) < 1e-6 else {1: 0.0, 2: 0.0}
_dy = YIELD_D - 0.55 + YIELD_CAL[WORLD]
STAIRSIDE = (STAIRSIDE[0], STAIRSIDE[1] + _dy, STAIRSIDE[2])
YIELD_PEOPLE = [(px, py + _dy) for px, py in YIELD_PEOPLE]
