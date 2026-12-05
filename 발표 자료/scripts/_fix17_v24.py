import copy, sys
from pptx import Presentation
from pptx.util import Inches
SRC, OUT = sys.argv[1], sys.argv[2]
p = Presentation(SRC); s = p.slides[16]
shapes = {sh.shape_id: sh for sh in s.shapes}
lab, tbl = shapes[4], shapes[18]
# 표를 아래로 내리고, 차트 라벨과 같은 꼴의 표 제목을 붙인다
tbl.top = Inches(2.1)
el = copy.deepcopy(lab._element)
s.shapes._spTree.append(el)
new = s.shapes[-1]
new.left, new.top, new.width = Inches(9.5), Inches(1.7), Inches(3.13)
runs = new.text_frame.paragraphs[0].runs
runs[0].text = "F1  "
runs[1].text = "정상 조건 (마스크 정합)"
for r in runs[2:]:
    r.text = ""
# 표 아래 해석 한 줄
cap = copy.deepcopy(shapes[12]._element)
s.shapes._spTree.append(cap)
c = s.shapes[-1]
c.left, c.top, c.width, c.height = Inches(9.5), Inches(5.5), Inches(3.13), Inches(0.45)
c.text_frame.word_wrap = True
cr = c.text_frame.paragraphs[0].runs
cr[0].text = "정상 조건에서는 현장 표준 F1이 약간 높다 (Precision 차이). 오프셋 52 cm에서는 0.61 대 0.84로 뒤집힌다."
for r in cr[1:]:
    r.text = ""
n = s.notes_slide.notes_text_frame
n.text = n.text.replace(
    "비용도 있습니다. 안전한 셀까지 조금 더 막아 Precision이 0.91에서 0.92로, 현장 표준의 0.97에서 0.98보다 낮습니다.",
    "비용도 있습니다. 안전한 셀까지 조금 더 막아 Precision이 0.91에서 0.92로, 현장 표준의 0.97에서 0.98보다 낮습니다. 그래서 오른쪽 표처럼 정상 조건의 F1은 현장 표준이 조금 높습니다. 이것이 저희가 치르는 대가이고, 도착과 시간은 같았습니다.")
assert "오른쪽 표처럼" in n.text
p.save(OUT)
print("ok")

# 2차: 표 줄바꿈 줄이기 (열 폭 · 행 라벨), 설명 줄이기
p = Presentation(OUT); s = p.slides[16]
tb = [sh for sh in s.shapes if sh.has_table][0]
t = tb.table
print([round(c.width / 914400, 2) for c in t.columns])
t.columns[0].width, t.columns[1].width, t.columns[2].width = Inches(0.78), Inches(1.1), Inches(1.25)
def set_cell(r, c, text):
    para = t.cell(r, c).text_frame.paragraphs[0]
    para.runs[0].text = text
    for x in para.runs[1:]:
        x.text = ""
set_cell(2, 0, "실패")
set_cell(3, 0, "시간")
for r in range(len(t.rows)):
    t.rows[r].height = Inches(0.4)
cap = s.shapes[-1]
cap.text_frame.paragraphs[0].runs[0].text = "정상 조건에선 현장 표준 F1이 약간 높다 = 대가. 52 cm 오프셋에선 0.61 대 0.84로 뒤집힌다."
cap.top = Inches(5.45)
p.save(OUT)
print("ok2")
