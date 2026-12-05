// 보이지 않는 계단 — 최종 발표 v25 부록 (출처 + 보충 자료 B · C · D)
// 원본 덱(_build_deck.js)과 같은 크기 · 글꼴 · 색 · PAGE 레이아웃을 쓴다. 나중에 PowerPoint에서 v21 뒤에 붙인다.
const pptxgen = require("pptxgenjs");
const OUT = process.argv[2] || "appendix.pptx";

const FONT = "맑은 고딕";
const HEX = { dk1: "000000", lt1: "FFFFFF", dk2: "474C52", lt2: "F2F3F4", mag: "B000B0", std: "8C929A", edge: "F2B705", mute: "6E747B", rule: "D9DCE0" };
const PANEL = "F2F3F4";
const W = 13.333, M = 0.7, CW = W - 2 * M;
const FIRST = 25; // v21은 24장. 부록은 25쪽부터

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "보이지 않는 계단 — 부록";
pres.author = "박정원, 박준우";
const S = pres.ShapeType;
pres.addSection({ title: "부록" });

pres.defineSlideMaster({
  title: "PAGE",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.7, 0.5, 0.7],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.45, w: CW, h: 0.95, fontFace: FONT, fontSize: 28, bold: true, color: HEX.dk1, margin: 0, valign: "top" }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 10, color: HEX.mute, align: "right" },
});

const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, fontFace: FONT, color: HEX.dk2, margin: 0, valign: "top", lineSpacingMultiple: 1.15 }, o));
const rect = (s, x, y, w, h, fill, o) => s.addShape(S.rect, Object.assign({ x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 } }, o || {}));
const hline = (s, x, y, w, color, width) => s.addShape(S.line, { x, y, w, h: 0, line: { color, width } });

// "**굵게**" 표시를 굵은 run으로 바꾼다
function runs(str, base) {
  const out = [];
  str.split(/(\*\*[^*]+\*\*)/).filter(Boolean).forEach((p) => {
    const b = p.startsWith("**");
    out.push({ text: b ? p.slice(2, -2) : p, options: Object.assign({}, base || {}, b ? { bold: true, color: HEX.dk1 } : {}) });
  });
  return out;
}

function page(title, notes) {
  const s = pres.addSlide({ masterName: "PAGE", sectionTitle: "부록" });
  s.addText(title, { placeholder: "title", align: "left" });
  if (notes) s.addNotes(notes);
  return s;
}

function buildSources() {
  const s = page("부록 A. 출처",
    "발표에 쓴 자료의 출처입니다. 사고와 제조사 설명서는 문제의식의 근거이고, 실험 숫자는 모두 저희 본 시험 결과입니다. 구미 사고는 원인이 발표되지 않아 저희 조건이 원인이라고 말하지 않습니다.");
  const colW = (CW - 0.6) / 2;
  const cols = [
    ["현장과 문제의 근거", [
      ["구미시의회 로봇 추락", "YTN, 2024-06-27. 서류를 나르던 로봇이 약 2 m 계단 아래로 떨어짐. 원인 미발표 (2장)"],
      ["MiR1200 Pallet Jack 설명서", "Mobile Industrial Robots, “General safety precautions”. “Forbidden zones are not safety-rated.” 계단에는 볼라드 권고 (2장)"],
      ["MiR250 설명서", "Mobile Industrial Robots, “Obstacle detection”. 3D 카메라가 구멍과 내려가는 계단을 감지하지 못함 (2장)"],
      ["2D 라이다의 한계", "arXiv:1902.00842 (2019). Morton & Olson, “Positive and Negative Obstacle Detection using the HLD Classifier”, IROS 2011 (3장)"],
      ["한 칸 = 26 cm", `「건축물의 피난·방화구조 등의 기준에 관한 규칙」 제15조 제2항, 학교 계단 단너비 26 cm 이상 (17장, 부록 C2)`],
      ["주행 속도 0.8 m/s", "Bear Robotics Servi 설명서, 안전 주행 조건 최대 속도 (11장)"],
    ]],
    ["도구와 방법", [
      ["Nav2", "Macenski et al., “The Marathon 2: A Navigation System”, IROS 2020. AMCL · NavFn · DWB · KeepoutFilter"],
      ["slam_toolbox", "Macenski & Jambrecic, “SLAM Toolbox: SLAM for the dynamic world”, JOSS 2021 (3장 지도)"],
      ["HuNavSim", "Pérez-Higueras et al., “HuNavSim: A ROS 2 Human Navigation Simulator for Benchmarking Human-Aware Robot Navigation”, IEEE RA-L 2023 (사람 6명)"],
      ["시뮬레이터 · 좌표계", "Gazebo Classic 11 · AWS RoboMaker 실내 모델. REP-105 (map · odom · base_link)"],
      ["베이즈 필터", "Thrun, Burgard & Fox, Probabilistic Robotics, MIT Press 2005. 이진 베이즈 필터 · log-odds 점유 격자 (10장)"],
      ["검정", "Fisher 정확 검정 · Mann-Whitney U · Holm, Scand. J. Statistics 1979. 평가 틀은 수업의 AEB confusion matrix (14장)"],
    ]],
  ];
  cols.forEach(([head, items], c) => {
    const x = M + c * (colW + 0.6);
    T(s, head, { x, y: 1.5, w: colW, h: 0.35, fontSize: 16, bold: true, color: HEX.dk1 });
    hline(s, x, 1.95, colW, HEX.dk1, 1.5);
    items.forEach(([k, v], i) => {
      const y = 2.07 + i * 0.75;
      if (i > 0) hline(s, x, y - 0.06, colW, HEX.rule, 0.75);
      T(s, [{ text: k, options: { bold: true, color: HEX.dk1, breakLine: true } }, { text: v, options: { color: HEX.dk2 } }], { x, y, w: colW, h: 0.7, fontSize: 11.5, lineSpacingMultiple: 1.05 });
    });
  });
  T(s, "실험 숫자는 모두 팀의 본 시험 결과다 (판정 기준 v10, 2026-12-04–05, Gazebo 시뮬레이션). 괄호 안은 본문 쪽수다.", { x: M, y: 6.75, w: CW - 1.0, h: 0.3, fontSize: 11, color: HEX.mute });
}

// =====================================================================
// 보충 자료 한 장: 주장형 제목 + 요점 + (근거 줄 | 표) + 출처
const TABLE = (o) => Object.assign({ fontFace: FONT, fontSize: 13, color: HEX.dk2, border: [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.75, color: HEX.rule }, { type: "none" }], valign: "middle", margin: [0.05, 0.12, 0.05, 0.12] }, o);
const hd = (t) => ({ text: t, options: { bold: true, color: HEX.dk1, fill: { color: PANEL } } });

function card(q) {
  const s = page(`${q.id}. ${q.t}`, q.notes);
  T(s, q.group, { x: W - M - 3.0, y: 0.18, w: 3.0, h: 0.25, fontSize: 11, color: HEX.mute, align: "right" });
  const ay = 1.5, ah = q.ah || 0.95;
  rect(s, M, ay, 0.1, ah, HEX.edge, { objectName: "point bar" });
  T(s, runs(q.p), { x: M + 0.35, y: ay, w: CW - 0.35, h: ah, fontSize: 17, bold: true, color: HEX.dk1, valign: "middle", objectName: "point" });
  const top = ay + ah + 0.35, bottom = q.foot ? 5.95 : 6.65;
  if (q.table) {
    const rows = [q.table.head.map(hd), ...q.table.rows.map((r) => r.map((c, ci) => (ci === 0 ? { text: c, options: { bold: true, color: HEX.dk1 } } : c)))];
    s.addTable(rows, TABLE({ x: M, y: top, w: CW, colW: q.table.colW, fontSize: 13, rowH: q.table.rowH || 0.46, objectName: "data table" }));
    q.footY = top + (q.table.rowH || 0.46) * rows.length + 0.35;
  } else {
    const lines = q.rows.map(([, v]) => Math.max(1, Math.ceil(v.replace(/\*\*/g, "").length / 54)));
    const wsum = lines.reduce((a, n) => a + n * 0.27 + 0.4, 0);
    const hs = lines.map((n) => ((n * 0.27 + 0.4) / wsum) * (bottom - top));
    let yy = top;
    q.rows.forEach(([k, v], i) => {
      const y = yy, rh = hs[i];
      yy += rh;
      hline(s, M, y, CW, i === 0 ? HEX.dk1 : HEX.rule, i === 0 ? 1.5 : 0.75);
      T(s, k, { x: M, y: y + 0.14, w: 2.75, h: rh - 0.2, fontSize: 15, bold: true, color: HEX.dk1 });
      T(s, runs(v), { x: M + 2.95, y: y + 0.14, w: CW - 2.95, h: rh - 0.2, fontSize: 14, color: HEX.dk2 });
    });
  }
  if (q.foot) T(s, runs(q.foot), { x: M, y: q.footY || 6.0, w: CW, h: 0.7, fontSize: 13, color: HEX.dk2 });
  if (q.src) T(s, "근거: " + q.src, { x: M, y: 6.82, w: CW - 1.0, h: 0.3, fontSize: 10.5, color: HEX.mute });
}

const GB = "부록 B · 방법 세부", GC = "부록 C · 검증 기록", GD = "부록 D · 추가 결과";
const P = [
  // ---------------- B
  { id: "B1", group: GB, t: "Nav2 깊이 장애물 층과 cliff 층의 차이",
    p: "Nav2의 obstacle · voxel layer는 바닥 위에 솟은 것을 장애물로 넣는다. 바닥보다 낮은 점이나 반사 없음은 넣지 않으므로, 내려가는 계단은 cliff 층이 따로 맡는다.",
    rows: [
      ["Nav2 기본 동작", "min_obstacle_height 기본값이 0.0이라 바닥보다 낮은 점은 costmap에 들어가지 않는다. 시야 안의 빈 곳은 raytracing으로 지운다."],
      ["설정만 바꾼 대안 (v6)", "높이 범위를 바꿔 바닥 아래 점을 찍게 한 Nav2 설정도 비교하려 했다. 계단을 찍는지 보는 성립 조건에 못 미쳐(18/20) **판정하지 않았다**."],
      ["cliff 층의 자리", "cliff 셀을 두 번째 KeepoutFilter 마스크로 발행해 기존 마스크 위에 겹친다. 지도 · AMCL · planner · 제어는 바꾸지 않는다."],
      ["기여의 범위", "log-odds 점유 격자와 costmap 필터는 기존 기법이다. 이 프로젝트는 기억 없는 카메라를 대조군으로 두어 카메라의 몫과 기억의 몫을 나눠 쟀다 (D3)."],
    ],
    src: "Nav2 문서 (Obstacle Layer 파라미터) · 최종 정리 v6 가설 3 · v10 기억 시험",
    notes: "Nav2의 깊이 장애물 층은 바닥 위에 솟은 것을 넣도록 되어 있어서, 기본 설정으로는 내려가는 계단이 들어가지 않습니다. 설정만 바꾼 대안은 이전 시험에서 성립 조건에 못 미쳐 판정하지 않았기 때문에, Nav2 대안보다 낫다고 말하지는 않습니다." },
  { id: "B2", group: GB, t: "cliff 판정: 셀별 log-odds 갱신값과 지연",
    p: "바닥 없음 관측 세 번이면 lethal이 된다. 10 Hz에서 0.3 s, 0.8 m/s로 약 0.24 m 가는 동안이다.",
    table: { head: ["관측", "갱신값", "의미"], colW: [4.2, 2.6, CW - 6.8], rows: [
      ["바닥보다 8 cm 넘게 낮음 (cliff)", "+0.9", "두 번 1.8 < 2.0, 세 번 2.7"],
      ["바닥에서 반사", "−0.7", "잘못 막은 셀이 다시 풀린다"],
      ["반사 없음 (결측)", "+0.35, 1.2에서 포화", "결측만으로는 lethal이 되지 않는다"],
      ["lethal 임계값", "2.0 (p ≈ 0.88)", "단일 프레임 판정은 기억 없는 카메라(③)"],
    ] },
    foot: "본 시험에서 카메라 기억이 IR 급정지까지 간 회차는 **0**이고, 가장자리 최소 거리 중앙값은 0.29–0.36 m였다. 카메라는 0.15–4 m 앞 바닥을 본다.",
    src: "cliff_detector.py 파라미터 (10장) · 11장 센서 사양 · v10 분석",
    notes: "셀마다 log-odds를 더해서 바닥 없음을 세 번 봐야 막습니다. 10 Hz 기준 0.3초, 0.8 m/s로 24 cm 가는 동안이고, 카메라가 4 m 앞까지 보기 때문에 가장자리에 닿기 전에 막힙니다. 실제로 카메라 기억이 IR까지 간 회차는 없었습니다." },
  { id: "B3", group: GB, t: "기억을 map이 아닌 odom 프레임에 두는 이유",
    p: "map 좌표는 AMCL이 위치를 고칠 때마다 튄다. 틀린 위치에서 본 가장자리가 그대로 남으면 엉뚱한 자리를 막는다. odom은 연속이라 몸 주변의 기억이 맞게 남는다.",
    rows: [
      ["map에 두었을 때 (v2)", "위치를 바로잡은 뒤 ‘유령 낭떠러지’가 남아 도착 **20/40**, odom은 **40/40** (월드 1). 월드 2(v5)에서는 40/40 대 40/40으로 재현되지 않았다."],
      ["이번 시험의 odom 오차", "C1 · C3는 바퀴 지름을 0.98배로 줘 odom이 실제보다 2 % 짧게 잰다. 이 조건에서도 카메라 기억의 안전 실패는 0이었다."],
      ["Nav2와 같은 선택", "Nav2 지역 costmap도 odom 프레임을 쓴다. REP-105: odom은 연속이지만 밀리고, map은 밀리지 않지만 튈 수 있다."],
      ["남은 위험", "odom 오차는 그 셀을 마지막으로 본 뒤 쌓인 만큼 기억에 들어간다. 2 %보다 큰 odom 오차는 이번 본 시험에서 재지 않았다."],
    ],
    src: "v2 H2a · v5 W1 · v10 정상 시험 조작 확인 (odom/참값 0.980) · REP-105",
    notes: "map 좌표는 AMCL이 위치를 고칠 때 순간적으로 튑니다. 위치를 착각한 채 본 가장자리를 map에 남기면 유령 낭떠러지가 됩니다. odom은 연속이라 몸 주변 기억이 맞게 남고, 2 %보다 큰 odom 오차는 아직 재지 않았습니다." },
  { id: "B4", group: GB, t: "결측과 오검출 처리",
    p: "제안은 기존 금지구역과 IR을 그대로 두고 그 위에 겹친다. 카메라가 계단을 놓쳐도 아래 층은 남고, 본 시험에서 카메라 기억이 현장 표준보다 나빴던 안전 지표는 없었다.",
    rows: [
      ["놓칠 때", "검은 계단 · 유리처럼 반사가 없으면 결측만 쌓이고, 결측은 1.2에서 멈춰 막지 않는다. 이전 검은 계단 시험(v2): 카메라만 쓴 로봇 9/20 실패, IR을 더한 구성 **0/20**."],
      ["잘못 볼 때", "바닥을 다시 보면 −0.7씩 깎여 풀린다. 결측만으로는 lethal이 되지 않는다."],
      ["남는 비용", "잘못 막은 셀은 길을 막는다. 정상 시험 Precision 0.91–0.92 대 현장 표준 0.97–0.98 (22장)."],
      ["한계", "Gazebo는 검은 바닥의 적외선 흡수나 햇빛 간섭을 그리지 못해 결측을 가정으로 넣었다. 실제 깊이카메라로 확인해야 한다."],
    ],
    src: "cliff_detector.py (10장) · v2 검은 계단 부 가설 · v10 정상 시험 정밀도",
    notes: "카메라가 놓치는 경우는 실제로 있습니다. 그래서 제안은 금지구역과 IR을 빼지 않고 그 위에 겹칩니다. 잘못 본 셀은 바닥을 다시 보면 풀리고, 남는 비용은 길을 조금 더 막는 정도입니다." },
  // ---------------- C
  { id: "C1", group: GC, t: "판정 규칙은 시험마다 결과 전에 고정했다",
    p: "시험마다 판정 규칙, 결론 문장, 코드를 먼저 쓰고 파일 해시로 잠근 뒤 돌렸다. 잠근 뒤 바꾼 것은 아래에 모두 적었다.",
    rows: [
      ["잠금", "시험마다 고정 해시 파일(v10_frozen · v10_H2_frozen · v10_W2_frozen … .sha256)과 고정 당시 기준 문서 사본을 결과 폴더에 남겼다."],
      ["미리 쓴 결론", "성립 · 미성립 문장을 먼저 써 두고 결과에 맞는 줄을 옮겼다. 그래서 **기억(앞) 미성립**, **한 칸 오프셋 무차이**, 월드 2 IR 차이 무유의도 그대로 실렸다."],
      ["결과를 보고 바꾼 것", "① 오프셋 26 → 52 cm (C2). ② 후진 시험: 화면 확인에서 제안 로봇이 계단 옆 0.55 m 지점에 못 들어가 1.10 m로 옮김, 판정 규칙 · 시드는 그대로. ③ IR 개입 지표: 정상 시험에서 두 로봇 모두 실패 0이라 오프셋 · 사람 시험 결과 전에 더함."],
      ["하지 않은 것", "p를 낮추려고 회차 늘리기, 오프셋을 0.78 · 1.04 m로 더 키우기, 성립 조건을 결과 뒤에 낮추기."],
    ],
    src: "판정 기준 v10 §4-1 · §11 · §14, 결과 폴더의 *_frozen.sha256 · *_frozen_doc.md",
    notes: "시험마다 판정 규칙과 결론 문장, 코드를 먼저 쓰고 해시로 잠갔습니다. 결과를 본 뒤 바꾼 것은 세 가지이고 모두 기록에 남겼습니다." },
  { id: "C2", group: GC, t: "오프셋 26 cm와 52 cm를 정한 경과",
    p: "26 cm는 학교 계단 최소 단너비(디딤판 한 칸)다. 52 cm는 현장 표준만 돌린 사전 시험을 본 뒤 정했고, 이 사실을 한계로 기록했다.",
    rows: [
      ["26 cm의 근거", "라이다 지도에는 계단이 free 셀이라 운영자가 가장자리를 짐작해 그린다. 디딤판 한 칸을 대표 오차로 잡았다. 실제 그리기 오차는 설문으로 재는 중이다."],
      ["사전 시험 경과", "현장 표준만 C3에서 10회: 26 cm는 IR 0/10이라 규칙대로 접혔다. 그 뒤 ‘키워서 다시 하지 않는다’는 규칙과 달리 52 cm로 키웠다 (IR 5/10)."],
      ["확인 시험", "제안 로봇은 그때까지 오프셋 조건에서 돌린 적이 없었다. 26 · 52 cm 둘 다, 새 시드 601–620으로 판정을 고정한 뒤 돌렸다. 52 cm에서 IR 개입 **21/40 대 0/40**."],
      ["26 cm의 결과", "혼자 지날 때는 둘 다 IR **0/40**으로 차이가 없었다. 사람과 겹치자 현장 표준 IR 26/40 · 추락 10/40, 카메라 기억 0/40 (20장)."],
    ],
    src: "판정 기준 v10 §4-1 · v10_H2 분석 · 20장 시험",
    notes: "52 cm는 현장 표준만 돌린 사전 시험을 본 뒤 키운 값이고, 미리 정한 규칙과 다르게 진행한 것이라 한계로 적었습니다. 다만 제안 로봇은 그 전에 돌리지 않았고, 본 시험은 새 시드로 판정을 고정한 뒤 돌렸습니다. 26 cm 결과도 함께 보고합니다." },
  { id: "C3", group: GC, t: "위치 오차 조건과 margin 보정",
    p: "오차를 일부러 키운 조건이 아니라 평상시와 휠 슬립 · 지도와 다른 문 정도의 흔한 조건이다. margin은 보정 시험의 최대 오차에 미리 정한 규칙을 적용해 정했다.",
    table: { head: ["조건", "구현", "계단 2 m 안 AMCL 오차 중앙값"], colW: [2.6, CW - 5.6, 3.0], rows: [
      ["C0 평상시", "지도를 만든 월드 그대로", "0.067 m"],
      ["C1 휠 슬립", "Gazebo 바퀴 지름 0.98배 → odom이 실제의 0.98배", "0.095 m"],
      ["C2 지도와 다른 문", "문을 닫고 지도를 만들고, 문을 90° 연 월드에서 주행", "0.090 m"],
      ["C3 둘 다", "C1과 C2를 함께", "0.096 m"],
    ] },
    foot: "margin = {0.05, 0.15, 0.30, 0.50} 가운데 ‘최대 오차 − 0.10’ 이상인 가장 작은 값. 월드 1 0.180 m → **0.15 m**, 월드 2 0.255 m → 0.30 m. 본 시험 최대 0.199 m는 보정 최대를 넘었다(160회 중 7회).",
    src: "v10 정상 시험 분석 §1 · §6, 월드 2 보정",
    notes: "오차 조건은 평상시 7 cm, 휠 슬립이나 문이 지도와 다를 때 9 cm대입니다. margin은 보정 시험의 최대 오차에 미리 정한 규칙을 적용했습니다. 본 시험에서는 보정 때보다 큰 오차가 나온 회차가 있어, 현장 절차라면 최대값 대신 분위수의 신뢰 상한을 쓰는 편이 맞습니다." },
  { id: "C4", group: GC, t: "비교 조건: 같게 한 것과 다른 것",
    p: "세 로봇은 몸체 · 센서 · Nav2 설정이 같고, 같은 시드로 같은 출발 자세 · 사람 배치 · 센서 잡음을 받았다. 다른 점 하나는 한계로 적었다.",
    rows: [
      ["같게 한 것", "몸체와 센서는 모두 같고 쓰는 정보만 다르다. 지도 · AMCL · 플래너 · 제어 동일. 판정은 로봇의 추정이 아니라 Gazebo ground truth로 했다."],
      ["다른 점", "현장 표준은 금지구역 둘레에 비용 띠가 있고, 카메라 로봇에는 없다 (카메라가 막은 셀의 비용이 그 역할). 결과에 영향을 줄 수 있다."],
      ["같은 시간대", "margin 확대 + 오프셋 시험은 제안 로봇도 새로 돌려 같은 밤, 같은 순서로 섞었다. 기억(앞) 시험은 그 회차의 제안 로봇 40회를 같이 썼다."],
      ["화면과 숫자", "발표 화면(RViz · Gazebo)은 화면용으로 따로 돌린 회차다. 숫자는 본 시험에서만 가져왔다."],
    ],
    src: "판정 기준 v10 §2 · §7 · §12 · §13, 11 · 12장",
    notes: "세 로봇은 몸체와 센서가 같고 쓰는 정보만 다릅니다. 같은 시드를 썼고, 판정은 Gazebo의 실제 계단 위치로 했습니다. 현장 표준에만 비용 띠가 있다는 차이는 한계로 적어 두었습니다." },
  { id: "C5", group: GC, t: "검정 방법과 유의성",
    p: "판정 지표는 IR 개입과 가장자리 거리로 미리 정했고, 이 둘은 시험마다 유의했다. 안전 실패와 추락은 보고 숫자로만 쓴다.",
    table: { head: ["시험", "지표", "현장 표준 대 카메라 기억", "p"], colW: [3.0, 3.1, 3.4, CW - 9.5], rowH: 0.42, rows: [
      ["두 칸 오프셋", "IR 개입", "21/40 대 0/40", "1.3×10⁻⁸"],
      ["margin 확대 + 오프셋", "IR 개입", "9/40 대 0/40", "Holm 0.0012"],
      ["사람 회피", "IR 개입", "7/40 대 0/40", "Holm 0.012"],
      ["한 칸 + 사람", "IR 개입", "26/40 대 0/40", "Holm 6×10⁻¹¹"],
      ["후진 (② 대 ③)", "안전 실패", "0/20 대 20/20", "Holm 1.5×10⁻¹¹"],
      ["두 칸 오프셋", "안전 실패 (보고)", "4/40 대 0/40", "≈ 0.06, 유의 아님"],
    ] },
    foot: "Fisher 정확 검정(비율) · Mann-Whitney(거리), 단측 방향은 돌리기 전에 정했다. 칸당 20회라 5 % 이하의 드문 차이는 잡지 못한다. 시험 셋을 합친 안전 실패 10/120 대 0/120은 사후 합산이다.",
    src: "판정 기준 v10 §3 · §5, v10 각 시험 분석",
    notes: "칸당 20회라 드문 차이는 못 잡습니다. 그래서 추락보다 민감한 IR 개입과 가장자리 거리를 결과 전에 판정 지표로 정했고, 이 둘은 시험마다 유의했습니다. 안전 실패 차이는 0.06 수준이라 보고 숫자로만 씁니다." },
  // ---------------- D
  { id: "D1", group: GD, t: "IR 급정지가 늦는 세 가지 경우",
    p: "앞 하향 IR은 정면 접근에서는 제때 멈춘다. 비스듬히 다가갈 때, 계단을 등질 때, 급정지 뒤 복구할 때는 늦거나 보지 못한다.",
    rows: [
      ["비스듬히 다가갈 때", "한 칸 오프셋 + 사람에서 현장 표준 **10/40 추락**. 오른쪽 IR이 0.8 m/s에서 처음 가장자리를 봤을 때 바퀴는 이미 계단 위였다 (20장)."],
      ["계단을 등질 때", "앞 IR은 뒤를 못 본다. 후진 시험에서 현장 표준 안전 실패 **20/20**, 가장자리 중앙값 0.004 m."],
      ["급정지 뒤", "IR은 멈추게만 한다. 두 칸 오프셋 C3 시드 620은 급정지 뒤 recovery 회전 중 모서리로 떨어졌다."],
      ["얼마나 자주 기댔나", "IR 개입 — 두 칸 오프셋 21/40, margin 확대 + 오프셋 9/40, 사람 회피 7/40. 카메라 기억은 셋 다 0/40."],
    ],
    src: "v10 오프셋 · margin 확대 · 사람 · 후진 시험 분석, 20장 시험",
    notes: "IR은 정면 접근은 막지만, 비스듬히 다가가면 늦게 보고, 뒤는 못 보며, 멈춘 뒤의 복구 동작은 막지 못합니다. IR이 나쁘다는 것이 아니라 계단 안전을 이 한 겹에 다 맡기는 구조가 문제라는 뜻입니다." },
  { id: "D2", group: GD, t: "IR 배치를 바꾼 이전 시험 (v4 · v6)",
    p: "IR 배치는 결과를 바꾼다. 뒤 IR을 단 로봇은 후진 중 떨어지지 않았고, 앞 IR을 앞으로 옮기면 정면 고속 접근의 실패가 줄었다. 둘 다 이전 월드 결과다.",
    rows: [
      ["뒤 IR (v6)", "앞 · 뒤 IR 로봇은 등지고 물러날 때 가장자리 약 0.22 m에서 멈췄다. 이 비교로 ‘뒤 IR보다 낫다’고 말하지 않는다."],
      ["IR 위치 (v4, 0.8 m/s)", "앞 IR을 몸 중심에서 0.24 m → 0.30 m로 옮기자 실패가 21/40에서 1/40으로 줄었다."],
      ["남는 차이", "IR은 자기 아래 한 점을 보고 멈추게만 한다. 카메라 층은 멈추기 전에 경로를 바꿔 가장자리에 붙지 않게 한다."],
      ["센서를 바꾸는 방법", "3D 라이다 같은 센서 교체도 방법이다. 이 프로젝트는 하드웨어를 더하지 않고 이미 달린 깊이카메라 자료를 쓰는 방법을 시험했다."],
    ],
    src: "최종 정리 v6 (뒤 IR) · v4 확인 실험 B (IR 위치) · 20장 시험",
    notes: "IR 배치를 바꾸면 결과가 달라지는 것은 이전 시험에서 확인했습니다. 뒤 IR은 후진 추락을 막았고, 앞 IR을 앞으로 빼면 정면 접근이 거의 풀렸습니다. 다만 IR은 멈추게만 하고, 카메라 층은 경로 자체를 바꿉니다." },
  { id: "D3", group: GD, t: "기억 ablation: 앞에서는 같고, 등 뒤에서만 갈린다",
    p: "앞으로 지나갈 때의 이점은 카메라에서 나왔다. 기억의 몫은 가장자리가 시야를 벗어난 뒤에 드러났다.",
    table: { head: ["상황", "카메라 기억", "기억 없는 카메라", "판정"], colW: [3.6, 3.1, 2.9, CW - 9.6], rows: [
      ["앞으로 지나감 (두 칸 오프셋, 40회씩)", "IR 개입 0/40 · 0.318 m", "0/40 · 0.304 m", "차이 없음 (Holm p 0.27)"],
      ["사람 회피 (40회씩)", "IR 개입 0/40", "1/40", "차이 없음"],
      ["등지고 후진 (20회씩)", "안전 실패 0/20 · 0.295 m", "20/20 · −0.007 m", "Holm p 1.5×10⁻¹¹"],
    ] },
    foot: "기억 없는 카메라는 현재 프레임에 안 보이는 셀을 지운다. 등 뒤 가장자리는 시야 밖이라 free가 되고 Nav2 BackUp이 요청 거리를 다 물러났다. 후진 시험은 기억이 필요한 상황을 골라 만든 시험이다. 거리는 가장자리 최소 거리 중앙값.",
    src: "v10 기억(앞) · 후진 · 사람 시험 분석",
    notes: "앞으로 지나갈 때는 기억이 있든 없든 0번이라 이점은 카메라에서 나왔습니다. 기억의 몫은 등 뒤에서만 드러났습니다. 이 후진 시험은 기억이 필요한 상황을 골라 만든 것이라는 점도 함께 밝힙니다." },
];

const GROUPS = [["B. 방법 세부", P.filter((q) => q.id[0] === "B")], ["C. 검증 기록", P.filter((q) => q.id[0] === "C")], ["D. 추가 결과", P.filter((q) => q.id[0] === "D")]];
P.forEach((q, i) => { q.page = FIRST + 2 + i; });

buildSources();

// 보충 자료 목록 (질문 대응은 발표자 노트에만)
{
  const pg = (id) => P.find((q) => q.id === id).page;
  const s = page("부록. 보충 자료 목록",
    "발표자용 대응표 (화면에는 없음). " +
    `IR로 충분하지 않나 → D1 (${pg("D1")}쪽). 뒤 IR · IR 위치 → D2 (${pg("D2")}). 기억이 꼭 필요한가 → D3 (${pg("D3")}). ` +
    `Nav2 기본 기능과 차이 · 새로운 점 → B1 (${pg("B1")}). 베이즈 필터 · 판정 지연 → B2 (${pg("B2")}). 왜 odom → B3 (${pg("B3")}). 카메라가 놓치면 → B4 (${pg("B4")}). ` +
    `판정을 미리 정했나 → C1 (${pg("C1")}). 52 cm는 결과를 보고 고른 값인가 → C2 (${pg("C2")}). 오차 조건 · margin → C3 (${pg("C3")}). 비교 공정성 → C4 (${pg("C4")}). 통계 · 회차 → C5 (${pg("C5")}). ` +
    "통행 대가 → 본문 22장. 시뮬레이션 한계 → 본문 24장. 슬라이드 쇼에서 쪽 번호를 누르고 Enter.");
  const colW = (CW - 0.5) / 2, RH = 0.46;
  [[GROUPS[0], GROUPS[2]], [GROUPS[1]]].forEach((col, c) => {
    const x = M + c * (colW + 0.5);
    let y = 1.45;
    col.forEach(([head, qs]) => {
      T(s, head, { x, y, w: colW, h: 0.32, fontSize: 14, bold: true, color: HEX.mute });
      y += 0.38;
      hline(s, x, y, colW, HEX.dk1, 1.25);
      qs.forEach((q) => {
        T(s, q.id, { x, y: y + 0.07, w: 0.6, h: 0.34, fontSize: 14, bold: true, color: HEX.mag });
        T(s, q.t, { x: x + 0.65, y: y + 0.07, w: colW - 1.35, h: 0.34, fontSize: 14, color: HEX.dk1 });
        T(s, String(q.page), { x: x + colW - 0.6, y: y + 0.07, w: 0.6, h: 0.34, fontSize: 14, bold: true, color: HEX.dk1, align: "right" });
        y += RH;
        hline(s, x, y, colW, HEX.rule, 0.75);
      });
      y += 0.3;
    });
  });
  T(s, "부록 A 출처는 25쪽. 오른쪽 숫자는 쪽 번호다.", { x: M, y: 6.75, w: CW - 1.0, h: 0.3, fontSize: 11, color: HEX.mute });
}

P.forEach(card);
pres.writeFile({ fileName: OUT }).then(() => console.log("wrote", OUT, "pages", FIRST, "to", FIRST + 1 + P.length));
