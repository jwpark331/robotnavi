"""한 회차: Gazebo + Nav2(AMCL 위치추정 + 주행) + 조건별 costmap filter + 시나리오 실행기.

    ros2 launch cliff_demo demo.launch.py scenario:=S2 condition:=P1 seed:=1 out_dir:=/tmp/run gui:=false

조건 (geometry.CONDITIONS):
  P0  SLAM 지도만                       — filter 없음
  P1  + Keepout                         — keepout_filter (운영자가 그린 마스크)
  P2  + 깊이카메라 단일 프레임          — keepout_filter + cliff_filter(cliff_detector mode=frame)
  P3  + 깊이카메라 베이즈 필터 (제안)   — keepout_filter + cliff_filter(cliff_detector mode=bayes)
"""
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, OpaqueFunction,
                            RegisterEventHandler)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

from cliff_demo import geometry as G


class NoAlias(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


# 12-04 사용자 "사람이 제자리에서만 돈다": ① 사람마다 붙인 충돌 원기둥(person*_body)을 다른 사람이 장애물로 또 피해 사람끼리 두 번 밀어냈다 → 무시 목록에 넣는다
# (사람끼리는 HuNav 소셜 포스가 이미 피한다). ② 갱신 100 Hz면 플러그인이 매 스텝 행동 노드 응답을 기다려 시뮬이 끊긴다 → 20 Hz.
HUNAV_IGNORE = "ground_plane lower_floor city_hall overhead_cam"   # 건물(벽 · 바닥이 모델 하나)과 아래층은 사람의 장애물 계산에서 뺀다 (모델 전체 상자로 계산해 발밑이 장애물이 된다)


def make_hunav_world(base, out, seed):
    """v10 H3 (12-04): 회차용 HuNav 사람 월드. hunav_people의 사람 설정 → hunav_loader + 월드 생성기(진짜 HuNav 도구)로
    out/hunav/generatedWorld.world를 만든다 (사람 actor + HuNav 플러그인 + 사람마다 보이지 않는 충돌 원기둥 *_body)."""
    import signal
    import subprocess
    import time
    from cliff_demo import hunav_people
    d = os.path.join(out, "hunav")
    os.makedirs(d, exist_ok=True)
    # 같은 이름(hunav_loader)의 노드가 남아 있으면 생성기가 옛 설정을 섞어 읽는다 (12-04 스모크) → 시작 전에 끈다
    subprocess.run(["pkill", "-f", "hunav_ws/install/hunav_agent_manager/lib/hunav_agent_manager/hunav_loader"], check=False)
    subprocess.run(["pkill", "-f", "hunav_ws/install/hunav_gazebo_wrapper/lib/hunav_gazebo_wrapper/hunav_gazebo_world_generator"], check=False)
    time.sleep(0.5)
    # 계단 구멍 표시 (12-04 스모크: HuNav는 구멍을 모르고 사람이 구멍 위를 걸었다). 충돌만 있고 모양(visual)이 없는 얇은 판을
    # 구멍 바닥 깊이(z −1.97 m, 아래층 바닥 바로 위)에 둔다 → 라이다(높이 0.26 m 수평) · 깊이 카메라(모양만 봄) · IR(0.07 m)에는 안 잡히고,
    # HuNav는 모델 상자에서 가장 가까운 점의 x, y를 장애물로 쓰므로 사람만 이 자리를 피한다
    w = open(base).read()
    pads = "".join(
        f'<model name="hunav_void_{k}"><static>true</static><pose>{(x0 + x1) / 2:.3f} {(y0 + y1) / 2:.3f} -1.97 0 0 0</pose>'
        f'<link name="l"><collision name="c"><geometry><box><size>{x1 - x0:.3f} {y1 - y0:.3f} 0.02</size></box></geometry></collision></link></model>\n'
        for k, (x0, y0, x1, y1, _) in G.VOIDS.items())
    # 벽 표시 (12-04 사용자 "사람이 벽을 뚫고 들어간다"): 건물 벽 · 바닥이 모델 하나(city_hall)라 HuNav가 그 모델을 큰 상자 하나로 보고 벽을 못 본다
    # (그래서 무시 목록에 넣었다). 벽 링크마다 같은 자리 · 크기의 충돌 전용 판을 따로 모델로 만들어 구멍 표시와 같은 깊이에 둔다 → HuNav만 벽을 피한다.
    # 벽은 모두 축 방향이다 (yaw 0 · ±90° · 180°).
    import re
    for i, (pose, size) in enumerate(re.findall(r'<link name="wall\d+"><pose>([^<]*)</pose><collision name="c"><geometry><box><size>([^<]*)</size>', w)):
        x, y, _, _, _, yaw = (float(v) for v in pose.split())
        lx, ly, _ = (float(v) for v in size.split())
        if abs(abs(yaw) - 1.5708) < 0.01:
            lx, ly = ly, lx
        pads += (f'<model name="hunav_wall_{i}"><static>true</static><pose>{x:.3f} {y:.3f} -1.97 0 0 0</pose>'
                 f'<link name="l"><collision name="c"><geometry><box><size>{lx:.3f} {ly:.3f} 0.02</size></box></geometry></collision></link></model>\n')
    # 방 안 표시 (12-04 스모크: 사람이 탕비실 문틈으로 밀려 들어가 방 안에 갇혔다 — 문틈은 벽이 아니라 HuNav가 못 막는다).
    # 사람은 복도 · 통로 · 가지 복도만 걸으므로(hunav_people 구역) 방마다 안쪽 전체를 같은 깊이의 충돌 전용 판으로 표시한다 (벽에서 0.1 m 안으로)
    from cliff_demo import make_world_aws as WA
    rooms = dict(WA.ROOMS)
    if G.WORLD == 1:
        rooms["사무실"] = (3.6, 7.2, 6.6, 10.0)   # 월드 1 ROOMS 목록에 빠진 방 (문 D1 = (6.6, 8.0))
    for i, (x0, y0, x1, y1) in enumerate(rooms.values()):
        x0, y0, x1, y1 = x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1
        pads += (f'<model name="hunav_room_{i}"><static>true</static><pose>{(x0 + x1) / 2:.3f} {(y0 + y1) / 2:.3f} -1.97 0 0 0</pose>'
                 f'<link name="l"><collision name="c"><geometry><box><size>{x1 - x0:.3f} {y1 - y0:.3f} 0.02</size></box></geometry></collision></link></model>\n')
    with open(os.path.join(d, "base.world"), "w") as f:
        f.write(w.replace("</world>", pads + "</world>"))
    with open(os.path.join(d, "agents.yaml"), "w") as f:
        f.write(hunav_people.yaml_text(seed))
    gen = os.path.join(d, "generatedWorld.world")
    log = open(os.path.join(d, "hunav_gen.log"), "w")
    loader = subprocess.Popen(["ros2", "run", "hunav_agent_manager", "hunav_loader", "--ros-args", "--params-file",
                               os.path.join(d, "agents.yaml")], stdout=log, stderr=log, start_new_session=True)
    time.sleep(2.0)
    wg = subprocess.Popen(["ros2", "run", "hunav_gazebo_wrapper", "hunav_gazebo_world_generator", "--ros-args",
                           "-p", f"base_world:={os.path.join(d, 'base.world')}", "-p", "use_gazebo_obs:=true",
                           "-p", "use_collision:=true", "-p", "update_rate:=20.0", "-p", "robot_name:=servi",
                           "-p", "global_frame_to_publish:=map", "-p", "use_navgoal_to_start:=true",
                           "-p", "navgoal_topic:=/hunav_go", "-p", f"ignore_models:={HUNAV_IGNORE} " + " ".join(f"person{k}_body" for k in range(6))],
                          stdout=log, stderr=log, start_new_session=True)
    t0 = time.time()
    while not os.path.exists(gen) and time.time() - t0 < 30:
        time.sleep(0.5)
    time.sleep(0.5)
    # 생성기는 회차 내내 켜 둔다: HuNav 플러그인이 시작할 때 생성기의 /get_agents 서비스로 사람 목록을 받는다
    # (12-04 스모크: 생성 직후 껐더니 플러그인이 이 서비스를 기다리며 Gazebo 전체가 멈췄다). 회차 뒤 tools/kill_sim.sh가 끈다
    if not os.path.exists(gen):
        for p in (wg, loader):
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        raise RuntimeError("HuNav 월드를 못 만들었다: " + os.path.join(d, "hunav_gen.log"))
    return gen


def setup(context):
    pkg = get_package_share_directory("cliff_demo")
    bringup = get_package_share_directory("nav2_bringup")
    a = {k: context.launch_configurations[k]
         for k in ("scenario", "condition", "seed", "out_dir", "gui", "timeout", "push_dx", "mat_dropout", "void_dropout", "floor_mu", "pitch_k",
                   "keepout_ring", "max_vel", "cam_kill_x")}
    scen, cond = G.SCENARIOS[a["scenario"]], G.CONDITIONS[a["condition"]]
    start = getattr(G, scen["start"]) if scen.get("start") else G.START   # S9만 시작 위치가 다르다 (v4)
    out = a["out_dir"]
    os.makedirs(out, exist_ok=True)

    p = yaml.safe_load(open(os.path.join(pkg, "params", "nav2.yaml")))
    max_vel = float(a["max_vel"])
    if max_vel > 0:                                     # v3 속도 시험: 최고 속도 세 값만 바꾼다 (가감속 한계 · 비용지도 · 카메라 상수는 그대로)
        fp = p["controller_server"]["ros__parameters"]["FollowPath"]
        fp["max_vel_x"] = fp["max_speed_xy"] = max_vel
        p["velocity_smoother"]["ros__parameters"]["max_velocity"][0] = max_vel
    if G.WHEEL_ACC < 3.0:                               # v5 B 제동 민감도: 바퀴가 낼 수 없는 가감속을 Nav2가 계획하지 않게 같은 값으로 낮춘다
        fp = p["controller_server"]["ros__parameters"]["FollowPath"]
        sm = p["velocity_smoother"]["ros__parameters"]
        fp["acc_lim_x"] = sm["max_accel"][0] = min(fp["acc_lim_x"], G.WHEEL_ACC)
        fp["decel_lim_x"] = sm["max_decel"][0] = max(fp["decel_lim_x"], -G.WHEEL_ACC)
    cliff_mask = cond["cliff"] not in (None, "points")      # v6 ⑤(points)는 cliff_detector가 마스크 대신 점군만 낸다
    filters = (["keepout_filter"] if cond["keepout"] else []) + (["cliff_filter"] if cliff_mask else [])
    for cm in ("local_costmap", "global_costmap"):
        if filters:                       # rcl 파라미터 파서는 빈 리스트를 못 읽는다
            p[cm][cm]["ros__parameters"]["filters"] = list(filters)
        if cond.get("nav2_voxel"):
            # v6 ⑤ (11/16, 판정 기준 v6 2-2): Nav2 VoxelLayer 하나를 두 비용지도에 더한다. 바꾸는 값은 높이 범위뿐이고 나머지는 Nav2 기본값.
            # 관측 높이 −3.0 ~ −0.08 m: 우리 감지기의 '바닥 없음' 기준(바닥보다 8 cm 넘게 아래)과 같다.
            # 격자 −3.0 ~ +1.0 m (0.25 m × 16칸): 구멍 안의 점과 카메라(높이 0.66 m)를 함께 덮어야 광선 지우기가 동작한다.
            r = p[cm][cm]["ros__parameters"]
            r["plugins"] = [x for x in r["plugins"] if x != "inflation_layer"] + ["drop_layer", "inflation_layer"]
            r["drop_layer"] = {
                "plugin": "nav2_costmap_2d::VoxelLayer", "enabled": True,
                "origin_z": -3.0, "z_resolution": 0.25, "z_voxels": 16,
                "observation_sources": "depth",
                "depth": {"topic": "/cliff_points", "data_type": "PointCloud2",
                          "min_obstacle_height": -3.0, "max_obstacle_height": -0.08,
                          "marking": True, "clearing": True},
            }
            if cm == "global_costmap":
                # 기록용 (v6 사전 시험 뒤 11-17): 평가 노드가 VoxelLayer가 찍은 칸만 세려고 복셀 격자를 내보낸다. 로봇 동작에는 영향이 없다
                r["drop_layer"]["publish_voxel_map"] = True
        # 12-03 결정 B로 잠깐 필터만 썼다가, v9(12-03 사용자): 현장 방식(Nav2 권장 · MiR)은 몸 기준이라 다시 벽처럼이 기본.
        # CLIFF_KEEPOUT_WALL=0이면 필터만 (v8_h3_check 재현용).
        if os.environ.get("CLIFF_KEEPOUT_WALL", "1") == "1" and G.AWS and cond["keepout"] and cm == "global_costmap":   # 로컬(odom 이동 창)에 넣으면 경로 점이 모두 막혀 컨트롤러가 멈췄다 (12-02 스모크) → 전역만
            # v8 (12-02 사용자 결정): 금지구역을 벽처럼 다룬다. Nav2 KeepoutFilter는 부풀림(inflation) 뒤에 칠해져 로봇 크기를 안 보므로,
            # 첫 본 실험에서 여유 폭 0.50 m의 0.90 m 통로에 ① · ② 모두 끼어 갇혔다. 같은 마스크(/keepout_filter_mask, 값 100 = 금지)를
            # 부풀림 앞의 StaticLayer로도 넣어 경로 계획 · 컨트롤러가 벽과 같이 로봇 반지름 0.25 m · 비용 0.55 m를 적용하게 한다.
            # 비용 띠(15–90)는 trinary(기본, 100 이상만 금지)라 이 층에서는 빈칸이고, 지금처럼 keepout_filter가 칠한다.
            # use_maximum은 층이 아니라 비용지도 전체 파라미터다 (층에 넣었더니 무시되어 금지구역 층이 지도의 벽을 빈칸으로 덮어썼다 — 12-02 스모크).
            # 비용지도는 갱신마다 '모름'에서 다시 칠하므로 static_layer는 덮어쓰기와 결과가 같다.
            r = p[cm][cm]["ros__parameters"]
            r["plugins"] = [x for x in r["plugins"] if x != "inflation_layer"] + ["keepout_layer", "inflation_layer"]
            r["keepout_layer"] = {"plugin": "nav2_costmap_2d::StaticLayer", "map_topic": "/keepout_filter_mask",
                                  "map_subscribe_transient_local": True, "subscribe_to_updates": False}
            r["use_maximum"] = True
    ring = bool(cond.get("keepout_ring")) or a["keepout_ring"].lower() == "true"   # v2는 모든 방식이 띠 keepout
    mask = G.MASK_PREFIX + "keepout_" + "".join(scen["keepout"]) + ("_ring" if ring else "")
    p["filter_mask_server"]["ros__parameters"]["yaml_filename"] = os.path.join(pkg, "maps", mask + ".yaml")
    if cond.get("relax"):       # v10 16장 ②r: 원본 금지구역은 다른 토픽으로 내고, keepout_relax가 푼 마스크를 /keepout_filter_mask로 낸다
        p["filter_mask_server"]["ros__parameters"]["topic_name"] = "/keepout_mask_raw"
    p["amcl"]["ros__parameters"]["initial_pose"].update(x=start[0], y=start[1], yaw=start[2])   # 월드 2 (월드 1은 같은 값)
    params = os.path.join(out, "nav2_params.yaml")
    with open(params, "w") as f:
        yaml.dump(p, f, Dumper=NoAlias, allow_unicode=True, sort_keys=False)   # rcl 파서는 YAML 별칭(&id)을 못 읽는다

    world = os.path.join(pkg, "worlds", G.WORLD_FILE)
    mu = float(a["floor_mu"])
    if mu < 1.0 or os.environ.get("CLIFF_W2_MAT"):      # 젖은 바닥: 계단 A 앞 모퉁이만 마찰을 낮춘 월드를 이 회차용으로 만든다 (H8 탐색: 옮긴 매트도 회차용 월드로)
        from cliff_demo.make_world import world as make_world
        world = os.path.join(out, "world.sdf")
        with open(world, "w") as f:
            f.write(make_world(mu if mu < 1.0 else None))

    hunav = bool(scen.get("hunav"))
    if hunav:
        world = make_hunav_world(world, out, int(a["seed"]))

    nav_args = {"use_sim_time": "true", "params_file": params, "autostart": "true", "use_composition": "False"}
    acts = [
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(pkg, "launch", "sim.launch.py")),
                                 launch_arguments={"gui": a["gui"], "world": world, "ir": "true" if cond.get("ir") else "false",
                                                   "ir_plus": "true" if cond.get("plus") else "false",
                                                   "ir_rear": "true" if cond.get("ir_rear") else "false",
                                                   **({"spawn_x": str(G.START_S3J[0]), "spawn_y": str(G.START_S3J[1]),
                                                       "spawn_yaw": str(G.START_S3J[2])} if scen.get("init_err") else {}),
                                                   **({"spawn_x": str(start[0]), "spawn_y": str(start[1]),
                                                       "spawn_yaw": str(start[2])} if scen.get("start") else {}),
                                                   "mat_dropout": a["mat_dropout"], "seed": a["seed"],
                                                   "ir_log": os.path.join(out, "ir.jsonl") if cond.get("ir") else ""}.items()),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(bringup, "launch", "localization_launch.py")),
                                 launch_arguments={**nav_args, "map": os.path.join(pkg, "maps", G.MAP_NAME + ".yaml")}.items()),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(bringup, "launch", "navigation_launch.py")),
                                 launch_arguments=nav_args.items()),
    ]
    managed = []
    if cond["keepout"]:
        acts += [Node(package="nav2_map_server", executable="map_server", name="filter_mask_server", output="log",
                      parameters=[params]),
                 Node(package="nav2_map_server", executable="costmap_filter_info_server",
                      name="costmap_filter_info_server", output="log", parameters=[params])]
        managed += ["filter_mask_server", "costmap_filter_info_server"]
    if cliff_mask:
        acts += [Node(package="nav2_map_server", executable="costmap_filter_info_server",
                      name="cliff_filter_info_server", output="log", parameters=[params])]
        managed += ["cliff_filter_info_server"]
    if cond.get("yield_mode") == "memory":
        # v6 ① (11/16): 후진 요청을 받아 기억 마스크 · 바퀴 odom만으로 갈 수 있는 거리를 정하고 물러난다. 참값을 구독하지 않는다.
        acts.append(Node(package="cliff_demo", executable="safe_backup", output="log",
                         parameters=[{"use_sim_time": True, "log_path": os.path.join(out, "safe_backup.jsonl")}]))
    if cond.get("relax"):
        acts += [Node(package="cliff_demo", executable="keepout_relax", output="log",
                      parameters=[{"use_sim_time": True, "log_path": os.path.join(out, "relax.jsonl")}])]
    if cond["cliff"]:
        acts += [Node(package="cliff_demo", executable="cliff_detector", output="log",
                      parameters=[{"publish_floor": bool(cond.get("relax")), "use_sim_time": True, "mode": cond["cliff"], "frame": cond["frame"], "artifacts": True,
                                   "seed": int(a["seed"]), "mat_dropout": float(a["mat_dropout"]),
                                   "void_dropout": float(a["void_dropout"]), "caution_cost": int(cond.get("caution", 0)),
                                   "pitch_k_deg": float(a["pitch_k"]), "sense_delay": G.SENSE_DELAY,
                                   **({"memory": cond["memory"]} if "memory" in cond else {}),
                                   **({"nan_neutral": True} if cond.get("nan_neutral") else {}),
                                   **({"nan_neutral": True, "view_gate": True, "ground_plane": True, "sigma_phi_deg": 1.0,
                                       "three_state": True, "ir_memory": True} if cond.get("plus") else {}),
                                   # v4: P3+의 속도 상한도 최고 속도를 따른다 (안 넘기면 VMAX를 줘도 v_nav 기본 0.45에 막힌다)
                                   **({"v_nav": max_vel} if cond.get("plus") and max_vel > 0 else {}),
                                   "log_path": os.path.join(out, "cliff.jsonl")}])]
    if managed:
        acts.append(Node(package="nav2_lifecycle_manager", executable="lifecycle_manager",
                         name="lifecycle_manager_filters", output="log",
                         parameters=[{"use_sim_time": True, "autostart": True, "node_names": managed}]))
    if hunav:
        # HuNav 사람 행동 계산 (소셜 포스 · REGULAR). 플러그인(gzserver 안)이 이 노드에 사람 상태를 묻고 받은 대로 사람을 옮긴다
        acts.append(Node(package="hunav_agent_manager", executable="hunav_agent_manager", name="hunav_agent_manager",
                         output="log", parameters=[{"use_sim_time": True}]))
    runner = Node(package="cliff_demo", executable="scenario", output="screen",
                  parameters=[{"use_sim_time": True, "scenario": a["scenario"], "condition": a["condition"],
                               "seed": int(a["seed"]), "out_dir": out, "timeout": float(a["timeout"]),
                               "push_dx": float(a["push_dx"]), "mat_dropout": float(a["mat_dropout"]),
                               "void_dropout": float(a["void_dropout"]), "floor_mu": float(a["floor_mu"]),
                               "pitch_k": float(a["pitch_k"]), "keepout_ring": ring, "max_vel": max_vel,
                               "cam_kill_x": float(a["cam_kill_x"])}])
    acts += [runner, RegisterEventHandler(OnProcessExit(target_action=runner, on_exit=[EmitEvent(event=Shutdown())]))]
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value="S1"),
        DeclareLaunchArgument("condition", default_value="P0"),
        DeclareLaunchArgument("seed", default_value="1"),
        DeclareLaunchArgument("out_dir", default_value="/tmp/cliff_run"),
        DeclareLaunchArgument("gui", default_value="false"),
        DeclareLaunchArgument("timeout", default_value="150"),
        DeclareLaunchArgument("push_dx", default_value="-1", description="S3 밀림 거리 고정 [m] (음수면 시드로 0.8–1.0)"),
        DeclareLaunchArgument("mat_dropout", default_value=str(G.MAT_DROPOUT), description="검은 매트 결측률"),
        DeclareLaunchArgument("pitch_k", default_value="0.0", description="실험: 가감속 연동 기울기 오차 [deg/(m/s²)] (0 = 끔)"),
        DeclareLaunchArgument("floor_mu", default_value=str(G.FLOOR_MU), description="젖은 바닥: 계단 A 앞 모퉁이 마찰계수 (1 = 기본 월드)"),
        DeclareLaunchArgument("keepout_ring", default_value="false", description="v2: 모든 방식의 운영자 keepout을 비용 띠 마스크로"),
        DeclareLaunchArgument("void_dropout", default_value=str(G.VOID_DROPOUT), description="검은 계단: 계단 구멍 광선 결측률"),
        DeclareLaunchArgument("max_vel", default_value="0", description="v3: 최고 속도 [m/s] (0 = nav2.yaml 그대로)"),
        DeclareLaunchArgument("cam_kill_x", default_value="-1", description="v4 D: 참값 x가 이 값 이상이 되면 cliff_detector 종료 (음수 = 끔)"),
        OpaqueFunction(function=setup),
    ])
