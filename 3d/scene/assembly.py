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
spec = importlib.util.spec_from_file_location("matlib", "/downloads/blender/matlib.py")
ml = importlib.util.module_from_spec(spec); spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--") + 1:]
OUT, W, S = a[0], int(a[1]), int(a[2])
GLB = a[3] if len(a) > 3 else None
MM = 0.001

PARAMS = dict(
    CHASSIS_Z0=15.5,          # bottom of bottom plate above ground
    AXLE_Z=32.6,              # wheel centre height = tyre radius
    MOT_Y=86.0,               # wheel centre distance from centreline
    MOT_X=-50.0,              # axle position along the car
    TOP_Z=15.5 + 4.2 + 30.0 + 4.2,        # top face of the top deck
    DECK_Z=15.5 + 4.2,        # top face of the bottom plate
    PLACE={                   # name: (x, y, rotZ deg)   z comes from the deck it sits on
        "l298n": (-8.0, 0.0, 0.0),
        "esp32": (38.0, 0.0, 0.0),
        "hcsr04": (82.0, 0.0, "stand"),
        "battery": (40.0, 0.0, 0.0),
        "buck": (-70.0, -34.0, 0.0),
        "bms": (-68.0, 34.0, 0.0),
    },
)


def group(name, objs, loc, rotz=0.0, z=0.0):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = (loc[0] * MM, loc[1] * MM, z * MM)
    if rotz == "stand":   # orig x->y, y->z, z->x: board upright, transducers face +x
        from mathutils import Quaternion
        e.rotation_mode = 'QUATERNION'
        e.rotation_quaternion = Quaternion(Vector((1, 1, 1)).normalized(), math.radians(120))
    else:
        e.rotation_euler = Euler((0, 0, math.radians(rotz)))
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
    for side, rz in (("L", 90.0), ("R", -90.0)):
        mo = al.load_part("motor_hw.py", ("build",))
        group("motor_wheel_" + side, mo, (P["MOT_X"], -P["MOT_Y"] if side == "L" else P["MOT_Y"]), rz, P["AXLE_Z"])
    for key, fn in (("l298n", "l298n_hw095.py"), ("esp32", "esp32_hw.py"), ("hcsr04", "hcsr04_hw.py"),
                    ("battery", "battery_hw.py")):
        objs = al.load_part(fn)
        mn, mx = al.bounds(objs)
        x, y, rz = P["PLACE"][key]
        z = P["DECK_Z"] if key == "battery" else P["TOP_Z"]
        if key == "hcsr04":
            z = P["TOP_Z"] + 10.0
        # centre the footprint on (x, y) in the part's own frame before placing
        c = (mn + mx) / 2
        for o in objs:
            if o.parent is None:
                o.location -= Vector((c.x, c.y, 0))
                o.location.z -= mn.z * 0 
        group(key, objs, (x, y), rz, z)
    # placeholders: cells in the holder, buck module, BMS, ball caster
    bx, by, _ = P["PLACE"]["battery"]
    for sy in (-1, 1):
        cylx("cell%d" % sy, 9.0 * MM, 65.0 * MM, (bx * MM, (by + sy * 20.0) * MM, (P["DECK_Z"] + 11.0) * MM), "#2a5fa8", 0.35)
    x, y, _ = P["PLACE"]["buck"]
    box("buck_placeholder", (43 * MM, 21 * MM, 14 * MM), (x * MM, y * MM, (P["TOP_Z"] + 7.0) * MM), "#2a4d7a")
    x, y, _ = P["PLACE"]["bms"]
    box("bms_placeholder", (50 * MM, 20 * MM, 4 * MM), (x * MM, y * MM, (P["TOP_Z"] + 2.0) * MM), "#2d4a3a")
    # nub caster
    cx = 88.0
    cylx("caster_post", 4.0 * MM, 8 * MM, (cx * MM, 0, (P["CHASSIS_Z0"] - 3.0) * MM), "#d8d8d4", 0.3, 'Z')
    bpy.ops.mesh.primitive_uv_sphere_add(radius=8.0 * MM, location=(cx * MM, 0, 8.0 * MM))
    bpy.context.object.name = "caster_ball"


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
        # merge by material (world transforms baked), then weld
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o.parent is not None:
                mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        by = {}
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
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
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.remove_doubles(threshold=2e-6)
            bpy.ops.object.mode_set(mode='OBJECT')
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
        print("MESHES_AFTER", len(objs))
        tot0 = sum(len(o.data.polygons) for o in objs)
        for o in objs:
            n = len(o.data.polygons)
            if n > 200 and float(os.environ.get('DEC', '1')) < 1.0:
                md = o.modifiers.new("dec", 'DECIMATE'); md.ratio = float(os.environ.get("DEC", "0.4"))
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
    view = os.environ.get("VIEW", "34")
    if view == "top":
        ml.frame(sc, ctr, size, elev=1.45, side=0.0, front=-0.05, dist=2.2, lens=85, fstop=16)
    else:
        ml.frame(sc, ctr, size, elev=0.5, side=-0.7, front=-0.8, dist=2.3, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
