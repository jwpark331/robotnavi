#!/usr/bin/env bash
# 기준 v10 19장: 장치 점검 → 고정 → 본 시험 120회(감시). 사람에게 막힘(시간 초과 · 주행 포기)은 결과, 장치 결함 · 무응답이면 멈춤.
cd "$(dirname "$0")/.."
RES=results_$(hostname); export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 19장 장치 점검"
v=$(./run_v10_hd.sh CHECK 2>&1 | tail -1); cat $RES/v10_HD_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_HD_frozen.sha256" ] || tools/freeze_v10_hd.sh || exit 1
echo "$(date +%T) 본 시험 시작 → 감시"
setsid nohup ./run_v10_hd.sh MAIN >> $RES/v10_HD_stdout.log 2>&1 < /dev/null &
sleep 20
WATCH_ALLOW="timeout failed" python3 tools/watch_run.py v10_HD run_v10_hd.sh MAIN
while ps -eo cmd | grep -q "^bash ./run_v10_hd.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_HD/analysis.md 2>/dev/null
