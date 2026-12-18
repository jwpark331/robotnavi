import json, re, sys
d = sys.argv[1]
w = open(d + "/hunav/base.world").read()
R = []
for pose, size in re.findall(r'<link name="wall\d+"><pose>([^<]*)</pose><collision name="c"><geometry><box><size>([^<]*)</size>', w):
    x, y, _, _, _, yaw = map(float, pose.split()); lx, ly, _ = map(float, size.split())
    if abs(abs(yaw) - 1.5708) < 0.01: lx, ly = ly, lx
    R.append((x - lx / 2, y - ly / 2, x + lx / 2, y + ly / 2))
t = json.load(open(d + "/track.json")); t = t if isinstance(t, list) else t.get("log", t)
n = len(t[0]["ped"]); hit = [0] * n; tot = 0
def dist(p, r):
    dx = max(r[0] - p[0], 0, p[0] - r[2]); dy = max(r[1] - p[1], 0, p[1] - r[3]); return (dx * dx + dy * dy) ** .5
for s in t:
    tot += 1
    for k, p in enumerate(s["ped"]):
        if min(dist(p, r) for r in R) < 0.15: hit[k] += 1   # 몸 반지름(0.3)의 절반 넘게 벽에 들어감
print("벽에 0.15 m 안으로 박힌 기록 비율 (사람별)", [round(h / tot, 3) for h in hit])
