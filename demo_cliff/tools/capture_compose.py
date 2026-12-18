"""캡처한 RViz · Gazebo 창에서 그림 부분만 잘라 나란히 붙인다 (발표 구성안 v10 5장 할 일 2, 12-05).

    python3 tools/capture_compose.py <장면 폴더> <출력 폴더> "<장면 제목>"

출력: frames/NNN.jpg (나란히 붙인 프레임) · scene.mp4 (3 fps) · sheet.jpg (고르기용 축소 모음)
자르는 자리는 capture.py의 창 배치(RViz 왼쪽 1280×1472, Gazebo 오른쪽 1280×1472)에 맞춘 고정값이다.
"""
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RV = (330, 1130, 564, 1104)        # RViz 3D 화면 가운데 (y0, y1, x0, x1) — 3D 화면이 좁아(540 px) 로봇이 계단 옆을 지나는 부분만
GZ = (180, 1300, 280, 1256)        # Gazebo 3D 화면 (로봇을 따라가는 카메라)
FONT = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
H = 800                           # 붙인 그림 높이


def label(img, text, size=34):
    bar = Image.new("RGB", (img.shape[1], size + 24), (30, 30, 30))
    ImageDraw.Draw(bar).text((16, 10), text, font=ImageFont.truetype(FONT, size), fill=(255, 255, 255))
    return np.vstack([np.asarray(bar)[:, :, ::-1], img])


def compose(rv, gz, title):
    a = rv[RV[0]:RV[1], RV[2]:RV[3]]
    b = gz[GZ[0]:GZ[1], GZ[2]:GZ[3]]
    a = cv2.resize(a, (a.shape[1] * H // a.shape[0], H))
    b = cv2.resize(b, (b.shape[1] * H // b.shape[0], H))
    a = label(a, "RViz — 로봇이 믿는 것")
    b = label(b, "Gazebo — 실제")
    sep = np.full((a.shape[0], 8, 3), 255, np.uint8)
    pair = np.hstack([a, sep, b])
    return label(pair, title, 40)


def main():
    src, dst, title = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(os.path.join(dst, "frames"), exist_ok=True)
    rvs = sorted(glob.glob(os.path.join(src, "png", "rviz_*.png")))
    out, vw = [], None
    for i, r in enumerate(rvs):
        g = r.replace("rviz_", "gazebo_")
        if not os.path.exists(g):
            continue
        im = compose(cv2.imread(r), cv2.imread(g), title)
        cv2.imwrite(os.path.join(dst, "frames", f"{i:03d}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if vw is None:
            vw = cv2.VideoWriter(os.path.join(dst, "scene.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 1 / 0.7, (im.shape[1], im.shape[0]))
        vw.write(im)
        out.append(im)
    if vw is not None:
        vw.release()
    idx = np.linspace(0, len(out) - 1, min(12, len(out))).astype(int)
    tiles = [cv2.putText(cv2.resize(out[i], (480, out[i].shape[0] * 480 // out[i].shape[1])), str(i), (8, 60),
                         cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3) for i in idx]
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[j:j + 4]) for j in range(0, len(tiles), 4)])
    cv2.imwrite(os.path.join(dst, "sheet.jpg"), sheet)
    print(f"{src} → {dst}: 프레임 {len(out)}")


if __name__ == "__main__":
    main()
