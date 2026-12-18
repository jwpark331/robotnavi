"""X11 창 하나를 내용만 찍는다 (다른 창에 가려져도 합성 관리자가 창 내용을 따로 갖고 있어 찍힌다). xwd 출력을 읽어 numpy BGR로.

    from xwin import find, grab
    wid = find("RViz")      # 창 제목에 이 글자가 든 가장 큰 창 id (없으면 None)
    img = grab(wid)         # H×W×3 BGR
"""
import re
import struct
import subprocess

import numpy as np


def find(title):
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    best = None
    for ln in out.splitlines():
        m = re.match(r'\s*(0x[0-9a-f]+) "([^"]*)".*?(\d+)x(\d+)\+', ln)
        if m and title in m.group(2):
            a = int(m.group(3)) * int(m.group(4))
            if best is None or a > best[0]:
                best = (a, m.group(1))
    return best[1] if best else None


def grab(wid):
    raw = subprocess.run(["xwd", "-silent", "-id", wid], capture_output=True).stdout
    h = struct.unpack(">25I", raw[:100])
    hsize, w, hgt, bo, bpp, bpl, ncol = h[0], h[4], h[5], h[7], h[11], h[12], h[19]
    off = hsize + ncol * 12
    a = np.frombuffer(raw[off:off + bpl * hgt], np.uint8).reshape(hgt, bpl)
    if bpl < w * 4:                    # 이 노트북은 bits_per_pixel 24로 적지만 실제로는 픽셀당 4바이트 (bytes_per_line = 4w)
        raise ValueError(f"bpp {bpp}, bytes_per_line {bpl}")
    a = a[:, :w * 4].reshape(hgt, w, 4)
    return np.ascontiguousarray(a[:, :, :3] if bo == 0 else a[:, :, 3:0:-1])


def grab_screen(wid):
    """창이 맨 위에 있을 때: 화면에서 창 자리만 잘라 찍는다 (xwd -id는 이 노트북에서 픽셀 형식이 깨져 나왔다, 12-05). H×W×3 BGR."""
    from PIL import ImageGrab
    info = subprocess.run(["xwininfo", "-id", wid], capture_output=True, text=True).stdout
    g = {k: int(re.search(rf"{k}:\s+(-?\d+)", info).group(1)) for k in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")}
    x, y, w, h = g["Absolute upper-left X"], g["Absolute upper-left Y"], g["Width"], g["Height"]
    im = np.asarray(ImageGrab.grab(bbox=(x, y, x + w, y + h)))
    return np.ascontiguousarray(im[:, :, ::-1])
