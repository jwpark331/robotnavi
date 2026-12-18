#!/usr/bin/env bash
# 판정 기준 v10 17장 A (계획: 발전 계획 1절) — 월드 1(aws1)을 6번 다시 매핑한다. 본 시험 지도 · 마스크는 건드리지 않는다.
# 바퀴 정상 3번 + 바퀴 2 % 미끄러짐(0.98) 3번, 실제 odom(스캔 매칭 켬), 라이다 잡음 0.01. 결과 $RES/v10_REMAP/map_<k>.{pgm,yaml}
cd "$(dirname "$0")/.."
RES=${RES:-results_$(hostname)}
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_LIDAR_NOISE=0.01 CLIFF_ODOM_SOURCE=0
export CLIFF_MAP_PATH_JSON=$PWD/ws/src/cliff_demo/worlds/aws1_map_path.json
P=$RES/v10_REMAP; mkdir -p "$P"
WORLD=$PWD/ws/install/cliff_demo/share/cliff_demo/worlds/aws1.world
for k in 1 2 3 4 5 6; do
  [ -f "$P/map_$k.yaml" ] && continue
  if [ $k -le 3 ]; then export CLIFF_ODOM_SCALE=1.0; else export CLIFF_ODOM_SCALE=0.98; fi
  echo "$(date '+%F %T') 매핑 $k (바퀴 배율 $CLIFF_ODOM_SCALE)" | tee -a "$P/run.log"
  tools/kill_sim.sh
  timeout 1200 ros2 launch cliff_demo mapping.launch.py map_path:="$PWD/$P/map_$k" world:="$WORLD" > "$P/mapping_$k.log" 2>&1
  echo "  → 종료 $? · $(ls "$P"/map_$k.* 2>/dev/null | wc -l)개 파일" | tee -a "$P/run.log"
done
tools/kill_sim.sh
python3 tools/analyze_remap_offset.py "$P" > "$P/analysis.md" && cat "$P/analysis.md"
