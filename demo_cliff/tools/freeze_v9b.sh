#!/usr/bin/env bash
# 판정 기준 v9 2단계 2A(움직이는 사람) 고정. 장치 점검 통과 뒤 한 번만.
cd "$(dirname "$0")/../.."
RES=${RES:-results_$(hostname)}
OUT="demo_cliff/$RES/v9b_frozen.sha256"
if [ -f "$OUT" ]; then echo "이미 고정됐다: $OUT" >&2; exit 1; fi
P=demo_cliff/ws/src/cliff_demo
FILES=(
  "보이지 않는 계단 — 판정 기준 v9 2단계 (사람 · 월드 2) (2026-12-03).md" "보이지 않는 계단 — 판정 기준 v9 초안 (2026-12-03).md"
  demo_cliff/run_v9_walk.sh demo_cliff/tools/analyze_v9_walk.py demo_cliff/tools/analyze_v9.py demo_cliff/tools/v9_plan.py
  demo_cliff/tools/analyze_v8.py demo_cliff/tools/analyze_v2.py demo_cliff/tools/analyze_v5.py demo_cliff/tools/find_faults.py
  demo_cliff/run_all.sh demo_cliff/env.sh
  $P/cliff_demo/geometry.py $P/cliff_demo/scenario.py $P/cliff_demo/walkers.py $P/cliff_demo/make_world_aws.py
  $P/cliff_demo/make_masks.py $P/cliff_demo/ir_guard.py $P/cliff_demo/cliff_detector.py $P/cliff_demo/safe_backup.py
  $P/launch/demo.launch.py $P/launch/sim.launch.py $P/urdf/servi.urdf.xacro $P/params/nav2.yaml
  $P/worlds/aws1.world $P/worlds/aws1_dooropen.world $P/maps/aws1.pgm $P/maps/aws1.yaml $P/maps/aws1_m*_keepout_*
)
sha256sum "${FILES[@]}" > "$OUT" && echo "고정: $OUT ($(wc -l < "$OUT")개 파일)"
