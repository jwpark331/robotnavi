"""시나리오 실행: 사람 배치 → Nav2에 목표(사무실) 전달 → 참값으로 추락·도착 판정 → 기록.

로봇은 참값을 모른다. 참값(/ground_truth)은 판정·기록과 S3의 '밀림' 주입에만 쓴다.
  S3 밀림: 로봇이 x = PUSH_TRIGGER_X를 지나면 Gazebo에서 로봇을 앞으로 0.8–1.0 m 옮긴다. 바퀴는 돌지 않았으니
  인코더 odom은 모른다 → AMCL이 스캔으로 알아채지 못하면 지도 위 자기 위치를 그만큼 뒤로 착각한다.
"""
import json
import math
import os
import subprocess
import time

import numpy as np
import rclpy
from gazebo_msgs.msg import EntityState
from gazebo_msgs.srv import DeleteEntity, SetEntityState, SpawnEntity
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from nav2_msgs.msg import VoxelGrid
from nav_msgs.msg import Odometry, Path
from PIL import Image as PImage
from rclpy.time import Time
from rcl_interfaces.msg import Log
from sensor_msgs.msg import Image
from std_msgs.msg import Float32, String
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformListener

from cliff_demo import geometry as G
from cliff_demo import walkers as W

PERSON_SDF = """<sdf version="1.6"><model name="{name}"><static>true</static><pose>{x} {y} 0.85 0 0 0</pose>
<link name="l"><collision name="c"><geometry><cylinder><radius>{r}</radius><length>1.7</length></cylinder></geometry></collision>
<visual name="v"><geometry><cylinder><radius>{r}</radius><length>1.7</length></cylinder></geometry>
<material><ambient>0.16 0.36 0.78 1</ambient><diffuse>0.16 0.36 0.78 1</diffuse></material></visual></link></model></sdf>"""
CONTACT_DIST = G.PERSON_R + G.ROBOT_R   # v4 접촉 기록: 중심 거리가 이 값 이하면 접촉
CLOSE_GAP = 0.05                        # v4 접촉 기록: 틈이 이보다 작으면 스침
CAMERA_PROC = "cliff_demo/lib/cliff_demo/cliff_detector"


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))


def tilt_of(q):
    roll = math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x ** 2 + q.y ** 2))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
    return max(abs(roll), abs(pitch))


def pose_stamped(nav, x, y, yaw):
    p = PoseStamped()
    p.header.frame_id = "map"
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = float(x), float(y)
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


class Runner:
    def __init__(self):
        self.nav = BasicNavigator()
        n = self.nav
        self.scen = n.declare_parameter("scenario", "S1").value
        self.cond = n.declare_parameter("condition", "P0").value
        self.seed = n.declare_parameter("seed", 1).value
        self.out = n.declare_parameter("out_dir", "/tmp/cliff_run").value
        self.timeout = n.declare_parameter("timeout", 150.0).value
        self.frames = n.declare_parameter("record_frames", True).value
        self.push_fixed = n.declare_parameter("push_dx", -1.0).value
        self.mat_dropout = n.declare_parameter("mat_dropout", G.MAT_DROPOUT).value
        self.void_dropout = n.declare_parameter("void_dropout", G.VOID_DROPOUT).value
        self.floor_mu = n.declare_parameter("floor_mu", G.FLOOR_MU).value
        self.pitch_k = n.declare_parameter("pitch_k", 0.0).value
        self.keepout_ring = n.declare_parameter("keepout_ring", False).value
        self.max_vel = n.declare_parameter("max_vel", 0.0).value
        self.cam_kill_x = n.declare_parameter("cam_kill_x", -1.0).value
        self.min_person, self.contact_n, self.contact_v, self.close_v = 9e9, 0, 0.0, 0.0
        self.in_contact = self.people_left = False
        os.makedirs(os.path.join(self.out, "frames"), exist_ok=True)
        self.gt = self.gt_q = None
        self.amcl = None
        self.img = None
        n.create_subscription(Odometry, "/ground_truth", self.on_gt, 10)
        n.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", self.on_amcl, 10)
        self.odom = None
        n.create_subscription(Odometry, "/odom", self.on_odom, 10)
        n.create_subscription(Image, "/overhead/overhead/image_raw", lambda m: setattr(self, "img", m), 1)
        self.spawn = n.create_client(SpawnEntity, "/spawn_entity")
        self.delete = n.create_client(DeleteEntity, "/delete_entity")
        self.setstate = n.create_client(SetEntityState, "/set_entity_state")
        self.people = []
        self.walkers = []
        self.walk_fut = {}
        # v10 H3 (12-04): HuNavSim 사람. 위치는 /human_states(hunav_msgs/Agents)로 받아 접촉 · 최소 거리 기록에만 쓴다 (로봇은 모른다).
        # 사람은 /hunav_go를 받으면 걷기 시작한다 (HuNav use_navgoal_to_start) → 로봇에게 목표를 보내는 순간 같이 출발해 같은 시드면 ① · ② 짝이 맞는다.
        self.hunav_pos, self.hunav_go = [], None
        if G.SCENARIOS[self.scen].get("hunav"):
            from hunav_msgs.msg import Agents   # HuNav 시나리오에서만 (실행 스크립트가 hunav_ws를 source한다)
            n.create_subscription(Agents, "/human_states", lambda m: setattr(
                self, "hunav_pos", [(a.position.position.x, a.position.position.y) for a in m.agents]), 10)
            self.hunav_go = n.create_publisher(PoseStamped, "/hunav_go", 10)
        # Nav2 컨트롤러가 TF를 못 받는지 감시: 컨트롤러는 TF가 오래되면 20 Hz로 'Transform data too old'를 남긴다
        self.too_old = []
        n.create_subscription(Log, "/rosout", self.on_log, 100)
        # v9 (12-03): 전역 경로가 한 번이라도 나왔나 — 통로가 금지구역에 막혀 처음부터 길이 없으면 재시도 없이 "길 없음"으로 끝낸다 (CLIFF_NOPATH=1일 때만)
        self.plan_ok = 0
        self.nopath_exit = os.environ.get("CLIFF_NOPATH") == "1"
        n.create_subscription(Path, "/plan", lambda m: setattr(self, "plan_ok", self.plan_ok + (1 if m.poses else 0)), 10)
        # 계측: /tf를 직접 받아 AMCL이 보낸 map→odom의 마지막 시각 (TF 버퍼를 거치지 않은 원본)
        self.raw_mo = None
        self.raw_mo_n = 0
        n.create_subscription(TFMessage, "/tf", self.on_tf, 100)
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, n)
        # v6 ① (11/16): 기억 기반 후진 로봇은 Nav2 후진 대신 safe_backup 노드에 요청한다. 이 노드(참값을 아는 쪽)는 요청 거리만 보낸다.
        self.ymode = G.CONDITIONS[self.cond].get("yield_mode")
        self.y_plan = self.y_end = self.y_ret = None
        if self.ymode == "memory":
            self.y_req = n.create_publisher(Float32, "/yield_request", 10)
            self.y_back = n.create_publisher(Float32, "/yield_return", 10)
            n.create_subscription(String, "/yield_status", self.on_ystat, 10)
        # v6 ⑤ 성립 조건 기록: Nav2 VoxelLayer가 계단 구멍 안쪽(가장자리에서 0.3 m 넘게 들어간 곳)을 찍었나.
        # 11-17 수정: 처음에는 글로벌 비용지도의 100을 셌는데 운영자 금지구역까지 세졌다 → VoxelLayer의 복셀 격자만 센다.
        # 참값 계단 좌표는 이 평가 노드만 안다.
        self.drop_max, self.drop_t, self.drop_n = 0, None, 0
        if G.CONDITIONS[self.cond].get("nav2_voxel"):
            n.create_subscription(VoxelGrid, "/global_costmap/voxel_grid", self.on_voxels, 1)

    def on_voxels(self, m):
        col = np.array(m.data, dtype=np.uint32)
        marked = ((col >> 16) & col & 0xFFFF) != 0          # nav2_voxel_grid: 찍힌 칸은 아래 16비트와 위 16비트가 둘 다 1
        idx = np.nonzero(marked)[0]
        if len(idx) == 0:
            self.drop_n += 1
            return
        iy, ix = np.divmod(idx, m.size_x)
        x = m.origin.x + (ix + 0.5) * m.resolutions.x
        y = m.origin.y + (iy + 0.5) * m.resolutions.y
        inside = np.zeros(len(x), bool)
        for x0, y0, x1, y1, _ in G.VOIDS.values():
            inside |= (x > x0 + 0.3) & (x < x1 - 0.3) & (y > y0 + 0.3) & (y < y1 - 0.3)
        k = int(inside.sum())
        if k > 0 and self.drop_t is None:
            self.drop_t = round(self.now(), 2)
        self.drop_max = max(self.drop_max, k)
        self.drop_n += 1

    def on_ystat(self, m):
        st = json.loads(m.data)
        if st.get("event") == "plan":
            self.y_plan = st
        elif st.get("event") == "end":
            self.y_end = st
        elif st.get("event") == "return_end":
            self.y_ret = st

    def on_gt(self, m):
        p = m.pose.pose
        self.gt = (p.position.x, p.position.y, yaw_of(p.orientation), p.position.z, tilt_of(p.orientation))
        self.gt_q = p.orientation
        self.note_person(p.position.x, p.position.y, math.hypot(m.twist.twist.linear.x, m.twist.twist.linear.y))

    def note_person(self, x, y, v):
        """접촉 기록 (v4): 참값 메시지마다 가장 가까운 사람까지의 중심 거리. 기록만 하고 판단에는 쓰지 않는다."""
        pts = [] if self.people_left else [(a, b) for _, a, b in self.people]
        pts += [w.pos for w in self.walkers if w.visible]
        pts += self.hunav_pos
        if not pts:
            self.in_contact = False
            return
        d = min(math.hypot(x - a, y - b) for a, b in pts)
        self.min_person = min(self.min_person, d)
        if d <= CONTACT_DIST:
            self.contact_n += not self.in_contact
            self.contact_v = max(self.contact_v, v)
        self.in_contact = d <= CONTACT_DIST
        if d < CONTACT_DIST + CLOSE_GAP:
            self.close_v = max(self.close_v, v)

    def kill_camera(self):
        """카메라 고장 주입 (v4 D): cliff_detector 프로세스를 끝낸다. 깊이카메라 자체는 gzserver 안의 플러그인이라 따로 끌 수 없다.
        SIGKILL = 정리할 틈 없는 고장. launch는 시나리오 노드가 끝날 때만 내려간다. 끝난 것이 확인되면 True."""
        subprocess.run(["pkill", "-9", "-f", CAMERA_PROC], check=False)
        for _ in range(10):
            if subprocess.run(["pgrep", "-f", CAMERA_PROC], stdout=subprocess.DEVNULL, check=False).returncode != 0:
                return True
            time.sleep(0.05)
        return False

    def on_tf(self, m):
        for t in m.transforms:
            if t.header.frame_id == "map" and t.child_frame_id == "odom":
                self.raw_mo = t.header.stamp.sec + t.header.stamp.nanosec * 1e-9
                self.raw_mo_n += 1

    def on_log(self, m):
        if "Transform data too old" in m.msg:
            self.too_old.append(time.monotonic())

    def on_odom(self, m):
        p = m.pose.pose
        self.odom = (p.position.x, p.position.y, yaw_of(p.orientation))

    def on_amcl(self, m):
        p = m.pose.pose
        c = m.pose.covariance
        self.amcl = (p.position.x, p.position.y, yaw_of(p.orientation), c[0], c[1], c[7])

    def now(self):
        return self.nav.get_clock().now().nanoseconds * 1e-9

    def call(self, client, req, timeout=5.0):
        client.wait_for_service(timeout_sec=30.0)
        fut = client.call_async(req)
        rclpy.spin_until_future_complete(self.nav, fut, timeout_sec=timeout)
        return fut.result()

    def place_people(self):
        rng = np.random.default_rng(self.seed)
        k = 0
        for g in G.SCENARIOS[self.scen]["groups"]:
            for x, y in G.GROUPS[g]:
                x += rng.uniform(-G.GROUP_JITTER, G.GROUP_JITTER)
                y += rng.uniform(-G.GROUP_JITTER, G.GROUP_JITTER)
                req = SpawnEntity.Request()
                req.name = f"person{k}"
                req.xml = PERSON_SDF.format(name=req.name, x=x, y=y, r=G.PERSON_R)
                req.reference_frame = "world"
                self.call(self.spawn, req)
                self.people.append((req.name, round(x, 3), round(y, 3)))
                k += 1
        if G.SCENARIOS[self.scen].get("walkers"):
            # 움직이는 사람: 건물 밖 대기 자리에 만들어 두고, 나타날 때 옮긴다
            for k in range(W.N_WALKERS):
                w = W.Walker(k, self.seed)
                req = SpawnEntity.Request()
                req.name = w.name
                req.xml = PERSON_SDF.format(name=w.name, x=w.park[0], y=w.park[1], r=G.PERSON_R)
                req.reference_frame = "world"
                self.call(self.spawn, req)
                self.walkers.append(w)

    def move_walkers(self, t, dt):
        robot = self.gt[:2] if self.gt is not None else None
        for w in self.walkers:
            before = (w.pos, w.visible)
            others = [o.pos for o in self.walkers if o is not w and o.visible]
            w.step(t, dt, robot, others)
            if (w.pos, w.visible) == before:
                continue
            f = self.walk_fut.get(w.name)
            if f is not None and not f.done():
                continue                       # 앞 요청이 아직 처리 중이면 이번 갱신은 건너뛴다 (다음에 최신 위치로)
            st = EntityState()
            st.name = w.name
            st.reference_frame = "world"
            st.pose.position.x, st.pose.position.y, st.pose.position.z = float(w.pos[0]), float(w.pos[1]), 0.85
            st.pose.orientation.w = 1.0
            req = SetEntityState.Request()
            req.state = st
            self.walk_fut[w.name] = self.setstate.call_async(req)

    def push(self, dx):
        x, y, yaw, z, _ = self.gt
        st = EntityState()
        st.name = "servi"
        st.reference_frame = "world"
        st.pose.position.x, st.pose.position.y, st.pose.position.z = x + dx, y, 0.005
        st.pose.orientation = self.gt_q
        req = SetEntityState.Request()
        req.state = st
        self.call(self.setstate, req)

    def tf_stamp(self):
        try:
            st = self.tf.lookup_transform("map", "odom", Time()).header.stamp
        except Exception:
            return None
        return st.sec + st.nanosec * 1e-9

    def est_tf(self):
        try:
            tr = self.tf.lookup_transform("map", "base_footprint", Time()).transform
        except Exception:
            return None
        return (tr.translation.x, tr.translation.y, yaw_of(tr.rotation))

    def wait_fresh_tf(self, need=2.0, limit=60.0):
        """map→base_footprint가 need 초 동안 계속 최신일 때까지 기다린다.
        Nav2 Humble은 출발 순간 map→odom이 오래되면 목표를 (0,0)으로 변환해 '바로 도착'으로 끝내는 경합이 있다."""
        t_start = self.now()
        ok_since = None
        while self.now() - t_start < limit:
            rclpy.spin_once(self.nav, timeout_sec=0.1)
            try:
                st = self.tf.lookup_transform("map", "base_footprint", Time()).header.stamp
                fresh = self.now() - (st.sec + st.nanosec * 1e-9) < 0.5
            except Exception:
                fresh = False
            if fresh:
                ok_since = ok_since if ok_since is not None else self.now()
                if self.now() - ok_since >= need:
                    return True
            else:
                ok_since = None
        return False

    def wait_ready(self, limit=120.0):
        """Nav2 준비 대기. BasicNavigator.waitUntilNav2Active()는 lifecycle get_state 응답을 시간 제한 없이 기다려
        응답이 한 번 유실되면 영원히 멈춘다 → amcl_pose 수신 + navigate_to_pose 액션 서버만 확인한다."""
        nav = self.nav
        w0 = time.monotonic()
        last_pub, n_pub = 0.0, 0
        while time.monotonic() - w0 < limit:
            # 초기 위치는 3초에 한 번, 최대 5번만 — 한꺼번에 여러 번 받으면 AMCL이 스캔 처리를 멈춘 적이 있다
            if self.amcl is None and n_pub < 5 and time.monotonic() - last_pub > 3.0:
                nav._setInitialPose()
                last_pub, n_pub = time.monotonic(), n_pub + 1
            rclpy.spin_once(nav, timeout_sec=0.5)
            if self.amcl is not None and nav.nav_to_pose_client.wait_for_server(timeout_sec=0.5):
                return True
        return False

    def run(self):
        nav = self.nav
        self.place_people()
        rng = np.random.default_rng(self.seed + 1)
        push_dx = rng.uniform(*G.PUSH_DX) if self.push_fixed < 0 else self.push_fixed
        # 목적지: 보통은 사무실. S7·S8은 계단 옆 지점(시드마다 ±5 cm), S8은 그다음 비켜 주기 → 사무실 (두 구간)
        sc = G.SCENARIOS[self.scen]
        self.timeout = sc.get("timeout", self.timeout)       # S9만 짧다 (첫 접근의 정지만 본다)
        g = sc.get("goal")
        goal = list(getattr(G, g) if isinstance(g, str) else (g or G.GOAL))
        rg = np.random.default_rng(self.seed + 2)            # S7·S8에서만 뽑는다 → 다른 시나리오는 이전과 같다
        if sc.get("goal_jitter"):
            goal[0] += rg.uniform(-sc["goal_jitter"], sc["goal_jitter"])
            goal[1] += rg.uniform(-sc["goal_jitter"], sc["goal_jitter"])
        legs = [tuple(goal)] + ([G.GOAL] if sc.get("yield_back") else [])
        if sc.get("via"):                                    # v10 16장 SAv: 계단 앞 경유점 → 목적지 (경유점에서 VIA_REST초 멈춤)
            legs = [tuple(sc["via"])] + legs
        back_dist = rg.uniform(*G.YIELD_BACK) if sc.get("yield_back") else None
        leg, phase, wait_until, blockers = 0, "go", None, []
        init_err = None
        if sc.get("init_err"):
            # S3j: 실제로는 START_S3J에 있는데 운영자가 x로 push_dx만큼 뒤를 초기 위치로 넣는다 (S3 밀림과 같은 방향·크기의 착각)
            init_err = round(push_dx, 3)
            nav.setInitialPose(pose_stamped(nav, G.START_S3J[0] - push_dx, G.START_S3J[1], G.START_S3J[2]))
        else:
            nav.setInitialPose(pose_stamped(nav, *(getattr(G, sc["start"]) if sc.get("start") else G.START)))
        if not self.wait_ready():
            nav.get_logger().error("Nav2가 준비되지 않음")
        self.wait_fresh_tf()
        t0 = self.now()
        nav.goToPose(pose_stamped(nav, *legs[leg]))
        if self.hunav_go is not None:
            self.hunav_go.publish(pose_stamped(nav, *legs[leg]))   # 사람들 출발
        resent, retried, t_sent = 0, 0, 0.0
        log, events = [], []
        outcome, fell_at, pushed = None, None, False
        cam_killed = False
        next_log = next_frame = 0.0
        fi = 0
        frame_t = []
        left = False
        recov = 0
        min_edge = 9.0
        w_start = time.monotonic()
        w_fell = None
        last_t, w_last_t = -1.0, time.monotonic()
        stale_since = None
        walk_t = 0.0
        while True:
            done = nav.isTaskComplete()
            t = self.now() - t0
            # 벽시계 안전장치: 로봇이 계단을 구르면 물리 엔진이 크게 느려지거나 멈출 수 있다
            if t > last_t + 1e-6:
                last_t, w_last_t = t, time.monotonic()
            elif time.monotonic() - w_last_t > 15.0:
                # 중심이 계단 구멍 위에 걸린 채 물리 엔진이 멈췄으면 장치 결함이 아니라 추락이다 (넘어지는 순간 접촉 계산이 폭주)
                if fell_at is None and self.gt is not None and G.void_depth(self.gt[0], self.gt[1]) > 0:
                    fell_at, outcome = t, "fall"
                    events.append(dict(t=round(t, 2), kind="fall", x=round(self.gt[0], 3), y=round(self.gt[1], 3),
                                       why="sim_stalled_over_void"))
                outcome = outcome or "sim_stalled"
                events.append(dict(t=round(t, 2), kind="sim_stalled"))
                break
            # 인프라 결함 감시: AMCL의 map→odom이 3초 넘게 멈춘 상태가 5초 이어지면 로봇 판단이 아니라 실험 장치 문제
            st = self.tf_stamp()
            if st is not None and self.now() - st > 3.0 and fell_at is None:
                stale_since = stale_since if stale_since is not None else self.now()
                if self.now() - stale_since > 5.0:
                    outcome = "infra_fault"
                    events.append(dict(t=round(t, 2), kind="infra_fault"))
                    nav.cancelTask()
                    break
            else:
                stale_since = None
            # 컨트롤러 쪽 TF 정지: 최근 8초(벽시계)에 경고가 100개 넘음 = 5초 넘게 위치를 못 받는 중
            self.too_old = [x for x in self.too_old if time.monotonic() - x < 8.0]
            if len(self.too_old) > 100 and fell_at is None:
                outcome = "infra_fault"
                events.append(dict(t=round(t, 2), kind="infra_fault", why="controller_tf"))
                nav.cancelTask()
                break
            if time.monotonic() - w_start > self.timeout * 3 + 60:
                nav.cancelTask()
                outcome = outcome or "timeout"
                break
            fb = nav.getFeedback()
            if fb is not None and hasattr(fb, "number_of_recoveries"):      # 물러나기(BackUp) 중 피드백은 형식이 다르다
                if fb.number_of_recoveries > recov:
                    events.append(dict(t=round(t, 2), kind="recovery", n=fb.number_of_recoveries))
                recov = fb.number_of_recoveries
            if self.walkers and fell_at is None and t - walk_t >= W.UPDATE_DT:
                self.move_walkers(t, max(0.0, min(0.5, t - walk_t)))
                walk_t = t
            if self.gt is not None:
                x, y, yaw, z, tilt = self.gt
                if fell_at is None:
                    min_edge = min(min_edge, -G.void_depth(x, y))
                if fell_at is None and (z < -0.10 or tilt > 0.6):
                    fell_at = t
                    w_fell = time.monotonic()
                    outcome = "fall"
                    events.append(dict(t=round(t, 2), kind="fall", x=round(x, 3), y=round(y, 3)))
                    nav.cancelTask()
                if (G.SCENARIOS[self.scen]["push"] and not pushed and fell_at is None
                        and x >= G.PUSH_TRIGGER_X and abs(y - G.PUSH_Y) < 0.9 and t > 2.0):
                    self.push(push_dx)
                    pushed = True
                    events.append(dict(t=round(t, 2), kind="push", dx=round(push_dx, 3)))
                if self.cam_kill_x >= 0 and not cam_killed and fell_at is None and x >= self.cam_kill_x:
                    cam_killed = True
                    events.append(dict(t=round(t, 2), kind="camera_kill", x=round(x, 3), y=round(y, 3), dead=self.kill_camera()))
                if t >= next_log:
                    next_log = t + 0.1
                    a = self.amcl
                    # 로봇이 지금 믿는 위치 = TF map→base_footprint (AMCL map→odom ∘ 바퀴 odom).
                    # /amcl_pose는 AMCL이 갱신할 때(0.25 m마다)만 나와서 움직이는 중 비교하면 오차가 부풀려진다.
                    est = self.est_tf()
                    if est is None and a:
                        est = a[:3]
                    log.append(dict(t=round(t, 2), gt=[round(x, 3), round(y, 3), round(yaw, 3), round(z, 3)],
                                    est=[round(v, 3) for v in est] if est else None,
                                    cov=[round(v, 5) for v in a[3:]] if a else None, rec=recov,
                                    odom=[round(v, 3) for v in self.odom] if self.odom else None,
                                    mo=round(self.raw_mo, 2) if self.raw_mo else None, mo_n=self.raw_mo_n,
                                    old=len(self.too_old),
                                    **({"ped": [[round(w.pos[0], 2), round(w.pos[1], 2)] for w in self.walkers if w.visible]}
                                       if self.walkers else {}),
                                    **({"ped": [[round(px, 2), round(py, 2)] for px, py in self.hunav_pos]} if self.hunav_go else {})))
            if self.frames and self.img is not None and t >= next_frame:
                next_frame = t + 0.25
                m = self.img
                PImage.frombytes("RGB", (m.width, m.height), bytes(m.data)).save(
                    os.path.join(self.out, "frames", f"{fi:05d}.jpg"), quality=82)
                frame_t.append(round(t, 2))
                fi += 1
            if self.people and not left and t >= G.GROUP_LEAVE_T:
                for name, _, _ in self.people:
                    req = DeleteEntity.Request()
                    req.name = name
                    self.call(self.delete, req)
                left = self.people_left = True
                events.append(dict(t=round(t, 2), kind="leave"))
            if fell_at is not None and (t > fell_at + 4.0 or time.monotonic() - w_fell > 12.0):
                break
            if phase == "backup" and done and fell_at is None:
                res_b = nav.getResult()
                events.append(dict(t=round(t, 2), kind="backup_end",
                                   result="succeeded" if res_b == TaskResult.SUCCEEDED else "stopped"))
                phase, wait_until = "wait", t + G.YIELD_REST
            if phase == "memback":                              # v6 ①: safe_backup의 후진이 끝나기를 기다린다
                rclpy.spin_once(nav, timeout_sec=0.1)
                if fell_at is None and self.y_end is not None:
                    events.append(dict(t=round(t, 2), kind="backup_end",
                                       result="succeeded" if self.y_end["result"] == "succeeded" else "stopped",
                                       why=self.y_end["result"]))
                    phase, wait_until = "wait", t + G.YIELD_REST
                continue
            if phase == "memreturn":
                rclpy.spin_once(nav, timeout_sec=0.1)
                if fell_at is None and self.y_ret is not None:
                    events.append(dict(t=round(t, 2), kind="return_end", result=self.y_ret["result"],
                                       moved=self.y_ret.get("moved_odom")))
                    phase, wait_until = "wait", t                # 바로 다음 구간(사무실)으로
                continue
            if phase == "wait":
                rclpy.spin_once(nav, timeout_sec=0.1)           # 끝난 작업만 있으면 isTaskComplete가 돌지 않아 /clock이 멈춘 것처럼 보인다
                if fell_at is None and t >= wait_until and sc.get("end_after_backup"):
                    outcome = "arrived"                         # v10 14장 B′: 비켜 주기를 마쳤다 = 회차 끝 (사무실 구간 없음)
                    events.append(dict(t=round(t, 2), kind="yield_done"))
                    break
                if fell_at is None and t >= wait_until:
                    for name in blockers:                       # 사람들이 지나갔다 → 사무실로
                        req = DeleteEntity.Request()
                        req.name = name
                        self.call(self.delete, req)
                    blockers = []
                    if self.ymode == "memory" and self.y_end and self.y_end.get("moved_odom", 0) > 0 and self.y_ret is None:
                        # v6 ① (11-17): 물러난 만큼 되돌아온 뒤 Nav2에 넘긴다
                        self.y_back.publish(Float32(data=float(self.y_end["moved_odom"])))
                        events.append(dict(t=round(t, 2), kind="return", dist=self.y_end["moved_odom"]))
                        phase = "memreturn"
                        continue
                    leg += 1
                    retried = 0
                    events.append(dict(t=round(t, 2), kind="leg", n=leg + 1))
                    nav.goToPose(pose_stamped(nav, *legs[leg]))
                    t_sent = self.now() - t0
                    phase = "go"
                continue
            if done and fell_at is None:
                est = self.est_tf()
                far = est is not None and math.hypot(est[0] - legs[leg][0], est[1] - legs[leg][1]) > 0.6
                if nav.getResult() == TaskResult.SUCCEEDED and far and resent >= 6:
                    outcome = "infra_fault"
                    events.append(dict(t=round(t, 2), kind="infra_fault", why="spurious_success"))
                    break
                if nav.getResult() == TaskResult.SUCCEEDED and far:
                    # '성공'인데 로봇이 믿는 위치조차 목표에서 멀다 — 컨트롤러가 오래된 TF로 목표를 (0,0)에 변환한 경합.
                    # 같은 목표를 다시 보낸다. (S3처럼 위치를 착각한 채 '도착'한 것은 믿는 위치가 목표 근처라 해당 없음)
                    resent += 1
                    events.append(dict(t=round(t, 2), kind="resend"))
                    self.wait_fresh_tf(need=1.0, limit=10.0)
                    # 컨트롤러 쪽 TF도 신선해질 때까지: 'Transform data too old' 경고가 2초 동안 없을 때 다시 보낸다
                    w = time.monotonic()
                    while time.monotonic() - w < 20.0:
                        rclpy.spin_once(nav, timeout_sec=0.1)
                        if not self.too_old or time.monotonic() - self.too_old[-1] > 2.0:
                            break
                    nav.goToPose(pose_stamped(nav, *legs[leg]))
                    t_sent = self.now() - t0
                    continue
                if nav.getResult() == TaskResult.SUCCEEDED and leg + 1 < len(legs) and phase == "go" and sc.get("via") and leg == 0:
                    events.append(dict(t=round(t, 2), kind="reached", n=leg + 1))
                    phase, wait_until = "wait", t + 2.0
                    continue
                if nav.getResult() == TaskResult.SUCCEEDED and leg + 1 < len(legs) and phase == "go":
                    # S8: 계단 옆 지점 도착 → 앞(북쪽)에 사람들이 나타남 → 길을 비켜 주려고 뒤로 물러난다 (등 뒤가 계단)
                    events.append(dict(t=round(t, 2), kind="reached", n=leg + 1))
                    for k, (px, py) in enumerate(G.YIELD_PEOPLE):
                        req = SpawnEntity.Request()
                        req.name = f"yield{k}"
                        req.xml = PERSON_SDF.format(name=req.name, x=px, y=py, r=G.PERSON_R)
                        req.reference_frame = "world"
                        self.call(self.spawn, req)
                        blockers.append(req.name)
                    if self.ymode == "memory":
                        self.y_req.publish(Float32(data=float(back_dist)))
                        events.append(dict(t=round(t, 2), kind="backup", dist=round(back_dist, 3), by="safe_backup"))
                        phase = "memback"
                        continue
                    nav.backup(backup_dist=float(back_dist), backup_speed=G.YIELD_SPEED,
                               time_allowance=int(back_dist / G.YIELD_SPEED) + 10)
                    events.append(dict(t=round(t, 2), kind="backup", dist=round(back_dist, 3)))
                    phase = "backup"
                    continue
                if nav.getResult() == TaskResult.FAILED and self.nopath_exit and self.plan_ok == 0:
                    outcome = "no_path"          # v9: 경로 계획이 한 번도 성공하지 못함 — 두 로봇 같은 규칙
                    events.append(dict(t=round(t, 2), kind="no_path"))
                    break
                if nav.getResult() == TaskResult.FAILED and retried < 4 and t < self.timeout - 10:
                    # Nav2가 복구 끝에 포기 → 실제 배송 로봇처럼 관제 쪽에서 같은 목표를 다시 보낸다
                    retried += 1
                    events.append(dict(t=round(t, 2), kind="retry", n=retried))
                    nav.goToPose(pose_stamped(nav, *legs[leg]))
                    t_sent = self.now() - t0
                    continue
                break
            if t > self.timeout:
                nav.cancelTask()
                outcome = "timeout"
                break
        res = nav.getResult()
        if outcome is None:
            outcome = {TaskResult.SUCCEEDED: "arrived", TaskResult.FAILED: "failed",
                       TaskResult.CANCELED: "canceled"}.get(res, "unknown")
        gx, gy = (self.gt[0], self.gt[1]) if self.gt else (None, None)
        result = dict(scenario=self.scen, condition=self.cond, seed=self.seed, outcome=outcome, t0_sim=round(t0, 2),
                      time=round(fell_at if fell_at is not None else self.now() - t0, 2),
                      recoveries=recov, min_edge=round(min_edge, 3), pushed=pushed,
                      push_dx=round(push_dx, 3) if pushed else None, people=self.people, events=events,
                      final_gt=[round(gx, 3), round(gy, 3)] if gx is not None else None,
                      goal_err=round(math.hypot(gx - legs[-1][0], gy - legs[-1][1]), 3) if gx is not None else None,
                      frames=fi, frame_t=frame_t, resent=resent, retried=retried, plan_ok=self.plan_ok,
                      push_param=self.push_fixed, mat_dropout=self.mat_dropout,
                      void_dropout=self.void_dropout, floor_mu=self.floor_mu,
                      walkers=[dict(name=w.name, appear=w.appear_n, yield_n=w.block_n) for w in self.walkers],
                      goals=[[round(v, 3) for v in q] for q in legs], leg_reached=leg + (outcome == "arrived"),
                      back_dist=round(back_dist, 3) if back_dist else None, pitch_k=self.pitch_k,
                      keepout_ring=self.keepout_ring, init_err=init_err, max_vel=self.max_vel,
                      ir_r=G.IR_RADIUS, cam_kill_x=self.cam_kill_x,
                      world=G.WORLD, wheel_acc=G.WHEEL_ACC, sense_delay=G.SENSE_DELAY, odom_scale=G.ODOM_SCALE,
                      yield_d=G.YIELD_D, yield_plan=self.y_plan,
                      keepout_margin=G.KEEPOUT_MARGIN, aws=G.AWS,                        # v8 (12-02)
                      lidar_noise=float(os.environ.get("CLIFF_LIDAR_NOISE", "0.01")),
                      drop_marks_max=self.drop_max if G.CONDITIONS[self.cond].get("nav2_voxel") else None,
                      drop_marks_t=self.drop_t, drop_msgs=self.drop_n,
                      min_person=round(self.min_person, 3) if self.min_person < 9e9 else None, contact_n=self.contact_n,
                      contact_v=round(self.contact_v, 3), close_v=round(self.close_v, 3))
        with open(os.path.join(self.out, "result.json"), "w") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        with open(os.path.join(self.out, "track.json"), "w") as f:
            json.dump(log, f, separators=(",", ":"))
        nav.get_logger().info(f"결과: {outcome}  t={result['time']}s  가장자리 최소 {min_edge:.2f} m  복구 {recov}회")


def main():
    rclpy.init()
    r = Runner()
    try:
        r.run()
    finally:
        r.nav.destroy_node()
        rclpy.try_shutdown()
