"""v10 16장 (12-05): ②r — 운영자가 그린 금지구역에서 "카메라가 확인한 바닥" 칸만 푼다.

입력: /keepout_mask_raw (map_server가 낸 원본 금지구역, map) · /cliff_floor_conf (cliff_detector, odom, 100 = 확인한 바닥)
출력: /keepout_filter_mask (Nav2 금지구역 필터 · 전역 비용지도 keepout_layer가 받는 토픽) — 원본에서 확인한 바닥 칸만 0으로.
카메라가 안 본 칸은 절대 풀지 않는다. 푼 칸 수 · 칸 번호를 log_path(relax.jsonl)에 바뀔 때마다 남긴다.
map→odom은 AMCL이 낸 TF를 쓴다 (로봇이 믿는 자리 기준 — 금지구역도 그렇게 쓰인다).
"""
import json
import math

import numpy as np
import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener


class KeepoutRelax(Node):
    def __init__(self):
        super().__init__("keepout_relax")
        self.log_path = self.declare_parameter("log_path", "").value
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
        self.pub = self.create_publisher(OccupancyGrid, "/keepout_filter_mask", qos)
        self.create_subscription(OccupancyGrid, "/keepout_mask_raw", self.on_raw, qos)
        self.create_subscription(OccupancyGrid, "/cliff_floor_conf", self.on_floor, qos)
        self.tf = Buffer(cache_time=Duration(seconds=10))
        self.tfl = TransformListener(self.tf, self)
        self.raw = None
        self.floor = None
        self.opened = np.zeros(0, np.int64)
        self.log = open(self.log_path, "a") if self.log_path else None
        self.create_timer(0.5, self.update)

    def on_raw(self, m):
        self.raw = m
        a = np.array(m.data, np.int16).reshape(m.info.height, m.info.width)
        self.raw_arr = a
        w, h, r = m.info.width, m.info.height, m.info.resolution
        ox, oy = m.info.origin.position.x, m.info.origin.position.y
        jj, ii = np.meshgrid(np.arange(w), np.arange(h))
        self.mx = ox + (jj + 0.5) * r
        self.my = oy + (ii + 0.5) * r
        self.blocked = a > 0
        self.pub.publish(m)                                   # 처음엔 원본 그대로
        self.get_logger().info(f"원본 금지구역 받음 {w}x{h}, 막힌 칸 {int(self.blocked.sum())}")

    def on_floor(self, m):
        self.floor = m

    def update(self):
        if self.raw is None or self.floor is None:
            return
        try:
            t = self.tf.lookup_transform("odom", "map", Time())
        except Exception:
            return
        q = t.transform.rotation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))
        tx, ty = t.transform.translation.x, t.transform.translation.y
        c, s = math.cos(yaw), math.sin(yaw)
        f = self.floor
        fa = np.array(f.data, np.int16).reshape(f.info.height, f.info.width) > 0
        sel = self.blocked
        X, Y = self.mx[sel], self.my[sel]
        OX, OY = tx + c * X - s * Y, ty + s * X + c * Y
        fr = f.info.resolution
        ix = np.floor((OX - f.info.origin.position.x) / fr).astype(int)
        iy = np.floor((OY - f.info.origin.position.y) / fr).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (ix < f.info.width) & (iy < f.info.height)
        hit = np.zeros(len(X), bool)
        hit[ok] = fa[iy[ok], ix[ok]]
        idx = np.flatnonzero(sel.ravel())[hit]
        if len(idx) == len(self.opened) and np.array_equal(idx, self.opened):
            return
        self.opened = idx
        out = self.raw_arr.ravel().copy()
        out[idx] = 0
        m = OccupancyGrid()
        m.header.frame_id = self.raw.header.frame_id
        m.header.stamp = self.get_clock().now().to_msg()
        m.info = self.raw.info
        m.data = out.astype(np.int8).tolist()
        self.pub.publish(m)
        if self.log:
            now = self.get_clock().now().nanoseconds * 1e-9
            self.log.write(json.dumps(dict(t=round(now, 2), n=int(len(idx)), idx=idx.tolist())) + "\n")
            self.log.flush()


def main():
    rclpy.init()
    n = KeepoutRelax()
    try:
        rclpy.spin(n)
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
