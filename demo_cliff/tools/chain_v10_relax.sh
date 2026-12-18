#!/usr/bin/env bash
# 기준 v10 16장 넓게 + 풀기: 장치 점검 → 고정 → 본 시험 60회 (도착 못 함은 결과 — 감시가 멈추지 않는다)(감시). 장치 결함 · 무응답이면 멈춤.
cd "$(dirname "$0")/.."
RES=results_$(hostname); export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 16장 장치 점검"
v=$(./run_v10_relax.sh CHECK 2>&1 | tail -1); cat $RES/v10_RELAX_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_RELAX_frozen.sha256" ] || tools/freeze_v10_relax.sh || exit 1
echo "$(date +%T) 본 시험 시작 → 감시"
setsid nohup ./run_v10_relax.sh MAIN >> $RES/v10_RELAX_stdout.log 2>&1 < /dev/null &
sleep 20
WATCH_ALLOW="failed timeout no_path" python3 tools/watch_run.py v10_RELAX run_v10_relax.sh MAIN
while ps -eo cmd | grep -q "^bash ./run_v10_relax.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_RELAX/analysis.md 2>/dev/null
