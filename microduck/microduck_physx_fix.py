#!/usr/bin/env python3
"""MicroDuck USD를 Isaac Sim 5.x(PhysX)에서 서 있게 고치는 스크립트.

NVIDIA가 공개한 microduck_walk.usd는 Isaac Lab의 Newton 물리엔진용이라
Isaac Sim 5.x의 PhysX로 Play하면 아래 문제가 생깁니다.

1. 링크(rigid body)들이 서로의 자식으로 중첩돼 있어서 PhysX가 안쪽 링크를
   몸체로 만들지 못합니다. 그래서 "CreateJoint - no bodies defined at body0
   and body1" 경고가 나고 관절이 생기지 않습니다.
2. 관절 드라이브의 stiffness/damping이 0입니다(Newton의 BAM 모터 모델이 토크를
   직접 계산하기 때문). 관절이 생겨도 다리에 힘이 없습니다.
3. 로봇 원점이 몸통 중심이라 발바닥이 원점보다 약 10cm 아래에 있습니다.
   z=0에 두면 다리가 바닥에 박혀서 튕기거나 넘어집니다.

이 스크립트가 하는 일
- 중첩된 링크를 모두 /microduck/Geometry 바로 아래로 옮깁니다(월드 위치는 그대로).
- 관절 body0/body1 등 모든 경로 참조를 새 위치로 바꿉니다.
- Isaac Lab의 서 있는 자세(microduck.py의 init_state)로 링크를 미리 돌려 둡니다.
- 관절 드라이브에 stiffness/damping과 목표 각도(서 있는 자세)를 넣습니다.
- ArticulationRootAPI를 /microduck으로 옮깁니다.
- 바닥, 조명, PhysicsScene이 들어 있는 장면 파일도 함께 만듭니다.

사용법 (호스트 터미널, Ubuntu 24.04):
    cd ~/microduck_usd
    uv run --no-project --with usd-core python microduck_physx_fix.py microduck_walk.usd

결과:
    microduck_walk_physx.usd   고친 로봇
    microduck_scene.usda       바닥 + 조명 + 로봇(이 파일을 Isaac Sim에서 열기)
"""

import argparse
import math
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics

# Isaac Lab microduck.py의 서 있는 자세 (단위: rad)
STAND_POSE_RAD = {
    "left_hip_yaw": 0.0,
    "right_hip_yaw": 0.0,
    "left_hip_roll": -0.0873,
    "right_hip_roll": 0.0873,
    "left_hip_pitch": -0.4579,
    "right_hip_pitch": 0.4579,
    "left_knee": -0.0049,
    "right_knee": 0.0049,
    "left_ankle": 0.4530,
    "right_ankle": -0.4530,
    "neck_pitch": 0.3491,
    "head_pitch": 0.3491,
    "head_yaw": 0.0,
    "head_roll": 0.0,
}

AXIS = {"X": Gf.Vec3d(1, 0, 0), "Y": Gf.Vec3d(0, 1, 0), "Z": Gf.Vec3d(0, 0, 1)}


def frame(pos, rot):
    """관절 로컬 프레임(위치 + 쿼터니언)을 4x4 행렬로."""
    m = Gf.Matrix4d()
    m.SetTransform(Gf.Rotation(Gf.Quatd(rot)), Gf.Vec3d(pos))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="원본 microduck_walk.usd")
    ap.add_argument("--out", default=None, help="고친 로봇 USD 경로")
    ap.add_argument("--scene", default=None, help="장면 파일 경로")
    ap.add_argument("--stiffness", type=float, default=0.1, help="PhysX 각도 드라이브 강성 [N·m/deg]")
    ap.add_argument("--damping", type=float, default=0.004, help="PhysX 각도 드라이브 감쇠 [N·m·s/deg]")
    ap.add_argument("--zero-pose", action="store_true", help="서 있는 자세 대신 모든 관절 0도")
    args = ap.parse_args()

    src = Path(args.src).resolve()
    out = Path(args.out) if args.out else src.with_name(src.stem + "_physx.usd")
    scene_path = Path(args.scene) if args.scene else src.with_name("microduck_scene.usda")
    pose = {k: 0.0 for k in STAND_POSE_RAD} if args.zero_pose else STAND_POSE_RAD

    # ---- 1. 원본에서 링크/관절 정보 읽기 -------------------------------------
    src_stage = Usd.Stage.Open(str(src))
    cache = UsdGeom.XformCache()
    root = src_stage.GetDefaultPrim()  # /microduck
    geom_path = root.GetPath().AppendChild("Geometry")

    bodies = [p for p in src_stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
    names = [b.GetName() for b in bodies]
    assert len(names) == len(set(names)), "링크 이름이 겹칩니다"
    world0 = {b.GetPath(): cache.GetLocalToWorldTransform(b) for b in bodies}
    base = next(b.GetPath() for b in bodies if b.HasAPI(UsdPhysics.ArticulationRootAPI))

    joints = []
    for p in src_stage.Traverse():
        if p.IsA(UsdPhysics.RevoluteJoint):
            j = UsdPhysics.RevoluteJoint(p)
            joints.append(dict(
                path=p.GetPath(), name=p.GetName(),
                b0=j.GetBody0Rel().GetTargets()[0], b1=j.GetBody1Rel().GetTargets()[0],
                f0=frame(j.GetLocalPos0Attr().Get(), j.GetLocalRot0Attr().Get()),
                f1=frame(j.GetLocalPos1Attr().Get(), j.GetLocalRot1Attr().Get()),
                axis=AXIS[j.GetAxisAttr().Get()],
            ))

    # ---- 2. 순기구학(FK)으로 서 있는 자세의 링크 위치 계산 -------------------
    # USD(Gf)는 행벡터 규약: world = local * parent
    # body1 = f1^-1 * R(axis, angle) * f0 * body0
    def fk(angles):
        world = {base: world0[base]}
        todo = list(joints)
        while todo:
            for j in list(todo):
                if j["b0"] in world:
                    r = Gf.Matrix4d().SetRotate(Gf.Rotation(j["axis"], math.degrees(angles.get(j["name"], 0.0))))
                    world[j["b1"]] = j["f1"].GetInverse() * r * j["f0"] * world[j["b0"]]
                    todo.remove(j)
        return world

    # 검산: 모든 관절 0도일 때 FK가 원본 위치와 같아야 함
    check = fk({})
    err = max((check[k].ExtractTranslation() - world0[k].ExtractTranslation()).GetLength() for k in world0)
    assert err < 1e-5, f"FK 검산 실패: {err}"
    world = fk(pose)

    # ---- 3. 새 레이어에서 링크를 Geometry 바로 아래로 옮기기 ------------------
    for f in (out, scene_path):
        if f.exists():
            f.unlink()  # 이전 실행 결과 덮어쓰기
    layer = Sdf.Layer.CreateNew(str(out))
    layer.TransferContent(Sdf.Layer.FindOrOpen(str(src)))

    new_path = {b.GetPath(): (b.GetPath() if b.GetPath() == base else geom_path.AppendChild(b.GetName())) for b in bodies}
    base_new = geom_path.AppendChild(Sdf.Path(base).name)
    new_path[base] = base_new

    # 깊은 링크부터 옮겨야 부모를 옮길 때 자식이 따라오지 않음
    for old in sorted(new_path, key=lambda p: -p.pathElementCount):
        dst = new_path[old]
        if old == dst:
            continue
        assert Sdf.CopySpec(layer, old, layer, dst), f"복사 실패 {old}"
        edit = Sdf.BatchNamespaceEdit()
        edit.Add(Sdf.NamespaceEdit.Remove(old))
        assert layer.Apply(edit), f"삭제 실패 {old}"

    def remap(p):
        best = None
        for old in new_path:
            if p.HasPrefix(old) and (best is None or old.pathElementCount > best.pathElementCount):
                best = old
        return p.ReplacePrefix(best, new_path[best]) if best is not None else p

    def fix_list(lst):
        for op in ("explicitItems", "addedItems", "prependedItems", "appendedItems", "deletedItems"):
            items = list(getattr(lst, op))
            if items:
                setattr(lst, op, [remap(x) if not x.isEmpty and x.IsAbsolutePath() else x for x in items])

    def visit(path):
        if path.IsPropertyPath():
            spec = layer.GetPropertyAtPath(path)
            if isinstance(spec, Sdf.RelationshipSpec):
                fix_list(spec.targetPathList)
            elif isinstance(spec, Sdf.AttributeSpec):
                fix_list(spec.connectionPathList)

    layer.Traverse(Sdf.Path.absoluteRootPath, visit)

    # ---- 4. 링크 위치, 관절 드라이브, 아티큘레이션 루트 수정 ------------------
    stage = Usd.Stage.Open(layer)
    for old, dst in new_path.items():
        prim = stage.GetPrimAtPath(dst)
        xf = UsdGeom.Xformable(prim)
        for name in ("xformOp:translate", "xformOp:orient", "xformOp:scale", "xformOp:transform"):
            if prim.HasAttribute(name):
                prim.RemoveProperty(name)
        xf.ClearXformOpOrder()
        t = Gf.Transform(world[old])
        xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(t.GetTranslation())
        xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(t.GetRotation().GetQuat()))

    for j in joints:
        prim = stage.GetPrimAtPath(remap(j["path"]))
        drive = UsdPhysics.DriveAPI.Get(prim, "angular")
        drive.GetStiffnessAttr().Set(args.stiffness)
        drive.GetDampingAttr().Set(args.damping)
        drive.GetTargetPositionAttr().Set(math.degrees(pose.get(j["name"], 0.0)))

    stage.GetPrimAtPath(base_new).RemoveAPI(UsdPhysics.ArticulationRootAPI)
    UsdPhysics.ArticulationRootAPI.Apply(root_prim := stage.GetPrimAtPath(root.GetPath()))

    # 발바닥이 z=0에 오도록 필요한 높이 계산 (충돌체는 purpose=guide)
    bbox = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
    zmin = bbox.ComputeWorldBound(root_prim).ComputeAlignedRange().GetMin()[2]
    height = -zmin + 0.002
    layer.Save()

    # 검산: 관절마다 body0 쪽 프레임과 body1 쪽 프레임 위치가 같은지
    cache2 = UsdGeom.XformCache()
    worst = 0.0
    for j in joints:
        w0 = j["f0"] * cache2.GetLocalToWorldTransform(stage.GetPrimAtPath(new_path[j["b0"]]))
        w1 = j["f1"] * cache2.GetLocalToWorldTransform(stage.GetPrimAtPath(new_path[j["b1"]]))
        worst = max(worst, (w0.ExtractTranslation() - w1.ExtractTranslation()).GetLength())
    nested = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)
              and any(a.HasAPI(UsdPhysics.RigidBodyAPI) for a in [p.GetParent()])]

    # ---- 5. 장면 파일 (바닥 + 조명 + PhysicsScene + 로봇) ---------------------
    scene = Usd.Stage.CreateNew(str(scene_path))
    UsdGeom.SetStageUpAxis(scene, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(scene, 1.0)
    world_prim = UsdGeom.Xform.Define(scene, "/World")
    scene.SetDefaultPrim(world_prim.GetPrim())
    ps = UsdPhysics.Scene.Define(scene, "/World/PhysicsScene")
    ps.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    ps.CreateGravityMagnitudeAttr(9.81)
    ground = UsdGeom.Cube.Define(scene, "/World/Ground")
    ground.CreateSizeAttr(1.0)
    ground.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.05))
    ground.AddScaleOp().Set(Gf.Vec3f(10, 10, 0.1))
    ground.CreateDisplayColorAttr([Gf.Vec3f(0.6, 0.6, 0.6)])
    UsdPhysics.CollisionAPI.Apply(ground.GetPrim())
    light = UsdLux.DistantLight.Define(scene, "/World/Light")
    light.CreateIntensityAttr(3000)
    light.AddRotateXYZOp().Set(Gf.Vec3f(-45, 0, 30))
    UsdLux.DomeLight.Define(scene, "/World/Dome").CreateIntensityAttr(500)
    robot = scene.DefinePrim("/World/microduck", "Xform")
    robot.GetReferences().AddReference("./" + out.name)
    UsdGeom.Xformable(robot).AddTranslateOp().Set(Gf.Vec3d(0, 0, height))
    scene.Save()

    print(f"고친 로봇  : {out}")
    print(f"장면 파일  : {scene_path}  <- Isaac Sim에서 이 파일을 여세요")
    print(f"링크 {len(bodies)}개, 관절 {len(joints)}개, 남은 중첩 링크 {len(nested)}개")
    print(f"관절 프레임 최대 오차 {worst * 1000:.3f} mm, 로봇 높이 {height:.4f} m")
    print(f"드라이브 stiffness {args.stiffness} N·m/deg, damping {args.damping} N·m·s/deg")


if __name__ == "__main__":
    main()
