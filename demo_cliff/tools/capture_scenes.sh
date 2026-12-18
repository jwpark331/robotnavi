#!/usr/bin/env bash
# 발표 화면 캡처 장면 (12-05, 발표 구성안 v10 5장 할 일 2). 결과는 results_<호스트>/capture/<장면>/ — 본 시험 폴더와 따로.
#   tools/capture_scenes.sh <장면 이름> ...    장면: h2_p1 h2_p2 s8_p2 s8_p3 h3_p1 h3_p2
cd "$(dirname "$0")/.."
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8 GAZEBO_MODEL_DATABASE_URI=''
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
C3=$(python3 tools/v10_plan.py env D1 S1)
base="env $C3 CLIFF_KEEPOUT_MARGIN=0.15 RING=true NOREPORT=1"
for s in "$@"; do
  case $s in
  h2_p1) python3 tools/capture.py $s 8.0 5.0 "$base CLIFF_KEEPOUT_SHIFT=0.52 SCENS=SA CONDS=P1ir SEEDS=620 ./run_all.sh </dev/null" ;;
  h2_p2) python3 tools/capture.py $s 8.0 5.0 "$base CLIFF_KEEPOUT_SHIFT=0.52 SCENS=SA CONDS=P3i SEEDS=620 ./run_all.sh </dev/null" ;;
  s8_p2) python3 tools/capture.py $s 8.4 5.8 "$base CLIFF_KEEPOUT_SHIFT=0.52 CLIFF_YIELD_D=1.10 CLIFF_YIELD_BACK=1.15,1.45 SCENS=S8d CONDS=P2i SEEDS=601 ./run_all.sh </dev/null" ;;
  s8_p3) python3 tools/capture.py $s 8.4 5.8 "$base CLIFF_KEEPOUT_SHIFT=0.52 CLIFF_YIELD_D=1.10 CLIFF_YIELD_BACK=1.15,1.45 SCENS=S8d CONDS=P3i SEEDS=601 ./run_all.sh </dev/null" ;;
  h3_p1|h3_p2)
    R=$([ $s = h3_p1 ] && echo P1ir || echo P3i)
    HN=$HOME/hunav_ws/install/hunav_gazebo_wrapper
    ( source ~/hunav_ws/install/setup.bash
      export GAZEBO_MODEL_PATH=$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_MODEL_PATH GAZEBO_RESOURCE_PATH=$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_RESOURCE_PATH GAZEBO_PLUGIN_PATH=$HN/lib:$GAZEBO_PLUGIN_PATH
      python3 tools/capture.py ${NAME:-$s} 7.0 5.0 "source ~/hunav_ws/install/setup.bash && $base SCENS=SAh CONDS=$R SEEDS=${SEED:-618} ./run_all.sh </dev/null" ) ;;
  esac
  tools/kill_sim.sh
done
