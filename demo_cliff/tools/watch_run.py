"""본 시험 감시 (H2 · 월드 2 공용): 장치 이상(결함 · 8분 무응답 · 추락 아닌 미도착)이면 실험을 멈추고 출력한다. 판정 파일 아님 (고정 대상 밖).

    python3 tools/watch_run.py <결과 폴더 이름> <실행 스크립트>   # 예: v10_W2 run_v10_w2.sh [단계, 기본 MAIN] — 그 단계가 끝나면 같이 끝난다
"""
import glob, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "results_JW-laptop", sys.argv[1])
SEEN = os.path.join(ROOT, "..", sys.argv[1] + "_watch_seen.txt")
seen = set(open(SEEN).read().split()) if os.path.exists(SEEN) else set()


def running():
    out = subprocess.run(["ps", "-eo", "cmd"], capture_output=True, text=True).stdout.splitlines()
    return any(l.startswith("bash ./" + sys.argv[2] + " " + (sys.argv[3] if len(sys.argv) > 3 else "MAIN")) for l in out)


while True:
    alerts = []
    for d in glob.glob(os.path.join(ROOT, "*", "*")):
        key = os.path.relpath(d, ROOT)
        if key in seen or not os.path.isdir(d):
            continue
        rj = os.path.join(d, "result.json")
        if not os.path.exists(rj):
            ml = os.path.join(d, "machine.txt")
            if os.path.exists(ml) and time.time() - os.path.getmtime(ml) > 480:
                alerts.append(f"{key}: 8분 넘게 결과 없음 (멈춤?)")
            continue
        r = json.load(open(rj))
        bad = None
        if r["outcome"] in ("infra_fault", "sim_stalled", "unknown", "canceled"):
            bad = f"장치 결함 의심 {r['outcome']}"
        elif r["outcome"] not in ("arrived", "fall") + tuple(os.environ.get("WATCH_ALLOW", "").split()):   # H3: WATCH_ALLOW="timeout failed" (사람에게 막힘 = 결과)      # 추락은 결과, 그 밖의 미도착은 장치 이상 의심 (12-03 규칙)
            bad = f"도착 못 함 {r['outcome']} {r['time']} s, 가장자리 최소 {r['min_edge']}"
        if bad:
            alerts.append(f"{key}: {bad}")
        seen.add(key)
    open(SEEN, "w").write("\n".join(sorted(seen)))
    n = len(glob.glob(os.path.join(ROOT, "*", "*", "result.json")))
    if alerts:
        pids = subprocess.run(["pgrep", "-f", "^bash ./" + sys.argv[2] + "|^bash ./run_all.sh|ros2 launch cliff_demo|^gzserver|^gzclient"],
                              capture_output=True, text=True).stdout.split()
        for p in pids:
            subprocess.run(["kill", "-9", p])
        subprocess.run([os.path.join(HERE, "kill_sim.sh")], capture_output=True)
        print(time.strftime("%H:%M:%S"), f"완료 {n}회 — 실험을 멈췄다 (프로세스 {len(pids)}개)", *alerts, sep="\n")
        sys.exit(0)
    if not running():
        print(time.strftime("%H:%M:%S"), sys.argv[2] + f" 끝남 (완료 {n}회)")
        sys.exit(0)
    time.sleep(60)
