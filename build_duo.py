# -*- coding: utf-8 -*-
"""
ClawHunt GT/BB 系列样件 —— 《双人协作搬运工》低模人物动作动画（原生工程）
用法：blender.exe --background --python build_duo.py
场景：两个低多边形人形合力抬起木箱，走到矮墙前，举箱过墙，放到墙另一侧。
结构：两个 Armature（11 骨/人，前臂 IK 约束锁定箱体把手）+ 独立木箱 Mesh +
LIMIT_ROTATION 约束；Action 关键帧驱动完整时间线（24fps × 240 帧 = 10 秒）。
产出：duo_carry.blend + evidence/proof_XX.jpg(4) + evidence/duo_carry.mp4
脚本不联网。Blender 4.2.9 可直接打开。
"""
import bpy, os, math

CWD = os.path.dirname(os.path.abspath(__file__))
FPS = 24
F_END = 240                      # 10 秒
OUT_BLEND = os.path.join(CWD, "duo_carry.blend")
EV = os.path.join(CWD, "evidence")
os.makedirs(EV, exist_ok=True)
PROOF_FRAMES = [int(x) for x in os.environ.get("GT_FRAMES", "30,70,180,220").split(",")]

WALL_X, WALL_H = 0.8, 0.5        # 矮墙位置/高度
BOX_HALF = 0.225                 # 木箱半长（X）

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------- 材质（程序化） ----------------
def make_mat(name, base, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m

MAT_SKIN1 = make_mat("SkinA", (0.55, 0.36, 0.25))
MAT_SKIN2 = make_mat("SkinB", (0.35, 0.30, 0.26))
MAT_SHIRT1 = make_mat("ShirtA", (0.15, 0.30, 0.45))
MAT_SHIRT2 = make_mat("ShirtB", (0.45, 0.20, 0.15))
MAT_PANTS = make_mat("Pants", (0.12, 0.13, 0.15))
MAT_WOOD = make_mat("WoodBox", (0.38, 0.24, 0.12), rough=0.7)
MAT_WALL = make_mat("WallBrick", (0.42, 0.30, 0.24), rough=0.8)
MAT_GROUND = make_mat("Ground", (0.16, 0.18, 0.14), rough=0.9)

def link(obj, mat):
    obj.data.materials.append(mat); return obj

# ---------------- 场景基础 ----------------
bpy.ops.mesh.primitive_plane_add(size=12, location=(0.2, 0, 0))
link(bpy.context.object, MAT_GROUND).name = "Ground"

def add_light(name, loc, energy, size=0.8, rot=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
    lo.location = loc
    if rot: lo.rotation_euler = rot
    return lo

add_light("Key", (1.0, -2.2, 2.0), 320,
          rot=(math.radians(50), 0, math.radians(15)))
add_light("Fill", (-1.6, -1.6, 1.2), 120,
          rot=(math.radians(60), 0, math.radians(-30)))
add_light("Rim", (0.6, 1.8, 1.6), 200,
          rot=(math.radians(115), 0, 0))

world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.05, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

# 矮墙
bpy.ops.mesh.primitive_cube_add(size=1, location=(WALL_X, 0, WALL_H / 2))
wall = bpy.context.object
wall.name = "LowWall"; wall.scale = (0.06, 1.3, WALL_H)
link(wall, MAT_WALL)
wall.modifiers.new("Bevel", 'BEVEL').width = 0.01

# 木箱（独立 Mesh）
BOX0 = (0.0, 0.0, 0.15)          # 初始位置（地面）
bpy.ops.mesh.primitive_cube_add(size=1, location=BOX0)
box = bpy.context.object
box.name = "WoodBox"; box.scale = (BOX_HALF * 2, 0.30, 0.30)
link(box, MAT_WOOD)
box.modifiers.new("Bevel", 'BEVEL').width = 0.012
box.location = BOX0

# ---------------- 人物构建 ----------------
def build_character(name, mat_skin, mat_shirt, spawn):
    """低模人形： hips/spine/head + 双臂(2) + 双腿(2)，11 骨。rest pose 站立。"""
    arm_data = bpy.data.armatures.new(name + "Rig")
    arm = bpy.data.objects.new(name + "Rig", arm_data)
    scene.collection.objects.link(arm)
    arm.location = spawn
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    H = 0.0                       # 局部（armature 原点=地面）

    def bone(nm, head, tail, parent=None):
        b = arm_data.edit_bones.new(nm)
        b.head, b.tail = head, tail
        if parent: b.parent = arm_data.edit_bones[parent]
        return b

    bone("Root",    (0, 0, 0.58), (0, 0, 0.66))
    bone("Spine",   (0, 0, 0.58), (0, 0, 0.88), "Root")
    bone("Head",    (0, 0, 0.88), (0, 0, 1.08), "Spine")
    for side, sy in (("L", 1), ("R", -1)):
        bone(f"Arm{side}_Upper", (0, 0.20 * sy, 0.82), (0, 0.20 * sy, 0.55), "Spine")
        bone(f"Arm{side}_Fore",  (0, 0.20 * sy, 0.55), (0, 0.20 * sy, 0.34), f"Arm{side}_Upper")
        bone(f"Leg{side}_Thigh", (0, 0.09 * sy, 0.56), (0, 0.09 * sy, 0.30), "Root")
        bone(f"Leg{side}_Shin",  (0, 0.09 * sy, 0.30), (0, 0.09 * sy, 0.05), f"Leg{side}_Thigh")
    bpy.ops.object.mode_set(mode='OBJECT')

    # 网格件（世界坐标 = spawn 偏移；随后 BONE 父级保持世界变换）
    parts = []   # (obj, bone_name)
    def part(kind, loc, scale, mat, bn, rot=(0, 0, 0)):
        if kind == "cube":
            bpy.ops.mesh.primitive_cube_add(size=1, location=(spawn[0]+loc[0], spawn[1]+loc[1], spawn[2]+loc[2]))
        elif kind == "sph":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=scale[0], location=(spawn[0]+loc[0], spawn[1]+loc[1], spawn[2]+loc[2]), segments=16, ring_count=12)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=scale[0], depth=scale[1],
                                                location=(spawn[0]+loc[0], spawn[1]+loc[1], spawn[2]+loc[2]), vertices=12)
        o = bpy.context.object
        if kind == "cube": o.scale = (scale[0], scale[1], scale[2]) if len(scale) == 3 else scale
        if rot != (0, 0, 0): o.rotation_euler = rot
        o.name = f"{name}_{bn}"
        link(o, mat)
        parts.append((o, bn))
        return o

    part("sph",  (0, 0, 0.955), (0.09,), mat_skin, "Head")
    part("cube", (0, 0, 0.72), (0.16, 0.13, 0.30), mat_shirt, "Spine")
    part("cube", (0, 0, 0.52), (0.15, 0.13, 0.10), MAT_PANTS, "Root")     # 髋
    for side, sy in (("L", 1), ("R", -1)):
        part("cyl", (0, 0.20 * sy, 0.685), (0.035, 0.27), mat_shirt, f"Arm{side}_Upper")
        part("cyl", (0, 0.20 * sy, 0.445), (0.030, 0.21), mat_skin, f"Arm{side}_Fore")
        part("cyl", (0, 0.09 * sy, 0.43), (0.045, 0.26), MAT_PANTS, f"Leg{side}_Thigh")
        part("cyl", (0, 0.09 * sy, 0.175), (0.038, 0.25), MAT_PANTS, f"Leg{side}_Shin")

    # BONE 父级（官方算子保持世界变换）
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    for bn in ("Head", "Spine", "Root",
               "ArmL_Upper", "ArmL_Fore", "ArmR_Upper", "ArmR_Fore",
               "LegL_Thigh", "LegL_Shin", "LegR_Thigh", "LegR_Shin"):
        for o in scene.objects:
            o.select_set(False)
        for o, b in parts:
            if b == bn: o.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        arm.data.bones.active = arm.data.bones[bn]
        bpy.ops.object.parent_set(type='BONE')
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return arm

armA = build_character("WorkerA", MAT_SKIN1, MAT_SHIRT1, (-1.45, 0, 0))   # 后位
armB = build_character("WorkerB", MAT_SKIN2, MAT_SHIRT2, (-1.05, 0, 0))   # 前位（绕箱）

# 手部 IK 目标（Empty 挂在木箱两端，随箱移动）
def hand_target(nm, sx):
    e = bpy.data.objects.new(nm, None); e.empty_display_size = 0.03
    scene.collection.objects.link(e)
    e.parent = box
    # box scale=(0.45,0.3,0.3)：size=1 立方体局部 ±0.5 → 箱端面世界 x=box.x±0.225
    e.location = (sx, 0, 0)
    return e

tgtA = hand_target("HandTargetA", -0.5)           # A 抓箱后端
tgtB = hand_target("HandTargetB", +0.5)           # B 抓箱前端

def pose(arm):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    return arm.pose.bones

def add_ik(arm, upper, fore, target):
    pb = arm.pose.bones[fore]
    c = pb.constraints.new('IK')
    c.target = target; c.chain_count = 2
    c.use_stretch = False
    return c

pbA, pbB = pose(armA), pose(armB)
ikA = add_ik(armA, "ArmL_Upper", "ArmL_Fore", tgtA)
ikB = add_ik(armB, "ArmR_Upper", "ArmR_Fore", tgtB)
for arm, c in ((armA, ikA), (armB, ikB)):
    # 双臂都锁箱：另一侧前臂也 IK 到同一目标（双手扶箱两端）
    other = "ArmR_Fore" if c is ikA else "ArmL_Fore"
    c2 = arm.pose.bones[other].constraints.new('IK')
    c2.target = c.target; c2.chain_count = 2; c2.use_stretch = False

# 限位：肘/膝只能绕swing轴弯（LIMIT_ROTATION，原生约束保留）
for arm in (armA, armB):
    for bn in ("ArmL_Fore", "ArmR_Fore", "LegL_Shin", "LegR_Shin"):
        lim = arm.pose.bones[bn].constraints.new('LIMIT_ROTATION')
        lim.use_limit_z = True
        lim.min_z, lim.max_z = math.radians(-10), math.radians(120)
for arm in (armA, armB):
    for bn in ("LegL_Thigh", "LegR_Thigh"):
        lim = arm.pose.bones[bn].constraints.new('LIMIT_ROTATION')
        lim.use_limit_z = True
        lim.min_z, lim.max_z = math.radians(-90), math.radians(60)

# ---------------- 关键帧工具 ----------------
def kf_pb(pb, f, x=0.0, y=0.0, z=0.0, loc=None):
    pb.rotation_euler = (x, y, z)
    pb.keyframe_insert("rotation_euler", frame=f)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=f)

def reset_pose(pbs, f):
    for nm, pb in pbs.items():
        if nm.startswith(("Arm", "Leg")):
            kf_pb(pb, f)

# 站立 rest pose 关键帧（f1）
for arm in (armA, armB):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    reset_pose({pb.name: pb for pb in arm.pose.bones}, 1)
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------------- 时间线动作 ----------------
# 分段：走近(1-55) 蹲下抓箱(55-70) 起身抬箱(70-90) 抬行(90-150) 举箱(150-175)
#       过墙(170-205) 放箱(205-230) 收尾(230-240)
GRAB_F, STAND_F, WALK_F, LIFT_F, CROSS_F, PUT_F = 55, 70, 90, 150, 175, 205

# IK 影响曲线：抓箱时 0→1，放箱后 1→0
for arm, c in ((armA, ikA), (armB, ikB)):
    for c2 in list(arm.pose.bones["ArmL_Fore"].constraints) + list(arm.pose.bones["ArmR_Fore"].constraints):
        if c2.type != 'IK': continue
        for f, v in [(1, 0.0), (GRAB_F - 8, 0.0), (GRAB_F + 5, 1.0),
                     (PUT_F + 15, 1.0), (PUT_F + 25, 0.0), (F_END, 0.0)]:
            c2.influence = v; c2.keyframe_insert("influence", frame=f)

# 木箱轨迹（关键帧）
box_traj = [
    (1, (0.0, 0, 0.15)), (50, (0.0, 0, 0.15)),
    (GRAB_F + 5, (0.0, 0, 0.15)),                 # 抓稳
    (STAND_F, (0.0, 0, 0.55)),                    # 腰高
    (WALK_F, (0.0, 0, 0.55)),
    (LIFT_F, (0.45, 0, 0.55)),                    # 走到墙前
    (CROSS_F, (0.45, 0, 1.02)),                   # 举过头顶
    (200, (1.15, 0, 1.02)),                       # 越墙
    (PUT_F, (1.35, 0, 0.55)),                     # 开始下放
    (225, (1.45, 0, 0.15)),                       # 落地
    (F_END, (1.45, 0, 0.15)),
]
for f, loc in box_traj:
    box.location = loc; box.keyframe_insert("location", frame=f)

# 人物根位移（armature object location 关键帧）
A_PATH = [(-1.45, 0, 0), (-0.55, 0, 0)]         # A 直线走到箱后端
B_PATH = [(-1.05, 0, 0), (-1.05, 0.62, 0), (0.45, 0.62, 0), (0.45, 0, 0)]  # B 绕箱
for f, loc in [(1, A_PATH[0]), (45, A_PATH[1]), (F_END, A_PATH[1])]:
    armA.location = loc; armA.keyframe_insert("location", frame=f)
for f, loc in [(1, B_PATH[0]), (20, B_PATH[1]), (40, B_PATH[2]),
               (45, B_PATH[3]), (F_END, B_PATH[3])]:
    armB.location = loc; armB.keyframe_insert("location", frame=f)
# 抬行/过墙：人物随箱平移（A=box-0.35, B=box+0.35）
for f, bx, *_ in [(WALK_F, 0.0), (LIFT_F, 0.45), (CROSS_F, 0.45), (200, 1.15),
                  (PUT_F, 1.35), (225, 1.45), (F_END, 1.45)]:
    armA.location = (bx - 0.35, 0, 0); armA.keyframe_insert("location", frame=f)
    armB.location = (bx + 0.35, 0, 0); armB.keyframe_insert("location", frame=f)

# 走路摆腿（正弦步态，逐 6 帧采样键入）+ 蹲/起/举/放的下肢姿态
def leg_keys(arm, segs):
    """segs: list of (f0, f1, stride, phase) 步态段；边界帧插入肢体姿态"""
    pbs = {pb.name: pb for pb in arm.pose.bones}
    for f0, f1, stride, phase in segs:
        n = max(2, (f1 - f0) // 6)
        for i in range(n + 1):
            f = f0 + (f1 - f0) * i // n
            t = 2 * math.pi * (i / n) + phase
            kf_pb(pbs["LegL_Thigh"], f, z=-stride * math.sin(t))
            kf_pb(pbs["LegR_Thigh"], f, z=stride * math.sin(t))
            kf_pb(pbs["LegL_Shin"], f, z=stride * 0.8 * max(0.0, math.sin(t + 0.6)))
            kf_pb(pbs["LegR_Shin"], f, z=stride * 0.8 * max(0.0, math.sin(t + math.pi + 0.6)))

leg_keys(armA, [(1, 45, 0.38, 0.0), (90, 195, 0.40, 1.6)])
leg_keys(armB, [(1, 45, 0.38, 0.0), (90, 148, 0.40, 0.0), (162, 218, 0.40, 0.0)])

# 蹲下抓箱 / 起身（Root 下移 + 膝弯曲；两人同步）
def crouch_keys(arm, f_deep, f_stand):
    pbs = {pb.name: pb for pb in arm.pose.bones}
    kf_pb(pbs["Root"], f_deep - 10, loc=(0, 0, 0))
    kf_pb(pbs["Root"], f_deep, loc=(0, -0.20, 0))
    kf_pb(pbs["LegL_Thigh"], f_deep, z=-0.95); kf_pb(pbs["LegR_Thigh"], f_deep, z=-0.95)
    kf_pb(pbs["LegL_Shin"], f_deep, z=1.5);  kf_pb(pbs["LegR_Shin"], f_deep, z=1.5)
    kf_pb(pbs["Spine"], f_deep, z=-0.35)
    kf_pb(pbs["Root"], f_stand, loc=(0, 0, 0))
    kf_pb(pbs["LegL_Thigh"], f_stand, x=0.0); kf_pb(pbs["LegR_Thigh"], f_stand, x=0.0)
    kf_pb(pbs["LegL_Shin"], f_stand, x=0.0);  kf_pb(pbs["LegR_Shin"], f_stand, x=0.0)
    kf_pb(pbs["Spine"], f_stand, x=0.0)

crouch_keys(armA, GRAB_F, STAND_F)
crouch_keys(armB, GRAB_F, STAND_F)

# 举箱过墙（微蹲发力）与放箱下蹲
def lift_keys(arm, f1, f2):
    pbs = {pb.name: pb for pb in arm.pose.bones}
    kf_pb(pbs["Root"], f1 - 10, loc=(0, 0, 0))
    kf_pb(pbs["Root"], f1, loc=(0, -0.10, 0))
    kf_pb(pbs["LegL_Thigh"], f1, z=-0.5); kf_pb(pbs["LegR_Thigh"], f1, z=-0.5)
    kf_pb(pbs["LegL_Shin"], f1, z=0.85); kf_pb(pbs["LegR_Shin"], f1, z=0.85)
    kf_pb(pbs["Spine"], f1, z=0.15)      # 上身后仰发力
    kf_pb(pbs["Root"], f2, loc=(0, 0, 0))
    kf_pb(pbs["LegL_Thigh"], f2, x=0.0); kf_pb(pbs["LegR_Thigh"], f2, x=0.0)
    kf_pb(pbs["LegL_Shin"], f2, x=0.0);  kf_pb(pbs["LegR_Shin"], f2, x=0.0)
    kf_pb(pbs["Spine"], f2, x=0.0)

lift_keys(armA, LIFT_F, CROSS_F)
lift_keys(armB, LIFT_F, CROSS_F)

def put_keys(arm, f1, f2):
    pbs = {pb.name: pb for pb in arm.pose.bones}
    kf_pb(pbs["Root"], f1, loc=(0, 0, 0))
    kf_pb(pbs["Root"], f2, loc=(0, -0.12, 0))
    kf_pb(pbs["LegL_Thigh"], f2, z=-0.6); kf_pb(pbs["LegR_Thigh"], f2, z=-0.6)
    kf_pb(pbs["LegL_Shin"], f2, z=1.0); kf_pb(pbs["LegR_Shin"], f2, z=1.0)
    kf_pb(pbs["Spine"], f2, z=-0.3)
    kf_pb(pbs["Root"], f2 + 12, loc=(0, 0, 0))
    kf_pb(pbs["LegL_Thigh"], f2 + 12, x=0.0); kf_pb(pbs["LegR_Thigh"], f2 + 12, x=0.0)
    kf_pb(pbs["LegL_Shin"], f2 + 12, x=0.0);  kf_pb(pbs["LegR_Shin"], f2 + 12, x=0.0)
    kf_pb(pbs["Spine"], f2 + 12, x=0.0)

put_keys(armA, PUT_F, 218)
put_keys(armB, PUT_F, 218)

# A 过墙跨步（f195-205：抬前腿跨过矮墙）
pbsA = {pb.name: pb for pb in armA.pose.bones}
kf_pb(pbsA["LegR_Thigh"], 195, x=0.0)
kf_pb(pbsA["LegR_Thigh"], 200, z=-1.15)
kf_pb(pbsA["LegR_Shin"], 200, z=0.9)
kf_pb(pbsA["LegR_Thigh"], 207, x=0.0)
kf_pb(pbsA["LegR_Shin"], 207, x=0.0)
# B 过墙跨步（f150-162，举箱同时跨）
pbsB = {pb.name: pb for pb in armB.pose.bones}
kf_pb(pbsB["LegR_Thigh"], 148, x=0.0)
kf_pb(pbsB["LegR_Thigh"], 153, z=-1.15)
kf_pb(pbsB["LegR_Shin"], 153, z=0.9)
kf_pb(pbsB["LegR_Thigh"], 160, x=0.0)
kf_pb(pbsB["LegR_Shin"], 160, x=0.0)

# ---------------- 相机 ----------------
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 38
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
cam.location = (0.20, -3.7, 1.10)
cam.keyframe_insert("location", frame=1)
cam.location = (1.10, -3.55, 1.05)
cam.keyframe_insert("location", frame=F_END)
tc = cam.constraints.new("TRACK_TO")
tgt = bpy.data.objects.new("LookAt", None)
scene.collection.objects.link(tgt)
tgt.location = (0.35, 0, 0.75)
tgt.keyframe_insert("location", frame=1)
tgt.location = (0.85, 0, 0.7)
tgt.keyframe_insert("location", frame=F_END)
tc.target = tgt
scene.camera = cam

# ---------------- 场景设置 ----------------
scene.frame_start = 1; scene.frame_end = F_END
scene.render.fps = FPS
scene.view_settings.view_transform = "Standard"
scene.render.engine = "BLENDER_EEVEE_NEXT"
try:
    scene.eevee.taa_render_samples = 32
except Exception:
    pass

# ---------------- 保存工程 ----------------
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print(f"[OK] saved {OUT_BLEND}")

# ---------------- 渲染 4 张关键截图 ----------------
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 85
for f in PROOF_FRAMES:
    scene.frame_set(f)
    scene.render.filepath = os.path.join(EV, f"proof_{f:02d}.jpg")
    bpy.ops.render.render(write_still=True)
    print(f"[OK] proof frame {f}")

# ---------------- 渲染 MP4（10 秒全时间线，720p） ----------------
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.filepath = os.path.join(EV, "duo_carry.mp4")
bpy.ops.render.render(animation=True)
print("[OK] MP4 rendered")

print("[DONE] build_duo.py finished")
