"""v25 본문: 순서를 바꾼 덱(main_v25_reord2)의 쪽 참조 · 중복 문구 · 노트 연결어를 고친다."""
import sys
from pptx import Presentation
def paragraphs(slide):
    for sh in slide.shapes:
        if sh.has_text_frame:
            yield from sh.text_frame.paragraphs
        if sh.has_table:
            for row in sh.table.rows:
                for c in row.cells:
                    yield from c.text_frame.paragraphs


def replace_in_para(para, old, new):
    runs = list(para.runs)
    full = "".join(r.text for r in runs)
    i = full.find(old)
    if i < 0:
        return False
    j = i + len(old)
    pos = 0
    first = True
    for r in runs:
        a, b = pos, pos + len(r.text)
        pos = b
        if b <= i or a >= j:
            continue
        s, e = max(a, i) - a, min(b, j) - a
        if first:
            r.text = r.text[:s] + new + r.text[e:]
            first = False
        else:
            r.text = r.text[:s] + r.text[e:]
    return True



SRC, OUT = sys.argv[1], sys.argv[2]
p = Presentation(SRC)
S = list(p.slides)

E = [
    (6, "현장 표준(baseline), 마스크 정합. 도착 회차 (80회 중)", "정상 시험 (설정은 11–15장), 마스크 정합. 도착 회차 (80회 중)"),
    (14, "사후 적용했다(17장)", "사후 적용했다(22장)"),
    (16, "정상 조건에서 도착은 둘 다 80/80, 안전 실패 0/80.", "한 칸 오프셋 + 사람: 추락 10/40 대 0/40 (20장). 정상 조건 도착은 둘 다 80/80."),
    (24, "현장 표준이 떨어졌다(21장)", "현장 표준이 떨어졌다(20장)"),
    (24, "21장의 추락 10/40도", "20장의 추락 10/40도"),
    (24, "차단물 없는 가장자리, 부록 C 검증", "차단물 없는 가장자리 (검증 기록은 부록 C)"),
]
miss = []
for sn, old, new in E:
    if not any([replace_in_para(pa, old, new) for pa in paragraphs(S[sn - 1])]):
        miss.append((sn, old))

# 4장(원인): 맨 아래 "margin을 키워 덮으면…" 문장과 노란 막대 삭제 (6장과 중복)
s4 = S[3]
for sh in list(s4.shapes):
    if sh.shape_id in (55, 56):
        sh._element.getparent().remove(sh._element)

N = {
    4: ("마스크가 어긋나는 원인은 셋입니다.", "이 두 가정은 현장에서 쉽게 깨집니다. 마스크가 어긋나는 원인은 셋입니다."),
    5: ("이 가정이 깨지는 시나리오가 셋 있습니다.", "가정이 깨지면 로봇이 계단 가장자리로 다가가는 시나리오가 셋 생깁니다."),
    14: ("결과는 17장에서 보여 드립니다.", "결과는 22장에서 보여 드립니다."),
    16: ("마스크가 정합인 정상 조건에서는 둘 다 80번 모두 도착했습니다.", "한 칸 오프셋에 사람이 겹치면 현장 표준은 10번 떨어졌습니다. 마스크가 정합인 정상 조건에서는 둘 다 80번 모두 도착했습니다. 이제 시나리오별로 보겠습니다."),
    21: ("마지막은 기억의 몫, ablation입니다.", "세 번째 시나리오, 후진입니다. 여기서 기억의 몫을 ablation으로 가릅니다."),
    22: ("정상 조건입니다. margin 0.15 m에서", "그럼 대가는 무엇일까요. 정상 조건, margin 0.15 m에서"),
}
for sn, (old, new) in N.items():
    tf = S[sn - 1].notes_slide.notes_text_frame
    if old not in tf.text:
        miss.append(("note", sn, old))
        continue
    tf.text = tf.text.replace(old, new)
p.save(OUT)
print("missing", miss)
