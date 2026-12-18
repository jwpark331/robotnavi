#!/usr/bin/env bash
# 기준 v10 9장 월드 2 재현 연쇄: 보정 → m_cal2 → δ 마스크 → 기준 문서 기입 → 장치 점검 → 고정 → 재현 시험(감시).
# 멈춤: m_cal2가 없거나 0.50(통로 막힘) · 장치 점검 실패 · 감시 이상. 끊겨도 다시 실행하면 이어서 돈다 (결과 있는 회차 건너뜀).
cd "$(dirname "$0")/.."
RES=results_$(hostname); DOC="../보이지 않는 계단 — 판정 기준 v10 초안 · 두 번째 안전층 (2026-12-04).md"
export DISPLAY=${DISPLAY:-:0}
echo "$(date +%T) 월드 2 보정"
v=$(./run_v10_w2.sh CAL 2>&1 | tail -1); echo "$v"
M=$(echo "$v" | cut -f2); E=$(echo "$v" | cut -f3)
if [ -z "$M" ] || [ "$M" = None ] || [ "$M" = 0.5 ]; then echo "$(date +%T) m_cal2 = $M → 멈춤 (사용자에게 묻기)"; exit 1; fi
MT=$(python3 -c "print(f'{round($M * 100):03d}')")
source env.sh
for d in 0.26 0.52; do CLIFF_AWS=1 CLIFF_WORLD=2 CLIFF_KEEPOUT_MARGIN=$M CLIFF_KEEPOUT_SHIFT=$d python3 -m cliff_demo.make_masks ws/src/cliff_demo/maps >/dev/null; done
(cd ws && colcon build --symlink-install --packages-select cliff_demo 2>&1 | tail -1)
ls ws/install/cliff_demo/share/cliff_demo/maps | grep -c "aws2_m${MT}_d0[25][26]_keepout_AB_ring.yaml"
grep -q "자동 기입: e_max2" "$DOC" || sed -i "s|^- \*\*보정:\*\* ① SA, 여유 0.15 m, 0.8 m/s, C0–C3 × 시드 651–660 (40회) → m_cal2|&\n  - 자동 기입: e_max2 = $E m → **m_cal2 = $M m** ($(date '+%m-%d %H:%M'), \`$RES/v10_W2_cal/calib.md\`)|" "$DOC"
echo "$(date +%T) 장치 점검 (m_cal2 $M)"
v=$(./run_v10_w2.sh CHECK 2>&1 | tail -1); cat $RES/v10_W2_check/check.md
[ "$v" = PASS ] || { echo "$(date +%T) 장치 점검 실패 → 멈춤"; exit 1; }
[ -f "$RES/v10_W2_frozen.sha256" ] || tools/freeze_v10_w2.sh || exit 1
echo "$(date +%T) 재현 시험 시작 → 감시"
setsid nohup ./run_v10_w2.sh MAIN >> $RES/v10_W2_stdout.log 2>&1 < /dev/null &
sleep 20
python3 tools/watch_run.py v10_W2 run_v10_w2.sh
while ps -eo cmd | grep -q "^bash ./run_v10_w2.sh MAIN"; do sleep 10; done
echo "$(date +%T) 연쇄 끝"
cat $RES/v10_W2/analysis.md 2>/dev/null
