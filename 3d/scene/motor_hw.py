"""TT gear motor (1:48) and 65 mm wheel, built from scratch at real dimensions.

Shaft axis is +Y. Dimensions in millimetres:
  gearbox 36 across x 46 long x 18 thick, motor can D20 x 24 behind it,
  mounting lugs to 41.5 overall with 2 x D3 holes, output shaft D5.4 with two
  flats 3.7 mm apart, 10 mm long. Wheel D65 x 26, yellow 5-spoke rim, black tyre.

Reference: /downloads/parts/src/redbot.jpg (the kit photo, no clean product shot).
  blender -b -P motor_hw.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector

spec = importlib.util.spec_from_file_location("matlib", "/downloads/blender/matlib.py")
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--")+1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
M = {}


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700, aniso=0.0, var=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if metallic > 0.5:
        b.inputs["Anisotropic"].default_value = aniso or 0.35
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 9.0
    n.inputs["Roughness"].default_value = 0.6
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00015
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if var:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = scale * 0.12
        n2.inputs["Detail"].default_value = 4.0
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.inputs["To Min"].default_value = max(0.02, rough - var)
        rng.inputs["To Max"].default_value = rough + var
        nt.links.new(n2.outputs["Fac"], rng.inputs["Value"])
        nt.links.new(rng.outputs["Result"], b.inputs["Roughness"])
    return m


def init():
    M["yellow"] = mk("gear_yellow", "#e8b520", 0.0, 0.34, 0.05, 900, var=0.06)
    M["yellow2"] = mk("wheel_yellow", "#f0c62a", 0.0, 0.28, 0.04, 800, var=0.05)
    M["can"] = mk("motor_can", "#b8b9bb", 1.0, 0.28, 0.04, 1400, var=0.06)
    M["white"] = mk("shaft_white", "#e6e4dc", 0.0, 0.38, 0.03, 900)
    M["rubber"] = mk("tyre_rubber", "#1a1a1c", 0.0, 0.72, 0.14, 900, var=0.05)
    M["steel"] = mk("steel", "#9d9d9a", 1.0, 0.30, 0.03, 1200, var=0.06)
    M["hole"] = mk("hole_dark", "#0a0a0b", 0.0, 0.80, 0.0, 900)


def cube(name, dims, loc, rot=(0, 0, 0), bevel=0.0, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (dims[0], dims[1], dims[2])
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = 2
    if mat:
        ob.data.materials.append(mat)
    return ob


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=64, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object
    ob.name = name
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = 2
    if mat:
        ob.data.materials.append(mat)
    return ob


def cut(target, cutter):
    md = target.modifiers.new("cut", 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def build():
    init()
    # ---------------- gearbox: 36 across (X) x 46 long (Y) x 18 thick (Z)
    box = cube("gearbox", (36 * MM, 46 * MM, 18 * MM), (0, -23 * MM, 0), bevel=1.6 * MM, mat=M["yellow"])
    # rounded front where the shaft exits
    boss = cyl("boss", 8.0 * MM, 3.0 * MM, (8 * MM, 0.5 * MM, 0), rot=(math.radians(90), 0, 0),
               verts=64, mat=M["yellow"], bevel=0.4 * MM)
    # ---------------- motor can behind the gearbox: D20 x 24
    can = cyl("can", 10.0 * MM, 24.0 * MM, (8 * MM, -58 * MM, 0), rot=(math.radians(90), 0, 0),
              verts=64, mat=M["can"])
    cap = cyl("can_cap", 10.2 * MM, 1.2 * MM, (8 * MM, -70 * MM, 0), rot=(math.radians(90), 0, 0),
              verts=64, mat=M["can"], bevel=0.4 * MM)
    # terminals at the back of the can
    for i, x in enumerate((4.0, 12.0)):
        cube("term%d" % i, (1.6 * MM, 3.0 * MM, 4.0 * MM), (x * MM, -71.5 * MM, 0), mat=M["steel"])
    # ---------------- mounting lugs: overall 41.5 across, 2 x D3 holes
    for sx in (-1, 1):
        lug = cube("lug%d" % (sx > 0), (6.0 * MM, 12.0 * MM, 8.0 * MM),
                   (sx * 17.75 * MM, -38 * MM, 0), bevel=0.8 * MM, mat=M["yellow"])
        h = cyl("lughole%d" % (sx > 0), 1.5 * MM, 12.0 * MM, (sx * 19.0 * MM, -38 * MM, 0),
                rot=(math.radians(90), 0, 0), verts=32, mat=M["hole"])
        cut(lug, h)
    # ---------------- output shaft: D5.4, two flats 3.7 apart, 10 mm long
    shaft = cyl("shaft", 2.7 * MM, 10.0 * MM, (8 * MM, 7.0 * MM, 0), rot=(math.radians(90), 0, 0),
                verts=64, mat=M["white"])
    for sz in (-1, 1):
        f = cube("flat%d" % (sz > 0), (8.0 * MM, 12.0 * MM, 2.0 * MM),
                 (8 * MM, 7.0 * MM, sz * (1.85 + 1.0) * MM), mat=M["white"])
        cut(shaft, f)
    # rear stub shaft (double-shaft version)
    cyl("shaft_rear", 2.7 * MM, 6.0 * MM, (8 * MM, -73.0 * MM, 0), rot=(math.radians(90), 0, 0),
        verts=64, mat=M["white"])
    # ---------------- wheel: D65 x 26, yellow 5-spoke rim, black tyre
    WY = 18 * MM          # wheel centre y: hub bottoms on the shaft
    # tyre: outer D65, inner D57
    tyre = cyl("tyre", 32.5 * MM, 26.0 * MM, (8 * MM, WY, 0), rot=(math.radians(90), 0, 0),
               verts=96, mat=M["rubber"], bevel=1.2 * MM)
    bore = cyl("tyre_bore", 28.5 * MM, 30.0 * MM, (8 * MM, WY, 0), rot=(math.radians(90), 0, 0),
               verts=96, mat=None)
    cut(tyre, bore)
    # tread blocks around the tyre
    for i in range(24):
        ang = 2 * math.pi * i / 24
        x = 8 * MM + 31.6 * MM * math.cos(ang)
        z = 31.6 * MM * math.sin(ang)
        b = cube("tread%d" % i, (2.9 * MM, 21 * MM, 3.0 * MM), (x, WY, z),
                 rot=(0, -ang, 0), bevel=0.4 * MM, mat=M["rubber"])
    # rim: disc D57 with 5 curved spokes
    rim = cyl("rim", 28.5 * MM, 22.0 * MM, (8 * MM, WY, 0), rot=(math.radians(90), 0, 0),
              verts=96, mat=M["yellow2"], bevel=1.0 * MM)
    # dished centre: shallow recess so the hub sits below the spoke face
    dish = cyl("dish", 15.5 * MM, 3.0 * MM, (8 * MM, WY + 11.0 * MM, 0), rot=(math.radians(90), 0, 0),
               verts=64, mat=None)
    cut(rim, dish)
    # windows between the spokes: 5 rounded cutters on a 34 mm circle
    for i in range(5):
        ang = 2 * math.pi * i / 5 + 0.3
        cx = 8 * MM + 18.0 * MM * math.cos(ang)
        cz = 18.0 * MM * math.sin(ang)
        # teardrop window: round at the hub end, tapering outward
        # curved slot: three overlapping bores along an arc, not a round hole
        for j in (-1, 0, 1):
            aj = ang + j * 0.235
            cxj = 8 * MM + 18.0 * MM * math.cos(aj)
            czj = 18.0 * MM * math.sin(aj)
            w = cyl("win%d_%d" % (i, j), 6.0 * MM, 30.0 * MM, (cxj, WY, czj),
                    rot=(math.radians(90), 0, 0), verts=40, mat=None)
            cut(rim, w)

    # gearbox detail: side ribs and four case screws
    for sz in (-1, 1):
        for i in range(3):
            cube("rib%d_%d" % (sz > 0, i), (1.6 * MM, 8.0 * MM, 0.8 * MM),
                 (-17.2 * MM * sz, -12 * MM - i * 11 * MM, 0), bevel=0.2 * MM, mat=M["yellow"])
        cyl("gscrew%d" % (sz > 0), 1.6 * MM, 1.2 * MM, (-18.4 * MM * sz, -8 * MM, 5 * MM),
            rot=(0, math.radians(90), 0), verts=24, mat=M["steel"])
    # shaft collar visible between the boss and the wheel
    cyl("collar", 3.4 * MM, 6.0 * MM, (8 * MM, 7.5 * MM, 0), rot=(math.radians(90), 0, 0),
        verts=48, mat=M["white"])

    # hub and centre screw
    hub = cyl("hub", 8.0 * MM, 26.5 * MM, (8 * MM, WY, 0), rot=(math.radians(90), 0, 0),
              verts=64, mat=M["yellow2"], bevel=0.6 * MM)
    scr = cyl("screw", 3.0 * MM, 27.5 * MM, (8 * MM, WY, 0), rot=(math.radians(90), 0, 0),
              verts=32, mat=M["steel"])
    cyl("screw_head", 2.6 * MM, 1.2 * MM, (8 * MM, WY + 13.6 * MM, 0), rot=(math.radians(90), 0, 0),
        verts=32, mat=M["steel"])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = W
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -0.55

    build()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)

    ml.setup_world(sc, 0.60)
    w = sc.world
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD':
            nt.nodes.remove(n)
    _out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    _bg = nt.nodes.new("ShaderNodeBackground")
    _bg.inputs[0].default_value = (0.93, 0.93, 0.91, 1.0)
    _bg.inputs[1].default_value = 0.75
    nt.links.new(_bg.outputs[0], _out.inputs[0])

    # light sweep floor so the part sits on something
    bpy.ops.mesh.primitive_plane_add(size=size * 14, location=(ctr[0], ctr[1], mn[2] - 0.0004))
    _g = bpy.context.object
    _g.name = "floor"
    _gm = bpy.data.materials.new("floor_white")
    _gm.use_nodes = True
    _gb = _gm.node_tree.nodes["Principled BSDF"]
    _gb.inputs["Base Color"].default_value = (0.80, 0.80, 0.78, 1.0)
    _gb.inputs["Roughness"].default_value = 0.55
    _g.data.materials.append(_gm)

    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 3.0)), (size * 2.2, size * 2.2), 1.10, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.6, size * 1.4)), (size * 1.8, size * 1.2), 0.45, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.4, size * 0.6, size * 1.2)), (size * 1.4, size * 1.0), 0.30, ctr)
    ml.frame(sc, ctr, size, elev=0.30, side=0.90, front=-0.55, dist=2.55, lens=85, fstop=16)

    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
