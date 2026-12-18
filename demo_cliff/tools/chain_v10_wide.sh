#!/usr/bin/env bash
# 기준 v10 12장 넓게 + 틀리게: 장치 점검 → 고정 → 본 시험 80회(감시). 장치 결함 · 무응답이면 멈춤.
cd "$(dirname "$0")/.."
RES=results_$(hostname); export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 넓게 + 틀리게 장치 점검"
v=$(./run_v10_wide.sh CHECK 2>&1 | tail -1); cat $RES/v10_WIDE_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_WIDE_frozen.sha256" ] || tools/freeze_v10_wide.sh || exit 1
echo "$(date +%T) 본 시험 시작 → 감시"
setsid nohup ./run_v10_wide.sh MAIN >> $RES/v10_WIDE_stdout.log 2>&1 < /dev/null &
sleep 20
python3 tools/watch_run.py v10_WIDE run_v10_wide.sh MAIN
while ps -eo cmd | grep -q "^bash ./run_v10_wide.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_WIDE/analysis.md 2>/dev/null
