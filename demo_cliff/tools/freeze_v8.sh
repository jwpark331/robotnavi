#!/usr/bin/env bash
# 판정 기준 v8 고정 — 판정에 닿는 파일의 해시를 $RES/v8_frozen.sha256에 쓴다. run_v8.sh는 이 해시가 맞을 때만 돈다.
# 박정원 확인 뒤 한 번만 실행한다. 그다음 커밋 · 푸시를 사용자가 하고, 푸시가 끝나야 실행한다.
# v7과 달리 지도 · 금지구역 마스크 · AWS 월드 파일도 고정한다 (판정 기하가 이 파일들에 있다).
#   tools/freeze_v8.sh
cd "$(dirname "$0")/../.."     # 저장소 맨 위
RES=${RES:-results_$(hostname)}
OUT="demo_cliff/$RES/v8_frozen.sha256"
if [ -f "$OUT" ]; then echo "이미 고정됐다: $OUT (다시 고정하려면 이유를 기준 문서에 적고 직접 지운다)" >&2; exit 1; fi
P=demo_cliff/ws/src/cliff_demo
FILES=(
  "보이지 않는 계단 — 판정 기준 v8 초안 (2026-12-02).md"
  demo_cliff/tools/v8_plan.py demo_cliff/tools/analyze_v8.py
  demo_cliff/tools/analyze_v2.py demo_cliff/tools/analyze_v3.py demo_cliff/tools/analyze_v4.py demo_cliff/tools/analyze_v5.py
  demo_cliff/tools/v5_plan.py demo_cliff/tools/find_faults.py
  demo_cliff/run_v8.sh demo_cliff/run_all.sh demo_cliff/env.sh
  $P/cliff_demo/geometry.py $P/cliff_demo/scenario.py $P/cliff_demo/walkers.py $P/cliff_demo/make_world_aws.py
  $P/cliff_demo/make_masks.py $P/cliff_demo/ir_guard.py $P/cliff_demo/cliff_detector.py $P/cliff_demo/safe_backup.py
  $P/setup.py $P/package.xml
  $P/launch/demo.launch.py $P/launch/sim.launch.py
  $P/urdf/servi.urdf.xacro $P/params/nav2.yaml
  $P/worlds/aws1.world $P/worlds/aws2.world
  $P/maps/aws1.pgm $P/maps/aws1.yaml $P/maps/aws2.pgm $P/maps/aws2.yaml
  $P/maps/aws?_m*_keepout_*
)
sha256sum "${FILES[@]}" > "$OUT" && echo "고정: $OUT ($(wc -l < "$OUT")개 파일)"
