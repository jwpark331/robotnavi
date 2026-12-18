#!/usr/bin/env bash
# 판정 기준 v10 16장 — 넓게(0.50 m) 그리고 카메라가 확인한 바닥만 푼다 (12-05 고정). 월드 1, 0.8 m/s, 어긋남 0, 시나리오 SAv(경유점).
#   ① P1ir · ② P3i · ②r P3ir × C0 · C3 × 시드 601–610 = 60회
#   ./run_v10_relax.sh SMOKE   → $RES/v10_RELAX_smoke   화면 확인 (① · ②r C0 시드 690, 판정에 안 씀)
#   ./run_v10_relax.sh CHECK   → $RES/v10_RELAX_check   장치 점검: 세 로봇 × C0 × 시드 631 (3회)
#   ./run_v10_relax.sh MAIN    → $RES/v10_RELAX         본 시험 60회 (고정 v10_RELAX_frozen.sha256 뒤에만)
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?SMOKE · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_RELAX_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_RELAX_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
M=0.50
run() {   # run 결과폴더 D S 로봇 시드
  local P=$1 g="w1-m050-d000-$2$3"
  [ -f "$P/$g/SAv_${4}_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SAv $4 $5" >> "$RES/v10_RELAX_run.log"
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g \
    SCENS=SAv CONDS=$4 SEEDS=$5 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_RELAX_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
SMOKE)
  P=$RES/v10_RELAX_smoke; mkdir -p "$P"; for c in ${SMOKE_ROBOTS:-P3ir P1ir}; do run "$P" D0 S0 $c ${SMOKE_SEED:-690}; done ;;
CHECK)
  P=$RES/v10_RELAX_check; mkdir -p "$P"
  for c in P1ir P3i P3ir; do run "$P" D0 S0 $c 631; done
  python3 tools/analyze_v10_relax.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_RELAX; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_relax.py --order | while read -r d s c k; do run "$P" $d $s $c $k; done; }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_RELAX_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_RELAX_run.log"
  python3 tools/analyze_v10_relax.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
