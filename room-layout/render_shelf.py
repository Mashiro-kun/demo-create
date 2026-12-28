"""Blender (bpy) script: engineer-style black bookshelf at the foot of the bed.

Run: python render_shelf.py <out_dir> [scale_percent] [samples] [variant]
variant: H = tall (180cm, 5 levels), M = mid (120cm, 3 levels)
Coords: x = right, y = toward the wall, z = up. Wall at y = 0.32, shelf 90 x 30.
Figures are generic little collectible figures (not modelled on any real character).
"""
import math
import random
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
PCT = int(sys.argv[2]) if len(sys.argv) > 2 else 100
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
VAR = sys.argv[4] if len(sys.argv) > 4 else "H"
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

W, DEP = 0.90, 0.30
HEIGHT = 1.80 if VAR == "H" else 1.20
LEVELS = [0.04, 0.42, 0.78, 1.12, 1.46, 1.78] if VAR == "H" else [0.04, 0.42, 0.80, 1.18]
WALL_Y = DEP + 0.02


def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, coat=0.0, trans=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = trans
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def box(name, dims, loc, m, bevel=0.002, rz=0.0, rx=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (dims[0] / 2, dims[1] / 2, dims[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (rx, 0, rz)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "NONE"
    o.data.materials.append(m)
    return o


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def sphere(name, loc, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.object
    if "leaf" in name:
        o.rotation_euler = (random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), random.uniform(0, 3.1))
    o.name = name
    o.scale = scale
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


# ---------------------------------------------------------------- materials
M_WALL = mat("wall", (0.62, 0.6, 0.57), 0.85)
M_FLOOR = mat("floor", (0.5, 0.47, 0.42), 0.45)
M_STEEL = mat("black_steel", (0.02, 0.02, 0.022), 0.35, metal=0.8)
M_BOARD = mat("black_board", (0.015, 0.015, 0.017), 0.4, coat=0.2)
M_LED = mat("led", (0, 0, 0), 0.5, emit=(1.0, 0.55, 0.22), strength=45)
M_POT = mat("pot", (0.03, 0.03, 0.03), 0.55)
M_POT_W = mat("pot_white", (0.75, 0.74, 0.7), 0.5)
M_LEAF = mat("leaf", (0.05, 0.2, 0.05), 0.5)
M_LEAF2 = mat("leaf2", (0.12, 0.3, 0.06), 0.5)
M_SOIL = mat("soil", (0.04, 0.025, 0.015), 0.9)
M_BED = mat("bed", (0.03, 0.03, 0.035), 0.9)
M_DUVET = mat("duvet", (0.1, 0.1, 0.11), 0.95)
M_FABRIC = mat("fabric_box", (0.04, 0.04, 0.045), 0.95)
M_ACRYL = mat("acrylic", (0.95, 0.97, 1.0), 0.02, trans=1.0)
M_PCB = mat("pcb", (0.02, 0.25, 0.08), 0.4)
M_CHIP = mat("chip", (0.05, 0.05, 0.05), 0.3)
M_FRAME = mat("frame", (0.02, 0.02, 0.02), 0.4)
M_CLOCK = mat("clock_face", (0, 0, 0), 0.3, emit=(1.0, 0.35, 0.15), strength=4)
M_CONSOLE = mat("console", (0.85, 0.85, 0.86), 0.35)
M_GOLD = mat("gold", (0.8, 0.6, 0.25), 0.25, metal=1.0)
BOOK_COLS = [(0.85, 0.84, 0.8), (0.08, 0.12, 0.25), (0.6, 0.1, 0.08), (0.05, 0.05, 0.05), (0.25, 0.35, 0.3),
             (0.75, 0.55, 0.2), (0.15, 0.15, 0.17), (0.55, 0.55, 0.58), (0.1, 0.25, 0.45), (0.9, 0.9, 0.88)]
BOOKS = [mat(f"book{i}", c, 0.7) for i, c in enumerate(BOOK_COLS)]
FIG_COLS = [(0.1, 0.25, 0.75), (0.75, 0.15, 0.1), (0.85, 0.7, 0.2), (0.2, 0.55, 0.3), (0.55, 0.3, 0.7)]
FIGS = [mat(f"fig{i}", c, 0.35, coat=0.6) for i, c in enumerate(FIG_COLS)]
M_SKIN = mat("fig_skin", (0.9, 0.72, 0.6), 0.45)

# print texture (abstract circuit-ish art)
img = bpy.data.images.new("art", 400, 520)
px = []
for yy in range(520):
    for xx in range(400):
        v = 0.92
        if (xx // 40 + yy // 40) % 5 == 0 and (xx % 40 < 3 or yy % 40 < 3):
            v = 0.15
        if ((xx - 200) ** 2 + (yy - 300) ** 2) < 90 ** 2 and ((xx - 200) ** 2 + (yy - 300) ** 2) > 84 ** 2:
            v = 0.1
        px += [v, v, v * 0.98, 1.0]
img.pixels = px
M_ART = bpy.data.materials.new("art")
M_ART.use_nodes = True
tex = M_ART.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
M_ART.node_tree.links.new(tex.outputs["Color"], M_ART.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

# ---------------------------------------------------------------- room
box("floor", (6, 6, 0.02), (0, 0, -0.01), M_FLOOR, bevel=0)
box("wall", (6, 0.05, 3), (0, WALL_Y + 0.025, 1.5), M_WALL, bevel=0)
box("skirt", (6, 0.01, 0.06), (0, WALL_Y - 0.005, 0.03), M_WALL, bevel=0)
# corner of the bed in the foreground left (bed foot ~0.5 m in front of the shelf)
# box("bed_frame", (1.0, 1.0, 0.22), (-1.05, -1.3, 0.19), M_BED, bevel=0.01)
# box("bed_duvet", (1.02, 1.02, 0.2), (-1.05, -1.3, 0.38), M_DUVET, bevel=0.05)

# ---------------------------------------------------------------- shelf frame (black steel open rack)
for sx in (-W / 2 + 0.012, W / 2 - 0.012):
    for sy in (0.012, DEP - 0.012):
        box("post", (0.024, 0.024, HEIGHT), (sx, sy, HEIGHT / 2), M_STEEL, bevel=0.003)
for z in LEVELS:
    box("board", (W - 0.01, DEP - 0.01, 0.022), (0, DEP / 2, z), M_BOARD, bevel=0.002)
    if z > 0.1:
        box("led", (W - 0.08, 0.008, 0.006), (0, 0.03, z - 0.014), M_LED, bevel=0)
# x-brace on the back for the tall one
if VAR == "H":
    for a, b in (((-W / 2, 0.1), (W / 2, HEIGHT - 0.1)), ((W / 2, 0.1), (-W / 2, HEIGHT - 0.1))):
        va, vb = Vector((a[0], DEP - 0.01, a[1])), Vector((b[0], DEP - 0.01, b[1]))
        o = cyl("brace", (va + vb) / 2, 0.004, (vb - va).length, M_STEEL)
        o.rotation_euler = (vb - va).to_track_quat("Z", "Y").to_euler()


def top(i):
    return LEVELS[i] + 0.011


def books(x0, x1, z, maxh=0.26, lean_last=True):
    x = x0
    while x < x1 - 0.02:
        t = random.uniform(0.018, 0.04)
        h = random.uniform(0.19, min(maxh, 0.27))
        d = random.uniform(0.15, 0.2)
        box("book", (t, d, h), (x + t / 2, DEP - 0.03 - d / 2, z + h / 2), random.choice(BOOKS), bevel=0.0015)
        x += t + 0.002
    return x


def figure(x, z, m, s=1.0):
    cyl("fig_base", (x, 0.16, z + 0.005), 0.03 * s, 0.01, M_STEEL)
    sphere("fig_body", (x, 0.16, z + 0.045 * s), 0.028 * s, m, scale=(1, 0.85, 1.25))
    sphere("fig_head", (x, 0.16, z + 0.1 * s), 0.026 * s, M_SKIN)
    sphere("fig_hair", (x, 0.165, z + 0.112 * s), 0.024 * s, m, scale=(1.05, 1.0, 0.7))


def pothos(x, z, trail=0.45):
    cyl("pot", (x, 0.15, z + 0.06), 0.06, 0.12, M_POT_W)
    cyl("soil", (x, 0.15, z + 0.118), 0.055, 0.005, M_SOIL)
    for k in range(10):
        sphere("leaf", (x + random.uniform(-0.06, 0.06), 0.15 + random.uniform(-0.05, 0.05), z + 0.14 + random.uniform(0, 0.06)),
               0.032, M_LEAF2, scale=(1, 0.22, 0.75))
    for vine in range(3):
        vx = x + random.uniform(-0.05, 0.05)
        vy = 0.06 + vine * 0.02
        steps = int(trail / 0.035)
        for s in range(steps):
            sphere("vine_leaf", (vx + math.sin(s * 0.9 + vine) * 0.02, vy - 0.03, z + 0.1 - s * 0.035), 0.022, M_LEAF2,
                   scale=(1, 0.22, 0.75))


def snake_plant(x, z):
    cyl("pot2", (x, 0.15, z + 0.07), 0.055, 0.14, M_POT)
    for k in range(7):
        a = k / 7 * math.tau
        o = box("blade", (0.03, 0.006, random.uniform(0.18, 0.28)), (x + math.cos(a) * 0.02, 0.15 + math.sin(a) * 0.02, z + 0.26), M_LEAF, bevel=0.002, rz=a)
        o.rotation_euler.x = random.uniform(-0.12, 0.12)


def dev_board(x, z):
    box("case", (0.1, 0.07, 0.03), (x, 0.14, z + 0.016), M_ACRYL, bevel=0.003)
    box("pcb", (0.085, 0.056, 0.002), (x, 0.14, z + 0.01), M_PCB, bevel=0)
    box("chip", (0.015, 0.015, 0.003), (x, 0.14, z + 0.013), M_CHIP, bevel=0)
    for k in range(4):
        box("port", (0.014, 0.012, 0.012), (x + 0.045, 0.12 + k * 0.013, z + 0.016), mat("port", (0.6, 0.6, 0.62), 0.3, metal=1.0), bevel=0)


def frame(x, z, w=0.2, h=0.26):
    o = box("frame", (w, 0.015, h), (x, DEP - 0.04, z + h / 2 + 0.01), M_FRAME, bevel=0.002, rx=-0.1)
    a = box("art", (w - 0.03, 0.002, h - 0.03), (x, DEP - 0.049, z + h / 2 + 0.01), M_ART, bevel=0, rx=-0.1)


def clock(x, z):
    box("clock", (0.1, 0.05, 0.04), (x, 0.12, z + 0.02), M_FRAME, bevel=0.004)
    box("clock_face", (0.085, 0.002, 0.025), (x, 0.094, z + 0.02), M_CLOCK, bevel=0)


# ---------------------------------------------------------------- dress the shelves
if VAR == "H":
    # bottom: storage boxes + console
    box("fbox", (0.36, 0.27, 0.3), (-0.2, DEP / 2, top(0) + 0.15), M_FABRIC, bevel=0.01)
    box("console", (0.27, 0.2, 0.06), (0.22, 0.15, top(0) + 0.03), M_CONSOLE, bevel=0.006)
    box("console2", (0.27, 0.2, 0.05), (0.22, 0.15, top(0) + 0.088), M_FRAME, bevel=0.006)
    # 2nd: tech books + a book face out
    e = books(-W / 2 + 0.03, 0.2, top(1))
    box("bookend", (0.008, 0.12, 0.14), (e + 0.01, 0.2, top(1) + 0.07), M_STEEL, bevel=0.001)
    snake_plant(0.32, top(1))
    # 3rd: figures display + dev board + clock
    box("riser", (0.4, 0.12, 0.04), (-0.18, 0.2, top(2) + 0.02), M_FRAME, bevel=0.003)
    for i, fx in enumerate((-0.32, -0.24, -0.16, -0.08)):
        figure(fx, top(2) + (0.04 if i % 2 == 0 else 0.0), FIGS[i], 1.25 if i % 2 == 0 else 1.05)
    dev_board(0.12, top(2))
    clock(0.3, top(2))
    # 4th: books (short row) + framed print
    e = books(-W / 2 + 0.03, -0.05, top(3))
    frame(0.2, top(3))
    # top shelf: trailing pothos + a figure
    pothos(-0.25, top(4), trail=0.5)
    figure(0.05, top(4), FIGS[4], 1.1)
    box("speaker", (0.11, 0.13, 0.17), (0.28, 0.15, top(4) + 0.085), M_FRAME, bevel=0.006)
    cyl("woofer", (0.28, 0.084, top(4) + 0.07), 0.035, 0.004, M_GOLD, rot=(math.pi / 2, 0, 0))
else:
    box("fbox", (0.36, 0.27, 0.3), (-0.2, DEP / 2, top(0) + 0.15), M_FABRIC, bevel=0.01)
    box("console", (0.27, 0.2, 0.06), (0.22, 0.15, top(0) + 0.03), M_CONSOLE, bevel=0.006)
    e = books(-W / 2 + 0.03, 0.18, top(1))
    dev_board(0.3, top(1))
    box("riser", (0.36, 0.12, 0.04), (-0.2, 0.2, top(2) + 0.02), M_FRAME, bevel=0.003)
    for i, fx in enumerate((-0.32, -0.24, -0.16)):
        figure(fx, top(2) + (0.04 if i % 2 == 0 else 0.0), FIGS[i], 1.25 if i % 2 == 0 else 1.05)
    frame(0.15, top(2), w=0.18, h=0.24)
    clock(0.34, top(2))
    # on top: plants + speaker
    pothos(-0.28, top(3), trail=0.35)
    snake_plant(0.05, top(3))
    box("speaker", (0.11, 0.13, 0.17), (0.3, 0.15, top(3) + 0.085), M_FRAME, bevel=0.006)
    cyl("woofer", (0.3, 0.084, top(3) + 0.07), 0.035, 0.004, M_GOLD, rot=(math.pi / 2, 0, 0))

# ---------------------------------------------------------------- light + camera
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.45, 0.4, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.08
bpy.ops.object.light_add(type="AREA", location=(0.6, -1.6, 2.4))
L = bpy.context.object
L.data.energy = 45
L.data.size = 1.5
L.data.color = (1.0, 0.88, 0.75)
L.rotation_euler = (math.radians(50), 0, math.radians(20))
bpy.ops.object.light_add(type="AREA", location=(-1.5, -0.8, 1.2))
L2 = bpy.context.object
L2.data.energy = 8
L2.data.size = 1.0
L2.rotation_euler = (math.radians(70), 0, math.radians(-60))

bpy.ops.object.light_add(type="POINT", location=(0.0, 0.05, HEIGHT + 0.15))
bpy.context.object.data.energy = 25
bpy.context.object.data.color = (1.0, 0.6, 0.3)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x = 1100
scene.render.resolution_y = 1400
scene.render.resolution_percentage = PCT
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 28
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
ch = HEIGHT / 2 + 0.05
cam.location = (-0.75, -2.0, ch + 0.25)
cam.rotation_euler = (Vector((0.0, DEP / 2, ch)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.filepath = f"{OUT}/shelf_{VAR}.png"
bpy.ops.render.render(write_still=True)
