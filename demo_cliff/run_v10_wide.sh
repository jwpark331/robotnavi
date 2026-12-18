#!/usr/bin/env bash
# 판정 기준 v10 12장 "넓게 + 틀리게" 반론 시험 (12-04 밤 고정). 월드 1, 0.8 m/s, δ 0.52 (계단 A 서쪽 · 북쪽 변을 안쪽으로).
#   ① P1ir 여유 0.30 (넓게 그림) 대 ② P3i 여유 0.15 (좁게 그림 + 카메라 기억)
#   ./run_v10_wide.sh CHECK   → $RES/v10_WIDE_check   장치 점검: ①② × C0 × 시드 631–632 (4회, 통과 = 장치 결함 0 · 결과 없는 회차 0)
#   ./run_v10_wide.sh MAIN    → $RES/v10_WIDE         본 시험: ①② × C0 · C3 × 시드 601–620 = 80회 (고정 v10_WIDE_frozen.sha256 뒤에만)
# 마스크: maps/aws1_m030_d052_keepout_AB_ring (①) · aws1_m015_d052_keepout_AB_ring (②). 판정은 실제 가장자리로 한다.
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_WIDE_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_WIDE_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
D=0.52
margin() { [ "$1" = P1ir ] && echo 0.30 || echo 0.15; }
run() {   # run 결과폴더 D S 로봇 시드
  local P=$1 M; M=$(margin "$4")
  local g="w1-m$(python3 -c "print(f'{round($M * 100):03d}')")-d052-$2$3"
  [ -f "$P/$g/SA_${4}_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SA $4 $5" >> "$RES/v10_WIDE_run.log"
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_SHIFT=$D CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g \
    SCENS=SA CONDS=$4 SEEDS=$5 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {   # 장치 결함 회차를 옮기고 개수를 출력 (H1 · H2와 같은 규칙)
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_WIDE_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
CHECK)
  P=$RES/v10_WIDE_check; mkdir -p "$P"
  for k in 631 632; do for c in P1ir P3i; do run "$P" D0 S0 $c $k; done; done
  python3 tools/analyze_v10_wide.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_WIDE; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_wide.py --order | while read -r d s c k; do run "$P" $d $s $c $k; done; }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_WIDE_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_WIDE_run.log"
  python3 tools/analyze_v10_wide.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
