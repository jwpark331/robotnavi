"""v26: lethal → '통행 불가' (슬라이드 · 부록 · 노트), 발표자 노트 문구 정리 (MiR 소개 · 역접 · 실제 발표 말투)."""
import sys
from pptx import Presentation

SRC, OUT = sys.argv[1], sys.argv[2]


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
    pos, first = 0, True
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


E = [
    (6, "통로에서 lethal이 아닌 셀을 찾지 못해", "통로에서 지나갈 수 있는 셀을 찾지 못해"),
    (9, "costmap에 lethal로 넣고", "costmap에 통행 불가로 넣고"),
    (9, "셀이 lethal이라 비켜 간다", "셀이 통행 불가라 비켜 간다"),
    (9, "보내 lethal로 만든다", "보내 통행 불가로 만든다"),
    (10, "증거가 쌓여야 lethal로 바꾼다", "증거가 쌓여야 통행 불가로 바꾼다"),
    (10, "lethal 임계값", "통행 불가 임계값"),
    (10, "포화돼 lethal이 되지 않는다", "포화돼 통행 불가가 되지 않는다"),
    (18, "자홍: lethal 셀", "자홍: 통행 불가 셀"),
    (21, "B lethal 셀 (마스크 ∪ 기억)", "B 통행 불가 셀 (마스크 ∪ 기억)"),
    (28, "lethal이 된다", "통행 불가가 된다"),
    (28, "결측만으로는 lethal이 되지 않는다", "결측만으로는 통행 불가가 되지 않는다"),
    (28, "lethal 임계값", "통행 불가 임계값"),
    (30, "결측만으로는 lethal이 되지 않는다", "결측만으로는 통행 불가가 되지 않는다"),
]

N = [
    (2, "대신 제조사 설명서가 업계 사정을 보여 줍니다. MiR 설명서는", "이 위험은 로봇을 만드는 회사도 알고 있습니다. 물류용 이동 로봇을 만드는 덴마크 회사 MiR은 설명서에"),
    (2, "그런데 사람이 쓰는 계단에는", "하지만 사람이 쓰는 계단에는"),
    (6, "계단 옆 통로가 lethal 셀로 덮여", "계단 옆 통로가 통행 불가 셀로 덮여"),
    (8, "그래서 질문은 이것입니다. 마스크는 그대로 두고 이 층을 더하면 세 시나리오를 막을 수 있는가.", "기존 마스크는 그대로 두고, 이 층을 하나 더 얹는 방식입니다."),
    (9, "제안은 한 문장입니다. 관측한 cliff 셀을 costmap에 lethal로 넣고, 지우지 않는다.", "제안은 깊이카메라로 본 cliff 셀을 costmap에서 통행 불가로 만들고, 시야를 벗어나도 지우지 않는 것입니다."),
    (9, "왼쪽은 현장 표준의 costmap입니다.", "먼저 왼쪽, 현장 표준의 costmap입니다."),
    (9, "오른쪽은 카메라 기억을 더한 costmap입니다.", "반면 오른쪽, 카메라 기억을 더한 costmap에서는"),
    (9, "셀이 lethal이라 경로가", "셀이 통행 불가라 경로가"),
    (9, "KeepoutFilter 마스크로 발행합니다.", "KeepoutFilter 마스크로 보내 통행 불가 셀로 만듭니다."),
    (10, "lethal로 바꿀지는", "통행 불가로 바꿀지는"),
    (10, "결측만으로는 lethal이 되지 않게", "결측만으로는 통행 불가가 되지 않게"),
    (11, "판정은 로봇의 추정이 아니라 Gazebo ground truth로 합니다.", "가장자리까지의 거리는 로봇이 추정한 위치가 아니라, 시뮬레이터가 알고 있는 실제 위치로 잽니다."),
    (13, "ground truth 기준으로 가장 가까이 간 거리이고", "시뮬레이터의 실제 위치로 잰 가장 가까운 거리이고"),
    (18, "오른쪽이 Gazebo ground truth입니다.", "오른쪽이 Gazebo의 실제 장면입니다."),
    (18, "자홍이 lethal 셀,", "자홍이 통행 불가 셀,"),
    (18, "costmap에서 lethal 셀은", "costmap에서 통행 불가 셀은"),
    (18, "C 자리에 lethal 셀이 더 있습니다.", "C 자리에 통행 불가 셀이 더 있습니다."),
    (23, "현장에 드리고 싶은 말은 하나입니다. keepout 마스크는 그대로 그리되 안전 장치로 믿지 말고, 차단물을 못 세우는 가장자리에는 직접 관측하고 기억하는 costmap 층을 하나 더 두자는 것입니다.",
     "keepout 마스크는 그대로 그리되, 안전 장치로만 믿어서는 안 됩니다. 차단물을 못 세우는 가장자리에는 로봇이 직접 보고 기억하는 costmap 층을 하나 더 두는 것이 필요합니다."),
]

p = Presentation(SRC)
S = list(p.slides)
miss = []
for sn, old, new in E:
    if not any([replace_in_para(pa, old, new) for pa in paragraphs(S[sn - 1])]):
        miss.append(("slide", sn, old))
for sn, old, new in N:
    tf = S[sn - 1].notes_slide.notes_text_frame
    if old not in tf.text:
        miss.append(("note", sn, old))
        continue
    tf.text = tf.text.replace(old, new)
p.save(OUT)
left = []
for i, s in enumerate(S, 1):
    t = " ".join(pa.text if hasattr(pa, "text") else "" for pa in paragraphs(s)) + s.notes_slide.notes_text_frame.text
    if "lethal" in t:
        left.append(i)
print("missing", miss, "lethal left on", left)
