#!/usr/bin/env bash
# 기준 v10 H3 사전 시험 (4 · 4-2장): ① SAh × C3 × 시드 671–680 + 감시 (사람에게 막힘 = 결과, 장치 결함이면 멈춤)
cd "$(dirname "$0")/.."
export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) H3 사전 시험 시작"
setsid nohup ./run_v10_h3.sh PILOT >> results_JW-laptop/v10_H3_stdout.log 2>&1 < /dev/null &
sleep 20
WATCH_ALLOW="timeout failed" python3 tools/watch_run.py v10_H3_pilot run_v10_h3.sh PILOT
while ps -eo cmd | grep -q "^bash ./run_v10_h3.sh PILOT"; do sleep 10; done
echo "$(date +%T) 끝"
cat results_JW-laptop/v10_H3_pilot/pilot.md 2>/dev/null
