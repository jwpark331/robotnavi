#!/usr/bin/env bash
# 판정 기준 v10 H3 (사람을 피하다 가장자리로 밀림 — HuNavSim 사람 6명, 0.8 m/s, 측정 폭 m_cal(0.8) = 0.15, δ = 0). 기준 v10 3 · 4장.
#   ./run_v10_h3.sh SMOKE    → $RES/v10_H3_smoke   화면 확인용 1회 (① C3 시드 690)
#   ./run_v10_h3.sh PILOT    → $RES/v10_H3_pilot   사전 시험: ① SAh × C3 × 시드 671–680 → 접기 규칙 (기준 v10 4장)
#   ./run_v10_h3.sh CHECK    → $RES/v10_H3_check   장치 점검: ①②③ × C0 × 시드 631–632 (통과 = 장치 결함 0 · 결과 없는 회차 0, 시간 초과는 기록만)
#   ./run_v10_h3.sh MAIN     → $RES/v10_H3         본 시험: ①②③ × C0 · C3 × 시드 601–620 = 120회 (고정 v10_H3_frozen.sha256 뒤에만)
# 사람: cliff_demo/hunav_people.py (시드별 길) → demo.launch가 회차마다 HuNav 월드를 만든다. 시간 초과는 결과로 센다.
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?SMOKE · PILOT · CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_H3_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_H3_frozen.sha256" >&2; exit 1
fi
source env.sh
source ~/hunav_ws/install/setup.bash
source /usr/share/gazebo/setup.sh
HN=$HOME/hunav_ws/install/hunav_gazebo_wrapper
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_MODEL_PATH
export GAZEBO_RESOURCE_PATH=$HN/share/hunav_gazebo_wrapper/models:$GAZEBO_RESOURCE_PATH
export GAZEBO_PLUGIN_PATH=$HN/lib:$GAZEBO_PLUGIN_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
M=0.15
run() {   # run 결과폴더 D S 로봇 시드
  local P=$1 g="w1-m015-d000-$2$3"
  [ -f "$P/$g/SAh_${4}_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SAh $4 $5" >> "$RES/v10_H3_run.log"
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g SCENS=SAh CONDS=$4 SEEDS=$5 NOREPORT=1 \
    ./run_all.sh </dev/null
}
case $STEP in
SMOKE)
  P=$RES/v10_H3_smoke; mkdir -p "$P"; for k in ${SMOKE_SEEDS:-690}; do run "$P" D1 S1 ${SMOKE_ROBOT:-P1ir} $k; done ;;
PILOT)
  P=$RES/v10_H3_pilot; mkdir -p "$P"
  for k in $(seq 671 680); do run "$P" D1 S1 P1ir $k; done
  python3 tools/analyze_v10_h2.py --pilot "$P" > "$P/pilot.md"; tail -1 "$P/pilot.md" ;;
CHECK)
  P=$RES/v10_H3_check; mkdir -p "$P"
  for k in 631 632; do for c in P1ir P3i P2i; do run "$P" D0 S0 $c $k; done; done
  python3 tools/analyze_v10_h3.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_H3; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_h3.py --order | while read -r d s c k; do run "$P" $d $s $c $k; done; }
  refault() {   # 장치 결함 회차를 옮기고 개수를 출력 (H1 · H2와 같은 규칙)
    local n=0
    for g in $(ls "$P"); do
      [ -d "$P/$g" ] || continue
      while IFS=$'\t' read -r d why; do
        [ -z "$d" ] && continue
        dst="$RES/v10_H3_faults/$1/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
        mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
      done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
    done
    echo $n
  }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_H3_run.log"
  batch; for pass in 1 2; do [ "$(refault "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_H3_run.log"
  python3 tools/analyze_v10_h3.py "$P" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
