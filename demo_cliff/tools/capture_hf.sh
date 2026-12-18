#!/usr/bin/env bash
# 발표 영상 재촬영 (12-07): 본 시험과 같은 설정으로 한 회차를 다시 돌리며 20 Hz 위 카메라로 녹화한다.
# 결과는 results_<호스트>/capture_hf/<장면>/try<번호>/ — 본 시험 폴더와 따로. 본 시험 결과 · 고정 파일은 건드리지 않는다.
#   tools/capture_hf.sh <장면 h2|wide|h3|s8> <로봇 P1ir|P3i> <시드> <시도 번호>
cd "$(dirname "$0")/.."
SC=$1 R=$2 K=$3 TRY=$4
RES=results_$(hostname)
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
C3=$(python3 tools/v10_plan.py env D1 S1)
M=0.15 D=0.52 S=SA
case $SC in
  h2) ;;
  wide) [ "$R" = P1ir ] && M=0.30 ;;
  h3) D=0 S=SAh
      source ~/hunav_ws/install/setup.bash
      HN=$HOME/hunav_ws/install/hunav_gazebo_wrapper
      export GAZEBO_MODEL_PATH=$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_MODEL_PATH
      export GAZEBO_RESOURCE_PATH=$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_RESOURCE_PATH
      export GAZEBO_PLUGIN_PATH=$HN/lib:$GAZEBO_PLUGIN_PATH ;;
  s8) S=S8d; export CLIFF_YIELD_D=1.10 CLIFF_YIELD_BACK=1.15,1.45 ;;
  *) echo "장면?" >&2; exit 1 ;;
esac
SHIFT=$([ "$D" = 0 ] && echo "" || echo "CLIFF_KEEPOUT_SHIFT=$D")
OUT=$RES/capture_hf/$SC/try$TRY
mkdir -p "$OUT"
tools/kill_sim.sh
HF=$OUT/${S}_${R}_${K}_hf
if [ -e "$HF" ] || [ -e "$OUT/${S}_${R}_${K}" ]; then echo "이미 있음: $OUT — 새 시도 번호를 쓰세요" >&2; exit 1; fi
env $C3 $SHIFT CLIFF_KEEPOUT_MARGIN=$M python3 tools/hf_capture.py "$HF" > "$OUT/${S}_${R}_${K}_hf.log" 2>&1 &
REC=$!
env $C3 $SHIFT CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$OUT SCENS=$S CONDS=$R SEEDS=$K NOREPORT=1 ./run_all.sh </dev/null
kill -INT $REC; sleep 2; kill -9 $REC 2>/dev/null
tools/kill_sim.sh
echo "hf frames: $(ls "$HF" 2>/dev/null | wc -l)"
