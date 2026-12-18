"""발표 영상용 고속 녹화 (12-07, 본 시험 코드와 무관 — 고정 파일을 건드리지 않는다)

회차가 도는 동안 같은 자리 · 같은 화각의 위 카메라를 하나 더 띄워(20 Hz, 원래는 4 Hz) 프레임을 시뮬레이션 시각 이름으로 저장한다.
    python3 tools/hf_capture.py <저장 폴더>      (env.sh와 회차와 같은 CLIFF_* 환경에서, 회차 시작 직전에 띄우고 끝나면 끈다)
정적 모델(충돌 없음, 카메라만)이라 로봇 · 사람의 물리에는 끼어들지 않는다. 렌더링이 늘어 실시간 배율은 조금 낮아질 수 있다.
"""
import math
import os
import sys

import rclpy
from gazebo_msgs.srv import SpawnEntity
from PIL import Image as PImage
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image

from cliff_demo import geometry as G
from cliff_demo.make_world import overhead_camera

HZ = 20


CROP = (240, 190, 700, 570)   # 원래 위 카메라(720×600) 화면에서 영상에 쓰는 계단 주변 — 이 부분만 같은 화소 크기로 찍는다


def camera_sdf():
    """원래 위 카메라와 같은 높이 · 같은 화소 크기로, CROP 영역만 찍는 카메라 (데이터량 ↓ — 1.3 MB × 20 Hz는 DDS에서 조각 손실로 끊겼다)."""
    o = G.OVERHEAD
    f = (o["w"] / 2) / math.tan(o["hfov"] / 2)                 # 원래 카메라 초점거리 [px]
    x0, y0, x1, y1 = CROP
    w, h = x1 - x0, y1 - y0
    du, dv = (x0 + x1) / 2 - o["w"] / 2, (y0 + y1) / 2 - o["h"] / 2
    cx, cy = o["x"] + du * o["z"] / f, o["y"] - dv * o["z"] / f   # 화면 오른쪽 = +x, 아래 = −y
    m = overhead_camera()
    m = m.replace(f"<pose>{o['x']} {o['y']} {o['z']} ", f"<pose>{cx:.4f} {cy:.4f} {o['z']} ")
    m = m.replace(f"<horizontal_fov>{o['hfov']}</horizontal_fov>", f"<horizontal_fov>{2 * math.atan((w / 2) / f):.6f}</horizontal_fov>")
    m = m.replace(f"<width>{o['w']}</width><height>{o['h']}</height>", f"<width>{w}</width><height>{h}</height>")
    m = m.replace('name="overhead_cam"', 'name="overhead_hf"').replace("<update_rate>4</update_rate>", f"<update_rate>{HZ}</update_rate>")
    m = m.replace("<namespace>/overhead</namespace>", "<namespace>/overhead_hf</namespace>")
    m = m.replace("<camera_name>overhead</camera_name>", "<camera_name>overhead_hf</camera_name>")
    m = m.replace('plugin name="overhead_cam"', 'plugin name="overhead_hf_cam"')
    assert all(s in m for s in (f"<update_rate>{HZ}</update_rate>", "/overhead_hf", f"<width>{w}</width>", f"<pose>{cx:.4f}"))
    return f'<?xml version="1.0"?><sdf version="1.6">{m}</sdf>'


class Rec(Node):
    def __init__(self, out):
        super().__init__("hf_capture", parameter_overrides=[Parameter("use_sim_time", Parameter.Type.BOOL, True)])
        self.out = out
        os.makedirs(out, exist_ok=True)
        self.n = 0
        self.cli = self.create_client(SpawnEntity, "/spawn_entity")
        self.create_subscription(Image, "/overhead_hf/overhead_hf/image_raw", self.on_img,
                                 QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE))   # 손실 허용이면 조각 하나만 빠져도 그 장을 버린다

    def spawn(self):
        while rclpy.ok() and not self.cli.wait_for_service(timeout_sec=1.0):
            pass
        req = SpawnEntity.Request()
        req.name, req.xml = "overhead_hf", camera_sdf()
        fut = self.cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=30)
        r = fut.result()
        self.get_logger().info(f"spawn: {r.success if r else None} {r.status_message if r else ''}")

    def on_img(self, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        PImage.frombytes("RGB", (m.width, m.height), bytes(m.data)).save(os.path.join(self.out, f"{self.n:05d}_{t:09.3f}.jpg"), quality=85)
        self.n += 1


def main():
    rclpy.init()
    n = Rec(sys.argv[1])
    try:
        n.spawn()
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        print(f"frames {n.n}", flush=True)
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
