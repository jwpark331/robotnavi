#!/usr/bin/env bash
# 기준 v10 13장 기억의 몫: 장치 점검 → 고정 → 본 시험 ③ 40회(감시). 장치 결함 · 무응답이면 멈춤.
cd "$(dirname "$0")/.."
RES=results_$(hostname); export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 기억의 몫 장치 점검"
v=$(./run_v10_h2c.sh CHECK 2>&1 | tail -1); cat $RES/v10_H2C_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_H2C_frozen.sha256" ] || tools/freeze_v10_h2c.sh || exit 1
echo "$(date +%T) 본 시험 시작 → 감시"
setsid nohup ./run_v10_h2c.sh MAIN >> $RES/v10_H2C_stdout.log 2>&1 < /dev/null &
sleep 20
python3 tools/watch_run.py v10_H2C run_v10_h2c.sh MAIN
while ps -eo cmd | grep -q "^bash ./run_v10_h2c.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_H2C/analysis.md 2>/dev/null
