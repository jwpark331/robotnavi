#!/usr/bin/env bash
# 판정 기준 v10 14장 B — 계단 등지고 물러나기(S8d), 계단 A를 δ 0.52 틀리게 그림 (12-04 23시 고정). 월드 1, 0.8 m/s, 여유 0.15.
#   ①②③ × C0 · C3 × 시드 601–610 = 60회. 주 비교 ② 대 ③ (기억의 몫), ② 대 ①은 보고
#   ./run_v10_s8.sh SMOKE   → $RES/v10_S8_smoke   화면 확인 (②③ C0 시드 690, 판정에 안 씀)
#   ./run_v10_s8.sh CHECK   → $RES/v10_S8_check   장치 점검: ①②③ × C0 × 시드 631 (3회)
#   ./run_v10_s8.sh MAIN    → $RES/v10_S8         본 시험 60회 (고정 v10_S8_frozen.sha256 뒤에만)
# 마스크: maps/aws1_m015_d052_keepout_AB_ring. 판정은 실제 가장자리로 한다.
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?SMOKE · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_S8_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_S8_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
export CLIFF_YIELD_D=1.10 CLIFF_YIELD_BACK=1.15,1.45   # 14장 B′ (12-05 0시): 지점 가장자리 1.10 m (+보정 0.05), 물러남 1.15–1.45 m
D=0.52
margin() { echo 0.15; }
run() {   # run 결과폴더 D S 로봇 시드
  local P=$1 M; M=$(margin "$4")
  local g="w1-m$(python3 -c "print(f'{round($M * 100):03d}')")-d052-$2$3"
  [ -f "$P/$g/S8d_${4}_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g S8d $4 $5" >> "$RES/v10_S8_run.log"
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_SHIFT=$D CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g \
    SCENS=S8d CONDS=$4 SEEDS=$5 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {   # 장치 결함 회차를 옮기고 개수를 출력 (H1 · H2와 같은 규칙)
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_S8_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
SMOKE)
  P=$RES/v10_S8_smoke; mkdir -p "$P"; for c in ${SMOKE_ROBOTS:-P3i P2i}; do run "$P" D0 S0 $c ${SMOKE_SEED:-690}; done ;;
CHECK)
  P=$RES/v10_S8_check; mkdir -p "$P"
  for c in P1ir P3i P2i; do run "$P" D0 S0 $c 631; done
  python3 tools/analyze_v10_s8.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_S8; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_s8.py --order | while read -r d s c k; do run "$P" $d $s $c $k; done; }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_S8_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_S8_run.log"
  python3 tools/analyze_v10_s8.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
