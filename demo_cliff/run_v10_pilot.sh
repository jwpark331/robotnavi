#!/usr/bin/env bash
# 판정 기준 v10 H1 사전 단계 (0.8 m/s 보정 · 장치 점검, 고정 전).
#   ./run_v10_pilot.sh CAL    → $RES/v10_pilot/CAL   보정: ① SA m 0.15 × (C1 · C3) × 시드 621–630 (C0 · C2는 P1 자료)
#   ./run_v10_pilot.sh CHECK  → $RES/v10_pilot/CHECK 장치 점검: ①② × m {0.05, m_cal, 0.50} × (C0 · C3) × 시드 631–632
#   (P1: 첫 설계의 문 확인 — C0 · C2 보정 자료로 쓴다)
# 통과 기준(미리 고정): CHECK — 끼임 · 시간 초과 0회 (0.50의 "길 없음"은 설계대로) → analyze_v10_h1.py --check
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?CAL 또는 CHECK}
P=$RES/v10_pilot/$STEP
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8   # v10: 0.8 m/s
run() {   # run M D S COND SEED
  local g="w1-m$(python3 -c "print(f'{int(round($1 * 100)):03d}')")-$2$3"
  [ -f "$P/$g/SA_${4}_$5/result.json" ] && return
  local t0=$(date +%s)
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_MARGIN=$1 RING=true OUT=$P/$g SCENS=SA CONDS=$4 SEEDS=$5 NOREPORT=1 \
    ./run_all.sh </dev/null
  echo "$g SA $4 $5 $(( $(date +%s) - t0 ))" >> "$P/wall_times.txt"
}
mkdir -p "$P"
if [ "$STEP" = CAL ]; then
  # 12-03 밤 배치 변경(벽 모서리 통로): 예전 P1 자료는 옛 배치라 네 조건 모두 새로 돈다
  for k in $(seq 621 630); do for ds in "D0 S0" "D1 S0" "D0 S1" "D1 S1"; do run 0.15 $ds P1ir $k; done; done
  python3 tools/analyze_v10_h1.py --calib "$P" > "$P/calib.md" && echo "→ $P/calib.md"
else
  MS=$(python3 -c "import sys; sys.path.insert(0, 'tools'); import v10_plan as V; print(' '.join(str(m) for m in V.margins()))")
  for k in 631 632; do for m in $MS; do for ds in "D0 S0" "D1 S1"; do for c in P1ir P3i; do run $m $ds $c $k; done; done; done; done
  python3 tools/analyze_v10_h1.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md"
fi
