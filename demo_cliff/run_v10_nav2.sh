#!/usr/bin/env bash
# 판정 기준 v10 18장 B — Nav2 기본 깊이 층(⑤i P2navi)과 비교. ②는 이미 돈 회차(12장 v10_WIDE · 14장 v10_S8)와 비교한다.
#   B1 앞으로 · 선 두 칸 어긋남: ⑤i × C0 · C3 × 시드 601–620 (SA, 여유 0.15, δ 0.52) = 40회
#   B2 계단 등지고 물러나기:    ⑤i × C0 · C3 × 시드 601–610 (S8d, 지점 1.10 m, 물러남 1.15–1.45, δ 0.52) = 20회
#   ./run_v10_nav2.sh SMOKE | CHECK | MAIN
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?SMOKE · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_NAV2_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_NAV2_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
run() {   # run 결과폴더 B1|B2 D S 시드
  local P=$1 B=$2 g="$2-w1-m015-d052-$3$4" sc ex
  if [ "$B" = B1 ]; then sc=SA; ex=""; else sc=S8d; ex="CLIFF_YIELD_D=1.10 CLIFF_YIELD_BACK=1.15,1.45"; fi
  [ -f "$P/$g/${sc}_P2navi_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $B $g $sc P2navi $5" >> "$RES/v10_NAV2_run.log"
  env $(python3 tools/v10_plan.py env $3 $4) $ex CLIFF_KEEPOUT_SHIFT=0.52 CLIFF_KEEPOUT_MARGIN=0.15 RING=true OUT=$P/$g \
    SCENS=$sc CONDS=P2navi SEEDS=$5 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_NAV2_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
SMOKE)
  P=$RES/v10_NAV2_smoke; mkdir -p "$P"; run "$P" B1 D0 S0 690; run "$P" B2 D0 S0 690 ;;
CHECK)
  P=$RES/v10_NAV2_check; mkdir -p "$P"; run "$P" B1 D0 S0 631; run "$P" B2 D0 S0 631
  python3 tools/analyze_v10_nav2.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_NAV2; mkdir -p "$P"
  batch() {
    for k in $(seq 601 620); do for ds in "D0 S0" "D1 S1"; do run "$P" B1 $ds $k; done; done
    for k in $(seq 601 610); do for ds in "D0 S0" "D1 S1"; do run "$P" B2 $ds $k; done; done
  }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_NAV2_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_NAV2_run.log"
  python3 tools/analyze_v10_nav2.py "$RES" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
