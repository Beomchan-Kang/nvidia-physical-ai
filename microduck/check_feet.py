"""MicroDuck 발바닥 접촉 확인 스크립트 (Isaac Sim 5.x)

하는 일
1. microduck_scene.usda를 엽니다.
2. 발바닥 충돌체(sole_left, sole_right)를 빨간색으로 보이게 하고,
   발의 겉모양(시각용 메시)은 숨깁니다. → 실제로 바닥에 닿는 모양이 보여요.
3. Play를 자동으로 누르고, 0.5초마다 발과 몸통이 처음보다 몇 도 기울었는지 출력합니다.
   (처음 자세에서는 발바닥이 바닥과 평행합니다.)

실행 (호스트 터미널):
    cd ~/nvidia_dli/isaacsim && ./python.sh ~/microduck_usd/check_feet.py
"""

import math
import os
import sys

from isaacsim import SimulationApp

scene_path = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/microduck_usd/microduck_scene.usda")
app = SimulationApp({"headless": False})

import omni.timeline
import omni.usd
from omni.physx import get_physx_interface
from pxr import Gf, Usd, UsdGeom

GEOM = "/World/microduck/Geometry"
FEET = {
    "왼발": ("ankle_left", "left_foot_collision", "sole_left"),
    "오른발": ("ankle_right", "right_foot_collision", "sole_right"),
}
SOLE_LENGTH = 0.054  # 발바닥 앞뒤 길이 [m]

omni.usd.get_context().open_stage(scene_path)
for _ in range(10):
    app.update()
stage = omni.usd.get_context().get_stage()

# ---- 발바닥 충돌체를 빨갛게 보이게, 겉모양은 숨기기 --------------------------
for ankle, coll, sole in FEET.values():
    ankle_path = f"{GEOM}/{ankle}"
    for child in stage.GetPrimAtPath(ankle_path).GetChildren():
        if child.GetName() == coll:
            child.SetInstanceable(False)  # 인스턴스는 수정할 수 없어서 풀어줌
        elif child.IsA(UsdGeom.Imageable) and not child.GetTypeName().startswith("Physics"):
            UsdGeom.Imageable(child).MakeInvisible()  # 시각용 메시 숨기기
    mesh = UsdGeom.Mesh(stage.GetPrimAtPath(f"{ankle_path}/{coll}/{sole}"))
    mesh.GetPurposeAttr().Set(UsdGeom.Tokens.default_)
    mesh.CreateDisplayColorAttr([Gf.Vec3f(1.0, 0.1, 0.1)])
    # 겉모양 머티리얼만 해제해서 빨간색이 보이게 (물리 머티리얼 material:binding:physics는 유지)
    rel = mesh.GetPrim().GetRelationship("material:binding")
    if rel:
        rel.ClearTargets(True)

# ---- 처음 자세(발바닥이 평평한 자세)의 회전 저장 -----------------------------
cache = UsdGeom.XformCache()
watch = {name: f"{GEOM}/{v[0]}" for name, v in FEET.items()}
watch["몸통"] = f"{GEOM}/trunk_base"
start_rot = {name: cache.GetLocalToWorldTransform(stage.GetPrimAtPath(p)).ExtractRotation() for name, p in watch.items()}


def tilt(name, path):
    """처음 자세 대비 앞뒤 기울기 [deg]. +면 앞(발끝)이 아래로."""
    t = get_physx_interface().get_rigidbody_transformation(path)
    if not t["ret_val"]:
        return None
    x, y, z, w = t["rotation"]
    now = Gf.Rotation(Gf.Quatd(w, x, y, z))
    rel = start_rot[name].GetInverse() * now
    fwd = rel.TransformDir(Gf.Vec3d(1, 0, 0))
    return math.degrees(math.atan2(-fwd[2], math.hypot(fwd[0], fwd[1])))


omni.timeline.get_timeline_interface().play()
print("\n[check_feet] Play 시작. 0.5초마다 기울기를 출력합니다. 창을 닫으면 끝나요.\n")

frame = 0
while app.is_running():
    app.update()
    frame += 1
    if frame % 30 == 0 and frame <= 30 * 20:
        parts = []
        for name, path in watch.items():
            a = tilt(name, path)
            if a is None:
                parts.append(f"{name} ?")
            elif name == "몸통":
                parts.append(f"{name} {a:+5.1f}°")
            else:
                heel = SOLE_LENGTH * math.sin(math.radians(a)) * 1000
                parts.append(f"{name} {a:+5.1f}° (뒤꿈치 {heel:+4.1f}mm)")
        print(f"[약 {frame / 60:4.1f}s] " + " | ".join(parts))
app.close()
