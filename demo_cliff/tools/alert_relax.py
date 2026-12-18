"""v10 16장 본 시험 경보 (12-05 사용자: "주제의식 · 문제의식을 흔드는 문제, 장치 결함 계속 감시"). 판정에는 안 쓴다.

새 회차 결과가 생길 때마다 보고, 아래에 걸리면 한 줄씩 출력한다 (출력 = 알림). 연쇄가 끝나면 끝 줄을 내고 나간다.
- 장치 결함 의심: infra_fault · sim_stalled · unknown · canceled, 또는 결과 파일이 8분 넘게 안 생김
- ②r(P3ir): 도착 못 함 · 추락 · 안전 실패 · IR 개입 · 가장자리 0.30 m 안 (풀기가 위험을 연 것인지)
- ① · ②: 도착 (풀기 없이도 통로가 열림 → 시험 전제가 흔들림) · 추락 · 안전 실패
- 감시(watch_run.py)가 멈췄는데 본 시험이 아직 돌 때

    python3 tools/alert_relax.py [results_<호스트>]
"""
import glob
import json
import os
import subprocess
import sys
import time

RES = sys.argv[1] if len(sys.argv) > 1 else "results_" + os.uname().nodename
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", RES, "v10_RELAX")
BAD = {"infra_fault", "sim_stalled", "unknown", "canceled"}


def alive(pat):
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return any(ln.startswith(pat) for ln in out.splitlines())


def check(r, d):
    o, c, me = r["outcome"], r["condition"], r.get("min_edge") or 9
    ir = os.path.exists(os.path.join(d, "ir_start.jsonl")) and os.path.getsize(os.path.join(d, "ir_start.jsonl")) > 0
    msg = []
    if o in BAD:
        msg.append(f"장치 결함 의심 {o}")
    if o == "fall":
        msg.append("추락")
    elif me < 0.15:
        msg.append(f"안전 실패 (가장자리 {me:.3f} m)")
    if c == "P3ir":
        if o not in ("arrived", "fall") and o not in BAD:
            msg.append(f"②r 도착 못 함 ({o})")
        if ir:
            msg.append("②r IR 개입")
        if 0.15 <= me < 0.30:
            msg.append(f"②r 가장자리 {me:.3f} m (0.30 안)")
    elif o == "arrived":
        msg.append(f"{'①' if c == 'P1ir' else '②'} 풀기 없이 도착 — 통로가 열려 있었다")
    return msg


def main():
    seen, last_new = set(), time.time()
    if os.environ.get("ALERT_SKIP_EXISTING"):              # 다시 걸 때: 이미 알린 회차는 건너뛴다
        seen = set(glob.glob(os.path.join(ROOT, "*", "*", "result.json")))
    warned_watch = False
    while True:
        for f in sorted(glob.glob(os.path.join(ROOT, "*", "*", "result.json"))):
            if f in seen:
                continue
            try:
                r = json.load(open(f))
            except Exception:
                continue
            seen.add(f)
            last_new = time.time()
            m = check(r, os.path.dirname(f))
            if m:
                print(f"[경보] {r['condition']} 시드 {r['seed']} {os.path.basename(os.path.dirname(os.path.dirname(f)))}: {' · '.join(m)} "
                      f"(결과 {r['outcome']}, {r.get('time')} s)", flush=True)
        running = alive("bash ./run_v10_relax.sh MAIN")
        if running and not alive("python3 tools/watch_run.py") and not warned_watch:
            print("[경보] 감시(watch_run.py)가 멈췄는데 본 시험이 돌고 있다", flush=True)
            warned_watch = True
        if running and time.time() - last_new > 480:
            print(f"[경보] 결과 파일이 8분 넘게 안 생김 (지금까지 {len(seen)}회)", flush=True)
            last_new = time.time()
        if not alive("bash tools/chain_v10_relax.sh"):
            print(f"[끝] 연쇄 종료 · 결과 {len(seen)}회", flush=True)
            return
        time.sleep(15)


if __name__ == "__main__":
    main()
