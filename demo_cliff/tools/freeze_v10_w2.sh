#!/usr/bin/env bash
# 판정 기준 v10 9장 월드 2 재현 고정. run_v10_w2.sh MAIN은 이 해시가 맞을 때만 돈다. H1 · H2 고정은 건드리지 않는다.
cd "$(dirname "$0")/../.."
RES=${RES:-results_$(hostname)}
OUT="demo_cliff/$RES/v10_W2_frozen.sha256"
if [ -f "$OUT" ]; then echo "이미 고정됐다: $OUT" >&2; exit 1; fi
M=$(tail -1 "demo_cliff/$RES/v10_W2_cal/calib.md" | cut -f2); MT=$(python3 -c "print(f'{round($M * 100):03d}')")
P=demo_cliff/ws/src/cliff_demo
FILES=(
  "보이지 않는 계단 — 판정 기준 v10 초안 · 두 번째 안전층 (2026-12-04).md"
  demo_cliff/tools/v10_plan.py demo_cliff/tools/analyze_v10_w2.py demo_cliff/tools/analyze_v10_h2.py demo_cliff/tools/analyze_v10_h1.py
  demo_cliff/tools/analyze_v8.py demo_cliff/tools/analyze_v2.py demo_cliff/tools/analyze_v5.py demo_cliff/tools/find_faults.py
  demo_cliff/run_v10_w2.sh demo_cliff/run_all.sh demo_cliff/env.sh "demo_cliff/$RES/v10_W2_cal/calib.md"
  $P/cliff_demo/geometry.py $P/cliff_demo/scenario.py $P/cliff_demo/make_world_aws.py
  $P/cliff_demo/make_masks.py $P/cliff_demo/ir_guard.py $P/cliff_demo/cliff_detector.py $P/cliff_demo/safe_backup.py
  $P/setup.py $P/package.xml $P/launch/demo.launch.py $P/launch/sim.launch.py
  $P/urdf/servi.urdf.xacro $P/params/nav2.yaml
  $P/worlds/aws2.world $P/worlds/aws2_dooropen.world $P/maps/aws2.pgm $P/maps/aws2.yaml
  $P/maps/aws2_m${MT}_d026_keepout_* $P/maps/aws2_m${MT}_d052_keepout_*
)
sha256sum "${FILES[@]}" > "$OUT" && echo "고정: $OUT ($(wc -l < "$OUT")개 파일)"
