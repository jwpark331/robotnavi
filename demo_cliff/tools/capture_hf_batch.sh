#!/usr/bin/env bash
# 발표 영상 재촬영 묶음 (12-07): 장면마다 본 시험과 같은 시드로, 원하는 장면이 나올 때까지 (최대 MAXTRY번) 다시 돌린다.
#   현장 표준(P1ir): h2 · wide · h3 = IR 정지가 한 번 이상 / s8 = 가장자리 15 cm 안 (안전 실패)
#   카메라 기억(P3i): IR 정지 없음 + 도착
# 기록: results_<호스트>/capture_hf/batch.log, 고른 시도: capture_hf/<장면>/pick_<로봇>.txt
cd "$(dirname "$0")/.."
RES=results_$(hostname)
MAXTRY=${MAXTRY:-6}
LOG=$RES/capture_hf/batch.log
mkdir -p "$RES/capture_hf"
ok() {   # ok 결과폴더 장면 로봇 → 조건에 맞으면 0
  python3 - "$1" "$2" "$3" <<'EOF'
import json, os, sys
d, sc, r = sys.argv[1:]
try:
    res = json.load(open(os.path.join(d, "result.json")))
except Exception:
    sys.exit(1)
p = os.path.join(d, "ir_start.jsonl")
ir = os.path.exists(p) and os.path.getsize(p) > 0
if r == "P1ir" and sc == "s8":
    good = res["min_edge"] < 0.15
elif r == "P1ir":
    # 12-07: 본 시험에서 드문 추락 회차는 쓰지 않는다 (H3 본 시험 추락 0/40), IR은 도착보다 0.3 s 이상 먼저 (도착 정지와 구분)
    t_ir = min(json.loads(l)["t"] for l in open(p) if l.strip()) if ir else None
    good = ir and res["outcome"] != "fall" and (res["outcome"] != "arrived" or t_ir <= res["time"] - 0.3)
else:
    good = (not ir) and res["outcome"] == "arrived"
sys.exit(0 if good else 1)
EOF
}
JOBS=${JOBS:-h2:P1ir:605 h2:P3i:605 wide:P1ir:605 wide:P3i:605 h3:P1ir:618 h3:P3i:618 s8:P1ir:605 s8:P3i:605}
for job in $JOBS; do
  IFS=: read -r sc r k <<< "$job"
  S=$([ $sc = h3 ] && echo SAh || ([ $sc = s8 ] && echo S8d || echo SA))
  [ -f "$RES/capture_hf/$sc/pick_$r.txt" ] && continue
  for n in $(seq 1 $MAXTRY); do
    t=10
    while [ -e "$RES/capture_hf/$sc/try$t/${S}_${r}_${k}" ] || [ -e "$RES/capture_hf/$sc/try$t/${S}_${r}_${k}_hf" ]; do t=$((t + 1)); done
    tools/capture_hf.sh $sc $r $k $t > "$RES/capture_hf/${sc}_${r}_try$t.out" 2>&1
    d=$RES/capture_hf/$sc/try$t/${S}_${r}_${k}
    if ok "$d" $sc $r && [ "$(ls "${d}_hf" 2>/dev/null | wc -l)" -ge 150 ]; then   # 녹화가 끊긴 회차도 버린다
      echo "$(date '+%T') $sc $r $k try$t 맞음" >> "$LOG"; echo "try$t $k" > "$RES/capture_hf/$sc/pick_$r.txt"; break
    fi
    echo "$(date '+%T') $sc $r $k try$t 안 맞음" >> "$LOG"
  done
done
echo "$(date '+%T') 끝" >> "$LOG"
