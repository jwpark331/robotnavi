import sys
from PIL import Image
import numpy as np
src, out = sys.argv[1], sys.argv[2]
m = np.array(Image.open(src).convert('L')); H, Wd = m.shape
ox, oy, r = 0.514, 0.408, 0.05
x0, x1, y0, y1 = 3.0, 11.6, 2.3, 6.54
c0, c1 = round((x0 - ox) / r), round((x1 - ox) / r)
r0, r1 = round(H - (y1 - oy) / r), round(H - (y0 - oy) / r)
sub = m[r0:r1, c0:c1]
rgb = np.zeros(sub.shape + (3,), np.uint8)
rgb[sub >= 250] = (255, 255, 255)
rgb[sub == 205] = (0xE3, 0xE5, 0xE8)
rgb[sub < 100] = (0, 0, 0)
im = Image.fromarray(rgb).resize((sub.shape[1] * 12, sub.shape[0] * 12), Image.NEAREST)
im.save(out)
# 실제 경계 (픽셀 경계 기준)
print('X', ox + c0 * r, ox + c1 * r, 'Y', oy + (H - r1) * r, oy + (H - r0) * r, im.size)
