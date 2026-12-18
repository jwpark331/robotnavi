#!/usr/bin/env bash
# 사람 장면(H3 ①)을 IR 긴급 정지가 나오는 회차가 찍힐 때까지 시드를 바꿔 찍는다 (12-05, 화면용 — 본 시험과 무관).
cd "$(dirname "$0")/.."
export DISPLAY=${DISPLAY:-:0}
for k in 618 605 612 602 613 601; do
  NAME=h3_p1_$k SEED=$k tools/capture_scenes.sh h3_p1
  d=results_JW-laptop/capture/h3_p1_$k
  if [ -s "$(ls $d/run/*/ir_start.jsonl 2>/dev/null | head -1)" ]; then echo "IR 찍힘: 시드 $k"; exit 0; fi
  echo "시드 $k: IR 없음"
done
echo "IR 회차 못 찍음"
