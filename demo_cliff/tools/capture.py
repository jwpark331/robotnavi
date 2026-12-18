"""발표용 화면 캡처 (12-05): 한 회차를 돌리면서 왼쪽 RViz · 오른쪽 Gazebo(gzclient)를 띄워 화면을 녹화한다.
본 시험 결과 폴더와 섞지 않는다 — 결과는 results_<호스트>/capture/<이름>/ 아래에만 쓴다.

    python3 tools/capture.py <이름> <중심 x> <중심 y> <회차 명령 (bash 문자열, OUT은 이 스크립트가 넘긴다)>

- RViz: tools/cliff_view.rviz 사본 — 왼쪽 절반, 위에서 본 시점을 (x, y)에 맞추고 확대
- Gazebo: ~/.gazebo/gui.ini를 잠깐 오른쪽 절반으로 바꿨다가 끝나면 되돌린다. 카메라는 로봇(servi)을 따라간다
- 녹화: RViz · Gazebo 창만 (xwd -id, 다른 창은 안 찍힘) 3 fps → screen.mp4 (두 창 나란히) + 0.7초마다 창별 PNG
"""
import os
import re
import shutil
import subprocess
import sys
import time

import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xwin import find, grab_screen as grab  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 2560, 1600


def rviz_cfg(src, dst, x, y, scale=120):
    s = open(src).read()
    s = re.sub(r"(Value: TopDownOrtho \(rviz_default_plugins\)\n\s*X: )[-\d.]+(\n\s*Y: )[-\d.]+", rf"\g<1>{x}\g<2>{y}", s)
    s = re.sub(r"(\n      Scale: )[\d.]+", rf"\g<1>{scale}", s, count=1)
    s = re.sub(r"\n  Height: \d+", f"\n  Height: {H - 80}", s)
    s = re.sub(r"\n  Width: \d+", f"\n  Width: {W // 2 - 140}", s)   # 왼쪽 독 140 px — Gazebo 창(x 1280부터)과 안 겹치게
    s = re.sub(r"\n  X: \d+\n  Y: \d+\n?$", "\n  X: 0\n  Y: 0\n", s)
    s = s.replace("Hide Left Dock: false", "Hide Left Dock: true")
    open(dst, "w").write(s)


def main():
    name, cx, cy, cmd = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    host = os.uname().nodename
    out = os.path.join(ROOT, f"results_{host}", "capture", name)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "png"))
    cfg = os.path.join(out, "view.rviz")
    rviz_cfg(os.path.join(HERE, "cliff_view.rviz"), cfg, cx, cy)
    gui = os.path.expanduser("~/.gazebo/gui.ini")
    backup = open(gui).read() if os.path.exists(gui) else None
    with open(gui, "w") as f:
        f.write(f"[geometry]\nx={W // 2}\ny=0\nwidth={W // 2}\nheight={H - 80}\n")
    env = dict(os.environ, OUT=os.path.relpath(os.path.join(out, "run"), ROOT))   # run_all.sh는 OUT을 상대 경로로 받는다
    # cv2(opencv-python)를 불러오면 QT_QPA_PLATFORM_PLUGIN_PATH가 cv2 안 Qt로 바뀌어, 여기서 띄운 RViz · gzclient가 Qt를 못 띄웠다 (12-05)
    for k in ("QT_QPA_PLATFORM_PLUGIN_PATH", "QT_PLUGIN_PATH", "QT_QPA_FONTDIR"):
        env.pop(k, None)
    src = f"cd {ROOT} && source env.sh && "
    procs = []
    try:
        # 회차가 0.8 m/s로 십여 초면 끝나므로, 화면을 먼저 띄워 두고 회차를 시작한다 (RViz는 토픽을 기다리고, gzclient는 서버가 뜰 때까지 다시 붙는다)
        procs.append(subprocess.Popen(["bash", "-c", src + f"exec ros2 run rviz2 rviz2 -d {cfg} --ros-args -p use_sim_time:=true"],
                                      stdout=open(os.path.join(out, "rviz.log"), "w"), stderr=subprocess.STDOUT, env=env))
        procs.append(subprocess.Popen(["bash", "-c", src + "while true; do gzclient --verbose; echo gzclient 끝남 $?; sleep 1; done"],
                                      stdout=open(os.path.join(out, "gzclient.log"), "w"), stderr=subprocess.STDOUT, start_new_session=True, env=env))
        time.sleep(5)
        run = subprocess.Popen(["bash", "-c", f"{src}{cmd}"], env=env)
        for _ in range(120):                               # 로봇이 생기면 Gazebo 카메라가 따라가게
            r = subprocess.run(["bash", "-c", src + "gz model -m servi -i 2>/dev/null | head -1"], capture_output=True, text=True, timeout=20)
            if r.stdout.strip():
                break
            time.sleep(0.5)
        procs.append(subprocess.Popen(["bash", "-c", src + "timeout 15 gz camera -c gzclient_camera -f servi"],   # 끝나지 않고 붙어 있는 일이 있어 기다리지 않는다
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env))
        # 화면 전체가 아니라 RViz · Gazebo 창만 찍는다 (12-05: 전체 화면은 앞에 있던 다른 창이 찍혔다 — 지움)
        vw, t0, last, k = None, time.time(), -99.0, 0
        follow = [4.0, 10.0, 20.0, 40.0]
        while run.poll() is None:
            t = time.time() - t0
            if follow and t >= follow[0]:              # 사람 월드처럼 늦게 뜨면 따라가기가 안 먹어 몇 번 더 보낸다 (12-05)
                follow.pop(0)
                procs.append(subprocess.Popen(["bash", "-c", src + "timeout 10 gz camera -c gzclient_camera -f servi"],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env))
            wr, wg = find("RViz"), find("Gazebo")
            try:
                ir = grab(wr) if wr else None
                ig = grab(wg) if wg else None
            except Exception as e:
                ir = ig = None
                print(f"찍기 실패 {wr} {wg}: {e}", file=sys.stderr)
            if ir is None or ig is None:
                print(f"{t:.1f}s 창 RViz {wr} · Gazebo {wg}", file=sys.stderr)
            if ir is not None and ig is not None:
                if t - last >= 0.7:
                    cv2.imwrite(os.path.join(out, "png", f"rviz_{k:03d}.png"), ir)
                    cv2.imwrite(os.path.join(out, "png", f"gazebo_{k:03d}.png"), ig)
                    last, k = t, k + 1
                hh = 720
                pair = np.hstack([cv2.resize(ir, (ir.shape[1] * hh // ir.shape[0], hh)), cv2.resize(ig, (ig.shape[1] * hh // ig.shape[0], hh))])
                if vw is None:
                    vw = cv2.VideoWriter(os.path.join(out, "screen.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 3, (pair.shape[1], hh))
                if pair.shape[1] == int(vw.get(cv2.CAP_PROP_FRAME_WIDTH) or pair.shape[1]):
                    vw.write(pair)
            time.sleep(max(0.0, 1 / 3 - (time.time() - t0 - t)))
        if vw is not None:
            vw.release()
    finally:
        for p in procs:
            try:
                os.killpg(p.pid, 15)
            except Exception:
                p.terminate()
        if backup is None:
            os.remove(gui)
        else:
            open(gui, "w").write(backup)
    print(f"{name}: → {out} (회차 종료 코드 {run.returncode})")


if __name__ == "__main__":
    main()
