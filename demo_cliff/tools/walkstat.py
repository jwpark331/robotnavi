import json, math, sys
d = sys.argv[1]
r = json.load(open(d + "/result.json")); print(r['outcome'], r['time'], 'edge', r['min_edge'], 'person', r['min_person'], 'rec', r['recoveries'])
t = json.load(open(d + "/track.json")); t = t if isinstance(t, list) else t.get("log", t)
V = (8.2, 3.0, 11.0, 5.4)
n = len(t[0].get("ped") or [])
dist = [0.0] * n; still = [0] * n
for a, b in zip(t, t[1:]):
    for k in range(n):
        s = math.dist(a["ped"][k], b["ped"][k]); dist[k] += s
        dt = b["t"] - a["t"]
        still[k] += dt if s / max(dt, 1e-3) < 0.1 else 0
T = t[-1]["t"]
print("걸은 거리 m", [round(x, 1) for x in dist], "평균 속도", [round(x / T, 2) for x in dist])
print("거의 멈춘 시간 비율", [round(x / T, 2) for x in still])
print("구멍 위", sum(1 for p in t for a, b in p["ped"] if V[0] < a < V[2] and V[1] < b < V[3]))
