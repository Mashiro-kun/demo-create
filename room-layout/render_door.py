"""Blender (bpy) script: view from the door, bed-vertical layout (plan_bed_vertical.png).

Run: python render_door.py <out_dir> [samples] [variant...]
variant: bed (shelf at the bed's foot faces the bed) / door (shelf faces the door)
Plan coords (cm, estimated): x = 0..360 (window wall -> door wall), py = 0..290 (far wall -> door-side wall).
Blender: metres, X = x, Y = 2.9 - py, Z up.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 64
VARIANTS = sys.argv[3:] or ["bed", "door"]
SUFFIX = "_jarvis"
STEP_IN = True
GAME_VIEW = True
W, D, H = 3.6, 2.9, 2.4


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


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.003):
    bpy.ops.mesh.primitive_cube_add(location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.scale = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        o.modifiers.new("bev", "BEVEL").width = bevel
    o.data.materials.append(m)
    return o


def pbox(name, x0, x1, py0, py1, z0, z1, m, **kw):
    """Box in plan coordinates (metres)."""
    return box(name, x0, x1, Y(py1), Y(py0), z0, z1, m, **kw)


def cyl(name, x, y, z0, z1, r, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2), vertices=24)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    return o


def ball(x, y, z, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12)
    bpy.ops.object.shade_smooth()
    bpy.context.object.data.materials.append(m)


def turn(before, pivot, angle):
    M = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-Vector(pivot))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name not in before:
            o.matrix_world = M @ o.matrix_world


def build(variant):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    random.seed(7)

    M_WALL = mat("wall", (0.86, 0.85, 0.82), 0.85)
    M_FLOOR = mat("floor", (0.45, 0.3, 0.17), 0.4)
    M_BLACK = mat("black", (0.018, 0.018, 0.02), 0.45)
    M_STEEL = mat("steel", (0.03, 0.03, 0.032), 0.35, metal=0.8)
    M_DUVET = mat("duvet", (0.5, 0.5, 0.52), 0.95)
    M_PILLOW = mat("pillow", (0.75, 0.75, 0.76), 0.95)
    M_CLOSET = mat("closet", (0.8, 0.78, 0.74), 0.6)
    M_GLASS = mat("window", (0.6, 0.7, 0.85), 0.1, emit=(0.6, 0.7, 0.9), strength=1.5)
    M_LED = mat("led", (0, 0, 0), 0.5, emit=(1.0, 0.6, 0.3), strength=20)
    M_SCREEN = mat("screen", (0, 0, 0), 0.2, emit=(0.2, 0.35, 0.7), strength=2.5)
    M_JARVIS = mat("jarvis", (0, 0, 0), 0.2, emit=(0.1, 0.75, 1.0), strength=4)
    M_POT = mat("pot", (0.85, 0.85, 0.83), 0.5)
    M_LEAF = mat("leaf", (0.08, 0.3, 0.06), 0.6)
    BOOKS = [mat(f"b{i}", c, 0.7) for i, c in enumerate(
        [(0.15, 0.25, 0.45), (0.8, 0.78, 0.72), (0.6, 0.12, 0.06), (0.1, 0.1, 0.1), (0.7, 0.55, 0.3), (0.25, 0.35, 0.25)])]
    FIGS = [mat(f"f{i}", c, 0.4) for i, c in enumerate([(0.1, 0.3, 0.8), (0.8, 0.15, 0.1), (0.8, 0.65, 0.2), (0.3, 0.7, 0.3)])]

    # ---- room shell (door wall at x = 3.6 left open where the camera stands)
    box("floor", 0, W, 0, D, -0.02, 0, M_FLOOR, bevel=0)
    box("ceiling", 0, W, 0, D, H, H + 0.05, M_WALL, bevel=0)
    box("wall_far", 0, W, D, D + 0.1, 0, H, M_WALL, bevel=0)
    box("wall_doorside", 0, W, -0.1, 0, 0, H, M_WALL, bevel=0)
    win0, win1 = Y(2.11), Y(1.30)
    box("wall_win_a", -0.1, 0, -0.1, win0, 0, H, M_WALL, bevel=0)
    box("wall_win_b", -0.1, 0, win1, D, 0, H, M_WALL, bevel=0)
    box("wall_win_c", -0.1, 0, win0, win1, 0, 0.85, M_WALL, bevel=0)
    box("wall_win_d", -0.1, 0, win0, win1, 2.05, H, M_WALL, bevel=0)
    box("window", -0.08, -0.06, win0, win1, 0.85, 2.05, M_GLASS, bevel=0)
    door0, door1 = Y(2.72), Y(1.85)
    box("wall_door_a", W, W + 0.1, -0.1, door0, 0, H, M_WALL, bevel=0)
    box("wall_door_b", W, W + 0.1, door1, D + 0.1, 0, H, M_WALL, bevel=0)
    box("wall_door_c", W, W + 0.1, door0, door1, 2.0, H, M_WALL, bevel=0)
    # closet + pillar (far right)
    pbox("closet", 2.76, W, 0, 0.97, 0, H, M_CLOSET, bevel=0)
    pbox("pillar", 2.54, 2.76, 0.79, 0.99, 0, H, M_WALL, bevel=0)

    # ---- double bed, head on the far wall, along the window wall
    pbox("bed_frame", 0.01, 1.47, 0.0, 2.11, 0.08, 0.3, M_BLACK, bevel=0.01)
    pbox("headboard", 0.01, 1.47, 0.0, 0.08, 0, 0.9, M_BLACK, bevel=0.01)
    pbox("mattress", 0.03, 1.45, 0.08, 2.09, 0.3, 0.5, M_PILLOW, bevel=0.04)
    pbox("duvet", 0.02, 1.46, 0.6, 2.1, 0.4, 0.56, M_DUVET, bevel=0.06)
    for px in (0.1, 0.78):
        pbox("pillow", px, px + 0.6, 0.12, 0.5, 0.5, 0.64, M_PILLOW, bevel=0.06)

    # ---- gaming desk 100cm on the far wall
    pbox("g_top", 1.53, 2.53, 0.0, 0.56, 0.7, 0.72, M_BLACK, bevel=0.003)
    for gx in (1.56, 2.48):
        pbox("g_leg", gx, gx + 0.03, 0.05, 0.5, 0, 0.7, M_STEEL)
    # G1: owned 27" landscape in front of the chair + 24" portrait on the right turned in 25 deg,
    # bottom edges aligned, LED wash on the wall behind
    M_GAME = mat("game_scr", (0, 0, 0), 0.2, emit=(0.9, 0.45, 0.2), strength=2.5)
    GB = 0.86                                      # bottom edge of both screens
    pbox("g27", 1.62, 2.235, 0.08, 0.105, GB, GB + 0.36, M_BLACK)
    pbox("g27_scr", 1.628, 2.227, 0.105, 0.107, GB + 0.008, GB + 0.352, M_GAME, bevel=0)
    cyl("g27_stand", 1.93, Y(0.06), 0.72, GB + 0.1, 0.015, M_STEEL)
    b0 = set(bpy.data.objects.keys())
    pbox("g24", 2.245, 2.58, 0.08, 0.105, GB, GB + 0.6, M_BLACK)
    pbox("g24_scr", 2.253, 2.572, 0.105, 0.107, GB + 0.008, GB + 0.592, M_GAME, bevel=0)
    turn(b0, Vector((2.245, Y(0.105), 0)), math.radians(-25))
    M_RGB = mat("rgb", (0, 0, 0), 0.5, emit=(0.5, 0.3, 1.0), strength=20)
    pbox("g_led", 1.65, 2.45, 0.0, 0.01, GB + 0.05, GB + 0.06, M_RGB, bevel=0)
    pbox("g_kb", 1.78, 2.1, 0.3, 0.43, 0.72, 0.74, M_BLACK)
    pbox("g_mouse", 2.2, 2.26, 0.32, 0.43, 0.72, 0.755, M_BLACK, bevel=0.015)
    # niche shelf 78x20
    pbox("niche_shelf", 2.56, 2.76, 0.0, 0.78, 0, 1.8, M_STEEL, bevel=0.002)
    # chair
    cx, cy = 2.05, Y(1.25)
    cyl("chair_col", cx, cy, 0.05, 0.45, 0.03, M_STEEL)
    box("chair_seat", cx - 0.26, cx + 0.26, cy - 0.25, cy + 0.25, 0.45, 0.53, M_BLACK, bevel=0.03)
    box("chair_back", cx - 0.25, cx + 0.25, cy + 0.2, cy + 0.28, 0.53, 1.25, M_BLACK, bevel=0.03)

    # ---- dev standing desk 140x70 on the door-side wall, screens face the room
    DZ = 0.72
    pbox("d_top", 1.28, 2.68, 2.2, 2.9, DZ - 0.025, DZ, M_BLACK, bevel=0.003)
    for dx in (1.38, 2.55):
        pbox("d_col", dx, dx + 0.07, 2.6, 2.66, 0, DZ - 0.025, M_STEEL)
    cxd = 1.98

    def screen(w, h, c, rz=0.0, m_scr=None, tilt=0.0):
        b = set(bpy.data.objects.keys())
        box("mon", c[0] - w / 2, c[0] + w / 2, c[1] - 0.012, c[1] + 0.012, c[2] - h / 2, c[2] + h / 2, M_BLACK)
        box("scr", c[0] - w / 2 + 0.006, c[0] + w / 2 - 0.006, c[1] + 0.012, c[1] + 0.014,
            c[2] - h / 2 + 0.007, c[2] + h / 2 - 0.007, m_scr or M_SCREEN, bevel=0)
        if tilt:  # tip the top toward the room (screen faces +Y)
            T = Matrix.Translation(Vector(c)) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Translation(-Vector(c))
            bpy.context.view_layer.update()
            for o in bpy.data.objects:
                if o.name not in b:
                    o.matrix_world = T @ o.matrix_world
        turn(b, Vector(c), rz)

    yb = Y(2.78)
    screen(0.54, 0.32, (cxd, yb, DZ + 0.29))
    # 4th monitor (Jarvis): 24" landscape above the centre one, tilted slightly down
    screen(0.54, 0.32, (cxd, yb, DZ + 0.66), m_scr=M_JARVIS, tilt=math.radians(-10))
    for s in (-1, 1):
        screen(0.29, 0.49, (cxd + s * 0.43, yb + 0.07, DZ + 0.48), rz=s * math.radians(30))
    cyl("pole", cxd, Y(2.86), DZ, DZ + 0.95, 0.02, M_STEEL)
    pbox("kb", cxd - 0.25, cxd + 0.1, 2.27, 2.4, DZ, DZ + 0.02, M_BLACK)

    # ---- shelf at the bed's foot (80w x 30d x 180h, black steel, LED under each board)
    b = set(bpy.data.objects.keys())
    # built facing +Y (toward the bed): x 0.08..0.88, back at Y=0.0, front at Y=0.30
    x0, x1, dep, hgt = 0.08, 0.88, 0.30, 1.8
    for xx in (x0, x1 - 0.025):
        for yy in (0.0, dep - 0.025):
            box("post", xx, xx + 0.025, yy, yy + 0.025, 0, hgt, M_STEEL, bevel=0.002)
    zs = [0.06 + i * (hgt - 0.08) / 5 for i in range(6)]
    for i, z in enumerate(zs):
        box("board", x0, x1, 0.0, dep, z, z + 0.02, M_BLACK, bevel=0.002)
        if i > 0:
            box("led", x0 + 0.05, x1 - 0.05, dep - 0.04, dep - 0.03, z - 0.008, z - 0.002, M_LED, bevel=0)
    for i, z in enumerate(zs[:-1]):
        z += 0.02
        gap = zs[i + 1] - z
        if i in (1, 3):  # books
            x = x0 + 0.04
            while x < x1 - 0.3:
                w = random.uniform(0.02, 0.045)
                box("book", x, x + w, 0.03, 0.2, z, z + random.uniform(0.6, 0.85) * gap, random.choice(BOOKS), bevel=0.002)
                x += w + 0.003
            cyl("pot", x1 - 0.15, 0.15, z, z + 0.14, 0.06, M_POT)
            for k in range(6):
                ball(x1 - 0.15 + random.uniform(-0.05, 0.05), 0.15 + random.uniform(-0.04, 0.04), z + 0.2 + random.uniform(0, 0.08), 0.045, M_LEAF)
        elif i in (2, 4):  # figures
            for k, fx in enumerate((0.2, 0.32, 0.44, 0.56)):
                m = FIGS[(k + i) % 4]
                ball(fx, 0.15, z + 0.05, 0.045, m)
                ball(fx, 0.15, z + 0.12, 0.035, M_POT)
            cyl("pot2", 0.72, 0.15, z, z + 0.12, 0.05, M_POT)
            for k in range(5):
                ball(0.72 + random.uniform(-0.04, 0.04), 0.15, z + 0.17 + random.uniform(0, 0.06), 0.04, M_LEAF)
        else:  # boxes
            box("storage", x0 + 0.05, x0 + 0.38, 0.03, 0.27, z, z + 0.25, M_BLACK, bevel=0.006)
    if variant == "door":
        # back against the window wall, front facing the door (+X); spans plan py 2.12..2.90
        turn(b, Vector((0, 0, 0)), math.radians(-90))
        bpy.context.view_layer.update()
        for n in set(bpy.data.objects.keys()) - b:
            bpy.data.objects[n].location.y += 0.88

    # ---- lights
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3
    bpy.ops.object.light_add(type="AREA", location=(1.8, 1.45, H - 0.02))
    l = bpy.context.object
    l.data.size = 0.6
    l.data.energy = 200
    l.data.color = (1.0, 0.85, 0.7)
    bpy.ops.object.light_add(type="AREA", location=(0.3, (win0 + win1) / 2, 1.45))
    l = bpy.context.object
    l.data.size = 0.8
    l.data.energy = 60
    l.rotation_euler = (0, math.radians(90), 0)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.6

    # camera: standing in the open doorway, eye height 160cm, looking at the bed-foot corner
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 16
    scene.collection.objects.link(cam)
    scene.camera = cam
    shots = [("", (3.75, Y(2.3), 1.6), (0.6, Y(2.2), 0.9))]
    if STEP_IN:  # two steps in from the door, turned toward the dev desk and shelf
        shots.append(("_stepin", (3.0, Y(1.35), 1.6), (1.2, Y(2.6), 1.0)))
    if GAME_VIEW:  # from in front of the dev desk, turned toward the gaming desk on the far wall
        shots.append(("_game", (1.75, Y(2.1), 1.7), (2.1, Y(0.1), 0.9)))
    only = os.environ.get("SHOTS")  # e.g. SHOTS=_game renders just that shot ("main" = the door shot)
    if only:
        shots = [sh for sh in shots if (sh[0] or "main") in only.split(",")]
    for tag, loc, target in shots:
        if tag == "_game":  # turn the shared chair around to face the gaming desk
            chair = {n for n in bpy.data.objects.keys() if not n.startswith("chair")}
            turn(chair, Vector((cx, cy, 0)), math.pi)
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{OUT}/door_view_{variant}{SUFFIX}{tag}.png"
        bpy.ops.render.render(write_still=True)


for v in VARIANTS:
    build(v)
