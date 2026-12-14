"""Blender (bpy) script: close-up of the dev setup on the standing desk.

Run: python render_desk.py <out_dir> [scale_percent] [samples]
Coords: x = right, y = toward the wall (away from the viewer), z = up. Desk top at z = 0.72.
"""
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
PCT = int(sys.argv[2]) if len(sys.argv) > 2 else 100
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
random.seed(3)
np.random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
DZ = 0.72          # desk surface height (seated)
WALL_Y = 0.62


# ---------------------------------------------------------------- helpers
def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def obox(name, dims, loc, m, rot_x=0.0, rot_z=0.0, bevel=0.002, segs=3):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (dims[0] / 2, dims[1] / 2, dims[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (rot_x, 0, rot_z)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "NONE"
    o.data.materials.append(m)
    return o


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=40):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def rod(name, a, b, r, m):
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl(name, (a + b) / 2, r, d.length, m)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def screen_plane(name, w, h, center, lean, img, strength=1.6):
    """Image plane facing the viewer (-y), top leaning back by `lean` radians."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=center)
    o = bpy.context.object
    o.name = name
    o.scale = (w, h, 1)
    o.rotation_euler = (math.pi / 2 - lean, 0, 0)
    m = bpy.data.materials.new(name + "_mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    o.data.materials.append(m)
    return o


def code_image(name, w, h, bg, palette, line_h=12, bar_h=5, sidebar=0, light=False):
    a = np.zeros((h, w, 4), dtype=np.float32)
    a[:, :] = (*bg, 1)
    if sidebar:
        a[:, :sidebar] = [c * 0.8 for c in bg] + [1]
        for y in range(h - 30, 20, -line_h * 2):
            x0 = 14 + random.choice([0, 0, 12])
            a[y:y + bar_h, x0:x0 + random.randint(30, sidebar - 30)] = (*palette[-1], 1)
    y = h - 20
    indent = 0
    while y > 14:
        if random.random() < 0.12:
            y -= line_h
            continue
        indent = max(0, min(5, indent + random.choice([-1, 0, 0, 1])))
        x = sidebar + 20 + indent * 16
        for _ in range(random.randint(1, 4)):
            L = random.randint(16, 90)
            if x + L > w - 20:
                break
            a[y:y + bar_h, x:x + L] = (*random.choice(palette), 1)
            x += L + 7
        y -= line_h
    img = bpy.data.images.new(name, w, h)
    img.pixels.foreach_set(a[::-1].ravel())   # numpy row 0 = top
    return img


# -------------------------------------------------------------- materials
M_WALL = mat("wall", (0.82, 0.81, 0.78), 0.85)
M_WALNUT = mat("desk_black", (0.012, 0.012, 0.013), 0.42, coat=0.15)
M_STEEL = mat("black_steel", (0.025, 0.025, 0.027), 0.35, metal=0.85)
M_BLACK = mat("black", (0.015, 0.015, 0.017), 0.45)
M_ALU_DARK = mat("space_gray", (0.22, 0.22, 0.23), 0.3, metal=1.0)
M_ALU = mat("silver", (0.62, 0.62, 0.63), 0.25, metal=1.0)
M_GRAPHITE = mat("graphite", (0.025, 0.025, 0.028), 0.5)
M_KEY = mat("key", (0.012, 0.012, 0.014), 0.55)
M_BALL = mat("trackball", (0.16, 0.2, 0.3), 0.08, coat=1.0)
M_GLASS_BLACK = mat("glass_black", (0.005, 0.005, 0.006), 0.05)
M_POT = mat("pot", (0.1, 0.1, 0.1), 0.7)
M_LEAF = mat("leaf", (0.05, 0.16, 0.05), 0.55)
M_MUG = mat("mug", (0.02, 0.02, 0.02), 0.25, coat=0.5)
M_LIGHTBAR = mat("lightbar", (0.0, 0.0, 0.0), 0.5, emit=(1.0, 0.78, 0.55), strength=18)
M_LED = mat("led", (0, 0, 0), 0.5, emit=(1.0, 0.55, 0.25), strength=12)

# textured grey/black mouse pad (heathered felt)
M_PAD = bpy.data.materials.new("pad")
M_PAD.use_nodes = True
nt = M_PAD.node_tree
b = nt.nodes["Principled BSDF"]
b.inputs["Roughness"].default_value = 0.95
n1 = nt.nodes.new("ShaderNodeTexNoise")
n1.inputs["Scale"].default_value = 260
n1.inputs["Detail"].default_value = 6
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.45
ramp.color_ramp.elements[0].color = (0.008, 0.008, 0.009, 1)
ramp.color_ramp.elements[1].position = 0.62
ramp.color_ramp.elements[1].color = (0.1, 0.1, 0.105, 1)
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.6
nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])

# wood floor
M_FLOOR = bpy.data.materials.new("floor")
M_FLOOR.use_nodes = True
nt = M_FLOOR.node_tree
fb = nt.nodes["Principled BSDF"]
fb.inputs["Roughness"].default_value = 0.4
br = nt.nodes.new("ShaderNodeTexBrick")
br.inputs["Scale"].default_value = 1.0
br.inputs["Brick Width"].default_value = 1.2
br.inputs["Row Height"].default_value = 0.15
br.inputs["Mortar Size"].default_value = 0.0015
br.inputs["Color1"].default_value = (0.5, 0.33, 0.18, 1)
br.inputs["Color2"].default_value = (0.42, 0.27, 0.14, 1)
tc = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
nt.links.new(br.outputs["Color"], fb.inputs["Base Color"])

# -------------------------------------------------------------- room bits
obox("floor", (6, 6, 0.02), (0, 0, -0.01), M_FLOOR, bevel=0)
obox("wall", (6, 0.1, 3), (0, WALL_Y + 0.05, 1.5), M_WALL, bevel=0)
obox("wall_side", (0.1, 3, 3), (-1.3, -0.9, 1.5), M_WALL, bevel=0)

# -------------------------------------------------------------- standing desk
obox("desk_top", (1.2, 0.6, 0.025), (0, 0.3, DZ - 0.0125), M_WALNUT, bevel=0.003)
for lx in (-0.42, 0.42):
    obox("desk_col", (0.07, 0.05, DZ - 0.07), (lx, 0.38, (DZ - 0.07) / 2 + 0.03), M_STEEL)
    obox("desk_foot", (0.08, 0.56, 0.03), (lx, 0.3, 0.015), M_STEEL)
obox("desk_beam", (0.84, 0.06, 0.05), (0, 0.38, DZ - 0.06), M_STEEL)
obox("cable_tray", (0.7, 0.12, 0.08), (0, 0.5, DZ - 0.08), M_STEEL)
obox("controller", (0.12, 0.04, 0.02), (0.38, 0.03, DZ - 0.035), M_BLACK)
# warm LED washing the wall behind the desk
obox("wall_led", (1.1, 0.01, 0.012), (0, WALL_Y - 0.01, DZ + 0.01), M_LED, bevel=0)

# -------------------------------------------------------------- MacBook on a very low riser
TILT = math.radians(10)
R = Matrix.Rotation(TILT, 3, "X")
MXc = -0.025
pc = Vector((MXc, 0.425, DZ + 0.028))
obox("riser_plate", (0.25, 0.23, 0.006), pc, M_ALU_DARK, rot_x=TILT, bevel=0.002)
obox("riser_back", (0.22, 0.012, 0.05), (MXc, 0.525, DZ + 0.025), M_ALU_DARK, bevel=0.002)
obox("riser_front", (0.22, 0.012, 0.012), (MXc, 0.32, DZ + 0.006), M_ALU_DARK, bevel=0.002)
bc = pc + R @ Vector((0, 0, 0.003 + 0.0075))
obox("mac_base", (0.304, 0.215, 0.015), bc, M_ALU, rot_x=TILT, bevel=0.004)
obox("mac_keys", (0.27, 0.11, 0.001), bc + R @ Vector((0, 0.035, 0.008)), M_KEY, rot_x=TILT, bevel=0)
obox("mac_pad", (0.12, 0.075, 0.001), bc + R @ Vector((0, -0.065, 0.008)), mat("tp", (0.5, 0.5, 0.52), 0.3, metal=1.0), rot_x=TILT, bevel=0)
hinge = bc + R @ Vector((0, 0.1075, 0.0075))
LEAN = math.radians(14)
RS = Matrix.Rotation(-LEAN, 3, "X")
obox("mac_lid", (0.304, 0.006, 0.205), hinge + RS @ Vector((0, 0.003, 0.1025)), M_ALU, rot_x=-LEAN, bevel=0.003)
obox("mac_bezel", (0.296, 0.001, 0.197), hinge + RS @ Vector((0, -0.0002, 0.1025)), M_GLASS_BLACK, rot_x=-LEAN, bevel=0)
term = code_image("term", 900, 580, (0.02, 0.025, 0.03),
                  [(0.3, 0.85, 0.45), (0.55, 0.6, 0.65), (0.9, 0.75, 0.3), (0.4, 0.7, 0.95)], line_h=16, bar_h=6)
screen_plane("mac_screen", 0.285, 0.185, hinge + RS @ Vector((0, -0.0012, 0.104)), LEAN, term, 1.4)

# -------------------------------------------------------------- 24" monitor on an arm, just above the MacBook
MB = DZ + 0.30          # bottom edge of the monitor
MW, MH = 0.54, 0.325
MT = math.radians(4)    # slight downward tilt toward the eyes
mc = Vector((MXc, 0.5, MB + MH / 2))
obox("monitor", (MW, 0.03, MH), mc, M_BLACK, rot_x=MT, bevel=0.004)
obox("monitor_back", (0.36, 0.03, 0.22), mc + Vector((0, 0.025, -0.01)), M_BLACK, rot_x=MT, bevel=0.02, segs=4)
ide = code_image("ide", 1600, 960, (0.07, 0.075, 0.09),
                 [(0.78, 0.47, 0.86), (0.4, 0.75, 0.95), (0.95, 0.8, 0.45), (0.6, 0.85, 0.5),
                  (0.75, 0.75, 0.78), (0.95, 0.55, 0.45), (0.45, 0.47, 0.52)], line_h=22, bar_h=8, sidebar=260)
screen_plane("monitor_screen", MW - 0.012, MH - 0.014, mc + Matrix.Rotation(MT, 3, "X") @ Vector((0, -0.0155, 0.002)), -MT, ide, 1.5)
# light bar on top
top = mc + Matrix.Rotation(MT, 3, "X") @ Vector((0, -0.005, MH / 2))
obox("lightbar", (0.45, 0.035, 0.022), top + Vector((0, -0.01, 0.016)), M_BLACK, bevel=0.004)
obox("lightbar_led", (0.42, 0.02, 0.002), top + Vector((0, -0.012, 0.004)), M_LIGHTBAR, bevel=0)
bpy.ops.object.light_add(type="AREA", location=top + Vector((0, -0.04, 0.0)))
lb = bpy.context.object
lb.data.shape = "RECTANGLE"
lb.data.size, lb.data.size_y = 0.42, 0.03
lb.data.energy = 6
lb.data.color = (1.0, 0.8, 0.6)
lb.rotation_euler = (math.radians(25), 0, 0)
# arm: clamp on the back edge, right of centre
PX, PY = 0.235, 0.585
obox("clamp", (0.07, 0.08, 0.05), (PX, PY, DZ + 0.025), M_STEEL, bevel=0.004)
cyl("pole", (PX, PY, DZ + 0.28), 0.016, 0.5, M_STEEL)
elbow = Vector((0.08, 0.6, MB + 0.17))
rod("arm1", (PX, PY, MB + 0.17), elbow, 0.014, M_STEEL)
rod("arm2", elbow, (MXc, 0.54, MB + 0.17), 0.014, M_STEEL)
# second monitor: 24" portrait on the right, top aligned with the landscape one
PW, PH = 0.33, 0.54
ptop = MB + MH
pcen = Vector((0.415, 0.495, ptop - PH / 2))
obox("monitor_p", (PW, 0.03, PH), pcen, M_BLACK, bevel=0.004)
obox("monitor_p_back", (0.2, 0.03, 0.3), pcen + Vector((0, 0.025, 0)), M_BLACK, bevel=0.02, segs=4)
code2 = code_image("code2", 800, 1320, (0.07, 0.075, 0.09),
                   [(0.78, 0.47, 0.86), (0.4, 0.75, 0.95), (0.95, 0.8, 0.45), (0.6, 0.85, 0.5), (0.75, 0.75, 0.78)],
                   line_h=22, bar_h=8)
screen_plane("monitor_p_screen", PW - 0.012, PH - 0.014, pcen + Vector((0, -0.0155, 0)), 0.0, code2, 1.5)
rod("arm3", (PX, PY, MB + 0.12), (0.33, 0.6, MB + 0.12), 0.014, M_STEEL)
rod("arm4", (0.33, 0.6, MB + 0.12), (0.415, 0.535, MB + 0.12), 0.014, M_STEEL)
# third monitor: 24" portrait on the left (arm runs behind the centre monitor)
lcen = Vector((-0.465, 0.495, ptop - PH / 2))
obox("monitor_l", (PW, 0.03, PH), lcen, M_BLACK, bevel=0.004)
obox("monitor_l_back", (0.2, 0.03, 0.3), lcen + Vector((0, 0.025, 0)), M_BLACK, bevel=0.02, segs=4)
code3 = code_image("code3", 800, 1320, (0.07, 0.075, 0.09),
                   [(0.55, 0.6, 0.65), (0.3, 0.85, 0.45), (0.9, 0.75, 0.3), (0.95, 0.5, 0.45)], line_h=20, bar_h=7)
screen_plane("monitor_l_screen", PW - 0.012, PH - 0.014, lcen + Vector((0, -0.0155, 0)), 0.0, code3, 1.5)
rod("arm5", (PX, PY, MB + 0.09), (-0.36, 0.605, MB + 0.09), 0.014, M_STEEL)
rod("arm6", (-0.36, 0.605, MB + 0.09), (-0.465, 0.535, MB + 0.09), 0.014, M_STEEL)
cyl("pole_top", (PX, PY, DZ + 0.53), 0.02, 0.02, M_STEEL)
cyl("joint", elbow, 0.02, 0.04, M_STEEL)

# -------------------------------------------------------------- iPad on a stand (left)
IP = Vector((-0.505, 0.2, DZ + 0.03))
ILEAN = math.radians(58)
obox("ipad_stand_base", (0.12, 0.16, 0.008), (-0.505, 0.27, DZ + 0.004), M_ALU_DARK, bevel=0.003)
obox("ipad_stand_arm", (0.05, 0.008, 0.07), (-0.505, 0.33, DZ + 0.035), M_ALU_DARK, rot_x=-math.radians(40), bevel=0.002)
obox("ipad", (0.178, 0.006, 0.25), IP + Matrix.Rotation(-ILEAN, 3, "X") @ Vector((0, 0, 0.125)), M_ALU_DARK, rot_x=-ILEAN, bevel=0.006)
docs = code_image("docs", 700, 1000, (0.93, 0.93, 0.92),
                  [(0.25, 0.25, 0.28), (0.45, 0.45, 0.5), (0.2, 0.45, 0.85)], line_h=18, bar_h=6, sidebar=200)
screen_plane("ipad_screen", 0.163, 0.235, IP + Matrix.Rotation(-ILEAN, 3, "X") @ Vector((0, -0.0035, 0.125)), ILEAN, docs, 1.1)

# -------------------------------------------------------------- keyboard (slim, graphite)
KC = Vector((-0.12, 0.15, DZ + 0.004))
KT = math.radians(3)
obox("kb_body", (0.43, 0.132, 0.014), KC + Vector((0, 0, 0.009)), M_GRAPHITE, rot_x=KT, bevel=0.004)
pitch = 0.0192
rows = [[1] * 15 + [0.0] + [1] * 4, [1.5] + [1] * 13 + [0.0] + [1] * 4, [1.75] + [1] * 12 + [1.25, 0.0] + [1] * 4,
        [2.25] + [1] * 11 + [1.75, 0.0] + [1] * 4, [1, 1, 1, 6, 1, 1, 1, 0.0, 1, 1, 1, 1]]
RK = Matrix.Rotation(KT, 3, "X")
for ri, row in enumerate(rows):
    x = -0.2
    yloc = 0.045 - ri * pitch
    for u in row:
        if u == 0.0:
            x += 0.012
            continue
        w = u * pitch
        p = KC + RK @ Vector((x + w / 2, yloc, 0.0175))
        obox("key", (w - 0.003, pitch - 0.003, 0.005), p, M_KEY, rot_x=KT, bevel=0.0015, segs=2)
        x += w

# -------------------------------------------------------------- mouse pad + trackball mouse (right)
obox("pad_edge", (0.806, 0.306, 0.0035), (0.0, 0.157, DZ + 0.00175), M_BLACK, bevel=0.012, segs=4)
obox("mousepad", (0.8, 0.3, 0.004), (0.0, 0.157, DZ + 0.002), M_PAD, bevel=0.012, segs=4)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24, location=(0.275, 0.15, DZ + 0.004))
mouse = bpy.context.object
mouse.name = "trackball_body"
mouse.scale = (0.05, 0.068, 0.034)
mouse.rotation_euler = (0, math.radians(-10), math.radians(-6))
for v in mouse.data.vertices:
    if v.co.z < 0:
        v.co.z *= 0.15
bpy.ops.object.shade_smooth()
mouse.data.materials.append(M_GRAPHITE)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0175, segments=48, ring_count=24, location=(0.233, 0.13, DZ + 0.026))
bpy.ops.object.shade_smooth()
bpy.context.object.data.materials.append(M_BALL)
cyl("ball_ring", (0.236, 0.13, DZ + 0.026), 0.0195, 0.006, M_BLACK, rot=(0, math.radians(80), 0))

# -------------------------------------------------------------- long armrest clamped to the front edge
M_LEATHER = mat("pu_leather", (0.012, 0.012, 0.013), 0.42)
obox("armrest_board", (0.9, 0.17, 0.016), (-0.02, -0.085, DZ - 0.012), M_STEEL, bevel=0.003)
obox("armrest_cushion", (0.88, 0.16, 0.014), (-0.02, -0.088, DZ - 0.002), M_LEATHER, bevel=0.007, segs=4)
for ax in (-0.32, 0.28):
    obox("armrest_clamp", (0.06, 0.2, 0.012), (ax, 0.04, DZ - 0.032), M_STEEL, bevel=0.002)
    obox("armrest_clamp_v", (0.06, 0.012, 0.045), (ax, 0.13, DZ - 0.05), M_STEEL, bevel=0.002)

# -------------------------------------------------------------- small props
cyl("mug", (0.5, 0.36, DZ + 0.05), 0.04, 0.1, M_MUG)
bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.006, location=(0.545, 0.36, DZ + 0.055), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(M_MUG)
cyl("pot", (-0.47, 0.42, DZ + 0.03), 0.04, 0.06, M_POT)
for k in range(14):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(0.022, 0.034), subdivisions=2,
        location=(-0.47 + random.uniform(-0.035, 0.035), 0.42 + random.uniform(-0.03, 0.03), DZ + 0.09 + random.uniform(0, 0.03)))
    bpy.context.object.data.materials.append(M_LEAF)

# -------------------------------------------------------------- lighting (evening)
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.4, 0.45, 0.55, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15
bpy.ops.object.light_add(type="AREA", location=(0.3, -0.6, 2.4))
key = bpy.context.object
key.data.size = 1.2
key.data.energy = 55
key.data.color = (1.0, 0.84, 0.68)
key.rotation_euler = (math.radians(20), 0, 0)

# -------------------------------------------------------------- render
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x = 1600
scene.render.resolution_y = 1100
scene.render.resolution_percentage = PCT
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.1


def shoot(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)


views = sys.argv[4].split(",") if len(sys.argv) > 4 else ["desk1", "desk2"]
if "desk1" in views:   # three-quarter view from the seat
    shoot("desk1", (0.6, -1.1, 1.45), (-0.03, 0.3, 0.98), 24)
if "desk2" in views:   # top-down-ish view of the surface
    shoot("desk2", (0.0, -0.45, 1.95), (0.0, 0.22, 0.74), 22)
