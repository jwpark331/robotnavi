#!/usr/bin/env bash
# 판정 기준 v10 H1 본 시험 (0.8 m/s, 정상 조건의 대가). 계획은 tools/v10_plan.py, 고정은 $RES/v10_frozen.sha256.
#   ./run_v10_h1.sh      # 월드 1, ①② × {m_cal(0.8), 0.50} × C0–C3 × 20 = 320회
# - 이미 result.json이 있는 회차는 건너뛰므로 끊겨도 다시 실행하면 이어서 돈다.
# - 고정 전에는 돌지 않는다: $RES/v10_frozen.sha256 해시가 없거나 맞지 않으면 멈춘다.
# - 금지구역은 몸 기준(CLIFF_KEEPOUT_WALL 기본 1) + 비용 띠(RING=true). 지도 · 마스크는 문 닫힘 월드로 만든 것 하나.
# - 경로가 한 번도 안 나오면 즉시 "길 없음"(CLIFF_NOPATH=1, 기준 v9 5장).
# - 장치 결함은 같은 시드로 다시 돌리고(최대 2번 더) 원본은 $RES/v10_H1_faults/에 보관 (v6–v8과 같은 규칙).
# 결과: $RES/v10_H1/<묶음>/SA_<로봇>_<시드>/  → $RES/v10_H1/analysis.md
cd "$(dirname "$0")"
RES=${RES:-results_$(hostname)}
if ! (cd .. && sha256sum --quiet -c "demo_cliff/$RES/v10_frozen.sha256"); then
  echo "고정 파일 해시가 없거나 맞지 않습니다: $RES/v10_frozen.sha256" >&2
  exit 1
fi
source env.sh
if [ -z "$DISPLAY" ] && [ -z "$WAYLAND_DISPLAY" ]; then
  echo "화면 변수(DISPLAY)가 없습니다. 없으면 Gazebo의 깊이카메라가 뜨지 않습니다 (11/05 스모크 시험)." >&2
  exit 1
fi
source /usr/share/gazebo/setup.sh
export GAZEBO_MODEL_PATH=$HOME/hunav_ws/src/hunav_gazebo_wrapper/media/models:$GAZEBO_MODEL_PATH
export GAZEBO_MODEL_DATABASE_URI=''
export CLIFF_AWS=1 CLIFF_WORLD=1 CLIFF_NOPATH=1 CLIFF_LIDAR_NOISE=0.01 VMAX=0.8   # v10: 최고 속도 0.8 m/s (Servi 제조사 안전 주행 상한)
echo "$(date '+%F %T') 시작" >> "$RES/v10_H1_run.log"
batch() {
  python3 tools/v10_plan.py order | while IFS=$'\t' read -r g s c k m d sl; do
    [ -f "$RES/v10_H1/$g/${s}_${c}_${k}/result.json" ] && continue
    echo "$(date '+%F %T') $g $s $c $k" >> "$RES/v10_H1_run.log"
    env $(python3 tools/v10_plan.py env "$d" "$sl") CLIFF_KEEPOUT_MARGIN=$m RING=true OUT=$RES/v10_H1/$g \
      SCENS=$s CONDS=$c SEEDS=$k NOREPORT=1 ./run_all.sh </dev/null
  done
}
batch
for pass in 1 2; do
  n=0
  for g in $(ls "$RES/v10_H1" 2>/dev/null); do
    [ -d "$RES/v10_H1/$g" ] || continue
    while IFS=$'\t' read -r d why; do
      [ -z "$d" ] && continue
      dst="$RES/v10_H1_faults/pass$pass/${g}_$(basename "$d")"
      mkdir -p "$(dirname "$dst")" && mv "$d" "$dst" && echo "$why" > "$dst/fault_reason.txt" && n=$((n + 1))
    done < <(python3 tools/analyze_v10_h1.py --faults "$RES/v10_H1/$g")
  done
  echo "== 결함 정리 $pass회차: $n개"
  [ "$n" -eq 0 ] && break
  batch
done
echo "$(date '+%F %T') 끝" >> "$RES/v10_H1_run.log"
python3 tools/analyze_v10_h1.py "$RES/v10_H1" > "$RES/v10_H1/analysis.md" && echo "→ $RES/v10_H1/analysis.md"
