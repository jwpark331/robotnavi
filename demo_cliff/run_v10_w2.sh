#!/usr/bin/env bash
# 판정 기준 v10 9장 — 월드 2 H2 재현 (0.8 m/s). 월드 1 H2 확인 시험(run_v10_h2.sh)과 같은 설계.
#   ./run_v10_w2.sh CAL     → $RES/v10_W2_cal     보정: ① SA m 0.15 × C0–C3 × 시드 651–660 → $RES/v10_W2_cal/calib.md (m_cal2)
#   ./run_v10_w2.sh CHECK   → $RES/v10_W2_check   장치 점검: ①② × C0 × δ {0.26, 0.52} × 시드 661–662 (m_cal2)
#   ./run_v10_w2.sh MAIN    → $RES/v10_W2         재현: ①② × C0 · C3 × δ {0.26, 0.52} × 시드 641–650 (고정 뒤에만)
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?CAL · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_W2_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_W2_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=2 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
mcal2() { tail -1 "$RES/v10_W2_cal/calib.md" | cut -f2; }
mtag() { python3 -c "print(f'{round($1 * 100):03d}')"; }
run() {   # run 결과폴더 m δ D S 로봇 시드
  local P=$1 g="w2-m$(mtag $2)-d$(mtag $3)-$4$5"
  [ -f "$P/$g/SA_${6}_$7/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SA $6 $7" >> "$RES/v10_W2_run.log"
  env $(python3 tools/v10_plan.py env $4 $5) CLIFF_KEEPOUT_SHIFT=$3 CLIFF_KEEPOUT_MARGIN=$2 RING=true OUT=$P/$g \
    SCENS=SA CONDS=$6 SEEDS=$7 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_W2_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
CAL)
  P=$RES/v10_W2_cal; mkdir -p "$P"
  batch() { for k in $(seq 651 660); do for ds in "D0 S0" "D0 S1" "D1 S0" "D1 S1"; do run "$P" 0.15 0 $ds P1ir $k; done; done; }
  batch; for pass in 1 2; do [ "$(refault "$P" "cal$pass")" -eq 0 ] && break; batch; done
  python3 tools/analyze_v10_w2.py --calib "$P" > "$P/calib.md"; tail -1 "$P/calib.md" ;;
CHECK)
  M=$(mcal2); P=$RES/v10_W2_check; mkdir -p "$P"
  for k in 661 662; do for D in 0.26 0.52; do for c in P1ir P3i; do run "$P" $M $D D0 S0 $c $k; done; done; done
  python3 tools/analyze_v10_w2.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  M=$(mcal2); P=$RES/v10_W2; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_w2.py --order | while read -r D d s c k; do run "$P" $M $D $d $s $c $k; done; }
  echo "$(date '+%F %T') 재현 시험 시작 (m_cal2 $M)" >> "$RES/v10_W2_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_W2_run.log"
  python3 tools/analyze_v10_w2.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
