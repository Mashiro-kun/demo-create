"""Blender (bpy) script: 3D render of the 5.8-jo room layout.

Run: python render_room.py <out_dir> [scale_percent] [samples]
Plan coords: x = 0..3.6m (left -> right), plan_y = 0..2.9m (top -> bottom).
Blender Y = 2.9 - plan_y, Z up.
"""
import math
import random
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
PCT = int(sys.argv[2]) if len(sys.argv) > 2 else 100
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 128
random.seed(7)

W, D, H = 3.6, 2.9, 2.4
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------------------------------------------------------------- helpers
def Y(py):
    return D - py


def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.004, segs=2):
    """Axis-aligned box in Blender coords."""
    bpy.ops.mesh.primitive_cube_add(
        location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.scale = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = segs
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = bevel > 0.01
    return o


def pbox(name, px0, px1, py0, py1, z0, z1, m, **kw):
    """Box using plan coordinates."""
    return box(name, px0, px1, Y(py1), Y(py0), z0, z1, m, **kw)


def cyl(name, x, y, z0, z1, r, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2), vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    return o


# -------------------------------------------------------------- materials
M_WALL = mat("wall", (0.86, 0.85, 0.82), 0.85)
M_CEIL = mat("ceil", (0.9, 0.9, 0.9), 0.9)
M_BLACK = mat("black_matte", (0.018, 0.018, 0.02), 0.45)
M_BLACK_GLOSS = mat("black_gloss", (0.01, 0.01, 0.012), 0.18)
M_STEEL = mat("black_steel", (0.03, 0.03, 0.032), 0.35, metal=0.8)
M_FABRIC = mat("fabric_charcoal", (0.05, 0.05, 0.055), 0.95)
M_DUVET = mat("duvet", (0.09, 0.09, 0.1), 0.95)
M_SHEET = mat("sheet", (0.55, 0.55, 0.56), 0.95)
M_PILLOW = mat("pillow", (0.35, 0.35, 0.37), 0.95)
M_RUG = mat("rug", (0.12, 0.12, 0.125), 1.0)
M_LED = mat("led", (0, 0, 0), 0.5, emit=(1.0, 0.55, 0.2), strength=25)
M_LED_RGB = mat("led_rgb", (0, 0, 0), 0.5, emit=(0.4, 0.3, 1.0), strength=18)
M_SCREEN = mat("screen", (0, 0, 0), 0.2, emit=(0.25, 0.45, 0.9), strength=3.5)
M_GLASS = mat("glass", (0.8, 0.85, 0.9), 0.02)
M_GLASS.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
M_DOOR = mat("door", (0.42, 0.3, 0.18), 0.55)
M_CLOSET = mat("closet_door", (0.8, 0.78, 0.74), 0.6)
M_POT = mat("pot", (0.05, 0.05, 0.05), 0.6)
M_LEAF = mat("leaf", (0.06, 0.18, 0.05), 0.6)
M_CURTAIN = mat("curtain", (0.16, 0.16, 0.17), 1.0)
M_WOODTOP = mat("dark_walnut", (0.06, 0.035, 0.02), 0.4)

# wood floor (planks via brick texture)
M_FLOOR = bpy.data.materials.new("floor")
M_FLOOR.use_nodes = True
nt = M_FLOOR.node_tree
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.35
tc = nt.nodes.new("ShaderNodeTexCoord")
brick = nt.nodes.new("ShaderNodeTexBrick")
brick.inputs["Scale"].default_value = 1.0
brick.inputs["Brick Width"].default_value = 1.2
brick.inputs["Row Height"].default_value = 0.15
brick.inputs["Mortar Size"].default_value = 0.0015
brick.inputs["Color1"].default_value = (0.52, 0.34, 0.18, 1)
brick.inputs["Color2"].default_value = (0.42, 0.27, 0.14, 1)
brick.inputs["Mortar"].default_value = (0.2, 0.12, 0.06, 1)
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 3.0
noise.inputs["Detail"].default_value = 8
mapn = nt.nodes.new("ShaderNodeMapping")
mapn.inputs["Scale"].default_value = (1, 40, 1)
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.blend_type = "MULTIPLY"
mix.inputs["Factor"].default_value = 0.35
nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
nt.links.new(tc.outputs["Object"], mapn.inputs["Vector"])
nt.links.new(mapn.outputs["Vector"], noise.inputs["Vector"])
nt.links.new(brick.outputs["Color"], mix.inputs[6])
nt.links.new(noise.outputs["Color"], mix.inputs[7])
nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

# -------------------------------------------------------------- room shell
T = 0.1
CL_X0, CL_PY1 = 2.75, 1.05          # closet: x 2.75..3.6, plan_y 0..1.05
WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = Y(2.10), Y(1.30), 0.85, 2.05
DOOR_Y0, DOOR_Y1 = Y(2.70), Y(1.85)

box("floor", 0, W, 0, D, -0.02, 0, M_FLOOR, bevel=0)
box("ceiling", -T, W + T, -T, D + T, H, H + 0.05, M_CEIL, bevel=0)
# bottom wall (Y=0) and top wall
box("wall_bottom", -T, W + T, -T, 0, 0, H, M_WALL, bevel=0)
box("wall_top", -T, W + T, D, D + T, 0, H, M_WALL, bevel=0)
# left wall with window hole
box("wall_left_a", -T, 0, 0, WIN_Y0, 0, H, M_WALL, bevel=0)
box("wall_left_b", -T, 0, WIN_Y1, D, 0, H, M_WALL, bevel=0)
box("wall_left_c", -T, 0, WIN_Y0, WIN_Y1, 0, WIN_Z0, M_WALL, bevel=0)
box("wall_left_d", -T, 0, WIN_Y0, WIN_Y1, WIN_Z1, H, M_WALL, bevel=0)
box("window_glass", -0.06, -0.05, WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1, M_GLASS, bevel=0)
box("window_frame_mid", -0.07, -0.04, (WIN_Y0 + WIN_Y1) / 2 - 0.02,
    (WIN_Y0 + WIN_Y1) / 2 + 0.02, WIN_Z0, WIN_Z1, M_STEEL, bevel=0)
# right wall with door
box("wall_right_a", W, W + T, 0, DOOR_Y0, 0, H, M_WALL, bevel=0)
box("wall_right_b", W, W + T, DOOR_Y1, D, 0, H, M_WALL, bevel=0)
box("wall_right_c", W, W + T, DOOR_Y0, DOOR_Y1, 2.0, H, M_WALL, bevel=0)
box("door", W - 0.01, W + 0.03, DOOR_Y0, DOOR_Y1, 0, 2.0, M_DOOR, bevel=0.003)
cyl("door_handle", W - 0.04, DOOR_Y1 - 0.08, 0.98, 1.02, 0.012, M_STEEL).rotation_euler = (0, math.pi / 2, 0)
# closet block (front face at plan_y 1.05) with doors
# (closet side face is provided by closet_back; a coincident box rendered black)
pbox("closet_doors", CL_X0 + 0.03, W, CL_PY1 - 0.03, CL_PY1, 0, 2.0, M_CLOSET, bevel=0.002)
pbox("closet_head", CL_X0, W, CL_PY1 - 0.03, CL_PY1, 2.0, H, M_WALL, bevel=0)
pbox("closet_back", CL_X0, W, 0, CL_PY1 - 0.03, 0, H, M_WALL, bevel=0)
pbox("closet_seam", CL_X0 + 0.03 + 0.4, CL_X0 + 0.035 + 0.4, CL_PY1 - 0.035, CL_PY1, 0, 2.0, M_BLACK, bevel=0)
# pillar
pbox("pillar", 2.55, CL_X0, 1.05, 1.25, 0, H, M_WALL, bevel=0)
# skirting
pbox("skirt_bottom", 0, W, 2.89, 2.9, 0, 0.06, M_WALL, bevel=0)

# curtains (dark grey) at window sides
for i, (a, b) in enumerate([(WIN_Y0 - 0.25, WIN_Y0 + 0.05), (WIN_Y1 - 0.05, WIN_Y1 + 0.25)]):
    c = box(f"curtain_{i}", 0.02, 0.1, a, b, 0.05, 2.25, M_CURTAIN, bevel=0.02, segs=3)
    w = c.modifiers.new("wave", "WAVE")
    w.use_x = False
    w.use_normal = False
cyl("curtain_rail", 0.08, (WIN_Y0 + WIN_Y1) / 2, 2.27, 2.29, 0.012, M_STEEL).rotation_euler = (math.pi / 2, 0, 0)
bpy.context.object.scale = (1, 1, (WIN_Y1 - WIN_Y0 + 0.6) / 0.02)



def mirror_new(before):
    """Flip objects created since `before` front-to-back (plan y -> 2.9 - y)."""
    for o in bpy.data.objects:
        if o.name not in before:
            o.location.y = D - o.location.y
            o.scale.y *= -1


# -------------------------------------------------------------- bed
# Head against the top wall (far from the door). The side drawers would face the wall, so they are given up.
FLIP = True   # head on the door-side wall: drawers face the room
_before = set(bpy.data.objects.keys())
BX0, BX1, BPY0, BPY1 = 0.03, 1.47, 0.03, 2.02
pbox("bed_frame", BX0, BX1, BPY0 + 0.18, BPY1, 0.08, 0.3, M_BLACK, bevel=0.01)
for (lx, lpy) in [(BX0 + 0.06, BPY1 - 0.06), (BX1 - 0.06, BPY1 - 0.06)]:
    pbox("bed_leg", lx - 0.03, lx + 0.03, lpy - 0.03, lpy + 0.03, 0, 0.08, M_BLACK)
pbox("headboard", BX0, BX1, BPY0, BPY0 + 0.18, 0, 0.85, M_BLACK, bevel=0.008)
pbox("headboard_shelf", BX0, BX1, BPY0, BPY0 + 0.2, 0.83, 0.86, M_WOODTOP, bevel=0.004)
pbox("mattress", BX0 + 0.02, BX1 - 0.02, BPY0 + 0.2, BPY1 - 0.02, 0.3, 0.52, M_SHEET, bevel=0.04, segs=4)
pbox("duvet", BX0 + 0.0, BX1 - 0.0, BPY0 + 0.75, BPY1 + 0.01, 0.38, 0.57, M_DUVET, bevel=0.06, segs=5)
pbox("throw", BX0 - 0.01, BX1 + 0.01, BPY1 - 0.55, BPY1 - 0.15, 0.4, 0.585, M_FABRIC, bevel=0.05, segs=5)
for px0 in (BX0 + 0.08, BX0 + 0.74):
    p = pbox("pillow", px0, px0 + 0.6, BPY0 + 0.24, BPY0 + 0.6, 0.52, 0.66, M_PILLOW, bevel=0.06, segs=5)
# headboard items: lamp + phone + small plant
cyl("hb_lamp_base", BX1 - 0.18, Y(BPY0 + 0.1), 0.86, 0.88, 0.05, M_STEEL)
cyl("hb_lamp_pole", BX1 - 0.18, Y(BPY0 + 0.1), 0.88, 1.15, 0.006, M_STEEL)
cyl("hb_lamp_shade", BX1 - 0.18, Y(BPY0 + 0.1), 1.12, 1.2, 0.07, mat("lampshade", (0.9, 0.8, 0.6), 0.6, emit=(1, 0.7, 0.4), strength=6))
cyl("hb_pot", BX0 + 0.15, Y(BPY0 + 0.1), 0.86, 0.97, 0.05, M_POT)
for k in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.05, subdivisions=2,
        location=(BX0 + 0.15 + random.uniform(-0.04, 0.04), Y(BPY0 + 0.1) + random.uniform(-0.03, 0.03), 1.0 + random.uniform(0, 0.08)))
    bpy.context.object.data.materials.append(M_LEAF)

# storage drawers on the room-facing side
for dpy in ((BPY0 + 0.45, BPY0 + 1.2) if FLIP else ()):
    pbox("bed_drawer", BX1 - 0.005, BX1 + 0.005, dpy, dpy + 0.7, 0.1, 0.28, M_BLACK_GLOSS, bevel=0.003)
    pbox("drawer_handle", BX1 + 0.005, BX1 + 0.015, dpy + 0.25, dpy + 0.45, 0.24, 0.255, M_STEEL, bevel=0)
if FLIP:
    mirror_new(_before)

# -------------------------------------------------------------- gaming desk (built on the top wall, then moved to the door-side wall)
_g0 = set(bpy.data.objects.keys())
GX0, GX1 = 1.52, 2.72
DZ = 0.72
pbox("gdesk_top", GX0, GX1, 0.02, 0.62, DZ - 0.03, DZ, M_BLACK_GLOSS, bevel=0.003)
for lx in (GX0 + 0.04, GX1 - 0.07):
    pbox("gdesk_leg", lx, lx + 0.03, 0.06, 0.58, 0.0, DZ - 0.03, M_STEEL)
pbox("gdesk_bar", GX0 + 0.05, GX1 - 0.05, 0.08, 0.11, 0.55, 0.62, M_STEEL)
pbox("deskmat", GX0 + 0.12, GX1 - 0.12, 0.2, 0.58, DZ, DZ + 0.003, M_FABRIC, bevel=0)
# monitor on arm
MX = (GX0 + GX1) / 2
pbox("monitor", MX - 0.47, MX + 0.15, 0.12, 0.15, 1.0, 1.36, M_BLACK, bevel=0.004)
pbox("monitor_screen", MX - 0.46, MX + 0.14, 0.15, 0.152, 1.01, 1.35, M_SCREEN, bevel=0)
pbox("monitor_p", MX + 0.17, MX + 0.505, 0.12, 0.15, 0.91, 1.45, M_BLACK, bevel=0.004)
pbox("monitor_p_screen", MX + 0.18, MX + 0.495, 0.15, 0.152, 0.92, 1.44, M_SCREEN, bevel=0)
cyl("arm_pole", MX + 0.4, Y(0.06), DZ, 1.18, 0.015, M_STEEL)
pbox("arm", MX, MX + 0.4, 0.06, 0.1, 1.15, 1.18, M_STEEL)
# keyboard + mouse
pbox("keyboard", MX - 0.22, MX + 0.14, 0.33, 0.46, DZ + 0.003, DZ + 0.03, M_BLACK, bevel=0.005)
pbox("kb_glow", MX - 0.225, MX + 0.145, 0.325, 0.465, DZ + 0.003, DZ + 0.008, M_LED_RGB, bevel=0)
pbox("mouse", MX + 0.24, MX + 0.3, 0.36, 0.46, DZ + 0.003, DZ + 0.04, M_BLACK, bevel=0.015, segs=4)
# speakers

# LED strip behind desk (wall wash)
pbox("led_strip", GX0 + 0.05, GX1 - 0.05, 0.0, 0.01, DZ + 0.02, DZ + 0.035, M_LED, bevel=0)
# PC case under desk (right side)
pbox("pc_case", GX1 - 0.3, GX1 - 0.08, 0.1, 0.55, 0.02, 0.5, M_BLACK, bevel=0.006)
pbox("pc_glass", GX1 - 0.302, GX1 - 0.3, 0.14, 0.51, 0.06, 0.46, mat("pc_glow", (0, 0, 0), 0.3, emit=(0.6, 0.35, 1.0), strength=4), bevel=0)

# -------------------------------------------------------------- chair (in front of gaming desk)
CX, CPY = MX, 0.95
CYB = Y(CPY)
cyl("chair_column", CX, CYB, 0.08, 0.42, 0.025, M_STEEL)
for k in range(5):
    a = k * 2 * math.pi / 5
    bpy.ops.mesh.primitive_cube_add(location=(CX + 0.15 * math.cos(a), CYB + 0.15 * math.sin(a), 0.07))
    o = bpy.context.object
    o.scale = (0.15, 0.02, 0.015)
    o.rotation_euler = (0, 0, a)
    o.data.materials.append(M_BLACK)
    cyl("caster", CX + 0.3 * math.cos(a), CYB + 0.3 * math.sin(a), 0.0, 0.05, 0.025, M_BLACK)
pbox("chair_seat", CX - 0.26, CX + 0.26, CPY - 0.24, CPY + 0.26, 0.42, 0.5, M_FABRIC, bevel=0.03, segs=4)
back = pbox("chair_back", CX - 0.25, CX + 0.25, CPY + 0.18, CPY + 0.28, 0.5, 1.28, M_FABRIC, bevel=0.035, segs=4)
back.location.z += 0.0
pbox("chair_headrest", CX - 0.13, CX + 0.13, CPY + 0.24, CPY + 0.34, 1.12, 1.24, M_BLACK, bevel=0.03, segs=4)
for sx in (CX - 0.3, CX + 0.26):
    pbox("armrest", sx, sx + 0.04, CPY - 0.15, CPY + 0.15, 0.66, 0.69, M_BLACK, bevel=0.01)
    pbox("armpost", sx + 0.005, sx + 0.035, CPY + 0.0, CPY + 0.04, 0.5, 0.66, M_STEEL)

_g1 = set(bpy.data.objects.keys())
# -------------------------------------------------------------- dev standing desk, 140cm, far wall (shared with the 6.1-jo room)
from mathutils import Matrix, Vector


def lbox(name, dims, loc, m, rz=0.0, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (dims[0] / 2, dims[1] / 2, dims[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (0, 0, rz)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(m)
    return o


def turn(before, pivot, angle):
    M = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-Vector(pivot))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name not in before:
            o.matrix_world = M @ o.matrix_world


M_JARVIS = mat("jarvis_scr", (0, 0, 0), 0.3, emit=(0.15, 0.6, 1.0), strength=1.6)
M_CODE = mat("code_scr", (0, 0, 0), 0.3, emit=(0.12, 0.16, 0.3), strength=1.2)
SZ = 0.72
DXc = 2.03                      # desk centre x (desk spans 1.33..2.73)
F0 = 2.28                       # desk front at Blender y=2.28 (plan 0.62), wall side at 2.88; screens face the room (-y)


def L(lx, ly, z):
    return Vector((DXc + lx, F0 + ly, z))


def screen(name, w, h, c, m_scr):
    lbox(name, (w, 0.025, h), c, M_BLACK)
    lbox(name + "_scr", (w - 0.012, 0.002, h - 0.014), c + Vector((0, -0.0135, 0)), m_scr, bevel=0)


_dev = set(bpy.data.objects.keys())
lbox("sdesk_top", (1.4, 0.6, 0.025), L(0, 0.3, SZ - 0.0125), M_BLACK_GLOSS)
for lx in (-0.52, 0.52):
    lbox("sdesk_col", (0.07, 0.05, SZ - 0.07), L(lx, 0.38, (SZ - 0.07) / 2 + 0.03), M_STEEL)
    lbox("sdesk_foot", (0.08, 0.56, 0.03), L(lx, 0.3, 0.015), M_STEEL)
lbox("sdesk_beam", (1.04, 0.06, 0.05), L(0, 0.38, SZ - 0.06), M_STEEL)
lbox("sdesk_led", (1.3, 0.01, 0.012), L(0, 0.6, SZ + 0.01), M_LED, bevel=0)
# centre 24" low, wings 21.5" raised and angled, Jarvis on top
CB = SZ + 0.13
screen("dev_center", 0.54, 0.32, L(0, 0.47, CB + 0.16), M_CODE)
for sgn in (-1, 1):
    _b = set(bpy.data.objects.keys())
    edge = L(sgn * 0.276, 0.47, SZ + 0.27 + 0.145)
    screen("dev_wing", 0.49, 0.29, edge + Vector((sgn * 0.245, 0, 0)), M_CODE)
    turn(_b, edge, -sgn * math.radians(30))
screen("dev_jarvis", 0.54, 0.32, L(0, 0.49, CB + 0.32 + 0.05 + 0.16), M_JARVIS)
cyl("dev_pole", DXc, F0 + 0.595, SZ, SZ + 0.95, 0.02, M_STEEL)
# MacBook (open, turned in) under the left wing, iPad under the right wing
_b = set(bpy.data.objects.keys())
lbox("mac_base", (0.304, 0.215, 0.015), L(-0.5, 0.27, SZ + 0.04), M_STEEL)
lbox("mac_lid", (0.304, 0.008, 0.205), L(-0.5, 0.385, SZ + 0.15), M_STEEL)
lbox("mac_scr", (0.285, 0.002, 0.185), L(-0.5, 0.38, SZ + 0.15), mat("mac_scr", (0, 0, 0), 0.3, emit=(0.7, 0.7, 0.75), strength=1.0), bevel=0)
turn(_b, L(-0.5, 0.27, 0), math.radians(-28))
_b = set(bpy.data.objects.keys())
lbox("ipad", (0.25, 0.008, 0.178), L(0.5, 0.27, SZ + 0.11), M_STEEL)
lbox("ipad_scr", (0.235, 0.002, 0.163), L(0.5, 0.265, SZ + 0.11), M_CODE, bevel=0)
turn(_b, L(0.5, 0.27, 0), math.radians(28))
# mat, keyboard, trackball
lbox("dev_mat", (0.7, 0.3, 0.004), L(0, 0.157, SZ + 0.002), mat("felt_gray", (0.2, 0.2, 0.21), 1.0))
lbox("dev_kb", (0.43, 0.13, 0.02), L(-0.11, 0.15, SZ + 0.014), M_BLACK)
lbox("dev_mouse", (0.09, 0.12, 0.045), L(0.22, 0.15, SZ + 0.026), M_BLACK, bevel=0.02)
# move the gaming desk + chair to the door-side wall (180 deg about the room's mid-line)
_M = Matrix.Translation((2.12, D / 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((-2.12, -D / 2, 0))
bpy.context.view_layer.update()
for _n in _g1 - _g0:
    _o = bpy.data.objects[_n]
    _o.matrix_world = _M @ _o.matrix_world

# -------------------------------------------------------------- shelves (bottom-left)
_before = set(bpy.data.objects.keys())
BOOK_COLS = [(0.03, 0.03, 0.03), (0.6, 0.55, 0.45), (0.12, 0.15, 0.25), (0.35, 0.12, 0.06),
             (0.8, 0.78, 0.72), (0.2, 0.2, 0.2), (0.45, 0.4, 0.3), (0.08, 0.2, 0.15)]
BOOK_MATS = [mat(f"book{i}", c, 0.7) for i, c in enumerate(BOOK_COLS)]


def shelf(name, x0, x1, levels, height=1.8, py0=2.58, py1=2.88):
    d = 0.02
    for xx in (x0, x1 - d):
        pbox(f"{name}_side", xx, xx + d, py0, py1, 0, height, M_STEEL, bevel=0.002)
    pbox(f"{name}_back", x0, x1, py1 - 0.01, py1, 0.03, height, M_BLACK, bevel=0)
    zs = [0.03 + i * (height - 0.05) / levels for i in range(levels + 1)]
    for z in zs:
        pbox(f"{name}_board", x0, x1, py0, py1, z, z + 0.02, M_STEEL, bevel=0.002)
    return zs


def fill_books(x0, x1, z, maxh, py1):
    x = x0 + 0.03
    while x < x1 - 0.06:
        if random.random() < 0.12:
            x += random.uniform(0.04, 0.1)
            continue
        w = random.uniform(0.018, 0.045)
        h = random.uniform(0.55, 0.92) * maxh
        dep = random.uniform(0.15, 0.22)
        pbox("book", x, x + w, py1 - 0.03 - dep, py1 - 0.03, z, z + h, random.choice(BOOK_MATS), bevel=0.002)
        x += w + 0.002


zs = shelf("shelfA", 0.03, 0.83, 5)
for i in range(len(zs) - 1):
    z = zs[i] + 0.02
    gap = zs[i + 1] - z
    if i == 1:  # storage boxes
        for bx in (0.07, 0.45):
            pbox("stor_box", bx, bx + 0.33, 2.62, 2.86, z, z + gap * 0.8, M_BLACK, bevel=0.006)
    elif i == 4:  # plant + objects on top shelf
        cyl("pot_top", 0.2, Y(2.73), z, z + 0.14, 0.07, M_POT)
        for k in range(9):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.06, subdivisions=2,
                location=(0.2 + random.uniform(-0.07, 0.07), Y(2.73) + random.uniform(-0.05, 0.05), z + 0.2 + random.uniform(0, 0.12)))
            bpy.context.object.data.materials.append(M_LEAF)
        fill_books(0.4, 0.83, z, gap, 2.88)
    else:
        fill_books(0.03, 0.83, z, gap, 2.88)
zs = shelf("shelfB", 0.86, 1.26, 5)
for i in range(len(zs) - 1):
    z = zs[i] + 0.02
    gap = zs[i + 1] - z
    if i in (0, 3):
        pbox("stor_box", 0.9, 1.22, 2.62, 2.86, z, z + gap * 0.8, M_BLACK, bevel=0.006)
    else:
        fill_books(0.86, 1.26, z, gap, 2.88)

if FLIP:
    mirror_new(_before)

# rug
pbox("rug", 1.5, 2.5, 0.42, 2.42, 0.0, 0.012, M_RUG, bevel=0.004)

# -------------------------------------------------------------- lighting
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6

# soft evening daylight coming through the window
bpy.ops.object.light_add(type="AREA", location=(-0.4, (WIN_Y0 + WIN_Y1) / 2, 1.5))
win = bpy.context.object
win.data.shape = "RECTANGLE"
win.data.size, win.data.size_y = 1.2, 0.9
win.data.energy = 220
win.data.color = (1.0, 0.85, 0.7)
win.rotation_euler = (0, math.radians(-90), 0)

# ceiling light (warm)
bpy.ops.object.light_add(type="AREA", location=(1.8, 1.45, H - 0.02))
cl = bpy.context.object
cl.data.shape = "DISK"
cl.data.size = 0.5
cl.data.energy = 260
cl.data.color = (1.0, 0.82, 0.62)
cyl("ceiling_fixture", 1.8, 1.45, H - 0.06, H, 0.26, mat("fixture", (0.9, 0.9, 0.9), 0.4, emit=(1, 0.85, 0.7), strength=4))

# -------------------------------------------------------------- render
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x = 1600
scene.render.resolution_y = 1100
scene.render.resolution_percentage = PCT
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3


def shoot(name, loc, target, lens=14):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)


views = sys.argv[4].split(",") if len(sys.argv) > 4 else ["view1", "view2", "view3"]
if "view1" in views:  # toward bed, window and gaming desk
    shoot("view1", (1.65, 0.7, 1.6), (2.05, 2.8, 1.05), lens=16)
if "view2" in views:  # from behind the gaming chair toward standing desk + shelves
    shoot("view2", (2.25, 2.0, 1.6), (1.3, 0.3, 0.85), lens=15)
if "view3" in views:  # cutaway overview: hide ceiling and the two near walls
    for o in bpy.data.objects:
        if o.name.startswith(("ceiling", "wall_bottom", "skirt")):
            o.visible_camera = False
    scene.render.film_transparent = True
    scene.view_settings.exposure = 0.9
    shoot("view3", (1.8, -1.3, 6.4), (1.8, 1.95, 0.3), lens=20)
