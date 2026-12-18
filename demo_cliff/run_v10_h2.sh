#!/usr/bin/env bash
# 판정 기준 v10 H2 (금지구역을 계단 안쪽으로 δ만큼 잘못 그린 경우, 0.8 m/s, 측정 폭 m_cal(0.8) = 0.15). 기준 v10 4 · 4-1장.
#   ./run_v10_h2.sh PILOT              → $RES/v10_H2_pilot         탐색: ① SA × C3 × 시드 671–680, δ = 0.26 (접기 규칙)
#   DELTA=0.52 ./run_v10_h2.sh PILOT   → $RES/v10_H2_pilot_d052    탐색: δ 사다리 (사용자 결정 12-04 07시)
#   ./run_v10_h2.sh CHECK              → $RES/v10_H2_check         장치 점검: ①② × C0 × δ {0.26, 0.52} × 시드 631–632
#   ./run_v10_h2.sh MAIN               → $RES/v10_H2               확인 시험: ①② × C0 · C3 × δ {0.26, 0.52} × 시드 601–620 (고정 뒤에만)
# 마스크: maps/aws1_m015_d<δ>_keepout_AB_ring (계단 A 서쪽 · 북쪽 변만 δ 안쪽, 띠도 그 선 기준). 판정은 실제 가장자리로 한다.
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?PILOT · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_H2_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_H2_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
M=0.15
dtag() { python3 -c "print(f'd{round($1 * 100):03d}')"; }
run() {   # run 결과폴더 δ D S 로봇 시드
  local P=$1 g="w1-m015-$(dtag $2)-$3$4"
  [ -f "$P/$g/SA_${5}_$6/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SA $5 $6" >> "$RES/v10_H2_run.log"
  env $(python3 tools/v10_plan.py env $3 $4) CLIFF_KEEPOUT_SHIFT=$2 CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g \
    SCENS=SA CONDS=$5 SEEDS=$6 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {   # 장치 결함 회차를 옮기고 개수를 출력 (H1과 같은 규칙)
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_H2_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
PILOT)
  D=${DELTA:-0.26}; T=$(dtag $D); SUF=$([ "$T" = d026 ] || echo "_$T")
  P=$RES/v10_H2_pilot$SUF; mkdir -p "$P"
  batch() { for k in $(seq 671 680); do run "$P" $D D1 S1 P1ir $k; done; }
  batch; for pass in 1 2; do [ "$(refault "$P" "pilot$SUF$pass")" -eq 0 ] && break; batch; done
  python3 tools/analyze_v10_h2.py --pilot "$P" > "$P/pilot.md"; tail -1 "$P/pilot.md" ;;
CHECK)
  P=$RES/v10_H2_check; mkdir -p "$P"
  for k in 631 632; do for D in 0.26 0.52; do for c in P1ir P3i; do run "$P" $D D0 S0 $c $k; done; done; done
  python3 tools/analyze_v10_h2.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_H2; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_h2.py --order | while read -r D d s c k; do run "$P" $D $d $s $c $k; done; }
  echo "$(date '+%F %T') 확인 시험 시작" >> "$RES/v10_H2_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_H2_run.log"
  python3 tools/analyze_v10_h2.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
