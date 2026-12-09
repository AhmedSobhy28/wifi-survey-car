"""Assembled car. Each part's own script builds it (build() only, never its main()); placement is
driven by the PARAMS dict below so a part can be swapped or moved without re-rigging.

  blender -b -P assembly.py -- <out.png> <width> <samples> [glb_path]
Frame: x forward (caster end), y left, z up, mm*0.001, ground at z=0.
Status: first assembly. Chassis is the known-weak plate/strut version (see 3d/ref/chassis/README.md).
Buck module, BMS and cells are PLACEHOLDER boxes/cylinders (no modelled reference yet).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import assembly_lib as al
import importlib.util
# the shared look lives beside these scripts so a fresh clone can build without
# anything outside the repo; the old absolute path is only a fallback
import os as _os
_ml = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "matlib.py")
if not _os.path.exists(_ml):
    _ml = "/downloads/blender/matlib.py"
spec = importlib.util.spec_from_file_location("matlib", _ml)
ml = importlib.util.module_from_spec(spec); spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--") + 1:]
OUT, W, S = a[0], int(a[1]), int(a[2])
GLB = a[3] if len(a) > 3 else None
MM = 0.001

PARAMS = dict(
    CHASSIS_Z0=15.5,          # bottom of bottom plate above ground
    AXLE_Z=32.6,              # wheel centre height = tyre radius
    MOT_Y=81.0,               # wheel centre distance from centreline
    MOT_X=-50.0,              # axle position along the car
    TOP_Z=15.5 + 3.0 + 30.0 + 3.0,        # top face of the top deck
    DECK_Z=15.5 + 3.0,        # top face of the bottom plate
    PLACE={                   # name: (x, y, rotZ deg)   z comes from the deck it sits on
        "board": (-20.0, 0.0, 0.0),
        "esp32": (30.0, 0.0, 0.0),
        "hcsr04": (50.0, 0.0, "stand"),
        "battery_holder": (40.0, 0.0, 0.0),
        "buck": (-45.0, 40.0, 0.0),
        "bms": (-45.0, -40.0, 0.0),
        "mpu6050": (6.0, -58.0, 0.0),
        "switch": (-62.0, 0.0, 0.0),
        "jumpers": (2.0, -30.0, -6.0),
    },
)


ROOT = None


def group(name, objs, loc, rotz=0.0, z=0.0, rotx=0.0):
    global ROOT
    if ROOT is None:
        ROOT = bpy.data.objects.new("root", None)
        bpy.context.scene.collection.objects.link(ROOT)
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = ROOT
    e.location = (loc[0] * MM, loc[1] * MM, z * MM)
    if rotz == "stand":   # orig x->y, y->z, z->x: board upright, transducers face +x
        from mathutils import Quaternion
        e.rotation_mode = 'QUATERNION'
        e.rotation_quaternion = Quaternion(Vector((1, 1, 1)).normalized(), math.radians(120))
    else:
        e.rotation_euler = Euler((math.radians(rotx), 0, math.radians(rotz)))
    for o in objs:
        if o.parent is None:
            o.parent = e
    return e


def box(name, dims, loc, color, rough=0.5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = dims
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(color), 1); b.inputs["Roughness"].default_value = rough
    o.data.materials.append(m)
    return o


def cylx(name, r, d, loc, color, rough=0.4, axis='X'):
    rot = (0, math.pi / 2, 0) if axis == 'X' else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=48)
    o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(color), 1); b.inputs["Roughness"].default_value = rough
    o.data.materials.append(m)
    return o


def build_all():
    P = PARAMS
    ch = al.load_part("chassis_hw.py")
    group("chassis", ch, (0, 0), 0, P["CHASSIS_Z0"])
    # motors + wheels (the part script builds a pair-in-one: wheel at x=0, motor out along +x)
    for side, rz in (("l", 90.0), ("r", -90.0)):
        loc = (P["MOT_X"], -P["MOT_Y"] if side == "l" else P["MOT_Y"])
        wh = al.load_part("motor_hw.py", ("build_wheel",))
        group("wheel_" + side, wh, loc, rz, P["AXLE_Z"])
        mo = al.load_part("motor_hw.py", ("build_motor",))
        # the can sits perpendicular to the axle, so the right motor is the same part
        # turned 180 deg about its own axle to keep both cans pointing forward
        rx = 180.0 if side == "r" else 0.0
        disc = [o for o in mo if o.name.startswith("encoder_")]
        sens = [o for o in mo if o.name.startswith("enc_")]
        body = [o for o in mo if o not in disc and o not in sens]
        group("motor_" + side, body, loc, rz, P["AXLE_Z"], rotx=rx)
        group("encoder_disc_" + side, disc, loc, rz, P["AXLE_Z"], rotx=rx)
        # the board is level and sits on the axle line, so the 180 deg body flip on the
        # right leaves both sensors at exactly the same height
        srx = rx
        group("encoder_sensor_" + side, sens, loc, rz, P["AXLE_Z"], rotx=srx)
    placed = {}
    for key, fn in (("board", "l298n_hw095.py"), ("esp32", "esp32_hw.py"), ("hcsr04", "hcsr04_hw.py"),
                    ("battery_holder", "battery_hw.py"), ("mpu6050", "mpu6050_hw.py"), ("switch", "switch_hw.py"),
                    ("jumpers", "jumper_hw.py")):
        objs = al.load_part(fn)
        mn, mx = al.bounds(objs)
        x, y, rz = P["PLACE"][key]
        z = P["DECK_Z"] if key == "battery_holder" else P["TOP_Z"]
        if key == "hcsr04":
            z = P["TOP_Z"] + 10.0
        # centre the footprint on (x, y) in the part's own frame before placing
        c = (mn + mx) / 2
        for o in objs:
            if o.parent is None:
                o.location -= Vector((c.x, c.y, 0))
                o.location.z -= mn.z * 0 
        group(key, objs, (x, y), rz, z)
        placed[key] = objs
    # cells in the holder (2S pack): wrapped cylinders, positive end proud, in series
    bx, by, _ = P["PLACE"]["battery_holder"]
    cells = []
    for sy in (-1, 1):
        cy = (by + sy * 20.0) * MM
        cz = (P["DECK_Z"] + 11.0) * MM
        cells.append(cylx("cell_body", 9.0 * MM, 65.0 * MM, (bx * MM, cy, cz), "#1f5fae", 0.35))
        cells.append(cylx("cell_pos", 3.5 * MM, 2.0 * MM, ((bx + 33.5) * MM, cy, cz), "#c9c9c4", 0.25))
        cells.append(cylx("cell_neg", 8.6 * MM, 1.0 * MM, ((bx - 32.8) * MM, cy, cz), "#9a9a96", 0.3))
        cells.append(cylx("cell_band", 9.1 * MM, 5.0 * MM, ((bx + 20) * MM, cy, cz), "#e8e8e4", 0.4))
    group("cells", cells, (0, 0), 0, 0)
    # buck module (fixed 5V, USB-out board style): PCB + coil + two caps + USB-A shell
    x, y, _ = P["PLACE"]["buck"]
    z0 = P["TOP_Z"]
    bk = [box("buck_pcb", (43 * MM, 21 * MM, 1.6 * MM), (0, 0, (z0 + 0.8) * MM), "#1b4f9c", 0.5),
          box("buck_coil", (10 * MM, 10 * MM, 7 * MM), (-8 * MM, 0, (z0 + 5.1) * MM), "#1a1a1a", 0.6),
          cylx("buck_cap1", 3.2 * MM, 8 * MM, (8 * MM, 5 * MM, (z0 + 5.6) * MM), "#1d1d22", 0.4, 'Z'),
          cylx("buck_cap2", 3.2 * MM, 8 * MM, (8 * MM, -5 * MM, (z0 + 5.6) * MM), "#1d1d22", 0.4, 'Z'),
          box("buck_usb", (14 * MM, 13 * MM, 6 * MM), (17 * MM, 0, (z0 + 4.6) * MM), "#c8c8c4", 0.3)]
    group("buck", bk, (x, y), 0, 0)
    placed["buck"] = bk
    # 2S BMS: PCB + two MOSFETs + IC + nickel strips
    x, y, _ = P["PLACE"]["bms"]
    # sunk 0.15 mm into the deck: sitting exactly on the face left a hairline that read as
    # a gap, and coincident faces fought in the shadow pass
    zb = z0 - 0.15
    bm = [box("bms_pcb", (50 * MM, 20 * MM, 1.6 * MM), (0, 0, (zb + 0.8) * MM), "#0a3f26", 0.55),
          box("bms_ic", (5 * MM, 4 * MM, 1.4 * MM), (-8 * MM, 3 * MM, (zb + 2.3) * MM), "#141414", 0.5),
          box("bms_fet1", (6 * MM, 5 * MM, 2 * MM), (6 * MM, 4 * MM, (zb + 2.6) * MM), "#141414", 0.5),
          box("bms_fet2", (6 * MM, 5 * MM, 2 * MM), (14 * MM, 4 * MM, (zb + 2.6) * MM), "#141414", 0.5),
          # nickel tab: a thin metal strip off the end of the board. It used to be a pale
          # patch lying on the face, which read as a white blob or a missing texture
          box("bms_strip", (5 * MM, 5 * MM, 0.4 * MM), (-26.5 * MM, -6 * MM, (zb + 1.9) * MM), "#8f8f88", 0.35),
          box("bms_pad1", (3 * MM, 3 * MM, 0.25 * MM), (2 * MM, -6 * MM, (zb + 1.7) * MM), "#9a9a94", 0.4),
          box("bms_pad2", (3 * MM, 3 * MM, 0.25 * MM), (2 * MM, 2 * MM, (zb + 1.7) * MM), "#9a9a94", 0.4),
          box("bms_conn", (5 * MM, 9 * MM, 3 * MM), (21 * MM, -3 * MM, (zb + 2.3) * MM), "#1a1a1c", 0.45)]
    for o in bm:                      # the tab and the pads are metal, not plastic
        if o.name.startswith(("bms_strip", "bms_pad")):
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    group("bms", bm, (x, y), 0, 0)
    placed["bms"] = bm
    # snap-on mounts: black acrylic clips that rise from the top deck and hook over the
    # board edges (the RedBot G mainboard mount idea, in the same black as the plates).
    # Clips are placed from each board's real footprint, so moving a board moves its clips.
    MOUNT = "#111114"
    mm = bpy.data.materials.new("mount_acrylic")
    mm.use_nodes = True
    _mb = mm.node_tree.nodes["Principled BSDF"]
    _mb.inputs["Base Color"].default_value = (*ml.srgb(MOUNT), 1)
    _mb.inputs["Roughness"].default_value = 0.58   # matte plastic: 0.42 blew a grey highlight on every clip

    def rect_of(objs):
        mn, mx = al.bounds(objs)
        return (mn.x / MM, mx.x / MM, mn.y / MM, mx.y / MM)

    def clips(tag, rect, z0, ztop, along="x"):
        x0, x1, y0, y1 = rect
        out = []
        h = (ztop - z0) + 5.5
        if along == "x":
            for s_, yy in (("a", y0), ("b", y1)):
                sgn = 1.0 if yy == y1 else -1.0
                cx = (x0 + x1) / 2
                out.append(box("mount_%s_%s_p" % (tag, s_), (9 * MM, 2.0 * MM, h * MM),
                               (cx * MM, (yy + sgn * 1.0) * MM, (z0 + h / 2) * MM), MOUNT, 0.42))
                out.append(box("mount_%s_%s_l" % (tag, s_), (9 * MM, 3.6 * MM, 2.0 * MM),
                               (cx * MM, (yy - sgn * 1.8) * MM, (z0 + h - 2.0) * MM), MOUNT, 0.42))
                out.append(box("mount_%s_%s_f" % (tag, s_), (11 * MM, 6 * MM, 1.8 * MM),
                               (cx * MM, (yy + sgn * 1.2) * MM, (z0 + 0.9) * MM), MOUNT, 0.42))
        else:
            for s_, xx in (("a", x0), ("b", x1)):
                sgn = 1.0 if xx == x1 else -1.0
                cy = (y0 + y1) / 2
                out.append(box("mount_%s_%s_p" % (tag, s_), (2.0 * MM, 9 * MM, h * MM),
                               ((xx + sgn * 1.0) * MM, cy * MM, (z0 + h / 2) * MM), MOUNT, 0.42))
                out.append(box("mount_%s_%s_l" % (tag, s_), (3.6 * MM, 9 * MM, 2.0 * MM),
                               ((xx - sgn * 1.8) * MM, cy * MM, (z0 + h - 2.0) * MM), MOUNT, 0.42))
                out.append(box("mount_%s_%s_f" % (tag, s_), (6 * MM, 11 * MM, 1.8 * MM),
                               ((xx + sgn * 1.2) * MM, cy * MM, (z0 + 0.9) * MM), MOUNT, 0.42))
        return out

    mt = []
    for tag, along in (("board", "x"), ("esp32", "x"), ("buck", "y"), ("bms", "y")):
        if tag in placed:
            mt += clips(tag, rect_of(placed[tag]), P["TOP_Z"], P["TOP_Z"] + 1.6, along)
    # HC-SR04 two-part bracket: a cheek each side of the module, screwed through the
    # module's own mounting holes, so it reads as clipped to the front rather than loose.
    if "hcsr04" in placed:
        hx0, hx1, hy0, hy1 = rect_of(placed["hcsr04"])
        for s_ in (-1, 1):
            yy = (hy1 + 1.5) * s_ if s_ > 0 else (hy0 - 1.5)
            sgn = 1.0 if s_ > 0 else -1.0
            mt.append(box("bracket_%d_p" % (s_ + 2), (2.2 * MM, 2.4 * MM, 13 * MM),
                          ((hx0 + 3.0) * MM, yy * MM, (P["TOP_Z"] + 6.5) * MM), MOUNT, 0.42))
            mt.append(box("bracket_%d_a" % (s_ + 2), (12 * MM, 2.4 * MM, 2.4 * MM),
                          ((hx0 + 7.0) * MM, yy * MM, (P["TOP_Z"] + 11.5) * MM), MOUNT, 0.42))
            mt.append(box("bracket_%d_f" % (s_ + 2), (14 * MM, 9 * MM, 2.0 * MM),
                          ((hx0 + 5.0) * MM, (yy + sgn * 1.5) * MM, (P["TOP_Z"] + 1.0) * MM), MOUNT, 0.42))
            mt.append(box("bracket_%d_t" % (s_ + 2), (2.0 * MM, 4.0 * MM, 6 * MM),
                          ((hx0 + 0.6) * MM, (yy - sgn * 2.0) * MM, (P["TOP_Z"] + 11.0) * MM), MOUNT, 0.42))
            mt.append(cylx("bracket_%d_screw" % (s_ + 2), 2.55 * MM, 1.0 * MM,
                           ((hx0 + 7.0) * MM, yy * MM, (P["TOP_Z"] + 12.9) * MM), "#8a8a86", 0.50, 'Z'))
    for o in mt:
        o.data.materials.clear()
        o.data.materials.append(mm)
    # --- M3 screws: a head and a slot in every mount foot, so the clips read as fastened
    def screw(x, y, z, tag):
        out = [cylx("screw_%s" % tag, 2.15 * MM, 0.9 * MM, (x * MM, y * MM, z * MM), "#5e5e5a", 0.62, 'Z')]
        out.append(box("screwslot_%s" % tag, (2.6 * MM, 0.5 * MM, 0.26 * MM),
                       (x * MM, y * MM, (z + 0.47) * MM), "#1d1d1c", 0.65))
        return out
    # Mount-foot screws are OFF. Two rounds (5.5 mm bright steel, then 4.3 mm dark steel)
    # both read as pale chips at hero distance rather than as fasteners, so the clips go
    # back to being plain and the only visible hardware is through the HC-SR04 bracket.
    # Main's call, and mine: a chip that reads as an error is worse than no screw.
    if os.environ.get("MOUNT_SCREWS"):
        n = 0
        for o in list(mt):
            if o.name.endswith("_f"):
                n += 1
                mt += screw(o.location.x / MM, o.location.y / MM, o.location.z / MM + 1.4, "m%d" % n)
    group("mounts", mt, (0, 0), 0, 0)
    # The switch bezel is the same black plastic as the deck plate. Give it the deck's
    # own material so the two cannot drift apart in the page's lighting: a probe render
    # showed the switch's separate black material catching the overhead card and reading
    # grey next to the plate.
    deck_mat = None
    for o in ch:
        for m in o.data.materials:
            if m and m.name.startswith("ch_acryl"):
                deck_mat = m
                break
        if deck_mat:
            break
    if deck_mat is not None:
        for o in placed.get("switch", []):
            if o.data.materials and o.data.materials[0] and \
                    o.data.materials[0].name.split(".")[0] in ("sw_bezel", "sw_rocker", "sw_body"):
                o.data.materials.clear()
                o.data.materials.append(deck_mat)
    # nub caster (placeholder: ball on post)
    cx = 70.0
    cp = [cylx("caster_post", 4.0 * MM, 8 * MM, (0, 0, (P["CHASSIS_Z0"] - 3.0) * MM), "#d8d8d4", 0.3, 'Z')]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=8.0 * MM, location=(0, 0, 8.0 * MM))
    bl = bpy.context.object; bl.name = "caster_ball"; cp.append(bl)
    group("caster", cp, (cx, 0), 0, 0)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = S; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.render.resolution_x = W; sc.render.resolution_y = int(W * 0.8)
    sc.view_settings.view_transform = 'Standard'
    build_all()
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = al.bounds(objs)
    print('BOUNDS_MM', [round(v * 1000) for v in mn], [round(v * 1000) for v in mx])
    if GLB:
        import bmesh
        DECR = {"wheel_l": 1.0, "wheel_r": 1.0, "mpu6050": 0.35, "switch": 0.45, "board": 0.10, "chassis": 0.12, "mounts": 0.15, "battery_holder": 0.20, "hcsr04": 0.25, "esp32": 0.25, "jumpers": 0.55, "motor_l": 0.40, "motor_r": 0.40}
        tot0 = sum(len(o.data.polygons) for o in objs)
        for e in [o for o in bpy.data.objects if o.type == 'EMPTY']:
            kids = [o for o in e.children if o.type == 'MESH']
            by = {}
            for o in kids:
                bpy.context.view_layer.objects.active = o
                for md in list(o.modifiers):
                    try:
                        bpy.ops.object.modifier_apply(modifier=md.name)
                    except Exception:
                        pass
                if len(o.material_slots) == 1 and o.material_slots[0].material:
                    by.setdefault(o.material_slots[0].material.name, []).append(o)
            for mname, lst in by.items():
                if len(lst) < 2:
                    continue
                bpy.ops.object.select_all(action='DESELECT')
                for o in lst:
                    o.select_set(True)
                bpy.context.view_layer.objects.active = lst[0]
                bpy.ops.object.join()
            ratio = float(os.environ.get("DEC", "1")) if "DEC" in os.environ else 1.0
            ratio = DECR.get(e.name, 0.3) if ratio < 1.0 else 1.0
            for o in [o for o in e.children if o.type == 'MESH']:
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
                bpy.ops.mesh.remove_doubles(threshold=2e-6)
                bpy.ops.object.mode_set(mode='OBJECT')
                if ratio < 1.0 and len(o.data.polygons) > 200:
                    md = o.modifiers.new("dec", 'DECIMATE'); md.ratio = ratio
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
        print("MESHES_AFTER", len(objs))
        print("POLYS_BEFORE", tot0)
        bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_apply=True, export_draco_mesh_compression_enable=bool(os.environ.get('DRACO')))
        print("GLB", GLB, os.path.getsize(GLB))
        bpy.context.view_layer.update()
    if OUT == "none":
        return
    ctr = (mn + mx) / 2; size = max(mx - mn)
    ml.setup_world(sc, 1.25)
    ml.card(sc, "top", ctr + Vector((0, 0, size * 2.4)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0, -size * 2.4, size * 1.0)), (size * 1.7, size * 1.0), 0.50, ctr)
    ml.card(sc, "side", ctr + Vector((size * 2.2, size * 0.5, size * 1.0)), (size * 1.3, size * 0.9), 0.32, ctr)
    # optional focus/size override so a close-up can be framed without editing the file
    fo = os.environ.get("FOCUS")
    if fo:
        ctr = Vector([float(v) * MM for v in fo.split(",")])
    if os.environ.get("SIZE"):
        size = float(os.environ["SIZE"]) * MM
    ev = lambda k, d: float(os.environ.get(k, d))
    view = os.environ.get("VIEW", "34")
    if view == "top":
        ml.frame(sc, ctr, size, elev=1.45, side=0.0, front=-0.05, dist=2.2, lens=85, fstop=16)
    else:
        # 85 mm and stepped back until the whole car fits: the near wheel used to crop
        ml.frame(sc, ctr, size, elev=ev("HERO_ELEV", 0.5), side=ev("HERO_SIDE", -0.7),
                 front=ev("HERO_FRONT", -0.8), dist=ev("HERO_DIST", 3.2),
                 lens=ev("HERO_LENS", 85), fstop=16)
    # a full-settings render runs longer than one command here, so it can be split into
    # border tiles: TILE="x0,y0,x1,y1" in 0..1 image coordinates, stitched afterwards
    tile = os.environ.get("TILE")
    if tile:
        x0, y0, x1, y1 = [float(v) for v in tile.split(",")]
        sc.render.use_border = True
        sc.render.use_crop_to_border = False
        sc.render.border_min_x, sc.render.border_min_y = x0, y0
        sc.render.border_max_x, sc.render.border_max_y = x1, y1
        sc.render.border_min_x = x0
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
