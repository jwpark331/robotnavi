"""풀기 시험(16장)이 끝난 뒤에 적용: geometry.CONDITIONS에 ⑤i P2navi(= P2nav + 앞 IR)를 더한다. (도는 시험의 고정 파일을 중간에 고치지 않으려고 미뤄 둠)

    python3 tools/pending/geometry_P2navi.patch.py
"""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ws", "src", "cliff_demo", "cliff_demo", "geometry.py")
s = open(p).read()
a = '''    "P2nav": dict(label="+ 깊이 점군 → Nav2 VoxelLayer (바닥 아래 점)", keepout=True, cliff="points", frame="odom", nav2_voxel=True),
'''
b = a + '''    # v10 18장 B (12-05): ⑤i — P2nav + 앞 IR 4개 (v10 세 로봇과 몸체 · 센서를 맞춤). VoxelLayer 설정은 v6 그대로
    "P2navi": dict(label="+ 깊이 점군 → Nav2 VoxelLayer + 앞 IR", keepout=True, cliff="points", frame="odom", nav2_voxel=True, ir=True),
'''
assert s.count(a) == 1 and "P2navi" not in s
open(p, "w").write(s.replace(a, b))
print("P2navi 추가")
