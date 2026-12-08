"""TT gearmotor + 65 mm yellow wheel, rebuilt from a proper product reference.

Reference set (saved in 3d/ref/wheel/):
  motor_tbd.jpg  - 4096 px product shot of the exact part, wheel 3/4 from the tyre
                   side (tread and gearbox moulding readable)
  t2.jpg         - face-on wheel, wheel fills the frame (rim spoke geometry)
  motor_eh.jpg   - 3/4 face view with the motor in shot

Dimensions (standard part, cross-checked against the reference proportions):
  wheel 65 mm OD x 26 mm wide, yellow rim 56 mm OD, 5 spokes, 5 open windows,
  hub boss 14 mm with a D bore, rubber sleeve 4.5 mm thick with a staggered lug tread.
  gearbox 36 x 44 x 22 mm, motor can 20 mm x 26 mm, shaft 5.4 mm with two flats,
  double shaft, total length 70 mm from the wheel centre.

  blender -b -P motor_hw.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector, Matrix

spec = importlib.util.spec_from_file_location("matlib", "/downloads/blender/matlib.py")
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--")+1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
M = {}

R_TYRE = 32.5 * MM
R_RIM = 25.8 * MM          # rim lip OD
W_WHEEL = 26.0 * MM
R_HUB = 6.2 * MM
SPOKES = 5
N_LUG = 30                 # tread lugs around the circumference

GB_L, GB_W, GB_T = 44.0 * MM, 36.0 * MM, 22.0 * MM
CAN_R, CAN_L = 10.0 * MM, 26.0 * MM
X_WHEEL_IN = W_WHEEL / 2   # +13


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700, aniso=0.0):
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
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.55
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00015
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def init():
    M["rubber"] = mk("wh_rubber", "#141416", 0.0, 0.72, 0.22, 2400)
    M["yellow"] = mk("wh_yellow", "#f4d400", 0.0, 0.34, 0.05, 1400)
    M["yellow_d"] = mk("wh_yellow_dark", "#dcbd00", 0.0, 0.40, 0.05, 1200)
    M["can"] = mk("wh_can", "#c9c9c6", 1.0, 0.26, 0.04, 1600, 0.30)
    M["cap"] = mk("wh_cap", "#17171a", 0.0, 0.45, 0.05, 900)
    M["tin"] = mk("wh_tin", "#bdbdb8", 1.0, 0.34, 0.04, 1500)
    M["shaft"] = mk("wh_shaft", "#d8d8d4", 1.0, 0.22, 0.03, 1600)
    M["white"] = mk("wh_white", "#e8e6e0", 0.0, 0.38, 0.04, 900)


def cube(name, dims, loc, rot=(0, 0, 0), bevel=0.0, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = dims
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


def ring(name, r_in, r_out, x0, x1, mat, verts=96):
    """Annulus between r_in and r_out, axis along X, from x0 to x1."""
    ob = cyl(name, r_out, x1 - x0, ((x0 + x1) / 2, 0, 0), rot=(0, math.pi / 2, 0), verts=verts, mat=mat)
    cutter = cyl(name + "_c", r_in, (x1 - x0) + 0.002, ((x0 + x1) / 2, 0, 0),
                 rot=(0, math.pi / 2, 0), verts=verts)
    cut(ob, cutter)
    return ob


def cut(target, cutter):
    md = target.modifiers.new("cut", 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def blade(name, r0, r1, w0, w1, x0, x1, mat, curve=0.20, segs=7):
    """Swept spoke blade: a curved plate from r0 to r1 in the wheel plane."""
    verts, faces = [], []
    for i in range(segs + 1):
        t = i / float(segs)
        r = r0 + (r1 - r0) * t
        w = w0 + (w1 - w0) * t
        ang = curve * (t ** 1.7)
        py, pz = r * math.sin(ang), r * math.cos(ang)
        ty, tz = math.cos(ang), -math.sin(ang)
        for x in (x0, x1):
            for sgn in (-1, 1):
                verts.append((x, py + sgn * (w / 2) * ty, pz + sgn * (w / 2) * tz))
    for i in range(segs):
        b = i * 4
        n = b + 4
        faces += [(b, b + 1, n + 1, n), (b + 2, b + 3, n + 3, n + 2),
                  (b + 1, b + 3, n + 3, n + 1), (b, b + 2, n + 2, n)]
    faces += [(0, 1, 3, 2), (segs * 4, segs * 4 + 1, segs * 4 + 3, segs * 4 + 2)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def place(ob, mtx):
    ob.matrix_world = mtx


def build_wheel():
    xf = -W_WHEEL / 2                      # outboard face
    xi = W_WHEEL / 2                       # inboard face
    # rubber sleeve: smooth carcass, then additive staggered lugs
    tyre_ob = ring("tyre", R_RIM - 0.6 * MM, R_TYRE - 1.5 * MM, xf, xi, M["rubber"], verts=128)
    R_LUG = R_TYRE - 1.5 * MM + 0.55 * MM
    pitch = 2 * math.pi / N_LUG
    for i in range(N_LUG):
        for side, dx in ((0, -6.6 * MM), (1, 6.6 * MM)):
            th = i * pitch
            base = 26.0 if side == 0 else -26.0
            tilt = (base if i % 2 == 0 else -base) * math.pi / 180.0
            lug = cube("lug%d_%d" % (i, side), (7.6 * MM, 3.9 * MM, 2.0 * MM),
                       (0, 0, 0), bevel=0.45 * MM, mat=M["rubber"])
            bpy.context.view_layer.objects.active = lug
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            mtx = (Matrix.Rotation(th, 4, 'X') @ Matrix.Translation((dx, 0, R_LUG))
                   @ Matrix.Rotation(tilt, 4, 'Z'))
            place(lug, mtx)
    for sx in (-1, 1):
        ring("shoulder%d" % sx, R_TYRE - 3.4 * MM, R_TYRE - 1.2 * MM,
             (xf if sx < 0 else xi - 3.2 * MM), (xf + 3.2 * MM if sx < 0 else xi), M["rubber"], verts=96)
    # rim: outboard lip, inboard lip, spokes, hub
    ring("lip_out", R_RIM - 5.0 * MM, R_RIM, xf, xf + 6.5 * MM, M["yellow"], verts=96)
    ring("lip_in", R_RIM - 5.0 * MM, R_RIM, xi - 6.5 * MM, xi, M["yellow"], verts=96)
    for i in range(SPOKES):
        th = i * 2 * math.pi / SPOKES
        b = blade("spoke%d" % i, R_HUB - 1.0 * MM, R_RIM - 3.6 * MM,
                  7.6 * MM, 11.5 * MM, xf + 0.6 * MM, xf + 5.2 * MM, M["yellow"], curve=0.13)
        b.rotation_euler = (th, 0, 0)
        # rib sits on the outboard face of the blade
        for o in b.children:
            pass
    ring("hub_ring", R_HUB, R_HUB + 1.6 * MM, xf + 0.2 * MM, xf + 1.6 * MM, M["yellow"], verts=64)
    # hub boss + D bore
    hub = cyl("hub", R_HUB, 12.0 * MM, (xf + 6.0 * MM, 0, 0), rot=(0, math.pi / 2, 0),
              verts=64, mat=M["yellow"], bevel=0.5 * MM)
    bore = cyl("bore", 2.8 * MM, 16 * MM, (0, 0, 0), rot=(0, math.pi / 2, 0), verts=96)
    flat = cube("flat", (16 * MM, 0.7 * MM, 5.9 * MM), (0, 0, 2.35 * MM))
    cut(hub, bore)
    cut(hub, flat)


def build_motor():
    x0 = X_WHEEL_IN + 1.0 * MM
    x1 = x0 + GB_L
    # gearbox body, chamfered along the top edge
    gb = cube("gearbox", (GB_L, GB_W, GB_T), ((x0 + x1) / 2, 0, -2.0 * MM),
              bevel=1.1 * MM, mat=M["yellow"])
    ch = cube("gb_chamfer", (GB_L + 6 * MM, GB_W + 6 * MM, 12 * MM),
              ((x0 + x1) / 2, 0, -2.0 * MM + GB_T / 2 + 5.4 * MM), rot=(0, 0, math.pi / 4))
    cut(gb, ch)
    cyl("gb_nose", GB_T / 2, 7.0 * MM, (x0 + 3.5 * MM, 0, -2.0 * MM),
        rot=(0, math.pi / 2, 0), verts=64, mat=M["yellow"])
    # output boss around the axle
    cyl("gb_boss", 11.5 * MM, 7.0 * MM, (x0 - 2.0 * MM, 0, 0), rot=(0, math.pi / 2, 0),
        verts=64, mat=M["yellow"], bevel=0.6 * MM)
    # two small holes in the side wall near the output end
    for zz in (-6.5 * MM, -11.0 * MM):
        h = cyl("gh", 1.5 * MM, GB_W + 4 * MM, (x0 + 6.0 * MM, 0, zz), rot=(math.pi / 2, 0, 0), verts=24)
        cut(gb, h)
    cube("gb_spine", (GB_L * 0.72, 9.0 * MM, 2.6 * MM),
         ((x0 + x1) / 2 - 1.0 * MM, 0, -2.0 * MM + GB_T / 2 + 0.6 * MM), bevel=0.5 * MM, mat=M["yellow"])
    for yy in (-9.0 * MM, 9.0 * MM):
        cut(gb, cyl("gh2%d" % int(yy * 1e5), 1.6 * MM, GB_T + 6 * MM,
                    (x0 + 9.0 * MM, yy, -2.0 * MM), rot=(0, 0, 0), verts=24))
    # axle with two flats, through the gearbox and out the far side
    ax = cyl("axle", 2.7 * MM, 26.0 * MM, (x0 + 6.0 * MM, 0, 0), rot=(0, math.pi / 2, 0),
             verts=48, mat=M["shaft"])
    cut(ax, cube("ax_f1", (30 * MM, 12 * MM, 1.1 * MM), (x0 + 6 * MM, 0, 2.55 * MM)))
    cut(ax, cube("ax_f2", (30 * MM, 12 * MM, 1.1 * MM), (x0 + 6 * MM, 0, -2.55 * MM)))
    # white plastic stub on the far side (double shaft)
    cyl("stub", 1.6 * MM, 9.0 * MM, (x1 + 4.5 * MM, 0, 3.0 * MM), rot=(0, math.pi / 2, 0),
        verts=32, mat=M["white"], bevel=0.3 * MM)
    # motor can + end cap + terminals
    cx0 = x1 - 2.0 * MM
    cyl("can", CAN_R, CAN_L, (cx0 + CAN_L / 2, 0, -7.0 * MM), rot=(0, math.pi / 2, 0),
        verts=64, mat=M["can"])
    cyl("cap", CAN_R + 0.2 * MM, 3.2 * MM, (cx0 + CAN_L + 1.2 * MM, 0, -7.0 * MM),
        rot=(0, math.pi / 2, 0), verts=64, mat=M["cap"], bevel=0.3 * MM)
    for yy in (-3.4 * MM, 3.4 * MM):
        cube("term%d" % int(yy * 1e5), (1.2 * MM, 1.6 * MM, 3.0 * MM),
             (cx0 + CAN_L + 2.8 * MM, yy, -7.0 * MM + 8.6 * MM), mat=M["tin"])


def build():
    build_wheel()
    build_motor()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = W
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0

    init()
    build()
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    print('BOUNDS', tuple(round(v, 4) for v in mn), tuple(round(v, 4) for v in mx))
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
    _bg.inputs[0].default_value = (0.97, 0.97, 0.96, 1.0)
    _bg.inputs[1].default_value = 1.25
    nt.links.new(_bg.outputs[0], _out.inputs[0])

    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 2.6)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.4, size * 1.2)), (size * 1.7, size * 1.1), 0.50, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.2, size * 0.5, size * 1.1)), (size * 1.3, size * 0.9), 0.32, ctr)
    ml.frame(sc, ctr, size, elev=0.45, side=-0.62, front=-0.80, dist=2.95, lens=85, fstop=16)

    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
