"""발표자료의 영상 슬라이드 4장(17 · 20 · 22 · 24)에 재촬영 영상 · 포스터 · 이 회차 숫자를 넣는다 (12-07). 나머지 슬라이드는 그대로.
또 사용자가 슬라이드 순서를 바꾼 뒤 어긋난 장 번호 참조를 고친다 ("24장" → 23장, 출처의 "21장, 부록 C2" → 18장).

    python3 tools/swap_deck_videos.py <입력 pptx> <출력 pptx>
"""
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

import cv2

SRC, OUT = sys.argv[1], sys.argv[2]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAP = f"{ROOT}/demo_cliff/results_JW-laptop/capture_hf"
VID = f"{ROOT}/발표 자료/화면/비교영상_재촬영"
NOTE = "같은 설정 · 같은 시드로 다시 돌려 0.05 s 간격으로 찍은 회차 (본 시험 회차 아님, 숫자는 위 본 시험 결과). 클릭하면 재생."
JOBS = [  # 슬라이드 번호(발표 순서), 장면, 바닥 시나리오, 기본 시드, 영상, 노트
    (17, "h2", "SA", 605, "1_두칸_오프셋", NOTE),
    (20, "wide", "SA", 605, "2_margin확대_오프셋", NOTE),
    (22, "h3", "SAh", 618, "3_사람_회피", NOTE),
    (24, "s8", "S8d", 605, "4_후진_등뒤계단", NOTE.replace(" 클릭하면", " 앞 IR은 등 뒤 바닥을 보지 못한다. 클릭하면")),
]
NUM_Y_LIMIT = 6309360          # 쪽 번호(y 6400800) 위


def run(sc, S, robot, seed):
    tr, *sd = open(f"{CAP}/{sc}/pick_{robot}.txt").read().split()
    seed = int(sd[0]) if sd else seed
    return json.load(open(f"{CAP}/{sc}/{tr}/{S}_{robot}_{seed}/result.json"))


def meters(v):
    return f"{v:.2f} m".replace("-", "−")


def fix_refs(path, rule):
    """문단 안에서 'N장'의 N을 rule(N, 뒤 글자)로 바꾼다 (숫자와 '장'이 다른 텍스트 조각에 있어도)."""
    x = open(path, encoding="utf-8").read()
    log = []

    def fp(mp):
        p = mp.group()
        ts = list(re.finditer(r"<a:t>([^<]*)</a:t>", p))
        texts = [m.group(1) for m in ts]
        starts, pos = [], 0
        for t in texts:
            starts.append(pos)
            pos += len(t)
        joined = "".join(texts)
        edits = []
        for m in re.finditer(r"(\d+)(?=\s*장)", joined):
            new = rule(int(m.group(1)), joined[m.end():m.end() + 8])
            if new is None:
                continue
            ri = max(i for i, s in enumerate(starts) if s <= m.start(1))
            lo = m.start(1) - starts[ri]
            edits.append((ri, lo, m.group(1), str(new)))
        if not edits:
            return p
        for ri, lo, old, new in sorted(edits, reverse=True):
            texts[ri] = texts[ri][:lo] + new + texts[ri][lo + len(old):]
            log.append(f"{joined[:40]}… {old}→{new}")
        out, last = [], 0
        for m, t in zip(ts, texts):
            out.append(p[last:m.start(1)] + t)
            last = m.end(1)
        return "".join(out) + p[last:]
    x2 = re.sub(r"<a:p>.*?</a:p>", fp, x, flags=re.S)
    if x2 != x:
        open(path, "w", encoding="utf-8").write(x2)
    return log


X = tempfile.mkdtemp()
with zipfile.ZipFile(SRC) as z:
    z.extractall(X)
pres = open(f"{X}/ppt/presentation.xml").read()
rels = open(f"{X}/ppt/_rels/presentation.xml.rels").read()
rid = {re.search(r'Id="(rId\d+)"', r).group(1): re.search(r'Target="([^"]+)"', r).group(1) for r in re.findall(r"<Relationship [^>]*>", rels)}
order = [rid[r] for r in re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres)]

for n, sc, S, seed, vid, note in JOBS:
    a, b = run(sc, S, "P1ir", seed), run(sc, S, "P3i", seed)
    assert a["seed"] == b["seed"]
    path = f"{X}/ppt/{order[n - 1]}"
    srels = open(path.replace("slides/", "slides/_rels/") + ".rels").read()
    mp4 = sorted(set(re.findall(r'Target="\.\./media/([^"]+\.mp4)"', srels)))
    img = [t for t in re.findall(r'Target="\.\./media/([^"]+)"', srels) if not t.endswith(".mp4")]
    assert len(mp4) == 1 and len(img) == 1, (n, mp4, img)
    shutil.copy(f"{VID}/{vid}.mp4", f"{X}/ppt/media/{mp4[0]}")
    shutil.copy(f"{VID}/{vid}_poster.jpg", f"{X}/ppt/media/{img[0]}")
    x = open(path, encoding="utf-8").read()
    assert "이 회차 가장자리 최소 거리 d" in x, n
    ts = re.findall(r"<a:t>([^<]*)</a:t>", x)
    i = ts.index("이 회차 가장자리 최소 거리 d")
    note_i = next(k for k in range(i, len(ts)) if "클릭하면 재생" in ts[k])
    rep = {i + 1: meters(a["min_edge"]), i + 3: meters(b["min_edge"]), note_i: note}
    k = [-1]

    def sub(mt):
        k[0] += 1
        return f"<a:t>{rep.get(k[0], mt.group(1))}</a:t>"
    x = re.sub(r"<a:t>([^<]*)</a:t>", sub, x)
    x = re.sub(r"같은 시드 \d+", f"같은 시드 {a['seed']}", x, count=1)
    # 영상 비율(그래프 추가로 1302×838)에 맞춰 영상 틀을 쪽 번호 위까지로 줄이고, 안내 문구를 그 아래로
    vh, vw = cv2.VideoCapture(f"{VID}/{vid}.mp4").read()[1].shape[:2]
    pm = re.search(r'(<p:pic>.*?<a:off x=")(\d+)(" y=")(\d+)("/>\s*<a:ext cx=")(\d+)(" cy=")(\d+)(")', x, re.S)
    px0, py0 = int(pm.group(2)), int(pm.group(4))
    cy = NUM_Y_LIMIT - 91440 - 274320 - py0
    cx = int(cy * vw / vh)
    x = x[:pm.start()] + "".join([pm.group(1), str(px0), pm.group(3), str(py0), pm.group(5), str(cx), pm.group(7), str(cy), pm.group(9)]) + x[pm.end():]
    sps = list(re.finditer(r"<p:sp>.*?</p:sp>", x, re.S))
    sp = next(m for m in sps if "같은 설정" in m.group())
    s2 = re.sub(r'<a:off x="\d+" y="\d+"/>\s*<a:ext cx="\d+"', f'<a:off x="{px0}" y="{py0 + cy + 91440}"/><a:ext cx="{cx}"', sp.group(), count=1)
    x = x[:sp.start()] + s2 + x[sp.end():]
    # 오른쪽 숫자 칸(영상 오른쪽에 있던 것)을 줄어든 영상 옆으로 붙인다
    new_x = px0 + cx + 365760
    x = re.sub(r'<a:off x="(\d+)" y="(\d+)"/>', lambda m: f'<a:off x="{new_x}" y="{m.group(2)}"/>' if int(m.group(1)) >= 9000000 and int(m.group(1)) < 10000000 else m.group(), x)
    open(path, "w", encoding="utf-8").write(x)
    print(n, mp4[0], img[0], "시드", a["seed"], meters(a["min_edge"]), meters(b["min_edge"]), f"영상 틀 {cx}×{cy}")

# 장 번호 참조 (사용자가 영상 슬라이드를 각 시나리오 앞으로 옮긴 순서 기준)
src29 = order[28]
files = [f"{X}/ppt/{f}" for f in order]
for f in list(files):
    sr = open(f.replace("slides/", "slides/_rels/") + ".rels").read()
    files += [f"{X}/ppt/notesSlides/{nt}" for nt in re.findall(r'Target="\.\./notesSlides/([^"]+)"', sr)]
for f in files:
    if f.endswith(src29):
        rule = lambda n, after: 18 if n == 21 and after.startswith("장, 부록 C2") else (23 if n == 24 else None)
    else:
        rule = lambda n, after: 23 if n == 24 else None
    for l in fix_refs(f, rule):
        print("참조:", os.path.basename(f), l)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(f"{X}/[Content_Types].xml", "[Content_Types].xml")
    for root, _, fs in os.walk(X):
        for f in fs:
            full = os.path.join(root, f)
            arc = os.path.relpath(full, X)
            if arc != "[Content_Types].xml":
                z.write(full, arc, compress_type=zipfile.ZIP_STORED if f.endswith(".mp4") else zipfile.ZIP_DEFLATED)
shutil.rmtree(X)
print("저장:", OUT)
