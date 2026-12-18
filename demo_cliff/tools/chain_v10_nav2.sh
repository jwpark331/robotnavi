#!/usr/bin/env bash
# 기준 v10 18장 B: 장치 점검 → 고정 → 본 시험 60회 (등지고 물러나기는 물러남 뒤 끝 = arrived)(감시). 장치 결함 · 무응답이면 멈춤.
cd "$(dirname "$0")/.."
RES=results_$(hostname); export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 18장 장치 점검"
v=$(./run_v10_nav2.sh CHECK 2>&1 | tail -1); cat $RES/v10_NAV2_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_NAV2_frozen.sha256" ] || tools/freeze_v10_nav2.sh || exit 1
echo "$(date +%T) 본 시험 시작 → 감시"
setsid nohup ./run_v10_nav2.sh MAIN >> $RES/v10_NAV2_stdout.log 2>&1 < /dev/null &
sleep 20
python3 tools/watch_run.py v10_NAV2 run_v10_nav2.sh MAIN
while ps -eo cmd | grep -q "^bash ./run_v10_nav2.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_NAV2/analysis.md 2>/dev/null
