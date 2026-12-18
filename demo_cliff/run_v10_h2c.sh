#!/usr/bin/env bash
# 판정 기준 v10 13장 기억의 몫 — H2 두 칸 틀림에서 ③ (12-04 23시 고정). 월드 1, 0.8 m/s, δ 0.52, 여유 0.15.
#   ③ P2i (단일 프레임 카메라) 만 돈다. ② P3i는 12장 본 시험(v10_WIDE, 같은 마스크 · 시드 · 코드)의 회차와 비교한다
#   ./run_v10_h2c.sh CHECK   → $RES/v10_H2C_check   장치 점검: ③ × C0 × 시드 631–632 (2회)
#   ./run_v10_h2c.sh MAIN    → $RES/v10_H2C         본 시험: ③ × C0 · C3 × 시드 601–620 = 40회 (고정 v10_H2C_frozen.sha256 뒤에만)
# 마스크: maps/aws1_m015_d052_keepout_AB_ring. 판정은 실제 가장자리로 한다.
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
STEP=${1:?CHECK · MAIN}
if [ "$STEP" = MAIN ] && ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_H2C_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_H2C_frozen.sha256" >&2; exit 1
fi
source env.sh
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8
D=0.52
margin() { echo 0.15; }
run() {   # run 결과폴더 D S 로봇 시드
  local P=$1 M; M=$(margin "$4")
  local g="w1-m$(python3 -c "print(f'{round($M * 100):03d}')")-d052-$2$3"
  [ -f "$P/$g/SA_${4}_$5/result.json" ] && return
  echo "$(date '+%F %T') $STEP $g SA $4 $5" >> "$RES/v10_H2C_run.log"
  env $(python3 tools/v10_plan.py env $2 $3) CLIFF_KEEPOUT_SHIFT=$D CLIFF_KEEPOUT_MARGIN=$M RING=true OUT=$P/$g \
    SCENS=SA CONDS=$4 SEEDS=$5 NOREPORT=1 ./run_all.sh </dev/null
}
refault() {   # 장치 결함 회차를 옮기고 개수를 출력 (H1 · H2와 같은 규칙)
  local P=$1 tag=$2 n=0
  for g in $(ls "$P"); do
    [ -d "$P/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_H2C_faults/$tag/${g}_$(basename "$d")"; mkdir -p "$(dirname "$dst")"
      mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$P/$g")
  done
  echo $n
}
case $STEP in
CHECK)
  P=$RES/v10_H2C_check; mkdir -p "$P"
  for k in 631 632; do run "$P" D0 S0 P2i $k; done
  python3 tools/analyze_v10_h2c.py --check "$P" > "$P/check.md"; tail -1 "$P/check.md" ;;
MAIN)
  P=$RES/v10_H2C; mkdir -p "$P"
  batch() { python3 tools/analyze_v10_h2c.py --order | while read -r d s c k; do run "$P" $d $s $c $k; done; }
  echo "$(date '+%F %T') 본 시험 시작" >> "$RES/v10_H2C_run.log"
  batch; for pass in 1 2; do [ "$(refault "$P" "main$pass")" -eq 0 ] && break; batch; done
  echo "$(date '+%F %T') 끝" >> "$RES/v10_H2C_run.log"
  python3 tools/analyze_v10_h2c.py "$RES" > "$P/analysis.md" && echo "→ $P/analysis.md" ;;
esac
