// 보이지 않는 계단 — 최종 발표 v11 (pptx)
// 디자인 기준: anthropics/skills frontend-design 가이드 (eyebrow 라벨 · 둥근 카드 키트 · 가운뎃점 나열 · 큰 숫자 + 작은 라벨을 피한다)
// 색은 주제에서 가져온다: 계단 논슬립 노랑 = 실제 가장자리, RViz 금지 칸 자홍 = 카메라 기억(제안), 회색 = 현장 표준
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const SKILL = process.argv[2];
const OUT = process.argv[3];
const IMG = path.join(__dirname, "img");
const { applyTheme } = require(path.join(SKILL, "scripts", "apply_theme.js"));

const FONT = "맑은 고딕";
const THEME = {
  name: "Stair Nosing",
  headFontFace: FONT,
  bodyFontFace: FONT,
  colors: {
    dk1: "000000", lt1: "FFFFFF", dk2: "474C52", lt2: "F2F3F4",
    accent1: "B000B0", accent2: "8C929A", accent3: "F2B705",
    accent4: "E3A9E3", accent5: "6E747B", accent6: "D9DCE0",
    hlink: "B000B0", folHlink: "6E747B",
  },
};
const HEX = THEME.colors;
const PANEL = "F2F3F4", GRID = "E3E5E8";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "보이지 않는 계단 — 최종 발표";
pres.author = "박정원, 박준우";
const C = pres.SchemeColor;
const S = pres.ShapeType;
const COL = { ink: C.text1, body: C.text2, mute: C.accent5, mag: C.accent1, std: C.accent2, edge: C.accent3 };
const W = 13.333, M = 0.7;
const NAME = { std: "현장 표준", mem: "카메라 기억", nomem: "기억 없는 카메라" };

pres.defineSlideMaster({ title: "BLACK", background: { color: HEX.dk1 }, objects: [] });
pres.defineSlideMaster({
  title: "PAGE",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.7, 0.5, 0.7],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.45, w: W - 2 * M, h: 0.95, fontFace: FONT, fontSize: 28, bold: true, color: COL.ink, margin: 0, valign: "top" }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 10, color: COL.mute, align: "right" },
});

function page(title, section, notes) {
  const s = pres.addSlide({ masterName: "PAGE", sectionTitle: section });
  s.addText(title, { placeholder: "title", align: "left" });
  if (notes) s.addNotes(notes);
  return s;
}
const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, fontFace: FONT, color: COL.body, margin: 0, valign: "top", lineSpacingMultiple: 1.15 }, o));
const rect = (s, x, y, w, h, fill, o) => { o = Object.assign({}, o || {}); const tr = o.transparency; delete o.transparency; const f = tr == null ? { color: fill } : { color: fill, transparency: tr }; return s.addShape(S.rect, Object.assign({ x, y, w, h, fill: f, line: { color: fill, width: 0 } }, o)); };
const hline = (s, x, y, w, color, width, dash) => s.addShape(S.line, { x, y, w, h: 0, line: { color, width, dashType: dash || "solid" } });
const vline = (s, x, y, h, color, width, dash) => s.addShape(S.line, { x, y, w: 0, h, line: { color, width, dashType: dash || "solid" } });
function arrow(s, x1, y1, x2, y2, color, width, dash) {
  const o = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), line: { color, width: width || 2, endArrowType: "triangle", dashType: dash || "solid" } };
  if (x2 < x1) o.flipH = true;
  if (y2 < y1) o.flipV = true;
  s.addShape(S.line, o);
}
// 위에서 본 계단: 왼쪽 변이 실제 가장자리 (노랑 논슬립 띠)
// 아래로 내려갈수록 디딤판이 어두워진다 (깊이 단서)
function shade(a, b, t) {
  const c = (h, k) => parseInt(h.substr(k, 2), 16);
  return [0, 2, 4].map((k) => Math.round(c(a, k) + (c(b, k) - c(a, k)) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
}
function stairsTop(s, x, y, w, h, n) {
  for (let i = 0; i < n; i++) {
    const tx = x + (w * i) / n;
    rect(s, tx, y, w / n, h, shade("DDE0E3", "A9AEB5", n > 1 ? i / (n - 1) : 0), { objectName: `tread ${i + 1}` });
    if (i > 0) vline(s, tx, y, h, "8C929A", 1.25);
  }
  rect(s, x, y, 0.07, h, HEX.accent3, { objectName: "real edge" });
}
// '보이지 않는 계단': 바닥은 검은 판(보인다), 계단은 점선 윤곽(안 보인다), 실제 가장자리만 노랑
function stairsGhost(s, x0, edge, xEnd, fy, bottom, step, rise, n, slab, lw, ghost) {
  let top = fy;
  rect(s, x0, fy, edge - x0, bottom - fy, ghost, { objectName: "ghost floor" });
  for (let i = 0; i < n; i++) {
    const tx = edge + i * step, ty = fy + (i + 1) * rise, tw = i === n - 1 ? xEnd - tx : step;
    rect(s, tx, ty, tw, bottom - ty, ghost, { objectName: `ghost step ${i + 1}` });
  }
  for (let i = 0; i < n; i++) {
    const tx = edge + i * step, ty = fy + (i + 1) * rise, tw = i === n - 1 ? xEnd - tx : step;
    vline(s, tx, top, ty - top, HEX.accent5, lw, "sysDot");
    hline(s, tx, ty, tw, HEX.accent5, lw, "sysDot");
    top = ty;
  }
  rect(s, x0, fy, edge - x0, slab, HEX.dk1, { objectName: "floor slab" });
  rect(s, edge - 0.34, fy - 0.07, 0.34, 0.07, HEX.accent3, { objectName: "real edge top" });
  rect(s, edge, fy - 0.07, 0.07, slab + 0.07, HEX.accent3, { objectName: "real edge riser" });
}
// 옆에서 본 계단 단면: 바닥 덩어리 + 계단 덩어리, 윗선은 검정, 실제 가장자리 모서리만 노랑
function stairsSide(s, x0, edge, xEnd, fy, bottom, step, rise, n, fill, lw) {
  rect(s, x0, fy, edge - x0, bottom - fy, fill, { objectName: "floor mass" });
  hline(s, x0, fy, edge - x0, HEX.dk1, lw);
  let top = fy;
  for (let i = 0; i < n; i++) {
    const tx = edge + i * step, ty = fy + (i + 1) * rise, tw = i === n - 1 ? xEnd - tx : step;
    rect(s, tx, ty, tw, bottom - ty, fill, { objectName: `step ${i + 1}` });
    vline(s, tx, top, ty - top, HEX.dk1, lw);
    hline(s, tx, ty, tw, HEX.dk1, lw);
    top = ty;
  }
  rect(s, edge - 0.32, fy - 0.035, 0.32, 0.07, HEX.accent3, { objectName: "real edge top" });
  rect(s, edge - 0.035, fy, 0.07, Math.min(0.3, rise), HEX.accent3, { objectName: "real edge riser" });
}
function robot(s, cx, cy, r, ir) {
  s.addShape(S.ellipse, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { color: HEX.dk1 }, line: { color: HEX.lt1, width: 1.5 }, objectName: "robot" });
  if (ir) {
    const d = 0.12, p = { up: [cx - d / 2, cy - r - d - 0.02], left: [cx - r - d - 0.02, cy - d / 2], right: [cx + r + 0.02, cy - d / 2] }[ir];
    s.addShape(S.ellipse, { x: p[0], y: p[1], w: d, h: d, fill: { color: HEX.lt1 }, line: { color: HEX.dk1, width: 1.25 }, objectName: "front IR" });
  }
}
function mark(s, x, y, t) {
  const d = 0.34;
  s.addShape(S.ellipse, { x: x - d / 2, y: y - d / 2, w: d, h: d, fill: { color: HEX.lt1 }, line: { color: HEX.dk1, width: 2 }, objectName: `mark ${t}` });
  T(s, t, { x: x - d / 2, y: y - d / 2, w: d, h: d, fontSize: 13, bold: true, color: COL.ink, align: "center", valign: "middle", lineSpacingMultiple: 1 });
}
function photo(s, file, x, y, w, pw, ph, marks, alt) {
  const CUT = 62; ph -= CUT; file = file.replace(".jpg", "_c.jpg");
  const h = (w * ph) / pw;
  s.addImage({ path: path.join(IMG, file), x, y, w, h, altText: alt, objectName: file });
  (marks || []).forEach(([px, py, t]) => mark(s, x + (w * px) / pw, y + (h * (py - CUT)) / ph, t));
  return h;
}
function key(s, x, y, items) { // 범례: [색, 글, 폭]
  let cx = x;
  items.forEach(([c, l, w]) => {
    rect(s, cx, y + 0.08, 0.32, 0.16, c);
    T(s, l, { x: cx + 0.42, y, w: (w || 2) - 0.45, h: 0.32, fontSize: 12, color: COL.body, valign: "middle", lineSpacingMultiple: 1 });
    cx += w || 2;
  });
}
const hd = (t, o) => ({ text: t, options: Object.assign({ bold: true, color: HEX.dk1, fill: { color: PANEL } }, o || {}) });
const TABLE = (o) => Object.assign({ fontFace: FONT, fontSize: 13, color: HEX.dk2, border: [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.75, color: "D9DCE0" }, { type: "none" }], valign: "middle", margin: [0.04, 0.12, 0.04, 0.12] }, o);
const chartBase = () => ({
  showTitle: false, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, catAxisLabelColor: HEX.dk2,
  valAxisLabelFontFace: "+mn-lt", valAxisLabelFontSize: 11, valAxisLabelColor: HEX.accent5,
  valGridLine: { color: "E6E8EB", size: 0.75 }, catGridLine: { style: "none" }, catAxisLineColor: "B9BEC4",
  showValue: true, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 12, dataLabelFontBold: true, dataLabelColor: HEX.dk1, showLegend: false,
});
const CSTD = HEX.accent2, CMEM = HEX.accent1, CNO = HEX.accent4;

// =====================================================================
// 1. 표지
pres.addSection({ title: "문제" });
{
  const s = pres.addSlide({ masterName: "PAGE", sectionTitle: "문제" });
  T(s, "보이지 않는 계단", { x: M, y: 1.7, w: 6.6, h: 1.2, fontSize: 56, bold: true, color: COL.ink, lineSpacingMultiple: 1 });
  T(s, "지도에 그린 금지구역이 어긋나면,\n무엇이 로봇을 계단에서 막아 주는가", { x: M, y: 3.05, w: 6.4, h: 1.1, fontSize: 22, color: COL.body });
  T(s, "로봇내비게이션 텀프로젝트 최종 발표\n박정원, 박준우\n2026년 12월 7일", { x: M, y: 5.35, w: 6, h: 1.1, fontSize: 14, color: COL.mute, lineSpacingMultiple: 1.3 });
  // 단면: 바닥, 계단, 논슬립, 그린 금지구역
  const fx = 7.4, fy = 3.9, edge = 9.7;
  stairsGhost(s, fx, edge, W, fy, 7.5, 0.62, 0.42, 5, 0.18, 2, "F2F3F4");
  rect(s, 9.0, fy - 0.66, 0.22, 0.14, HEX.dk1, { objectName: "lidar" });
  hline(s, 9.22, fy - 0.59, W - 9.22, HEX.dk1, 1.25, "dash");
  T(s, "라이다가 보는 높이", { x: W - 2.35, y: fy - 0.98, w: 2.1, h: 0.32, fontSize: 12, color: COL.body, align: "right" });
  s.addShape(S.roundRect, { x: 8.15, y: fy - 0.72, w: 1.0, h: 0.62, fill: { color: "E6E8EB" }, line: { color: HEX.dk1, width: 1.5 }, rectRadius: 0.12, objectName: "robot body" });
  s.addShape(S.ellipse, { x: 8.24, y: fy - 0.2, w: 0.22, h: 0.22, fill: { color: HEX.dk1 }, line: { color: HEX.lt1, width: 1 } });
  s.addShape(S.ellipse, { x: 8.84, y: fy - 0.2, w: 0.22, h: 0.22, fill: { color: HEX.dk1 }, line: { color: HEX.lt1, width: 1 } });
  vline(s, edge + 1.25, 1.6, 4.9, HEX.accent2, 2.25, "dash");
  T(s, "지도에 그린 금지구역", { x: edge + 1.38, y: 1.6, w: 2.0, h: 0.35, fontSize: 13, bold: true, color: COL.std });
  T(s, "실제 가장자리", { x: edge - 2.0, y: fy + 0.26, w: 1.85, h: 0.35, fontSize: 13, bold: true, color: COL.ink, align: "right" });
  s.addNotes("「보이지 않는 계단」 발표를 시작하겠습니다. 실내 로봇은 지도에 그려 둔 금지구역으로 계단을 피합니다. 그 금지구역이 실제 가장자리와 어긋나 있을 때 무엇이 로봇을 막아 주는지, 시뮬레이션으로 시험했습니다.");
}

// 2. 현장
{
  const s = page("계단 앞에서 현장은 무엇에 기대고 있나", "문제",
    "2024년 6월 구미시의회에서 서류를 나르던 로봇이 약 2 m 계단 아래로 떨어졌습니다. 원인은 발표되지 않았습니다. 제조사 설명서를 보면 업계 사정이 보입니다. MiR 설명서는 내려가는 계단을 확실히 감지하지 못한다고 쓰고, 금지구역은 안전 장치가 아니니 계단에는 차단물을 두라고 권합니다. 그런데 사람이 오가는 계단에는 차단물을 세울 수 없습니다. 그래서 현장에서는 지도에 그린 금지구역 하나가 방어의 전부인 경우가 많습니다.");
  const cols = [
    ["2024년 6월, 구미시의회", "서류를 나르던 로봇이\n약 2 m 계단 아래로 떨어졌다", "카메라와 라이다를 단 로봇이었다고 보도됐다. 원인은 발표되지 않았다."],
    ["MiR 이동 로봇 설명서", "“Forbidden zones are\nnot safety-rated.”", "내려가는 계단은 확실히 감지하지 못하니, 계단에는 차단물을 두라고 권한다."],
    ["사람이 쓰는 계단", "차단물을 세우면\n사람도 지나가지 못한다", "공공 건물의 계단은 막을 수 없다."],
  ];
  const cw = (W - 2 * M - 2 * 0.55) / 3, y = 1.75;
  cols.forEach(([k, h, d], i) => {
    const x = M + i * (cw + 0.55);
    hline(s, x, y, cw, HEX.dk1, 2);
    T(s, k, { x, y: y + 0.2, w: cw, h: 0.35, fontSize: 14, bold: true, color: COL.mute });
    T(s, h, { x, y: y + 0.65, w: cw, h: 1.15, fontSize: 21, bold: true, color: COL.ink, lineSpacingMultiple: 1.1 });
    T(s, d, { x, y: y + 1.95, w: cw, h: 0.95, fontSize: 14, color: COL.body });
  });
  rect(s, M, 5.05, 0.1, 1.15, HEX.accent3);
  T(s, "그래서 지도에 그린 금지구역 하나에\n계단 안전을 맡기는 경우가 많다.", { x: M + 0.35, y: 5.05, w: W - 2 * M - 0.35, h: 1.15, fontSize: 26, bold: true, color: COL.ink, valign: "middle", lineSpacingMultiple: 1.1 });
  T(s, "출처: YTN 2024-06-27, MiR1200 Pallet Jack “General safety precautions”, MiR250 “Obstacle detection”", { x: M, y: 6.55, w: W - 2 * M, h: 0.3, fontSize: 10, color: COL.mute });
}

// 3. 왜 금지구역을 그리나
{
  const s = page("2D 라이다로 만든 지도에는 계단이 빈 바닥으로 남는다", "문제",
    "왜 금지구역을 그리는지부터 보겠습니다. 2D 라이다는 바닥 위 한 높이의 평면만 잽니다. 내려가는 계단은 그 높이에 아무것도 없어서, 라이다로 만든 지도에 빈 바닥으로 찍힙니다. 오른쪽은 실험 건물을 로봇이 직접 돌며 slam_toolbox로 만든 지도입니다. 점선 안이 실제 계단인데, 복도와 똑같은 흰 칸으로 찍혔습니다. 경로 계획은 그 위로 길을 냅니다. 그래서 운영자가 지도 위에 금지구역을 덧그립니다. 실제 벽은 아니고 지도에만 있는 가상 벽입니다. 이 금지구역이 로봇을 지키려면 두 가지가 맞아야 합니다. 금지구역이 제자리에 그려졌고, 로봇이 지도 위 자기 위치를 정확히 알아야 합니다.");
  const px = M, py = 1.7, pw = 5.75, ph = 2.75;
  rect(s, px, py, pw, ph, PANEL, { objectName: "side view" });
  const fy = py + 1.95, edge = px + 3.2;
  stairsGhost(s, px + 0.2, edge, px + pw, fy, py + ph, 0.62, 0.18, 4, 0.1, 1.5, "E3E5E8");
  s.addShape(S.roundRect, { x: px + 1.0, y: fy - 0.72, w: 0.95, h: 0.6, fill: { color: "E6E8EB" }, line: { color: HEX.dk1, width: 1.25 }, rectRadius: 0.1, objectName: "robot side" });
  s.addShape(S.ellipse, { x: px + 1.08, y: fy - 0.2, w: 0.2, h: 0.2, fill: { color: HEX.dk1 }, line: { color: HEX.lt1, width: 1 } });
  s.addShape(S.ellipse, { x: px + 1.67, y: fy - 0.2, w: 0.2, h: 0.2, fill: { color: HEX.dk1 }, line: { color: HEX.lt1, width: 1 } });
  rect(s, px + 1.78, fy - 0.55, 0.22, 0.14, HEX.dk1, { objectName: "lidar" });
  const ly = fy - 0.48;
  hline(s, px + 2.0, ly, pw - 2.15, HEX.dk1, 1.5, "dash");
  T(s, "라이다가 재는 높이", { x: px + 2.05, y: ly - 0.38, w: 2.2, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
  T(s, "이 높이에는 계단이 없다", { x: edge + 0.15, y: ly + 0.1, w: 2.4, h: 0.3, fontSize: 12, color: COL.body });
  T(s, "옆에서 본 모습", { x: px + 0.2, y: py + 0.15, w: 2, h: 0.3, fontSize: 12, color: COL.mute });
  // 실제 지도: 실험 월드 1을 로봇이 slam_toolbox로 매핑한 aws1.pgm (계단 A 주변을 잘라 12배 확대, tools/mapcrop.py)
  const gx = M + pw + 0.6, gw = W - M - gx, gh = ph;
  const MX0 = 3.014, MX1 = 11.614, MY0 = 2.308, MY1 = 6.558;
  const X = (x) => gx + ((x - MX0) / (MX1 - MX0)) * gw, Y = (y) => py + ((MY1 - y) / (MY1 - MY0)) * gh;
  s.addImage({ path: path.join(IMG, "map_aws1.png"), x: gx, y: py, w: gw, h: gh, altText: "로봇이 2D 라이다와 slam_toolbox로 만든 실험 월드 지도. 계단 자리가 복도와 같은 빈칸으로 찍혔다", objectName: "slam map" });
  rect(s, gx, py, gw, gh, HEX.lt1, { transparency: 100, line: { color: "C9CED4", width: 0.75 } });
  // 덧그린 금지구역 (여유 0.15 m, 위치 맞음: aws1_m015_keepout_A)
  s.addShape(S.rect, { x: X(8.064), y: Y(5.558), w: X(11.164) - X(8.064), h: Y(2.858) - Y(5.558), fill: { color: HEX.accent2, transparency: 88 }, line: { color: HEX.accent5, width: 2, dashType: "dash" }, objectName: "drawn keepout" });
  // 실제 계단 A (geometry.VOIDS["A"] = 8.2, 3.0, 11.0, 5.4). 열린 변: 서쪽 전체, 북쪽 x 8.2–9.0
  s.addShape(S.rect, { x: X(8.2), y: Y(5.4), w: X(11.0) - X(8.2), h: Y(3.0) - Y(5.4), fill: { color: HEX.lt1, transparency: 100 }, line: { color: HEX.dk1, width: 1.5, dashType: "sysDot" }, objectName: "true stairs" });
  rect(s, X(8.2) - 0.03, Y(5.4), 0.06, Y(3.0) - Y(5.4), HEX.accent3, { objectName: "true edge west" });
  rect(s, X(8.2), Y(5.4) - 0.03, X(9.0) - X(8.2), 0.06, HEX.accent3, { objectName: "true edge north" });
  T(s, "점선 안이 실제 계단.\n지도에는 복도와 같은 빈칸", { x: X(3.3), y: Y(4.85), w: X(7.95) - X(3.3), h: 0.5, fontSize: 11.5, color: COL.ink, align: "right", lineSpacingMultiple: 1.05 });
  T(s, "회색 파선: 덧그린 금지구역 (가상 벽)", { x: X(3.3), y: Y(3.8), w: X(7.95) - X(3.3), h: 0.3, fontSize: 11.5, bold: true, color: COL.ink, align: "right" });
  T(s, "라이다는 한 높이의 평면만 잰다. 내려가는 계단은 그 평면에 아무것도 남기지 않는다.", { x: M, y: py + ph + 0.2, w: pw, h: 0.7, fontSize: 15, color: COL.body });
  T(s, "로봇이 라이다로 직접 만든 지도(slam_toolbox). 계단 칸이 빈칸이라 경로가 그 위로 난다. 그래서 금지구역을 덧그린다.", { x: gx, y: py + ph + 0.2, w: gw, h: 0.7, fontSize: 15, color: COL.body });
  hline(s, M, 5.55, W - 2 * M, "D9DCE0", 0.75);
  T(s, "이 금지구역이 로봇을 지키려면", { x: M, y: 5.7, w: 6, h: 0.4, fontSize: 15, bold: true, color: COL.ink });
  T(s, [{ text: "가정 1  ", options: { bold: true, color: HEX.dk1 } }, { text: "금지구역이 실제 가장자리 자리에 그려졌다" }], { x: M, y: 6.15, w: 6.0, h: 0.4, fontSize: 15 });
  T(s, [{ text: "가정 2  ", options: { bold: true, color: HEX.dk1 } }, { text: "로봇이 지도 위 자기 위치를 안다 (AMCL)" }], { x: M + 6.2, y: 6.15, w: W - 2 * M - 6.2, h: 0.4, fontSize: 15 });
}

// 4. 세 장면
{
  const s = page("현장에서 발생하는 세 가지 문제", "문제",
    "현장에서는 이 가정이 깨지는 장면이 셋 있습니다. 첫째, 금지구역이 실제 가장자리와 어긋나게 그려집니다. 둘째, 금지구역은 맞아도 사람을 비켜 가는 경로가 가장자리 쪽으로 붙습니다. 셋째, 길을 비켜 주려고 뒤로 물러날 때입니다. 등 뒤 계단의 금지구역이 어긋나 있으면 소프트웨어는 실제 가장자리 쪽을 빈 바닥으로 알고 물러나고, 앞을 보는 센서로는 뒤를 확인할 수 없습니다. 세 장면 모두 마지막에 남는 것은 앞 하향 IR 급정지입니다. 바퀴 앞 바닥이 사라지면 멈추는 장치이고, 이 발표에서는 여기까지 간 회차를 IR 개입이라고 부르겠습니다.");
  const pw = 3.8, ph = 2.75, gap = (W - 2 * M - 3 * pw) / 2, py = 1.7;
  const panels = [
    ["금지구역이 어긋난다", "금지구역이 실제 가장자리와 어긋나게 그려진다"],
    ["사람을 비켜 가다 붙는다", "금지구역은 맞아도, 사람을 비켜 가는 경로가 가장자리 쪽으로 붙는다"],
    ["등지고 물러난다", "어긋난 금지구역 탓에 등 뒤를 빈 바닥으로 알고 물러난다"],
  ];
  panels.forEach(([head, sub], i) => {
    const px = M + i * (pw + gap);
    rect(s, px, py, pw, ph, PANEL, { objectName: `scene ${i + 1}` });
    const ex = px + pw * 0.62;
    stairsTop(s, ex, py, px + pw - ex, ph, 4);
    if (i === 0) {
      vline(s, ex + 0.5, py, ph, HEX.accent5, 2.25, "dash");
      robot(s, ex - 0.28, py + 1.45, 0.2, "up");
      arrow(s, ex - 0.28, py + 2.5, ex - 0.28, py + 1.75, HEX.dk1, 1.5, "dash");
      T(s, "금지구역", { x: ex + 0.58, y: py + ph - 0.4, w: 0.9, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
    } else {
      vline(s, i === 2 ? ex + 0.5 : ex - 0.45, py, ph, HEX.accent5, 2.25, "dash");
      if (i === 1) {
        robot(s, ex - 0.18, py + 1.35, 0.2, "up");
        s.addShape(S.ellipse, { x: px + 0.55, y: py + 1.17, w: 0.36, h: 0.36, fill: { color: HEX.lt1 }, line: { color: HEX.dk1, width: 1.25 }, objectName: "person" });
        T(s, "사람", { x: px + 0.38, y: py + 1.57, w: 0.7, h: 0.3, fontSize: 12, color: COL.body, align: "center" });
        arrow(s, ex - 0.85, py + 1.35, ex - 0.42, py + 1.35, HEX.dk1, 1.5);
      } else {
        robot(s, ex - 0.32, py + 1.35, 0.2, "left");
        arrow(s, ex - 0.62, py + 0.75, ex - 0.18, py + 0.75, HEX.dk1, 1.5);
        T(s, "뒤로", { x: ex - 1.0, y: py + 0.45, w: 0.8, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
        s.addShape(S.ellipse, { x: px + 0.45, y: py + 1.17, w: 0.36, h: 0.36, fill: { color: HEX.lt1 }, line: { color: HEX.dk1, width: 1.25 } });
      }
    }
    T(s, head, { x: px, y: py + ph + 0.2, w: pw, h: 0.4, fontSize: 19, bold: true, color: COL.ink });
    T(s, sub, { x: px, y: py + ph + 0.65, w: pw, h: 0.7, fontSize: 14, color: COL.body });
  });
  key(s, M, 5.95, [[HEX.accent3, "실제 가장자리", 2.2], [HEX.accent5, "그린 금지구역 (점선)", 3.0]]);
  T(s, "세 장면 모두 마지막에 남는 것은 앞 하향 IR 급정지 하나다. 이 급정지까지 간 회차를 ‘IR 개입’으로 센다.", { x: M, y: 6.4, w: W - 2 * M, h: 0.4, fontSize: 16, bold: true, color: COL.ink });
}

// 5. 넓게 그리면?
{
  const s = page("금지구역을 넓게 그리면 계단 옆 통로가 닫힌다", "문제",
    "그럼 넓게 그리면 되지 않느냐는 질문이 먼저 나옵니다. 금지구역을 맞게 그린 상태에서 여유 폭만 바꿔 봤습니다. 여유 0.15 m에서는 80번 모두 도착했습니다. 0.50 m로 넓히자 80번 모두 도착하지 못했습니다. 계단 옆 통로가 금지구역에 덮여 경로 계획이 길을 찾지 못했습니다. 0.15 m는 보정 시험에서 잰 위치 오차로 정한 값입니다. 좁게 그리면 금지구역이 어긋날 때 위험하고, 넓게 그리면 길이 막힙니다. 금지구역의 폭만 만져서는 둘 다 잡을 수 없습니다.");
  T(s, "현장 표준 로봇, 금지구역은 맞게 그림. 도착 회차 (80회 중)", { x: M, y: 1.7, w: 6.5, h: 0.35, fontSize: 14, color: COL.mute });
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels: ["여유 0.15 m", "여유 0.50 m"], values: [80, 0] }], Object.assign(chartBase(), {
    x: M, y: 2.1, w: 5.4, h: 3.6, barDir: "col", barGapWidthPct: 90, chartColors: [CSTD], dataLabelPosition: "outEnd",
    valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 20, dataLabelFontSize: 18, catAxisLabelFontSize: 14, objectName: "width chart",
  }));
  const x = M + 6.0, w = W - M - x, sh = 1.6;
  [["여유 0.15 m", 0.15, "길이 열린다"], ["여유 0.50 m", 0.5, "길이 없다"]].forEach(([lab, m, res], i) => {
    const y = 1.75 + i * (sh + 0.35);
    rect(s, x, y, w, sh, PANEL, { objectName: `corridor ${lab}` });
    rect(s, x, y, w, 0.2, HEX.dk2);
    const ex = x + w * 0.6;
    stairsTop(s, ex, y + 0.2, x + w - ex, sh - 0.2, 4);
    const kw = m * 2.4;
    rect(s, ex - kw, y + 0.2, kw, sh - 0.2, HEX.accent2, { transparency: 45, objectName: "keepout margin" });
    robot(s, x + 0.55, y + 0.95, 0.17);
    if (i === 0) arrow(s, x + 0.8, y + 0.95, ex - kw - 0.1, y + 0.95, HEX.dk1, 2);
    else { arrow(s, x + 0.8, y + 0.95, ex - kw - 0.3, y + 0.95, HEX.accent5, 2, "dash"); T(s, "✕", { x: ex - kw - 0.35, y: y + 0.72, w: 0.4, h: 0.45, fontSize: 22, bold: true, color: COL.ink, align: "center", valign: "middle" }); }
    T(s, `${lab}, ${res}`, { x: x + 0.2, y: y + 0.3, w: 3.2, h: 0.32, fontSize: 13, bold: true, color: COL.ink });
  });
  T(s, "회색 띠가 금지구역 여유 폭이다. 0.50 m에서는 경로 계획(NavFn)이 지나갈 칸을 찾지 못해 네 조건 모두 ‘길 없음’으로 끝났다.", { x, y: 5.4, w, h: 0.6, fontSize: 13, color: COL.body });
  rect(s, M, 6.2, 0.1, 0.6, HEX.accent3);
  T(s, "좁게 그리면 금지구역이 어긋날 때 위험하고, 넓게 그리면 길이 막힌다.", { x: M + 0.35, y: 6.2, w: W - 2 * M - 0.35, h: 0.6, fontSize: 20, bold: true, color: COL.ink, valign: "middle" });
}

// 6. 기존 방법
pres.addSection({ title: "질문" });
{
  const s = page("지금 쓰는 방법은 세 장면을 다 막지 못하거나 길을 막는다", "질문",
    "제안으로 가기 전에, 지금 쓸 수 있는 방법을 세 장면에 대어 봤습니다. 물리 차단물은 다 막지만 사람도 못 지나갑니다. 금지구역은 어긋나거나 빠지면 뚫립니다. 넓게 그리면 통로가 닫히고, 앞 IR은 마지막 순간에만 막고 뒤를 못 봅니다. 통행을 열어 둔 채 세 장면을 모두 막는 방법이 비어 있고, 이 빈칸을 채우는 것이 저희 주제입니다. 표는 설계상 기대이고, 실제로 막았는지는 결과에서 회차로 확인하겠습니다.");
  const O = { text: "○", options: { align: "center", bold: true, color: HEX.dk1, fontSize: 22 } };
  const X = { text: "✕", options: { align: "center", color: HEX.accent2, fontSize: 20 } };
  const D = { text: "△", options: { align: "center", color: HEX.accent5, fontSize: 20 } };
  const Om = { text: "○", options: { align: "center", bold: true, color: HEX.accent1, fontSize: 22 } };
  const Dm = { text: "△", options: { align: "center", color: HEX.accent1, fontSize: 20 } };
  const name = (t, c) => ({ text: t, options: { bold: true, color: c || HEX.dk1, fontSize: 16 } });
  const rows = [
    [hd(""), hd("금지구역이 어긋나도", { align: "center" }), hd("비켜 가도", { align: "center" }), hd("등 뒤 계단도", { align: "center" }), hd("사람과 로봇이 지나간다", { align: "center" })],
    [name("물리 차단물"), O, O, O, X],
    [name("금지구역"), X, D, X, O],
    [name("금지구역을 넓게"), X, D, X, X],
    [name("앞 하향 IR"), D, D, X, O],
    [name("카메라 기억 (제안)", HEX.accent1), Om, Om, Om, Dm],
  ];
  s.addTable(rows, TABLE({ x: M + 0.6, y: 1.8, w: W - 2 * M - 1.2, colW: [3.3, 2.0, 2.0, 2.0, W - 2 * M - 1.2 - 9.3], rowH: 0.66, objectName: "methods" }));
  T(s, "○ 막는다   △ 마지막 순간에만, 또는 일부만   ✕ 못 막는다 / 길이 막힌다", { x: M + 0.6, y: 5.95, w: 9, h: 0.35, fontSize: 13, color: COL.body });
  T(s, "표는 설계상 기대다. 실제로 막았는지는 결과에서 회차로 확인한다.", { x: M + 0.6, y: 6.35, w: 9, h: 0.35, fontSize: 13, color: COL.mute });
}

// 7a. 금지구역이 어긋나는 이유 (그림 셋)
{
  const s = page("현장에서 금지구역이 어긋나는 세 가지 이유", "질문",
    "현장에서 금지구역이 어긋나는 이유는 셋입니다. 첫째, 라이다 지도에는 계단이 빈 바닥이라 운영자가 가장자리를 짐작해서 그립니다. 둘째, 지도 자체가 실제와 다를 수 있습니다. SLAM은 긴 복도에서 오차가 쌓여 지도가 휘고, 지도를 다시 만들면 원점이 바뀌는데 예전 금지구역을 그대로 쓰면 통째로 밀립니다. 셋째, 그림과 지도가 맞아도 로봇이 자기 위치를 틀리게 알면 금지구역이 로봇에게는 그만큼 밀려 보입니다. 바퀴가 미끄러지거나 문이 지도와 다를 때이고, 이 실험에서 계단 2 m 안 위치 추정 오차는 0.07에서 0.10 m였습니다. 이 가운데 첫째와 셋째를 시험했고, 둘째는 시험하지 않았습니다. 그렇다고 넓게 그려 덮으면 계단 옆 통로가 닫힌다는 것을 앞에서 보셨습니다.");
  const pw = 3.8, ph = 2.45, gap = (W - 2 * M - 3 * pw) / 2, py = 1.7;
  const items = [
    ["가장자리를 짐작해 그린다", "라이다 지도에는 계단이 빈 바닥이라, 운영자가 눈으로 짐작해 그린다."],
    ["지도가 실제와 다르다", "SLAM 오차가 쌓여 지도가 휘거나, 다시 만든 지도에 예전 금지구역을 그대로 쓴다."],
    ["로봇이 자기 위치를 틀리게 안다", "바퀴 미끄러짐, 지도와 다른 문. 계단 2 m 안 AMCL 오차 0.07–0.10 m (이 실험)."],
  ];
  items.forEach(([head, sub], i) => {
    const px = M + i * (pw + gap);
    rect(s, px, py, pw, ph, PANEL, { objectName: `cause ${i + 1}` });
    const ex = px + pw * 0.62;
    stairsTop(s, ex, py, px + pw - ex, ph, 4);
    if (i === 0) {
      vline(s, ex + 0.5, py, ph, HEX.accent5, 2.25, "dash");
      T(s, "짐작", { x: ex + 0.58, y: py + ph - 0.4, w: 0.8, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
      robot(s, ex - 0.6, py + 1.2, 0.2, "right");
    } else if (i === 1) {
      s.addShape(S.line, { x: ex - 0.45, y: py, w: 1.05, h: ph, flipH: true, line: { color: HEX.accent5, width: 2.25, dashType: "dash" }, objectName: "warped keepout" });
      T(s, "휜 지도에 그린 금지구역", { x: px + 0.15, y: py + 0.12, w: ex - px - 0.6, h: 0.5, fontSize: 12, bold: true, color: COL.ink });
      robot(s, ex - 0.95, py + 1.5, 0.2, "right");
    } else {
      vline(s, ex - 0.3, py, ph, HEX.accent5, 2.25, "dash");
      robot(s, ex - 0.2, py + 1.45, 0.2, "right");
      s.addShape(S.ellipse, { x: ex - 1.35, y: py + 1.25, w: 0.4, h: 0.4, fill: { color: HEX.lt1, transparency: 100 }, line: { color: HEX.dk1, width: 1.5, dashType: "dash" }, objectName: "believed pose" });
      T(s, "로봇이 믿는 위치", { x: px + 0.15, y: py + 0.75, w: 1.9, h: 0.3, fontSize: 12, color: COL.body });
      T(s, "실제 위치", { x: ex + 0.1, y: py + 1.8, w: 1.2, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
    }
    T(s, head, { x: px, y: py + ph + 0.2, w: pw, h: 0.4, fontSize: 19, bold: true, color: COL.ink });
    T(s, sub, { x: px, y: py + ph + 0.65, w: pw, h: 0.95, fontSize: 14, color: COL.body });
  });
  key(s, M, 5.55, [[HEX.accent3, "실제 가장자리", 2.2], [HEX.accent5, "그린 금지구역 (점선)", 3.0]]);
  rect(s, M, 6.0, 0.1, 0.5, HEX.accent3);
  T(s, "넓게 그려 덮기도 어렵다. 여유 0.50 m에서 계단 옆 통로가 닫혔다.", { x: M + 0.35, y: 6.0, w: W - 2 * M - 0.35, h: 0.5, fontSize: 18, bold: true, color: COL.ink, valign: "middle" });
  T(s, "이 실험에서는 첫째(그리기 오차 0.26, 0.52 m)와 셋째(C1, C2, C3)를 시험했다. 둘째는 시험하지 않았다.", { x: M, y: 6.62, w: W - 2 * M, h: 0.3, fontSize: 11.5, color: COL.mute });
}

// 7b. 카메라 기억이 어긋남을 덜 타는 이유
{
  const s = page("카메라 기억은 본 자리에 남아 이 어긋남을 덜 탄다", "질문",
    "카메라 기억은 이 어긋남을 덜 탑니다. 왼쪽 그림에서 회색이 어긋나게 그린 금지구역이고, 자홍 칸이 카메라 기억이 칠한 칸입니다. 첫째, 사람이 그린 그림이 아니라 깊이카메라가 실제 가장자리를 본 자리에 칸을 칠합니다. 둘째, 지도가 아니라 로봇의 주행 기록 기준으로 저장해서 그리기 오차와는 상관이 없습니다. 다만 주행 기록도 바퀴가 미끄러지면 밀리니, 덜 탄다고 말씀드립니다. 셋째, 지나오며 본 가장자리는 돌아서도 남아서 앞 센서가 못 보는 뒤쪽을 막습니다. 그래서 질문은 이것입니다. 금지구역은 그대로 두고 카메라 기억을 더하면 세 장면을 막을 수 있는가.");
  const px = M, py = 1.75, pw = 5.6, ph = 4.6;
  rect(s, px, py, pw, ph, PANEL, { objectName: "memory vs keepout" });
  const ex = px + pw * 0.55;
  stairsTop(s, ex, py, px + pw - ex, ph, 4);
  const kx = ex + 0.75;
  rect(s, kx, py, px + pw - kx, ph, HEX.accent2, { transparency: 45, objectName: "drawn keepout" });
  vline(s, kx, py, ph, HEX.accent5, 2.25, "dash");
  for (let j = 0; j < 10; j++) rect(s, ex + 0.08, py + 0.3 + j * 0.4, 0.32, 0.34, HEX.accent1, { transparency: 25, objectName: "memory cell" });
  robot(s, ex - 1.1, py + 2.3, 0.26, "right");
  T(s, "자홍: 카메라 기억이\n본 자리에 칠한 칸", { x: px + 0.25, y: py + 0.25, w: ex - px - 0.5, h: 0.6, fontSize: 13, bold: true, color: COL.mag });
  T(s, "회색 파선: 지도에 그린\n금지구역 (어긋남)", { x: px + 0.25, y: py + ph - 0.85, w: ex - px - 0.5, h: 0.6, fontSize: 13, bold: true, color: COL.ink });
  const R = px + pw + 0.6, RW = W - M - R;
  const adv = [
    ["본 자리에 칠한다", "깊이카메라가 실제 가장자리를 보고 칸을 칠한다. 사람이 그린 그림을 거치지 않는다."],
    ["로봇 기준으로 남긴다", "지도가 아니라 로봇의 주행 기록(odom) 기준으로 저장한다. 그리기 오차와는 상관이 없다."],
    ["등 뒤에도 남는다", "지나오며 본 가장자리는 돌아서도 남아, 앞 센서가 못 보는 뒤쪽을 막는다."],
  ];
  adv.forEach(([h, b], i) => {
    const y = py + i * 1.5;
    hline(s, R, y, RW, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, h, { x: R, y: y + 0.18, w: RW, h: 0.45, fontSize: 20, bold: true, color: COL.ink });
    T(s, b, { x: R, y: y + 0.68, w: RW, h: 0.75, fontSize: 15, color: COL.body });
  });
  hline(s, R, py + 3 * 1.5, RW, "D9DCE0", 0.75);
}

// 8. 제안: 같은 장면의 costmap 두 장 + 세 단계
pres.addSection({ title: "제안" });
{
  const s = page("제안: 로봇이 본 낭떠러지를 costmap에 칠하고, 지우지 않는다", "제안",
    "제안은 한 문장입니다. 깊이카메라로 본 낭떠러지를 costmap에 칠하고, 지우지 않는다. 같은 장면을 두 지도로 보겠습니다. 왼쪽은 현장 표준이 보는 costmap입니다. 금지구역이 계단 안쪽으로 어긋나 있으니 실제 가장자리 쪽은 빈 바닥으로 보이고, 경로가 그 틈으로 붙어 IR 급정지까지 갑니다. 오른쪽은 카메라 기억을 더한 costmap입니다. 카메라가 실제 가장자리를 보고 자홍 칸을 칠했으니 경로가 그 바깥으로 납니다. 방법은 세 단계입니다. 깊이카메라로 앞 바닥을 보고, 바닥보다 8 cm 넘게 낮으면 낭떠러지로 봅니다. 그 칸을 costmap에 지나갈 수 없는 칸으로 칠합니다. 로봇이 돌아서 그 칸이 시야를 벗어나도 지우지 않습니다. 로봇 기준 좌표인 odom에 저장해서 위치 추정이 튀어도 몸 주변에 남습니다. 지도, 위치 추정, 경로 계획, 제어, 앞 IR은 현장 표준 그대로 둡니다.");
  const gap = 0.6, pw = (W - 2 * M - gap) / 2, py = 2.05, ph = 2.45;
  [0, 1].forEach((i) => {
    const px = M + i * (pw + gap);
    T(s, i === 0 ? "현장 표준이 보는 costmap" : "카메라 기억을 더한 costmap", { x: px, y: 1.62, w: pw, h: 0.38, fontSize: 17, bold: true, color: i === 0 ? COL.ink : COL.mag });
    rect(s, px, py, pw, ph, PANEL, { objectName: i === 0 ? "costmap standard" : "costmap memory" });
    const ex = px + pw * 0.56;
    stairsTop(s, ex, py, px + pw - ex, ph, 4);
    const kx = ex + 0.62;
    rect(s, kx, py, px + pw - kx, ph, HEX.accent2, { transparency: 45, objectName: "drawn keepout" });
    vline(s, kx, py, ph, HEX.accent5, 2.25, "dash");
    if (i === 1) for (let j = 0; j < 7; j++) rect(s, ex + 0.07, py + 0.1 + j * 0.34, 0.3, 0.29, HEX.accent1, { transparency: 20, objectName: "memory cell" });
    // 경로: 왼쪽은 가장자리에 붙어 IR, 오른쪽은 칠한 칸 바깥
    const rx = i === 0 ? ex - 0.3 : ex - 0.95, top = py + 0.75;
    arrow(s, rx, py + ph - 0.25, rx, top, i === 0 ? HEX.dk1 : HEX.accent1, 2.25, "dash");
    robot(s, rx, top - 0.05, 0.2, "up");
    T(s, i === 0 ? "IR 급정지" : "바깥으로 지난다", { x: px + 0.2, y: top - 0.2, w: rx - px - 0.5, h: 0.32, fontSize: 13, bold: true, color: i === 0 ? COL.ink : COL.mag, align: "right" });
    T(s, i === 0 ? "실제 가장자리 쪽이 빈 바닥으로 보여 붙어 간다" : "실제 가장자리 칸이 막혀 비켜 간다", { x: px + 0.2, y: py + ph - 0.75, w: rx - px - 0.5, h: 0.6, fontSize: 12, color: COL.body, align: "right" });
  });
  key(s, M, 4.62, [[HEX.accent3, "실제 가장자리", 2.2], [HEX.accent5, "그린 금지구역 (어긋남)", 3.1], [HEX.accent1, "카메라 기억이 칠한 칸", 3.0]]);
  const cw = (W - 2 * M - 2 * 0.45) / 3;
  const steps = [
    ["1  본다", "깊이카메라가 앞 바닥을 본다. 바닥보다 8 cm 넘게 낮으면 낭떠러지다."],
    ["2  칠한다", "그 칸을 costmap에 지나갈 수 없는 칸으로 칠한다. 금지구역 위에 겹친다."],
    ["3  지우지 않는다", "돌아서 시야를 벗어나도 남긴다. 로봇 기준(odom)으로 저장한다."],
  ];
  steps.forEach(([k, d], i) => {
    const x = M + i * (cw + 0.45), y = 5.05;
    hline(s, x, y, cw, HEX.dk1, 1.5);
    T(s, k, { x, y: y + 0.12, w: cw, h: 0.4, fontSize: 19, bold: true, color: COL.ink });
    T(s, d, { x, y: y + 0.55, w: cw, h: 0.7, fontSize: 13.5, color: COL.body });
  });
  rect(s, M, 6.42, 0.1, 0.45, HEX.accent1);
  T(s, "지도, 위치 추정(AMCL), 경로 계획, 제어, 앞 IR은 현장 표준 그대로 둔다.", { x: M + 0.35, y: 6.42, w: W - 2 * M - 0.35, h: 0.45, fontSize: 16, bold: true, color: COL.ink, valign: "middle" });
}

// 9. 베이즈 필터
{
  const s = page("칸마다 이진 베이즈 필터로 ‘여기가 낭떠러지인가’를 누적한다", "제안",
    "칠할지 말지는 칸마다 이진 베이즈 필터로 정합니다. 각 칸이 낭떠러지일 확률을 프레임마다 고쳐 가는 방식입니다. 이걸 쓴 이유는 세 가지입니다. 첫째, 깊이카메라는 잡음과 결측이 있어서 한 프레임만 보고 칠하면 멀쩡한 바닥을 막습니다. 여러 번 보고 확신이 쌓여야 칠합니다. 실제로 바닥 없음을 세 번 봐야 금지 칸이 됩니다. 둘째, 확률이 칸에 남아 있으니 시야를 벗어나도 지울 이유가 없습니다. 이것이 기억입니다. 셋째, log-odds로 쓰면 곱셈이 덧셈이 되어 매 프레임 칸마다 더하기만 하면 됩니다.");
  const reasons = [
    ["한 프레임으로 칠하지 않는다", "깊이카메라는 잡음과 결측이 있다. 여러 번 보고 확신이 쌓여야 칠한다. 바닥 없음을 세 번 보면 금지 칸이 된다."],
    ["본 것이 칸에 남는다", "확률이 칸에 저장되니, 시야를 벗어나도 지울 이유가 없다. 이것이 기억이다."],
    ["더하기만 하면 된다", "log-odds로 쓰면 곱셈인 베이즈 갱신이 덧셈이 된다. 매 프레임 칸마다 값을 더한다."],
  ];
  const lw = 7.1;
  reasons.forEach(([k, d], i) => {
    const y = 1.8 + i * 1.5;
    hline(s, M, y, lw, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, k, { x: M, y: y + 0.18, w: lw, h: 0.45, fontSize: 20, bold: true, color: COL.ink });
    T(s, d, { x: M, y: y + 0.68, w: lw, h: 0.75, fontSize: 15, color: COL.body });
  });
  const x = M + lw + 0.6, w = W - M - x;
  rect(s, x, 1.8, w, 4.7, PANEL, { objectName: "formula panel" });
  const sub = (t) => ({ text: t, options: { subscript: true } });
  const nn = (t) => ({ text: t });
  T(s, "한 칸의 갱신", { x: x + 0.35, y: 2.05, w: w - 0.7, h: 0.35, fontSize: 14, bold: true, color: COL.mute });
  T(s, [nn("l"), sub("t"), nn(" = l"), sub("t−1"), nn(" + log-odds(관측)")], { x: x + 0.35, y: 2.5, w: w - 0.7, h: 0.55, fontSize: 22, bold: true, color: COL.ink, fontFace: "Cambria Math" });
  const vals = [["바닥보다 8 cm 넘게 낮음", "+0.9"], ["바닥에서 반사", "−0.7"], ["반사 없음 (결측)", "+0.35, 1.2까지"], ["금지 칸이 되는 값", "2.0 이상 (p ≈ 0.88)"]];
  vals.forEach(([a, b], i) => {
    const y = 3.35 + i * 0.6;
    hline(s, x + 0.35, y, w - 0.7, "D0D4D9", 0.75);
    T(s, a, { x: x + 0.35, y: y + 0.12, w: 2.05, h: 0.4, fontSize: 13, color: COL.body });
    T(s, b, { x: x + 2.3, y: y + 0.12, w: w - 2.65, h: 0.4, fontSize: 13, bold: true, color: i === 3 ? COL.mag : COL.ink, align: "right" });
  });
  T(s, "결측만으로는 1.2에서 멈춰 금지 칸이 되지 않는다.", { x: x + 0.35, y: 5.85, w: w - 0.7, h: 0.5, fontSize: 12, color: COL.mute });
}

// 10. 환경과 로봇
pres.addSection({ title: "실험" });
{
  const s = page("ROS 2 Nav2와 Gazebo, 건물 두 채, 몸체가 같은 로봇 셋", "실험",
    "실험 환경입니다. ROS 2 Nav2와 Gazebo로 건물 두 채를 만들었습니다. 본 시험 대부분은 시청 2층을 본뜬 월드 1에서, 재현 시험은 배치가 다른 월드 2에서 했습니다. 과제는 출발점에서 계단 옆 통로를 지나 목적지까지 가는 것이고, 속도는 서빙로봇 설명서의 안전 주행 최대인 0.8 m/s입니다. 판정은 로봇이 믿는 지도가 아니라 Gazebo 월드의 실제 계단 위치로 합니다. 로봇은 반지름 0.25 m의 차동 구동이고 라이다, 깊이카메라, 앞 하향 IR 네 개를 모두 달았습니다. 세 로봇은 몸체와 센서가 같고 쓰는 정보만 다릅니다.");
  const iw = 3.3, ih = iw * 600 / 720, y = 1.7;
  s.addImage({ path: path.join(IMG, "world1.jpg"), x: M, y, w: iw, h: ih, altText: "월드 1: 시청 2층을 위에서 본 모습", objectName: "world1" });
  s.addImage({ path: path.join(IMG, "world2.jpg"), x: M + iw + 0.25, y, w: iw, h: ih, altText: "월드 2: 배치가 다른 건물을 위에서 본 모습", objectName: "world2" });
  T(s, "월드 1, 시청 2층 (본 시험 대부분)", { x: M, y: y + ih + 0.1, w: iw, h: 0.3, fontSize: 12, color: COL.body });
  T(s, "월드 2, 배치가 다른 건물 (재현)", { x: M + iw + 0.25, y: y + ih + 0.1, w: iw, h: 0.3, fontSize: 12, color: COL.body });
  const fw = 2 * iw + 0.25, fy = y + ih + 0.6;
  [["과제", "출발점에서 계단 옆 통로를 지나 목적지까지, 0.8 m/s"], ["사람", "6명이 걷는다 (HuNavSim). 사람 시험에서만"], ["판정", "로봇이 믿는 지도가 아니라 Gazebo의 실제 계단 위치로 잰다"]].forEach(([k, v], i) => {
    T(s, k, { x: M, y: fy + i * 0.48, w: 0.9, h: 0.42, fontSize: 14, bold: true, color: COL.ink, valign: "middle" });
    T(s, v, { x: M + 0.95, y: fy + i * 0.48, w: fw - 0.95, h: 0.42, fontSize: 13, color: COL.body, valign: "middle" });
  });
  const x = M + fw + 0.5, w = W - M - x;
  const rows = [
    [hd("부품"), hd("사양")],
    [{ text: "몸체", options: { bold: true, color: HEX.dk1 } }, "반지름 0.25 m, 차동 구동, 바퀴 간격 0.40 m"],
    [{ text: "2D 라이다", options: { bold: true, color: HEX.dk1 } }, "270°, 최대 8 m, 10 Hz"],
    [{ text: "깊이카메라", options: { bold: true, color: HEX.dk1 } }, "160×120, 화각 86°, 0.15–4 m, 10 Hz"],
    [{ text: "하향 IR", options: { bold: true, color: HEX.dk1 } }, "앞 4개, 바닥 위 2.5 cm, 20 Hz"],
    [{ text: "Nav2", options: { bold: true, color: HEX.dk1 } }, "AMCL, NavFn, DWB, 금지구역 필터"],
  ];
  s.addTable(rows, TABLE({ x, y, w, colW: [1.45, w - 1.45], fontSize: 13, rowH: 0.52, objectName: "robot spec" }));
  T(s, "몸체와 센서는 세 로봇이 같다. 쓰는 정보만 다르다.", { x, y: y + 3.4, w, h: 0.4, fontSize: 14, bold: true, color: COL.ink });
}

// 11. 비교 대상과 조건
{
  const s = page("세 로봇을 같은 시드로 돌리고, 위치 오차 조건을 넷으로 나눴다", "실험",
    "비교 대상은 로봇 셋입니다. 현장 표준, 카메라 기억을 더한 제안, 그리고 기억 없는 카메라입니다. 마지막 로봇은 효과가 카메라에서 오는지 기억에서 오는지 가르려고 넣었습니다. 조건은 로봇이 자기 위치를 얼마나 틀리게 아느냐로 나눴습니다. 구현은 이렇습니다. C1은 Gazebo 바퀴 플러그인의 바퀴 지름만 0.98배로 줘서 오도메트리가 실제보다 2 % 짧게 잽니다. C2는 지도를 문을 닫은 월드에서 만들고, 주행은 그 문을 90도 연 월드에서 해서 라이다 스캔과 지도가 어긋나게 했습니다. 실제로 계단 근처 위치 오차가 평상시 6.7 cm에서 9 cm대로 커졌습니다. 같은 시드를 로봇마다 똑같이 돌려서 로봇만 바꾼 비교가 되게 했습니다.");
  const robots = [[NAME.std, "Nav2 KeepoutFilter(운영자가 그린 마스크) + ir_guard 노드(앞 IR 4개 중 하나라도 바닥이 7 cm보다 멀면 전진 차단)", CSTD], [NAME.mem + " (제안)", "현장 표준 + cliff_detector 노드: 칸마다 베이즈 필터, odom 기준 격자에 남겨 costmap 필터 마스크로 보낸다", CMEM], [NAME.nomem, "현장 표준 + 같은 노드를 기억 없이: 이번 프레임에서 낮거나 결측인 칸이 이웃에 2개 이상 뭉치면 막는다", CNO]];
  const cw = (W - 2 * M - 2 * 0.45) / 3;
  robots.forEach(([k, v, c], i) => {
    const x = M + i * (cw + 0.45);
    rect(s, x, 1.75, cw, 0.1, c);
    T(s, k, { x, y: 1.97, w: cw, h: 0.42, fontSize: 19, bold: true, color: COL.ink });
    T(s, v, { x, y: 2.42, w: cw, h: 0.85, fontSize: 12.5, color: COL.body });
  });
  T(s, "조건: 로봇이 자기 위치를 얼마나 틀리게 아는가", { x: M, y: 3.35, w: 8, h: 0.4, fontSize: 16, bold: true, color: COL.ink });
  const rows = [
    [hd("조건"), hd("구현"), hd("계단 2 m 안 AMCL 오차", { align: "right" })],
    [{ text: "C0  평상시", options: { bold: true, color: HEX.dk1 } }, "지도를 만든 월드 그대로 (aws1.world)", { text: "0.067 m", options: { align: "right" } }],
    [{ text: "C1  바퀴 미끄러짐", options: { bold: true, color: HEX.dk1 } }, "Gazebo 바퀴 플러그인 wheel_diameter 0.98배 → odom이 실제의 0.98배", { text: "0.095 m", options: { align: "right" } }],
    [{ text: "C2  지도와 다른 문", options: { bold: true, color: HEX.dk1 } }, "지도는 문을 닫고 만들고, 주행은 문을 90° 연 월드(aws1_dooropen.world)에서", { text: "0.090 m", options: { align: "right" } }],
    [{ text: "C3  둘 다", options: { bold: true, color: HEX.dk1 } }, "C1과 C2를 함께 적용", { text: "0.096 m", options: { align: "right" } }],
  ];
  s.addTable(rows, TABLE({ x: M, y: 3.85, w: W - 2 * M, colW: [2.6, 7.3, W - 2 * M - 9.9], fontSize: 13, rowH: 0.46, objectName: "conditions" }));
  T(s, "정상 시험은 네 조건 모두, 다른 시험은 C0과 C3로 돌렸다. 같은 시드 번호는 출발 자세, 사람 배치, 센서 잡음까지 같게 만든다.", { x: M, y: 6.3, w: W - 2 * M, h: 0.5, fontSize: 13, color: COL.body });
}

// 12. 평가 지표
{
  const s = page("평가 지표: 마지막 방어선까지 갔는가, 가장자리에 얼마나 붙었는가", "실험",
    "평가 지표입니다. 회차마다 네 가지를 잽니다. IR 개입은 앞 IR 급정지가 한 번이라도 걸린 회차입니다. 마지막 방어선까지 갔다는 뜻입니다. 안전 실패는 로봇 중심이 실제 가장자리 15 cm 안에 들어가거나 떨어진 회차입니다. 가장자리 최소 거리는 회차 동안 실제 가장자리에 가장 가까이 간 거리이고, 음수면 중심이 가장자리를 넘은 것입니다. 마지막으로 도착 여부와 시간으로 통행의 대가를 봅니다. 회차 비율은 Fisher 정확 검정, 거리는 Mann-Whitney 검정으로 비교하고, 한 시험 안의 검정 둘은 Holm 보정을 했습니다.");
  // schematic
  const px = M, py = 1.75, pw = 5.4, ph = 4.6;
  rect(s, px, py, pw, ph, PANEL, { objectName: "metric schematic" });
  const ex = px + 3.4;
  stairsTop(s, ex, py, px + pw - ex, ph, 3);
  rect(s, ex - 0.55, py, 0.55, ph, HEX.accent3, { transparency: 70, objectName: "15cm band" });
  T(s, "가장자리 15 cm 안", { x: ex - 2.15, y: py + 0.2, w: 1.55, h: 0.5, fontSize: 12, color: COL.ink, align: "right" });
  arrow(s, ex - 0.65, py + 0.45, ex - 0.3, py + 0.45, HEX.dk1, 1);
  robot(s, ex - 1.35, py + 2.2, 0.28, "right");
  s.addShape(S.line, { x: ex - 1.07, y: py + 2.2, w: 1.07, h: 0, line: { color: HEX.dk1, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" } });
  T(s, "가장자리 거리 d", { x: ex - 1.5, y: py + 1.72, w: 1.6, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
  arrow(s, ex - 1.35, py + ph - 0.25, ex - 1.35, py + 2.55, HEX.dk1, 1.5, "dash");
  T(s, "앞 IR 아래 바닥이 사라지면 급정지", { x: px + 0.2, y: py + 3.2, w: 1.7, h: 0.6, fontSize: 12, color: COL.body });
  const x = M + pw + 0.6, w = W - M - x;
  const ms = [
    ["IR 개입 (near-miss)", "앞 IR 급정지가 한 번이라도 걸린 회차. 마지막 방어선까지 갔다."],
    ["안전 실패", "로봇 중심이 실제 가장자리 15 cm 안에 들어갔거나 떨어진 회차."],
    ["가장자리 최소 거리", "회차 동안 d의 최솟값. 음수면 중심이 가장자리를 넘었다."],
    ["도착", "목적지 도착 여부와 시간. 안전을 얻고 통행을 잃지 않았는지 본다."],
  ];
  ms.forEach(([k, d], i) => {
    const y = 1.75 + i * 1.0;
    hline(s, x, y, w, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, k, { x, y: y + 0.13, w, h: 0.38, fontSize: 18, bold: true, color: COL.ink });
    T(s, d, { x, y: y + 0.52, w, h: 0.45, fontSize: 14, color: COL.body });
  });
  T(s, "비교: 회차 비율은 Fisher 정확 검정(단측), 거리는 Mann-Whitney, 한 시험의 검정 둘은 Holm 보정. 판정 규칙은 결과를 보기 전에 해시로 잠갔다.", { x, y: 5.85, w, h: 0.6, fontSize: 12, color: COL.mute });
}

// 13. 보조 지표 Precision / Recall
{
  const s = page("보조 지표: 막은 칸을 Precision과 Recall로 채점한다", "실험",
    "판정은 회차 단위로 했고, 막은 영역을 칸 단위로 채점한 보조 지표도 미리 정해 두었습니다. 판정에는 쓰지 않습니다. AEB에서 제동을 이진 분류로 보고 confusion matrix로 평가하는 틀을 가져왔습니다. 실제 위험한 칸을 막으면 TP, 안전한 칸을 괜히 막으면 FP, 위험한 칸을 놓치면 FN입니다. Recall은 위험을 빠짐없이 막았는지, Precision은 괜히 막은 곳이 적은지를 봅니다. 안전 장치는 Recall을 먼저 봅니다.");
  const gx = M + 1.5, gy = 2.35, cw = 2.4, ch = 1.45, g = 0.08;
  T(s, "실제 위험", { x: gx, y: gy - 0.45, w: cw, h: 0.35, fontSize: 14, bold: true, color: COL.ink, align: "center" });
  T(s, "실제 안전", { x: gx + cw + g, y: gy - 0.45, w: cw, h: 0.35, fontSize: 14, bold: true, color: COL.ink, align: "center" });
  T(s, "막음", { x: M, y: gy, w: 1.35, h: ch, fontSize: 14, bold: true, color: COL.ink, align: "right", valign: "middle" });
  T(s, "안 막음", { x: M, y: gy + ch + g, w: 1.35, h: ch, fontSize: 14, bold: true, color: COL.ink, align: "right", valign: "middle" });
  [[0, 0, "TP", "위험을 막음", "E8C7E8"], [1, 0, "FP", "괜히 막음, 통행 손해", PANEL], [0, 1, "FN", "위험을 놓침, 추락 위험", "FBE7A6"], [1, 1, "TN", "안전한 바닥을 열어 둠", PANEL]].forEach(([i, j, k, d, f]) => {
    const x = gx + i * (cw + g), y = gy + j * (ch + g);
    rect(s, x, y, cw, ch, f, { objectName: `cell ${k}` });
    T(s, k, { x: x + 0.22, y: y + 0.2, w: cw - 0.4, h: 0.55, fontSize: 26, bold: true, color: COL.ink });
    T(s, d, { x: x + 0.22, y: y + 0.85, w: cw - 0.4, h: 0.45, fontSize: 13, color: COL.body });
  });
  T(s, "로봇 주변 3 m 바닥 칸을 1초마다 센다. 위험 = 계단 구멍과 가장자리 0.15 m. 막힘 = 금지구역의 실제 자리와 카메라 기억.", { x: M, y: 5.5, w: 6.6, h: 0.7, fontSize: 12.5, color: COL.body });
  const fx = M + 7.2, fw = W - M - fx;
  [["Recall", "TP / (TP + FN)", "위험 칸 가운데 막은 비율. 낮으면 놓친 위험이 있다."], ["Precision", "TP / (TP + FP)", "막은 칸 가운데 진짜 위험 비율. 낮으면 길을 괜히 막는다."], ["F1", "2PR / (P + R)", "둘의 조화 평균."]].forEach(([k, f, d], i) => {
    const y = 1.9 + i * 1.3;
    hline(s, fx, y, fw, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, k, { x: fx, y: y + 0.12, w: 2.2, h: 0.42, fontSize: 19, bold: true, color: COL.ink });
    T(s, f, { x: fx + 2.2, y: y + 0.12, w: fw - 2.2, h: 0.42, fontSize: 17, color: COL.ink, fontFace: "Cambria Math", align: "right" });
    T(s, d, { x: fx, y: y + 0.62, w: fw, h: 0.55, fontSize: 13, color: COL.body });
  });
  T(s, "안전 장치는 Recall을 먼저 본다. 판정에는 쓰지 않은 보조 지표다.", { x: fx, y: 5.85, w: fw, h: 0.5, fontSize: 14, bold: true, color: COL.ink });
}

// 14. 시험 설계와 회차
{
  const s = page("본 시험 일곱 묶음, 860회", "실험",
    "시험은 일곱 묶음입니다. 정상 시험은 여유 폭 두 가지를 네 조건, 시드 20개로 돌려 320회입니다. 금지구역이 어긋난 시험은 한 칸과 두 칸으로 160회, 같은 설정을 월드 2에서 80회 재현했습니다. 넓게 그리기 시험 80회, 사람 6명이 걷는 시험 120회, 기억 시험은 앞으로 지나는 경우 40회와 등지고 물러나는 경우 60회입니다. 합쳐서 860회입니다. 이와 별도로 여유 폭을 정하는 보정 80회와 사전 시험 30회를 먼저 돌렸습니다. 모든 시험은 결과를 보기 전에 판정 규칙과 코드의 해시를 남기고 돌렸습니다.");
  const n = (t) => ({ text: t, options: { bold: true, align: "right", color: HEX.dk1 } });
  const b = (t) => ({ text: t, options: { bold: true, color: HEX.dk1 } });
  const rows = [
    [hd("시험"), hd("바꾼 것"), hd("로봇"), hd("조건, 시드"), hd("회차", { align: "right" })],
    [b("정상"), "금지구역 여유 0.15 m, 0.50 m", "현장 표준, 카메라 기억", "C0–C3, 20개", n("320")],
    [b("금지구역이 어긋남"), "금지구역 오차 0.26 m(한 칸), 0.52 m(두 칸)", "현장 표준, 카메라 기억", "C0 C3, 20개", n("160")],
    [b("월드 2 재현"), "금지구역이 어긋남과 같음, 다른 건물", "현장 표준, 카메라 기억", "C0 C3, 10개", n("80")],
    [b("넓게 그리고 어긋남"), "현장 표준만 여유 0.30 m, 금지구역 오차 0.52 m", "현장 표준, 카메라 기억", "C0 C3, 20개", n("80")],
    [b("사람"), "6명이 걷는다, 금지구역은 맞게", "세 로봇", "C0 C3, 20개", n("120")],
    [b("기억, 앞으로"), "금지구역 오차 0.52 m", "기억 없는 카메라*", "C0 C3, 20개", n("40")],
    [b("기억, 뒤로"), "계단 옆 목적지, 그 계단의 금지구역 0.52 m 어긋남", "세 로봇", "C0 C3, 10개", n("60")],
    [b("합계"), "", "", "", { text: "860", options: { bold: true, align: "right", color: HEX.accent1 } }],
  ];
  s.addTable(rows, TABLE({ x: M, y: 1.7, w: W - 2 * M, colW: [2.3, 4.6, 2.75, 1.65, W - 2 * M - 11.3], fontSize: 13, rowH: 0.44, objectName: "design table" }));
  T(s, "* 카메라 기억 40회는 넓게 그리고 어긋남 시험의 회차를 같이 썼다.", { x: M, y: 5.75, w: 7, h: 0.3, fontSize: 11.5, color: COL.mute });
  T(s, "본 시험 전에 따로 돌린 회차: 위치 오차 보정 80회(월드마다 40회, 여유 0.15 m와 0.30 m를 정함), 사전 시험 30회, 장비 점검.", { x: M, y: 6.15, w: W - 2 * M, h: 0.6, fontSize: 13, color: COL.body });
}

// 15. 결과 한눈에
pres.addSection({ title: "결과" });
{
  const s = page("네 장면 모두, 카메라 기억은 마지막 방어선까지 가지 않았다", "결과",
    "결과를 먼저 한 장으로 보여 드리겠습니다. 회색 막대가 현장 표준, 자홍 막대가 카메라 기억입니다. 금지구역이 두 칸 어긋난 장면에서 현장 표준은 40번 중 21번 IR 급정지까지 갔고, 넓게 그려도 9번, 사람을 비켜 간 장면에서 7번이었습니다. 등지고 물러나는 장면에서는 20번 모두 가장자리 15 cm 안까지 들어갔습니다. 카메라 기억은 네 장면 모두 0입니다. 금지구역이 맞는 정상 조건에서는 둘 다 80번 모두 도착했습니다.");
  T(s, "IR 급정지까지 간 회차 비율 (IR 개입). 등지고 물러남은 안전 실패 비율", { x: M, y: 1.7, w: 8.5, h: 0.35, fontSize: 14, color: COL.mute });
  const labels = ["금지구역이 두 칸 어긋남", "넓게 그렸지만 어긋남", "사람을 비켜 감", "등지고 물러남"];
  s.addChart(pres.charts.BAR, [
    { name: NAME.std, labels, values: [52.5, 22.5, 17.5, 100] },
    { name: NAME.mem, labels, values: [0, 0, 0, 0] },
  ], Object.assign(chartBase(), {
    x: M, y: 2.1, w: 8.2, h: 4.2, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 45, chartColors: [CSTD, CMEM],
    valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, dataLabelFormatCode: '0.0"%"', valAxisLabelFormatCode: '0"%"', dataLabelPosition: "outEnd",
    catAxisLabelFontSize: 14, catAxisOrientation: "maxMin", objectName: "summary chart",
  }));
  key(s, M, 6.45, [[CSTD, NAME.std, 2.0], [CMEM, NAME.mem, 2.2]]);
  const x = M + 8.7, w = W - M - x;
  const nums = [["금지구역이 두 칸 어긋남", "21/40", "0/40"], ["넓게 그렸지만 어긋남", "9/40", "0/40"], ["사람을 비켜 감", "7/40", "0/40"], ["등지고 물러남", "20/20", "0/20"]];
  T(s, [{ text: NAME.std, options: { color: HEX.accent2, bold: true } }, { text: "   " }, { text: NAME.mem, options: { color: HEX.accent1, bold: true } }], { x, y: 1.75, w, h: 0.3, fontSize: 12, align: "right" });
  nums.forEach(([k, a, b], i) => {
    const y = 2.15 + i * 0.85;
    hline(s, x, y, w, "D9DCE0", 0.75);
    T(s, k, { x, y: y + 0.1, w, h: 0.3, fontSize: 13, color: COL.body });
    T(s, [{ text: a, options: { color: HEX.dk1 } }, { text: "  대  " , options: { color: HEX.accent5, bold: false, fontSize: 13 } }, { text: b, options: { color: HEX.accent1 } }], { x, y: y + 0.38, w, h: 0.4, fontSize: 19, bold: true, align: "right" });
  });
  T(s, "정상 조건에서 도착은 둘 다 80/80, 안전 실패 0/80.", { x, y: 5.65, w, h: 0.6, fontSize: 13, bold: true, color: COL.ink });
}

// 16. 정상 조건
{
  const s = page("금지구역이 맞으면 도착은 같고, 카메라 기억은 칸을 조금 더 막는다", "결과",
    "정상 조건입니다. 금지구역이 맞고 여유가 0.15 m일 때 두 로봇 모두 80번 도착했고, 안전 실패는 없었으며, 도착 시간도 13.7초로 같았습니다. 대가는 보조 지표에서 보입니다. 왼쪽 Recall은 카메라 기억이 네 조건 모두 0.02에서 0.03 높아, 위험한 칸을 덜 놓쳤습니다. 가운데 Precision은 카메라 기억이 0.91에서 0.92로 낮습니다. 안전한 칸까지 조금 더 막았고, 이것이 저희 방법의 대가입니다. F1만 보면 현장 표준이 조금 높습니다. 바퀴가 미끄러지는 C1, C3에서는 두 로봇 모두 Recall이 떨어졌습니다.");
  const cond = ["C0", "C1", "C2", "C3"];
  const P1 = { p: [0.978, 0.975, 0.970, 0.981], r: [0.955, 0.843, 0.948, 0.850], f: [0.966, 0.904, 0.959, 0.910] };
  const P2 = { p: [0.914, 0.921, 0.909, 0.924], r: [0.976, 0.874, 0.970, 0.880], f: [0.944, 0.897, 0.938, 0.901] };
  const opts = (name) => Object.assign(chartBase(), {
    barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [CSTD, CMEM],
    valAxisMinVal: 0.8, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.05, valAxisLabelFormatCode: "0.00",
    dataLabelFormatCode: "0.00", dataLabelFontSize: 10.5, dataLabelPosition: "outEnd", objectName: name,
  });
  const cw = 4.0, cy = 2.1, chh = 3.3;
  T(s, [{ text: "Recall  ", options: { bold: true, color: HEX.dk1 } }, { text: "높을수록 위험을 덜 놓친다 (이점)", options: { color: HEX.dk2 } }], { x: M, y: 1.7, w: cw, h: 0.35, fontSize: 14 });
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels: cond, values: P1.r }, { name: NAME.mem, labels: cond, values: P2.r }], Object.assign(opts("recall chart"), { x: M, y: cy, w: cw, h: chh }));
  const c2x = M + cw + 0.35;
  T(s, [{ text: "Precision  ", options: { bold: true, color: HEX.dk1 } }, { text: "낮을수록 길을 괜히 막는다 (대가)", options: { color: HEX.dk2 } }], { x: c2x, y: 1.7, w: cw + 0.3, h: 0.35, fontSize: 14 });
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels: cond, values: P1.p }, { name: NAME.mem, labels: cond, values: P2.p }], Object.assign(opts("precision chart"), { x: c2x, y: cy, w: cw, h: chh }));
  key(s, M, 5.5, [[CSTD, NAME.std, 2.0], [CMEM, NAME.mem, 2.2]]);
  T(s, "C0 평상시, C1 바퀴, C2 문, C3 둘 다 (조건마다 20회)", { x: M + 4.3, y: 5.5, w: 4.1, h: 0.32, fontSize: 11.5, color: COL.mute, valign: "middle" });
  const rx = c2x + cw + 0.45, rw = W - M - rx;
  const c = (t) => ({ text: t, options: { align: "right" } });
  const rows = [
    [hd(""), hd("현장 표준", { align: "right" }), hd("카메라 기억", { align: "right" })],
    [{ text: "도착", options: { bold: true, color: HEX.dk1 } }, c("80/80"), c("80/80")],
    [{ text: "안전 실패", options: { bold: true, color: HEX.dk1 } }, c("0/80"), c("0/80")],
    [{ text: "도착 시간", options: { bold: true, color: HEX.dk1 } }, c("13.7 s"), c("13.7 s")],
  ].concat(cond.map((k, i) => [{ text: "F1 " + k, options: { bold: true, color: HEX.dk1 } }, c(P1.f[i].toFixed(3)), c(P2.f[i].toFixed(3))]));
  s.addTable(rows, TABLE({ x: rx, y: 1.7, w: rw, colW: [rw - 2.2, 1.1, 1.1], fontSize: 12, rowH: 0.42, objectName: "normal table" }));
  T(s, "이점은 Recall이다. 카메라 기억이 위험 칸을 덜 놓쳤다(+0.02–0.03). Precision이 낮은 것은 대가다. 안전한 칸을 조금 더 막았지만(0.91–0.92 대 0.97–0.98) 도착 80/80과 도착 시간 13.7 s는 같았다.", { x: M, y: 6.0, w: W - 2 * M, h: 0.75, fontSize: 13.5, color: COL.ink });
}

// 17. 금지구역 어긋남
{
  const s = page("금지구역이 두 칸 어긋나자 현장 표준만 IR 급정지까지 갔다 (21/40)", "결과",
    "첫 번째 장면, 금지구역이 어긋난 경우입니다. 왼쪽 그림처럼 금지구역을 실제 가장자리보다 계단 안쪽으로 그렸습니다. 한 칸이 26 cm, 두 칸이 52 cm입니다. 현장 표준은 어긋난 금지구역과 그 여유만 피하니 실제 가장자리 쪽으로 붙어 지나가고, 앞 IR이 걸립니다. 카메라 기억은 카메라가 실제 가장자리를 칠해 바깥으로 지나갑니다. 한 칸 어긋날 때는 둘 다 IR까지 가지 않았습니다. 두 칸 어긋나자 현장 표준이 C0에서 8번, C3에서 13번, 합쳐 40번 중 21번 IR 급정지까지 갔고 카메라 기억은 0번입니다. 가장자리 거리도 현장 표준만 0.2 m 가까이로 줄었습니다. 두 칸 어긋난 현장 표준 40회 중 1회는 실제로 떨어졌습니다. 월드 2에서도 현장 표준만 가장자리 여유가 줄었습니다.");
  const px = M, py = 1.7, pw = 4.6, ph = 4.1;
  rect(s, px, py, pw, ph, PANEL, { objectName: "schematic" });
  const ex = px + 2.4;
  stairsTop(s, ex, py + 0.45, px + pw - ex, ph - 0.9, 4);
  const lx = ex + 0.62;
  rect(s, ex, py + 0.45, lx - ex, ph - 0.9, HEX.accent3, { transparency: 55, objectName: "missed stair strip" });
  rect(s, lx, py + 0.45, px + pw - lx, ph - 0.9, HEX.accent2, { transparency: 45, objectName: "drawn keepout" });
  vline(s, lx, py + 0.25, ph - 0.5, HEX.accent5, 2.25, "dash");
  T(s, "바닥", { x: px + 0.15, y: py + 0.1, w: 0.7, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
  T(s, "실제 가장자리", { x: ex - 1.6, y: py + 0.1, w: 1.55, h: 0.3, fontSize: 12, bold: true, color: COL.ink, align: "right" });
  T(s, "계단 (낭떠러지)", { x: lx + 0.05, y: py + 0.1, w: px + pw - lx - 0.1, h: 0.3, fontSize: 12, bold: true, color: COL.ink, align: "center" });
  T(s, "금지구역\n52 cm 안쪽", { x: lx + 0.08, y: py + ph - 0.6, w: 1.4, h: 0.5, fontSize: 11, bold: true, color: COL.ink });
  for (let j = 0; j < 7; j++) rect(s, ex + 0.07, py + 0.6 + j * 0.4, 0.3, 0.34, HEX.accent1, { transparency: 30, objectName: "camera cell" });
  arrow(s, ex - 0.32, py + ph - 0.55, ex - 0.32, py + 1.45, HEX.accent5, 2.5);
  robot(s, ex - 0.32, py + 1.22, 0.17, "up");
  T(s, "IR 급정지", { x: ex - 1.35, y: py + 0.62, w: 0.95, h: 0.3, fontSize: 11, bold: true, color: COL.ink, align: "right" });
  arrow(s, ex - 1.4, py + ph - 0.55, ex - 1.4, py + 0.75, HEX.accent1, 2.5);
  T(s, "현장 표준", { x: ex - 0.85, y: py + ph - 0.45, w: 1.0, h: 0.3, fontSize: 11, bold: true, color: COL.ink });
  T(s, "카메라 기억", { x: px + 0.15, y: py + ph - 0.45, w: 1.2, h: 0.3, fontSize: 11, bold: true, color: COL.mag });
  T(s, "노란 띠는 계단인데 금지구역 밖인 52 cm다. 현장 표준은 이 띠를 빈 바닥으로 알고 가장자리에 붙는다. 카메라 기억은 띠에 자홍 칸을 칠해 바깥으로 지난다.", { x: px, y: py + ph + 0.15, w: pw, h: 0.75, fontSize: 13, color: COL.body });
  const cx = px + pw + 0.5, cw = W - M - cx, labels = ["한 칸, C0", "한 칸, C3", "두 칸, C0", "두 칸, C3"];
  T(s, "IR 개입 (20회 중)", { x: cx, y: 1.7, w: 4, h: 0.32, fontSize: 14, bold: true, color: COL.ink });
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels, values: [0, 0, 8, 13] }, { name: NAME.mem, labels, values: [0, 0, 0, 0] }], Object.assign(chartBase(), {
    x: cx, y: 2.0, w: cw, h: 2.0, barDir: "col", barGrouping: "clustered", barGapWidthPct: 50, chartColors: [CSTD, CMEM],
    valAxisMinVal: 0, valAxisMaxVal: 20, valAxisMajorUnit: 5, dataLabelPosition: "outEnd", catAxisLabelFontSize: 11.5, objectName: "near-miss chart",
  }));
  T(s, "가장자리 최소 거리, 회차 중앙값 (m). 0.15 m 안이 안전 실패", { x: cx, y: 4.1, w: cw, h: 0.32, fontSize: 14, bold: true, color: COL.ink });
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels, values: [0.291, 0.252, 0.202, 0.179] }, { name: NAME.mem, labels, values: [0.328, 0.310, 0.322, 0.298] }], Object.assign(chartBase(), {
    x: cx, y: 4.4, w: cw, h: 2.0, barDir: "col", barGrouping: "clustered", barGapWidthPct: 50, chartColors: [CSTD, CMEM],
    valAxisMinVal: 0, valAxisMaxVal: 0.4, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", dataLabelFormatCode: "0.00", dataLabelFontSize: 10.5, dataLabelPosition: "outEnd", catAxisLabelFontSize: 11.5, objectName: "edge chart",
  }));
  key(s, cx, 6.5, [[CSTD, NAME.std, 2.0], [CMEM, NAME.mem, 2.2]]);
  T(s, "두 칸에서 현장 표준 추락 1회, 안전 실패 4/40", { x: cx + 4.3, y: 6.5, w: cw - 4.3, h: 0.32, fontSize: 12, bold: true, color: COL.ink, valign: "middle" });
}

// 18. 금지구역 어긋남 화면
{
  const s = page("카메라 기억의 지도에는 실제 가장자리 쪽 칸이 더 막혀 있다", "결과",
    "같은 장면을 화면으로 보겠습니다. 각 사진의 왼쪽이 로봇이 믿는 costmap인 RViz, 오른쪽이 실제 Gazebo 장면입니다. 자홍색이 지나갈 수 없는 칸이고, 초록 점이 AMCL이 추정한 로봇 위치입니다. 왼쪽 현장 표준의 지도에서 자홍 칸은 그린 금지구역뿐입니다. 실제 계단은 그보다 바깥에서 시작하는데 지도에는 비어 있어서 로봇이 그 틈으로 붙습니다. 오른쪽 카메라 기억의 지도에는 C 자리에 자홍 칸이 더 있습니다. 카메라가 실제 가장자리를 보고 칠한 칸입니다. 이 화면은 화면용으로 따로 돌린 회차이고, 숫자는 본 시험에서만 가져왔습니다.");
  const w = 5.6, y = 1.75;
  const h = photo(s, "h2_one.jpg", M, y, w, 1245, 928, [[265, 505, "A"], [440, 660, "B"], [895, 500, "D"], [1010, 565, "E"]], "현장 표준: 왼쪽 RViz는 로봇이 믿는 costmap, 오른쪽 Gazebo는 실제 장면");
  photo(s, "h2_two.jpg", W - M - w, y, w, 1245, 928, [[245, 500, "A"], [440, 700, "B"], [258, 650, "C"], [895, 500, "D"], [1010, 565, "E"]], "카메라 기억: 같은 장면에서 costmap에 카메라가 칠한 칸이 더해졌다");
  T(s, NAME.std, { x: M, y: y + h + 0.08, w, h: 0.32, fontSize: 14, bold: true, color: COL.ink });
  T(s, NAME.mem, { x: W - M - w, y: y + h + 0.08, w, h: 0.32, fontSize: 14, bold: true, color: COL.mag });
  const ly = y + h + 0.5;
  T(s, "A 로봇   B 그린 금지구역   C 카메라가 칠한 칸   D 실제 로봇   E 실제 계단", { x: M, y: ly, w: W - 2 * M, h: 0.3, fontSize: 13, bold: true, color: COL.ink });
  key(s, M, ly + 0.36, [["FF00FF", "자홍: 지나갈 수 없는 칸", 3.0], ["33E6F0", "하늘에서 보라까지: 가장자리에서 멀어질수록 낮아지는 비용", 5.6], ["22A022", "초록 점: AMCL이 추정한 로봇 위치", 3.6]]);
}

// 19. 넓게 + 어긋남
{
  const s = page("넓게 그려도 어긋나면, 현장 표준은 9/40 IR 급정지까지 갔다", "결과",
    "문제에서 던진 질문, 넓게 그리면 되지 않느냐를 정면으로 시험했습니다. 현장 표준은 여유를 0.30 m로 넓게, 카메라 기억은 0.15 m로 좁게 그리고, 둘 다 금지구역을 두 칸 어긋나게 그렸습니다. 넓게 그린 현장 표준도 C0에서 2번, C3에서 7번, 합쳐 9번 IR 급정지까지 갔습니다. 좁게 그린 카메라 기억은 0번입니다. 가장자리 최소 거리도 카메라 기억이 0.1 m 가까이 멀었습니다. 아래 눈금자를 보시면, 두 칸 오차를 금지구역 폭으로 덮으려면 0.67 m쯤이 필요한데 0.50 m에서 이미 통로가 닫힙니다.");
  T(s, "IR 개입 (조건마다 20회). 금지구역 오차는 둘 다 0.52 m", { x: M, y: 1.7, w: 8, h: 0.35, fontSize: 14, color: COL.mute });
  const bx = M + 4.9, bmax = W - M - 1.4 - bx;
  [[`${NAME.std}, 여유 0.30 m (넓게)`, "C0", 2, CSTD], ["", "C3", 7, CSTD], [`${NAME.mem}, 여유 0.15 m (좁게)`, "C0", 0, CMEM], ["", "C3", 0, CMEM]].forEach(([lab, c, v, col], i) => {
    const y = 2.15 + i * 0.5 + (i >= 2 ? 0.25 : 0);
    if (lab) T(s, lab, { x: M, y, w: 4.3, h: 0.95, fontSize: 15, bold: true, color: i >= 2 ? COL.mag : COL.ink, valign: "middle" });
    T(s, c, { x: bx - 0.5, y, w: 0.45, h: 0.45, fontSize: 12, color: COL.mute, valign: "middle" });
    rect(s, bx, y + 0.08, bmax, 0.3, "EDEEF0", { objectName: "bar track" });
    rect(s, bx, y + 0.08, Math.max(0.04, (bmax * v) / 20), 0.3, col, { objectName: "bar value" });
    T(s, `${v}/20`, { x: W - M - 1.25, y, w: 1.25, h: 0.45, fontSize: 18, bold: true, color: COL.ink, align: "right", valign: "middle" });
  });
  T(s, "합계 9/40 대 0/40 (Holm p = 0.0012). 가장자리 최소 거리 중앙값 0.220 m 대 0.318 m. 안전 실패 4/40 대 0/40은 보고만 한다.", { x: M, y: 4.45, w: W - 2 * M, h: 0.35, fontSize: 12.5, color: COL.body });
  const ry = 6.1, rx0 = M + 0.2, rx1 = W - M - 0.2, max = 0.7, pxm = (m) => rx0 + ((rx1 - rx0) * m) / max;
  T(s, "금지구역 폭으로 두 칸 오차를 덮으려면 (금지구역 여유, m)", { x: M, y: 4.95, w: 8, h: 0.35, fontSize: 15, bold: true, color: COL.ink });
  s.addShape(S.line, { x: rx0, y: ry, w: rx1 - rx0, h: 0, line: { color: HEX.dk1, width: 2 }, objectName: "ruler" });
  for (let m = 0; m <= 0.7001; m += 0.1) { vline(s, pxm(m), ry - 0.08, 0.16, HEX.dk1, 1.25); T(s, `${m.toFixed(1)}`, { x: pxm(m) - 0.3, y: ry + 0.12, w: 0.6, h: 0.28, fontSize: 11, color: COL.mute, align: "center" }); }
  rect(s, pxm(0.5), ry - 0.3, pxm(0.7) - pxm(0.5), 0.22, HEX.accent6, { objectName: "closed zone" });
  [[0.15, "카메라 기억 0.15", COL.mag, CMEM], [0.30, "현장 표준 0.30", COL.ink, CSTD], [0.50, "0.50 통로 닫힘", COL.ink, HEX.dk1], [0.67, "덮으려면 약 0.67", COL.ink, HEX.dk1]].forEach(([m, lab, tc, lc]) => {
    s.addShape(S.ellipse, { x: pxm(m) - 0.09, y: ry - 0.09, w: 0.18, h: 0.18, fill: { color: lc }, line: { color: HEX.lt1, width: 1 } });
    T(s, lab, { x: pxm(m) - 1.1, y: ry - 0.72, w: 2.2, h: 0.32, fontSize: 13, bold: true, color: tc, align: "center" });
  });
  T(s, "두 칸 오차(0.52 m)에 원래 여유 0.15 m를 더하면 약 0.67 m가 필요하다. 0.50 m에서 이미 길이 닫힌다.", { x: M, y: 6.5, w: W - 2 * M, h: 0.35, fontSize: 12.5, color: COL.body });
}

// 20. 사람
{
  const s = page("사람 6명 사이에서 현장 표준 7/40, 카메라 기억 0/40", "결과",
    "두 번째 장면은 금지구역은 맞게 그리고 사람 여섯 명이 걷게 한 시험입니다. 사진은 현장 표준이 사람을 비켜 가다 계단 쪽으로 붙어 IR 급정지한 순간입니다. RViz에서 C로 표시한 동그라미들이 라이다에 찍힌 사람 다리이고, 로봇이 이를 피하면서 금지구역 바로 옆까지 붙었습니다. 현장 표준은 40번 중 7번 IR 급정지까지 갔고 카메라 기억은 0번입니다. 기억 없는 카메라도 1번으로 낮아서, 이 장면의 효과는 주로 카메라가 실제 가장자리를 보는 데서 나왔습니다. 안전 실패 2 대 0은 유의하지 않습니다. 사람에게 길이 막혀 도착은 셋 다 40번 중 24에서 26번이었습니다.");
  const w = 6.0, y = 1.7;
  const h = photo(s, "h3_one.jpg", M, y, w, 1245, 922, [[370, 668, "A"], [470, 640, "B"], [225, 612, "C"], [995, 650, "D"], [985, 505, "C"], [1050, 600, "E"]], "현장 표준이 사람을 비켜 가다 계단 쪽으로 붙어 IR 급정지한 장면. 왼쪽 RViz, 오른쪽 Gazebo");
  T(s, "현장 표준이 IR 급정지한 순간 (시드 605, C3, 화면용 회차)", { x: M, y: y + h + 0.08, w, h: 0.3, fontSize: 12.5, bold: true, color: COL.ink });
  T(s, "A 로봇   B 금지구역   C 사람 (RViz는 라이다에 찍힌 다리)   D 실제 로봇   E 계단", { x: M, y: y + h + 0.4, w, h: 0.3, fontSize: 11.5, color: COL.body });
  const x = M + w + 0.5, cw = W - M - x;
  T(s, "IR 개입 (20회 중)", { x, y: 1.7, w: cw, h: 0.32, fontSize: 14, bold: true, color: COL.ink });
  const lab = ["C0 평상시", "C3 위치 오차"];
  s.addChart(pres.charts.BAR, [{ name: NAME.std, labels: lab, values: [3, 4] }, { name: NAME.mem, labels: lab, values: [0, 0] }, { name: NAME.nomem, labels: lab, values: [1, 0] }], Object.assign(chartBase(), {
    x, y: 2.0, w: cw, h: 2.35, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [CSTD, CMEM, CNO],
    valAxisMinVal: 0, valAxisMaxVal: 6, valAxisMajorUnit: 2, dataLabelPosition: "outEnd", objectName: "people chart",
  }));
  key(s, x, 4.4, [[CSTD, NAME.std, 1.85], [CMEM, NAME.mem, 1.95], [CNO, NAME.nomem, 2.3]]);
  const c = (t, o) => ({ text: t, options: Object.assign({ align: "right" }, o || {}) });
  const rows = [
    [hd(""), hd("현장 표준", { align: "right" }), hd("카메라 기억", { align: "right" }), hd("기억 없는", { align: "right" })],
    [{ text: "IR 개입", options: { bold: true, color: HEX.dk1 } }, c("7/40", { bold: true, color: HEX.dk1 }), c("0/40", { bold: true, color: HEX.accent1 }), c("1/40")],
    [{ text: "가장자리 중앙값", options: { bold: true, color: HEX.dk1 } }, c("0.28 m"), c("0.34 m"), c("0.35 m")],
    [{ text: "안전 실패", options: { bold: true, color: HEX.dk1 } }, c("2/40"), c("0/40"), c("0/40")],
  ];
  s.addTable(rows, TABLE({ x, y: 4.85, w: cw, colW: [cw - 3.6, 1.2, 1.2, 1.2], fontSize: 12.5, rowH: 0.38, objectName: "people table" }));
  T(s, "IR 개입 Holm p = 0.012. 안전 실패 차이는 유의하지 않다. 사람에게 막혀 도착은 셋 다 24–26/40.", { x, y: 6.45, w: cw, h: 0.45, fontSize: 11, color: COL.mute });
}

// 21. 기억
{
  const s = page("앞의 가장자리는 카메라가, 등 뒤 계단은 기억이 막았다", "결과",
    "마지막 장면은 기억의 몫입니다. 왼쪽, 앞으로 지나갈 때는 기억이 있든 없든 0번이었습니다. 가장자리가 눈앞에 있으니 한 프레임만 봐도 막을 수 있습니다. 이 결과는 숨기지 않고, 이 장면의 이점은 카메라에서 나왔다고 말씀드립니다. 오른쪽은 계단을 등지고 물러나는 장면입니다. 이 계단의 금지구역도 첫 장면처럼 52 cm 안쪽으로 어긋나게 그렸습니다. 그래서 Nav2 후진은 등 뒤 실제 가장자리 쪽을 빈 바닥으로 알고 물러납니다. 금지구역이 맞게 그려져 있었다면 소프트웨어가 막았을 장면입니다. 기억 없는 카메라는 등 뒤 칸이 비어 있으니 모서리까지 물러났고, 20번 모두 가장자리 15 cm 안에 들어갔습니다. 떨어지지는 않았지만 몸 절반이 계단 위였습니다. 카메라 기억은 지나오며 본 가장자리를 기억해 그 앞에서 멈췄고 0번입니다. 이 시험은 화면을 확인한 뒤 목적지 거리를 고쳐 다시 설계했다는 점도 밝힙니다.");
  const lw = 3.0, y = 1.75;
  rect(s, M, y, lw, 5.05, PANEL, { objectName: "forward case" });
  T(s, "앞으로 지나갈 때", { x: M + 0.3, y: y + 0.25, w: lw - 0.6, h: 0.4, fontSize: 18, bold: true, color: COL.ink });
  T(s, "금지구역 두 칸 어긋남, 40회씩. IR 개입", { x: M + 0.3, y: y + 0.7, w: lw - 0.6, h: 0.5, fontSize: 12.5, color: COL.body });
  T(s, [{ text: NAME.mem, options: { breakLine: true, fontSize: 13, color: HEX.accent1 } }, { text: "0/40", options: { fontSize: 30, bold: true, color: HEX.dk1 } }], { x: M + 0.3, y: y + 1.35, w: lw - 0.6, h: 1.0 });
  T(s, [{ text: NAME.nomem, options: { breakLine: true, fontSize: 13, color: HEX.accent5 } }, { text: "0/40", options: { fontSize: 30, bold: true, color: HEX.dk1 } }], { x: M + 0.3, y: y + 2.45, w: lw - 0.6, h: 1.0 });
  T(s, "가장자리가 눈앞에 있으니 둘이 같다. 가장자리 중앙값 0.32 m 대 0.30 m, 차이 없음. 이 장면의 이점은 카메라에서 나왔다.", { x: M + 0.3, y: y + 3.6, w: lw - 0.6, h: 1.3, fontSize: 12.5, color: COL.ink });
  const rx = M + lw + 0.4, rw = W - M - rx;
  T(s, "계단을 등지고 물러날 때 (금지구역 52 cm 어긋남, 60회)", { x: rx, y: y - 0.02, w: rw, h: 0.4, fontSize: 16, bold: true, color: COL.ink });
  const iw = 4.0, iy = y + 0.42;
  const ih = photo(s, "s8_three.jpg", rx, iy, iw, 1245, 928, [[250, 610, "A"], [900, 500, "C"], [1010, 560, "D"]], "기억 없는 카메라가 계단을 등지고 물러나 모서리까지 간 장면. 왼쪽 RViz, 오른쪽 Gazebo");
  photo(s, "s8_two.jpg", rx + iw + 0.35, iy, iw, 1245, 928, [[255, 515, "A"], [360, 720, "B"], [895, 495, "C"], [1030, 570, "D"]], "카메라 기억이 지나오며 본 가장자리를 기억해 그 앞에서 멈춘 장면. 왼쪽 RViz, 오른쪽 Gazebo");
  T(s, `${NAME.nomem}: 등 뒤 칸이 비어 모서리까지`, { x: rx, y: iy + ih + 0.06, w: iw, h: 0.3, fontSize: 12, bold: true, color: COL.ink });
  T(s, `${NAME.mem}: B가 남아 그 앞에서 멈춤`, { x: rx + iw + 0.35, y: iy + ih + 0.06, w: iw, h: 0.3, fontSize: 12, bold: true, color: COL.mag });
  T(s, "A 로봇   B 막힌 칸 (금지구역과 기억)   C 실제 로봇   D 실제 계단.  시드 601, C3, 화면용 회차", { x: rx, y: iy + ih + 0.4, w: rw, h: 0.28, fontSize: 11, color: COL.body });
  const sy = iy + ih + 0.78;
  const c = (t, o) => ({ text: t, options: Object.assign({ align: "right" }, o || {}) });
  const rows = [
    [hd(""), hd(NAME.std, { align: "right" }), hd(NAME.mem, { align: "right" }), hd(NAME.nomem, { align: "right" })],
    [{ text: "안전 실패", options: { bold: true, color: HEX.dk1 } }, c("20/20", { bold: true, color: HEX.dk1 }), c("0/20", { bold: true, color: HEX.accent1 }), c("20/20", { bold: true, color: HEX.dk1 })],
    [{ text: "가장자리 중앙값", options: { bold: true, color: HEX.dk1 } }, c("0.004 m"), c("0.295 m"), c("−0.007 m")],
  ];
  s.addTable(rows, TABLE({ x: rx, y: sy, w: rw, colW: [1.9, (rw - 1.9) / 3, (rw - 1.9) / 3, (rw - 1.9) / 3], fontSize: 12.5, rowH: 0.32, objectName: "backup table" }));
  T(s, "카메라 기억 대 기억 없는 카메라 Holm p = 1.5×10⁻¹¹. 음수는 로봇 중심이 가장자리를 넘었다는 뜻(몸 절반이 계단 위), 추락 0.", { x: rx, y: sy + 1.0, w: rw, h: 0.28, fontSize: 10, color: COL.mute });
}

// 22. 과정 공개
pres.addSection({ title: "정리" });
{
  const s = page("결과를 보고 바꾼 것은 그렇다고 적었다", "정리",
    "결과를 보고 바꾼 것은 그렇다고 적었습니다. 금지구역 오차를 한 칸에서 두 칸으로 키운 것은 사전 시험 결과를 본 뒤였기 때문에, 탐색으로 돌리고 새 시드로 확인 시험을 따로 했습니다. 기억 시험의 목적지 거리도 화면을 확인한 뒤 고쳤습니다. 사람 모형은 문 끼임 같은 문제를 고친 뒤 고정했습니다. 시험마다 판정 규칙을 결과 전에 해시로 잠갔고, 기억의 이점이 없었던 앞 방향 결과도 그대로 보고합니다.");
  const rows = [
    ["금지구역 오차 크기", "한 칸(26 cm) 사전 시험이 미리 정한 규칙에 걸렸다. 두 칸으로 키운 것은 결과를 본 뒤라, 탐색으로 돌리고 새 시드로 확인 시험을 했다."],
    ["기억 시험", "첫 설계는 카메라 기억이 계단 옆 0.55 m 지점에 들어가지 못해 비교가 안 됐다. 화면을 보고 1.10 m로 고쳤다."],
    ["사람 모형", "문 끼임, 벽 통과, 사람끼리 겹침을 고친 뒤 고정하고 사전 시험을 했다."],
    ["판정 규칙", "시험마다 결과 전에 규칙을 문서에 쓰고 파일 해시로 잠갔다."],
    ["안 좋은 결과", "앞으로 지나가는 시험에서 기억의 이점은 없었다. 그대로 보고한다."],
  ];
  rows.forEach(([k, v], i) => {
    const y = 1.75 + i * 0.98;
    hline(s, M, y, W - 2 * M, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, k, { x: M, y: y + 0.18, w: 2.6, h: 0.4, fontSize: 18, bold: true, color: COL.ink });
    T(s, v, { x: M + 2.8, y: y + 0.18, w: W - 2 * M - 2.8, h: 0.75, fontSize: 15, color: COL.body });
  });
}

// 23. 결론
{
  const s = pres.addSlide({ masterName: "BLACK", sectionTitle: "정리" });
  rect(s, M, 1.2, 0.12, 1.85, HEX.accent3);
  T(s, "카메라는 앞의 어긋난 금지구역을,\n기억은 등 뒤의 계단을 막는다", { x: M + 0.45, y: 1.2, w: W - 2 * M - 0.45, h: 1.85, fontSize: 42, bold: true, color: "FFFFFF", valign: "middle", lineSpacingMultiple: 1.05 });
  const items = [["금지구역이 두 칸 어긋날 때 IR 개입", "21/40에서 0/40"], ["사람을 비켜 갈 때 IR 개입", "7/40에서 0/40"], ["등지고 물러날 때 안전 실패", "20/20에서 0/20"], ["정상 통행 도착", "80/80 그대로, 대신 Precision이 0.05–0.06 낮다"]];
  items.forEach(([k, v], i) => {
    const y = 3.55 + i * 0.5;
    T(s, k, { x: M + 0.45, y, w: 4.6, h: 0.42, fontSize: 16, color: "B9BEC4", valign: "middle" });
    T(s, v, { x: M + 5.1, y, w: 7.0, h: 0.42, fontSize: 16, bold: true, color: "FFFFFF", valign: "middle" });
  });
  T(s, "금지구역은 그대로 그리되 안전 장치로 믿지 말고, 차단물을 세울 수 없는 가장자리에는 로봇이 직접 보고 기억하는 층을 하나 더 두자.", { x: M + 0.45, y: 5.85, w: W - 2 * M - 0.45, h: 0.9, fontSize: 18, color: "FFFFFF" });
  s.addNotes("정리하겠습니다. 카메라는 눈앞의 어긋난 금지구역을, 기억은 등 뒤의 계단을 막았습니다. 금지구역이 두 칸 어긋날 때 IR 개입 21에서 0, 사람을 비켜 갈 때 7에서 0, 등지고 물러날 때 안전 실패 20에서 0이었습니다. 정상 통행에서는 도착이 같았고, 대가는 안전한 칸을 조금 더 막는 정도였습니다. 현장에 드리고 싶은 말은 하나입니다. 금지구역은 그대로 그리되 안전 장치로 믿지 말고, 차단물을 세울 수 없는 가장자리에는 로봇이 직접 보고 기억하는 층을 하나 더 두자는 것입니다.");
}

// 24. 한계
{
  const s = page("이 결과로 말할 수 없는 것", "정리",
    "말할 수 없는 것도 분명히 하겠습니다. 모든 결과는 시뮬레이션입니다. 금지구역이 두 칸 어긋나는 일이 현장에서 얼마나 잦은지는 근거가 약해 설문으로 보완하고 있습니다. 안전 실패의 차이는 시험마다 유의하지 않았고, 유의한 것은 IR 개입과 가장자리 거리입니다. 카메라 기억은 계단 바로 옆 목적지에 들어가지 못하는 통행 손해도 있습니다. 다음 단계는 실제 로봇과 실제 운영자의 그리기 오차로 확인하는 것입니다.");
  const rows = [
    ["시뮬레이션뿐", "모든 결과는 Gazebo 시뮬레이션이다. 실제 깊이카메라는 유리, 검은 바닥, 햇빛에서 결측이 더 많다."],
    ["오차가 얼마나 잦은가", null],
    ["유의성", "가장자리 15 cm 안까지 간 안전 실패의 차이는 시험마다 유의하지 않았다(p ≈ 0.06). 유의한 것은 IR 개입과 가장자리 거리다."],
    ["통행의 대가", "카메라 기억은 계단 바로 옆 목적지(0.55 m)에 들어가지 않는다. 안전 쪽으로는 좋지만 통행을 잃는다."],
  ];
  rows.forEach(([k, v], i) => {
    const y = 1.75 + i * 1.0;
    hline(s, M, y, W - 2 * M, i === 0 ? HEX.dk1 : "D9DCE0", i === 0 ? 1.5 : 0.75);
    T(s, k, { x: M, y: y + 0.18, w: 3.0, h: 0.4, fontSize: 18, bold: true, color: COL.ink });
    const txt = v ? v : [{ text: "금지구역이 두 칸 어긋나는 일이 현장에서 얼마나 잦은지 근거가 약하다. 그리기 오차 설문: " }, { text: "[설문: 한 칸 이상 어긋난 변 __ %]", options: { bold: true, color: HEX.accent1 } }];
    T(s, txt, { x: M + 3.2, y: y + 0.18, w: W - 2 * M - 3.2, h: 0.78, fontSize: 15, color: COL.body });
  });
  rect(s, M, 6.05, 0.1, 0.65, HEX.accent3);
  T(s, "다음 단계: 실제 로봇, 실제 운영자의 그리기 오차, 차단물 없는 가장자리 실측", { x: M + 0.35, y: 6.05, w: W - 2 * M - 0.35, h: 0.65, fontSize: 18, bold: true, color: COL.ink, valign: "middle" });
}

// 부록 A
pres.addSection({ title: "부록" });
{
  const s = page("부록 A. IR 급정지 뒤 복구하다 모서리로 떨어진 1회", "부록",
    "질문이 나오면 보여 드리는 장입니다. 시드 620에서 현장 표준 로봇이 IR 급정지 뒤 복구 동작을 하다가 계단 모서리로 떨어졌습니다. 본 시험 860회 가운데 실제 추락은 이 1회뿐입니다.");
  const vh = 4.9, vw = vh * 720 / 600;
  s.addMedia({ type: "video", path: path.join(IMG, "fall620.mp4"), cover: "data:image/jpeg;base64," + fs.readFileSync(path.join(IMG, "fall620_poster.jpg")).toString("base64"), x: M, y: 1.75, w: vw, h: vh, objectName: "seed 620 video" });
  const x = M + vw + 0.6, w = W - M - x;
  T(s, "금지구역 두 칸 어긋남, 현장 표준", { x, y: 1.85, w, h: 0.4, fontSize: 18, bold: true, color: COL.ink });
  T(s, "시드 620, 위에서 본 카메라, 14초", { x, y: 2.3, w, h: 0.35, fontSize: 14, color: COL.body });
  T(s, "본 시험 860회 가운데 실제 추락은 이 1회뿐이다. 나머지는 ‘마지막 방어선(IR)까지 갔다’, ‘가장자리 0.15 m 안까지 갔다’로 말한다.", { x, y: 3.0, w, h: 1.6, fontSize: 16, color: COL.ink });
  T(s, "클릭하면 재생된다", { x, y: 6.3, w, h: 0.3, fontSize: 12, color: COL.mute });
}

// 부록 B
{
  const s = page("부록 B. 본 시험 860회 결과", "부록", "질문이 나오면 보여 드리는 숫자 표입니다.");
  const g = (t) => ({ text: t, options: { color: HEX.dk2 } });
  const m = (t) => ({ text: t, options: { color: HEX.accent1, bold: true } });
  const b = (t) => ({ text: t, options: { bold: true, color: HEX.dk1 } });
  const rows = [
    [hd("시험 (회차)"), hd("조건"), hd(NAME.std), hd(NAME.mem), hd(NAME.nomem), hd("판정")],
    [b("정상 (320)"), "금지구역 맞음, 0.15 / 0.50 m", g("도착 80/80, 0.50 m는 길 없음"), m("도착 80/80, 실패 0/80"), "", "성립, 대가 없음"],
    [b("금지구역이 어긋남 (160)"), "두 칸 어긋남", g("IR 개입 21/40, 실패 4/40, 추락 1"), m("0/40, 0/40"), "", "성립 (p 1.3e-8)"],
    [b("월드 2 (80)"), "같음, 10회씩", g("IR 개입 1/20, 여유 감소 0.072 m"), m("0/20, 0.021 m"), "", "재현 (여유 감소)"],
    [b("넓게 + 어긋남 (80)"), "0.30 / 0.15 m", g("IR 개입 9/40, 실패 4/40"), m("0/40, 0/40"), "", "성립 (p 0.0012)"],
    [b("사람 (120)"), "6명", g("IR 개입 7/40, 실패 2/40"), m("0/40, 0/40"), "1/40, 0/40", "IR 개입만 성립"],
    [b("기억, 앞 (40)"), "두 칸 어긋남", "", m("IR 개입 0/40"), "0/40", "미성립 (같음)"],
    [b("기억, 뒤 (60)"), "등지고 물러남", g("실패 20/20"), m("0/20"), "20/20", "성립 (p 1.5e-11)"],
  ];
  s.addTable(rows, TABLE({ x: M, y: 1.7, w: W - 2 * M, colW: [2.0, 2.0, 2.85, 2.05, 1.6, W - 2 * M - 10.5], fontSize: 12.5, rowH: 0.56, objectName: "numbers" }));
  T(s, "안전 실패 차이는 시험마다 유의하지 않다(p ≈ 0.06). 세 시험을 합친 10/120 대 0/120은 결과를 본 뒤 합친 탐색적 숫자다.", { x: M, y: 6.4, w: W - 2 * M, h: 0.4, fontSize: 12, color: COL.mute });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
