import json, math, sys, itertools
for d in sys.argv[1:]:
    t = json.load(open(d + "/track.json")); t = t if isinstance(t, list) else t.get("log", t)
    ov = deep = tot = 0; mind = 9
    for s in t:
        for a, b in itertools.combinations(s["ped"], 2):
            r = math.dist(a, b); tot += 1; mind = min(mind, r)
            ov += r < 0.5; deep += r < 0.3
    print(d.split("/")[-1], f"사람 쌍 기록 중 0.5 m 안 {ov}/{tot} ({ov/tot:.1%}) · 0.3 m 안 {deep} · 최소 {mind:.2f} m")
