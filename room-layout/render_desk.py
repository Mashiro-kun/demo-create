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
n1.inputs["Scale"].default_value = 600
n1.inputs["Detail"].default_value = 6
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.45
ramp.color_ramp.elements[0].color = (0.12, 0.12, 0.125, 1)
ramp.color_ramp.elements[1].position = 0.62
ramp.color_ramp.elements[1].color = (0.26, 0.26, 0.27, 1)
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.25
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
VAR = sys.argv[5] if len(sys.argv) > 5 else "C"
COMPACT = VAR == "D"          # D: 125cm desk on the bed-head wall
DESK_W = 1.25 if COMPACT else 1.4
MAT_W = 0.6 if COMPACT else 0.7
obox("desk_top", (DESK_W, 0.6, 0.025), (0, 0.3, DZ - 0.0125), M_WALNUT, bevel=0.003)
for lx in (-(DESK_W / 2 - 0.18), DESK_W / 2 - 0.18):
    obox("desk_col", (0.07, 0.05, DZ - 0.07), (lx, 0.38, (DZ - 0.07) / 2 + 0.03), M_STEEL)
    obox("desk_foot", (0.08, 0.56, 0.03), (lx, 0.3, 0.015), M_STEEL)
obox("desk_beam", (DESK_W - 0.36, 0.06, 0.05), (0, 0.38, DZ - 0.06), M_STEEL)
obox("cable_tray", (0.7, 0.12, 0.08), (0, 0.5, DZ - 0.08), M_STEEL)
obox("controller", (0.12, 0.04, 0.02), (0.38, 0.03, DZ - 0.035), M_BLACK)
# warm LED washing the wall behind the desk
obox("wall_led", (DESK_W - 0.1, 0.01, 0.012), (0, WALL_Y - 0.01, DZ + 0.01), M_LED, bevel=0)

# -------------------------------------------------------------- screens: IDE-like images
def ui_image(name, w, h, seed, kind="ide"):
    import os
    sd = os.environ.get("SCREENS")
    if sd and os.path.exists(os.path.join(sd, name + ".png")):
        return bpy.data.images.load(os.path.join(sd, name + ".png"))
    random.seed(seed)
    bg = (0.06, 0.065, 0.08)
    a = np.zeros((h, w, 4), dtype=np.float32)
    a[:, :] = (*bg, 1)
    pal = [(0.78, 0.47, 0.86), (0.4, 0.75, 0.95), (0.95, 0.8, 0.45), (0.6, 0.85, 0.5),
           (0.72, 0.74, 0.8), (0.95, 0.55, 0.45), (0.42, 0.45, 0.52)]

    def lines(x0, x1, y0, y1, lh, bh, palette, indent=True):
        y = y0 + 10
        ind = 0
        while y < y1 - lh:
            if random.random() < 0.1:
                y += lh
                continue
            ind = max(0, min(5, ind + random.choice([-1, 0, 0, 1]))) if indent else 0
            x = x0 + 12 + ind * 14
            for _ in range(random.randint(1, 4)):
                L = random.randint(14, 80)
                if x + L > x1 - 10:
                    break
                a[y:y + bh, x:x + L] = (*random.choice(palette), 1)
                x += L + 6
            y += lh

    if kind == "ide":
        side = int(w * 0.16)
        a[:, :side] = (0.045, 0.048, 0.06, 1)                      # file tree
        lines(0, side, 50, h - 30, 20, 6, [(0.55, 0.57, 0.63)], indent=True)
        a[:36, side:] = (0.05, 0.053, 0.066, 1)                     # tabs
        for i in range(4):
            a[8:28, side + 10 + i * 150: side + 140 + i * 150] = (0.09, 0.095, 0.115, 1) if i else (0.12, 0.125, 0.15, 1)
        term_y = int(h * 0.68)
        a[term_y:, side:] = (0.035, 0.038, 0.048, 1)                # terminal panel
        a[term_y:term_y + 2, side:] = (0.15, 0.16, 0.2, 1)
        lines(side + 30, w, 40, term_y, 22, 8, pal)                  # code
        lines(side, w, term_y + 20, h - 30, 18, 6, [(0.3, 0.85, 0.45), (0.65, 0.68, 0.72)], indent=False)
        a[h - 22:, :] = (0.15, 0.35, 0.75, 1)                        # status bar
    elif kind == "logs":
        a[:30, :] = (0.05, 0.053, 0.066, 1)
        lines(0, w, 40, h // 2 - 10, 18, 6, [(0.3, 0.85, 0.45), (0.65, 0.68, 0.72), (0.95, 0.8, 0.45)], indent=False)
        a[h // 2 - 2:h // 2, :] = (0.15, 0.16, 0.2, 1)
        # simple bar chart (monitoring)
        for i in range(22):
            bh = random.randint(30, 200)
            x = 30 + i * int((w - 60) / 22)
            a[h - 40 - bh:h - 40, x:x + int((w - 60) / 22) - 6] = (0.25, 0.55, 0.95, 1)
    elif kind == "jarvis":
        a[:, :] = (0.01, 0.02, 0.035, 1)
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy = w // 2, h // 2
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        ang = np.arctan2(yy - cy, xx - cx)
        cyan = np.array([0.25, 0.8, 1.0, 1.0], dtype=np.float32)
        glow = np.exp(-d / (h * 0.09)) * 0.9
        a[:, :, :3] += glow[..., None] * cyan[:3] * 0.6
        for r, wdt, dash in ((h * 0.1, 3, 0), (h * 0.17, 6, 12), (h * 0.24, 2, 0), (h * 0.31, 10, 40), (h * 0.36, 2, 0)):
            ring = np.abs(d - r) < wdt
            if dash:
                ring &= (np.floor((ang + np.pi) / (2 * np.pi) * dash) % 2) == 0
            a[ring] = cyan
        wave = (np.abs(yy - (h * 0.86 + 18 * np.sin(xx / 23.0) * np.sin(xx / 97.0))) < 2) & (xx > w * 0.2) & (xx < w * 0.8)
        a[wave] = cyan
        for k in range(6):
            a[40 + k * 26:48 + k * 26, 40:40 + random.randint(80, 200)] = (0.25, 0.6, 0.8, 1)
            a[40 + k * 26:48 + k * 26, w - 40 - random.randint(80, 200):w - 40] = (0.25, 0.6, 0.8, 1)
    elif kind == "code":
        a[:30, :] = (0.05, 0.053, 0.066, 1)
        lines(0, w, 40, h - 30, 22, 8, pal)
        a[h - 22:, :] = (0.15, 0.35, 0.75, 1)
    elif kind == "dash":
        a[:, :] = (0.045, 0.05, 0.06, 1)
        a[:34, :] = (0.06, 0.065, 0.08, 1)
        cols, rows_ = 3, 2
        pw, ph = (w - 40) // cols, (h - 60) // rows_
        for r in range(rows_):
            for c in range(cols):
                x0, y0 = 20 + c * pw, 46 + r * ph
                a[y0:y0 + ph - 14, x0:x0 + pw - 14] = (0.075, 0.08, 0.1, 1)
                col = random.choice([(0.3, 0.85, 0.45), (0.25, 0.55, 0.95), (0.95, 0.75, 0.3), (0.85, 0.4, 0.75)])
                kind2 = random.choice(["bars", "line", "stat"])
                if kind2 == "bars":
                    n = 16
                    bw = (pw - 60) // n
                    for k in range(n):
                        bh = random.randint(20, ph - 80)
                        a[y0 + ph - 30 - bh:y0 + ph - 30, x0 + 20 + k * bw:x0 + 20 + k * bw + bw - 4] = (*col, 1)
                elif kind2 == "line":
                    yv = ph // 2
                    for xx in range(x0 + 20, x0 + pw - 34):
                        yv = max(40, min(ph - 40, yv + random.randint(-4, 4)))
                        a[y0 + yv:y0 + yv + 4, xx] = (*col, 1)
                else:
                    a[y0 + ph // 2 - 30:y0 + ph // 2 + 30, x0 + 40:x0 + pw - 80] = (*col, 1)
                a[y0 + 12:y0 + 22, x0 + 16:x0 + 120] = (0.6, 0.62, 0.68, 1)
    else:  # chat / browser, light
        a[:, :] = (0.93, 0.93, 0.92, 1)
        a[:, :int(w * 0.22)] = (0.2, 0.12, 0.25, 1)
        lines(0, int(w * 0.22), 40, h - 20, 22, 7, [(0.75, 0.7, 0.8)], indent=False)
        lines(int(w * 0.22) + 20, w, 30, h - 60, 26, 7, [(0.25, 0.25, 0.28), (0.45, 0.45, 0.5), (0.2, 0.45, 0.85)], indent=False)
    img = bpy.data.images.new(name, w, h)
    img.pixels.foreach_set(a[::-1].ravel())
    return img


def rotate_group(before, pivot, angle):
    """Rotate objects created since `before` about a vertical axis through `pivot`."""
    M = (Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-Vector(pivot)))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name not in before:
            o.matrix_world = M @ o.matrix_world


M_HALO = mat("halo", (0, 0, 0), 0.5, emit=(0.55, 0.7, 1.0), strength=10)


def monitor(name, w, h, center, img, tilt=0.0, strength=1.5, halo=True):
    """Monitor facing -y; `tilt` > 0 tips the top toward the viewer."""
    center = Vector(center)
    R = Matrix.Rotation(tilt, 3, "X")
    obox(name, (w, 0.025, h), center, M_BLACK, rot_x=tilt, bevel=0.003)
    obox(name + "_back", (w * 0.55, 0.035, h * 0.55), center + R @ Vector((0, 0.028, 0)), M_BLACK, rot_x=tilt, bevel=0.02, segs=4)
    if halo:  # bias light on the back, washing the wall
        obox(name + "_halo", (w * 0.85, 0.004, h * 0.8), center + R @ Vector((0, 0.047, 0)), M_HALO, rot_x=tilt, bevel=0)
    screen_plane(name + "_screen", w - 0.01, h - 0.012, center + R @ Vector((0, -0.013, 0.001)), -tilt, img, strength)


# -------------------------------------------------------------- 140cm desk: centre 24" low at eye level, 21.5" wings raised,
# MacBook (open, BoYata stand turned inward) under the left wing, iPad under the right wing, Jarvis display on top.
CW, CH = 0.54, 0.32           # centre 24"
PORTRAIT = VAR in ("E", "F")  # E: 21.5" wings turned portrait, F: right wing only
SW2, SH2 = (0.29, 0.49) if PORTRAIT else (0.49, 0.29)
CENTER_B = DZ + 0.13
SIDE_B = DZ + (0.24 if PORTRAIT else 0.27)  # high enough for the MacBook / iPad underneath
ROW_Y = 0.47
WING = math.radians(40 if COMPACT else 30)
CC = Vector((0.0, ROW_Y, CENTER_B + CH / 2))
monitor("center", CW, CH, CC, ui_image("center_img", 1600, 950, 51, "ide"))
obox("lightbar", (0.42, 0.035, 0.022), CC + Vector((0, -0.008, CH / 2 + 0.013)), M_BLACK, bevel=0.004)
obox("lightbar_led", (0.39, 0.02, 0.002), CC + Vector((0, -0.012, CH / 2 + 0.001)), M_LIGHTBAR, bevel=0)
bpy.ops.object.light_add(type="AREA", location=CC + Vector((0, -0.05, CH / 2)))
lb = bpy.context.object
lb.data.shape = "RECTANGLE"
lb.data.size, lb.data.size_y = 0.39, 0.03
lb.data.energy = 6
lb.data.color = (1.0, 0.8, 0.6)
lb.rotation_euler = (math.radians(25), 0, 0)
for sgn, nm, seed in ((-1, "left", 52), (1, "right", 53)):
    if VAR == "F" and sgn < 0:
        continue
    _b = set(bpy.data.objects.keys())
    edge = Vector((sgn * (CW / 2 + 0.006), ROW_Y, SIDE_B + SH2 / 2))
    monitor(nm, SW2, SH2, edge + Vector((sgn * SW2 / 2, 0, 0)), ui_image(nm + ("1" if VAR == "F" else "") + "_img", 950 if PORTRAIT else 1600, 1600 if PORTRAIT else 950, seed, "code"))
    rotate_group(_b, edge, -sgn * WING)

JC = Vector((0.0, ROW_Y + 0.02, CC.z + CH / 2 + 0.05 + CH / 2))
monitor("jarvis", CW, CH, JC, ui_image("jarvis_img", 1600, 950, 60, "jarvis"), tilt=math.radians(10), strength=2.0)

# one pole behind the centre monitor
PX, PY = 0.0, 0.595
obox("clamp", (0.08, 0.08, 0.05), (PX, PY, DZ + 0.025), M_STEEL, bevel=0.004)
POLE_TOP = JC.z + 0.08
cyl("pole", (PX, PY, (DZ + POLE_TOP) / 2), 0.02, POLE_TOP - DZ, M_STEEL)
cyl("pole_cap", (PX, PY, POLE_TOP), 0.024, 0.014, M_STEEL)
bpy.context.view_layer.update()
rod("arm_c", (PX, PY, CC.z), (CC.x, CC.y + 0.05, CC.z), 0.013, M_STEEL)
rod("arm_j", (PX, PY, JC.z), (JC.x, JC.y + 0.05, JC.z), 0.013, M_STEEL)
for n, z in (("left_back", SIDE_B + SH2 / 2 + 0.02), ("right_back", SIDE_B + SH2 / 2 - 0.02)):
    if n not in bpy.data.objects:
        continue
    t = bpy.data.objects[n].matrix_world.translation
    mid = Vector(((PX + t.x) / 2, 0.6, z))
    rod("arm", (PX, PY, z), mid, 0.013, M_STEEL)
    rod("arm", mid, (t.x, t.y + 0.02, z), 0.013, M_STEEL)
    cyl("arm_joint", mid, 0.018, 0.03, M_STEEL)

# -------------------------------------------------------------- MacBook, open, on a low stand turned inward (left wing)
_b = set(bpy.data.objects.keys())
SC = Vector((-0.45 if COMPACT else -0.5, 0.27, 0))
obox("boyata_base", (0.2, 0.18, 0.01), (SC.x, SC.y + 0.01, DZ + 0.005), M_ALU_DARK, bevel=0.003)
obox("boyata_post", (0.04, 0.03, 0.02), (SC.x, SC.y + 0.06, DZ + 0.02), M_ALU_DARK, bevel=0.003)
pc = Vector((SC.x, SC.y, DZ + 0.033))
obox("boyata_top", (0.25, 0.22, 0.006), pc, M_ALU_DARK, bevel=0.002)
bc = pc + Vector((0, 0, 0.0105))
obox("mac_base", (0.304, 0.215, 0.015), bc, M_ALU, bevel=0.004)
obox("mac_keys", (0.27, 0.11, 0.001), bc + Vector((0, 0.035, 0.008)), M_KEY, bevel=0)
obox("mac_pad", (0.12, 0.075, 0.001), bc + Vector((0, -0.065, 0.008)), mat("tp", (0.5, 0.5, 0.52), 0.3, metal=1.0), bevel=0)
hinge = bc + Vector((0, 0.1075, 0.0075))
LEAN = math.radians(14)
RS = Matrix.Rotation(-LEAN, 3, "X")
obox("mac_lid", (0.304, 0.006, 0.205), hinge + RS @ Vector((0, 0.003, 0.1025)), M_ALU, rot_x=-LEAN, bevel=0.003)
obox("mac_bezel", (0.296, 0.001, 0.197), hinge + RS @ Vector((0, -0.0002, 0.1025)), M_GLASS_BLACK, rot_x=-LEAN, bevel=0)
screen_plane("mac_screen", 0.285, 0.185, hinge + RS @ Vector((0, -0.0012, 0.104)), LEAN, ui_image("mac_img", 1000, 650, 54, "chat"), 1.2)
rotate_group(_b, SC, math.radians(-40 if COMPACT else -28))

# -------------------------------------------------------------- iPad on a low stand turned inward (right wing)
_b = set(bpy.data.objects.keys())
IP = Vector((0.45 if COMPACT else 0.5, 0.25, DZ + 0.03))
ILEAN = math.radians(28)
obox("ipad_stand_base", (0.12, 0.12, 0.008), (IP.x, IP.y + 0.04, DZ + 0.004), M_ALU_DARK, bevel=0.003)
obox("ipad_stand_arm", (0.05, 0.008, 0.05), (IP.x, IP.y + 0.05, DZ + 0.025), M_ALU_DARK, rot_x=-math.radians(30), bevel=0.002)
obox("ipad", (0.25, 0.006, 0.178), IP + Matrix.Rotation(-ILEAN, 3, "X") @ Vector((0, 0, 0.089)), M_ALU_DARK, rot_x=-ILEAN, bevel=0.006)
screen_plane("ipad_screen", 0.235, 0.163, IP + Matrix.Rotation(-ILEAN, 3, "X") @ Vector((0, -0.0035, 0.089)), ILEAN,
             ui_image("ipad_img", 1000, 700, 55, "code"), 1.1)
rotate_group(_b, IP, math.radians(40 if COMPACT else 28))

# -------------------------------------------------------------- optional: 14.5" 32:9 strip touchscreen in front of the centre monitor
import os as _os
if _os.environ.get("STRIP") == "big":
    # 15.6" 16:9 touch monitor laid back like a drafting table
    LS = math.radians(58)
    SCN = Vector((0.0, 0.33, DZ + 0.075))
    NRM = Vector((0, -math.cos(LS), math.sin(LS)))
    obox("strip_body", (0.36, 0.012, 0.225), SCN - NRM * 0.008, M_BLACK, rot_x=-LS, bevel=0.004)
    screen_plane("strip_screen", 0.345, 0.194, SCN - NRM * 0.0005, LS, ui_image("big_img", 1600, 900, 62, "logs"), 1.3)
    obox("strip_stand", (0.22, 0.12, 0.012), (0.0, 0.37, DZ + 0.006), M_BLACK, bevel=0.003)
    obox("strip_leg", (0.06, 0.012, 0.11), (0.0, 0.41, DZ + 0.05), M_BLACK, rot_x=-math.radians(30), bevel=0.002)
elif _os.environ.get("STRIP"):
    LS = math.radians(35)
    SCN = Vector((0.0, 0.345, DZ + 0.072))
    NRM = Vector((0, -math.cos(LS), math.sin(LS)))
    obox("strip_body", (0.37, 0.014, 0.118), SCN - NRM * 0.008, M_BLACK, rot_x=-LS, bevel=0.004)
    screen_plane("strip_screen", 0.345, 0.097, SCN - NRM * 0.0005, LS, ui_image("strip_img", 1600, 450, 61, "logs"), 1.4)
    obox("strip_stand", (0.12, 0.08, 0.012), (0.0, 0.37, DZ + 0.006), M_BLACK, bevel=0.003)
    obox("strip_leg", (0.05, 0.012, 0.06), (0.0, 0.39, DZ + 0.035), M_BLACK, rot_x=-math.radians(20), bevel=0.002)

# -------------------------------------------------------------- keyboard (slim, graphite)
KC = Vector((-0.07 if COMPACT else -0.11, 0.15, DZ + 0.004))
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
obox("pad_edge", (MAT_W + 0.006, 0.306, 0.0035), (0.0, 0.157, DZ + 0.00175), M_BLACK, bevel=0.012, segs=4)
obox("mousepad", (MAT_W, 0.3, 0.004), (0.0, 0.157, DZ + 0.002), M_PAD, bevel=0.012, segs=4)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24, location=(0.21 if COMPACT else 0.235, 0.15, DZ + 0.004))
mouse = bpy.context.object
mouse.name = "trackball_body"
mouse.scale = (0.05, 0.068, 0.034)
mouse.rotation_euler = (0, math.radians(-10), math.radians(-6))
for v in mouse.data.vertices:
    if v.co.z < 0:
        v.co.z *= 0.15
bpy.ops.object.shade_smooth()
mouse.data.materials.append(M_GRAPHITE)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0175, segments=48, ring_count=24, location=(0.168 if COMPACT else 0.193, 0.13, DZ + 0.026))
bpy.ops.object.shade_smooth()
bpy.context.object.data.materials.append(M_BALL)
cyl("ball_ring", (0.171 if COMPACT else 0.196, 0.13, DZ + 0.026), 0.0195, 0.006, M_BLACK, rot=(0, math.radians(80), 0))

# -------------------------------------------------------------- long wrist rest on the desk, in front of keyboard + mouse
M_LEATHER = mat("pu_leather", (0.012, 0.012, 0.013), 0.42)
obox("wristrest", (0.70, 0.075, 0.018), (-0.02, 0.044, DZ + 0.004 + 0.009), M_LEATHER, bevel=0.008, segs=4)

# -------------------------------------------------------------- small props
cyl("mug", (0.55 if COMPACT else 0.62, 0.08, DZ + 0.05), 0.04, 0.1, M_MUG)
bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.006, location=(0.595 if COMPACT else 0.665, 0.08, DZ + 0.055), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(M_MUG)
cyl("pot", (-0.63, 0.55, DZ + 0.03), 0.04, 0.06, M_POT)
for k in range(14):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(0.022, 0.034), subdivisions=2,
        location=(-0.63 + random.uniform(-0.035, 0.035), 0.55 + random.uniform(-0.03, 0.03), DZ + 0.09 + random.uniform(0, 0.03)))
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
key.data.energy = 35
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
    scene.render.filepath = f"{OUT}/{name}_{VAR}.png"
    bpy.ops.render.render(write_still=True)


views = sys.argv[4].split(",") if len(sys.argv) > 4 else ["desk1", "desk2"]
if "desk1" in views:   # three-quarter view from the seat
    shoot("desk1", (0.85, -1.25, 1.5), (0.0, 0.35, 1.02), 22)
if "desk2" in views:   # top-down-ish view of the surface
    shoot("desk2", (0.0, -0.95, 1.2), (0.0, 0.42, 1.02), 18)
