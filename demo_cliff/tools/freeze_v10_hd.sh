#!/usr/bin/env bash
# 판정 기준 v10 19장 한 칸 어긋남 + 사람 본 시험 고정. run_v10_hd.sh MAIN은 이 해시가 맞을 때만 돈다. 기준 문서 사본도 같이 남긴다 (11장 약속).
cd "$(dirname "$0")/../.."
RES=${RES:-results_$(hostname)}
OUT="demo_cliff/$RES/v10_HD_frozen.sha256"
if [ -f "$OUT" ]; then echo "이미 고정됐다: $OUT" >&2; exit 1; fi
DOC="보이지 않는 계단 — 판정 기준 v10 초안 · 두 번째 안전층 (2026-12-04).md"
cp "$DOC" "demo_cliff/$RES/v10_HD_frozen_doc.md"
P=demo_cliff/ws/src/cliff_demo
HN=$HOME/hunav_ws/src/hunav_sim/hunav_agent_manager/src/agent_manager.cpp
FILES=(
  "$DOC" "demo_cliff/$RES/v10_HD_frozen_doc.md"
  demo_cliff/tools/v10_plan.py demo_cliff/tools/analyze_v10_hd.py demo_cliff/tools/analyze_v10_h3.py demo_cliff/tools/analyze_v10_h2.py demo_cliff/tools/analyze_v10_h1.py
  demo_cliff/tools/analyze_v8.py demo_cliff/tools/analyze_v2.py demo_cliff/tools/analyze_v5.py demo_cliff/tools/find_faults.py
  demo_cliff/run_v10_hd.sh demo_cliff/run_all.sh demo_cliff/env.sh demo_cliff/tools/kill_sim.sh
  $P/cliff_demo/geometry.py $P/cliff_demo/scenario.py $P/cliff_demo/make_world_aws.py $P/cliff_demo/walkers.py $P/cliff_demo/hunav_people.py
  $P/cliff_demo/make_masks.py $P/cliff_demo/ir_guard.py $P/cliff_demo/cliff_detector.py $P/cliff_demo/safe_backup.py
  $P/setup.py $P/package.xml $P/launch/demo.launch.py $P/launch/sim.launch.py
  $P/urdf/servi.urdf.xacro $P/params/nav2.yaml
  $P/worlds/aws1.world $P/worlds/aws1_dooropen.world $P/maps/aws1.pgm $P/maps/aws1.yaml
  $P/maps/aws1_m015_d026_keepout_AB_ring.pgm $P/maps/aws1_m015_d026_keepout_AB_ring.yaml
  "$HN"
)
sha256sum "${FILES[@]}" > "$OUT" && echo "고정: $OUT ($(wc -l < "$OUT")개 파일)"
