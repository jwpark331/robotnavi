#!/usr/bin/env bash
# 판정 기준 v9 고정 — 판정에 닿는 파일의 해시를 $RES/v9_frozen.sha256에 쓴다. run_v9.sh는 이 해시가 맞을 때만 돈다.
# 사전 시험(run_v9_pilot.sh) 통과 뒤 한 번만 실행한다. 지도 · 금지구역 마스크 · 두 월드 파일(문 닫힘 · 열림)도 고정한다.
#   tools/freeze_v9.sh
cd "$(dirname "$0")/../.."     # 저장소 맨 위
RES=${RES:-results_$(hostname)}
OUT="demo_cliff/$RES/v9_frozen.sha256"
if [ -f "$OUT" ]; then echo "이미 고정됐다: $OUT (다시 고정하려면 이유를 기준 문서에 적고 직접 지운다)" >&2; exit 1; fi
P=demo_cliff/ws/src/cliff_demo
FILES=(
  "보이지 않는 계단 — 판정 기준 v9 초안 (2026-12-03).md"
  demo_cliff/tools/v9_plan.py demo_cliff/tools/analyze_v9.py demo_cliff/tools/analyze_v8.py
  demo_cliff/tools/analyze_v2.py demo_cliff/tools/analyze_v5.py demo_cliff/tools/find_faults.py
  demo_cliff/run_v9.sh demo_cliff/run_all.sh demo_cliff/env.sh
  $P/cliff_demo/geometry.py $P/cliff_demo/scenario.py $P/cliff_demo/make_world_aws.py
  $P/cliff_demo/make_masks.py $P/cliff_demo/ir_guard.py $P/cliff_demo/cliff_detector.py $P/cliff_demo/safe_backup.py
  $P/setup.py $P/package.xml
  $P/launch/demo.launch.py $P/launch/sim.launch.py
  $P/urdf/servi.urdf.xacro $P/params/nav2.yaml
  $P/worlds/aws1.world $P/worlds/aws1_dooropen.world
  $P/maps/aws1.pgm $P/maps/aws1.yaml
  $P/maps/aws1_m*_keepout_*
)
sha256sum "${FILES[@]}" > "$OUT" && echo "고정: $OUT ($(wc -l < "$OUT")개 파일)"
