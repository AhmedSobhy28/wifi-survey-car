"""4-cell 18650 holder, built from scratch at real dimensions.

  Outer case 78 x 77.5 x 21.8 mm, 1.2 mm ABS walls, 2.2 mm floor, four bays at
  19.4 mm pitch (18.0 mm cavities) with divider ribs, flat + contact plate at -X,
  coil spring at +X, "18650 / 3.7V / x4" moulded text on the floor.
  Case lies in XY, open face up, cell axis along X.

Reference: /downloads/parts/src/batbox.jpg (CC0).
  blender -b -P battery_hw.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector

# the shared look lives beside these scripts so a fresh clone can build without
# anything outside the repo; the old absolute path is only a fallback
import os as _os
_ml = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "matlib.py")
if not _os.path.exists(_ml):
    _ml = "/downloads/blender/matlib.py"
spec = importlib.util.spec_from_file_location("matlib", _ml)
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--")+1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
M = {}

LX, LY, LZ = 78.0 * MM, 77.5 * MM, 21.8 * MM
WALL, FLOOR = 1.2 * MM, 2.2 * MM
PITCH = 19.4 * MM
RBAY = 9.0 * MM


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
    n.inputs["Roughness"].default_value = 0.55
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0002
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def init():
    M["abs"] = mk("bat_abs", "#131316", 0.0, 0.44, 0.05, 640, var=0.10)
    M["tin"] = mk("bat_tin", "#b9b9b4", 1.0, 0.32, 0.04, 1400)
    M["spring"] = mk("bat_spring", "#cfcfca", 1.0, 0.26, 0.03, 1600)
    M["ink"] = mk("bat_ink", "#6e6e6a", 0.0, 0.55, 0.02, 900)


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


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=48, mat=None, bevel=0.0):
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


def coil(name, x0, x1, r, wire, turns, yz, mat):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = wire
    cu.bevel_resolution = 3
    cu.resolution_u = 10
    sp = cu.splines.new('POLY')
    n = int(turns * 16) + 1
    sp.points.add(n - 1)
    for i in range(n):
        t = i / (n - 1.0)
        ang = t * turns * 2 * math.pi
        sp.points[i].co = (x0 + (x1 - x0) * t, yz[0] + r * math.cos(ang), yz[1] + r * math.sin(ang), 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def build():
    case = cube("case", (LX, LY, LZ), (0, 0, LZ / 2), bevel=0.7 * MM, mat=M["abs"])
    cut(case, cube("cav", (LX - 2 * WALL, LY - 2 * WALL, LZ), (0, 0, FLOOR + LZ / 2 + 0.0005)))
    ys = [(-1.5 + i) * PITCH for i in range(4)]
    for i, y in enumerate(ys):
        cut(case, cyl("bay%d" % i, RBAY, LX - 2 * WALL + 0.002, (0, y, FLOOR + RBAY),
                      rot=(0, math.pi / 2, 0), verts=56))
    for i, y in enumerate(ys):
        cut(case, cube("pk%d" % i, (1.3 * MM, 16.4 * MM, 16.4 * MM),
                       (-LX / 2 + WALL + 0.65 * MM, y, FLOOR + RBAY)))
        cut(case, cube("pk2%d" % i, (1.3 * MM, 16.4 * MM, 16.4 * MM),
                       (LX / 2 - WALL - 0.65 * MM, y, FLOOR + RBAY)))
    for i, y in enumerate(ys):
        cube("plus%d" % i, (0.45 * MM, 13.2 * MM, 13.2 * MM),
             (-LX / 2 + WALL + 0.55 * MM, y, FLOOR + RBAY), bevel=0.2 * MM, mat=M["tin"])
        cyl("nip%d" % i, 2.1 * MM, 1.0 * MM, (-LX / 2 + WALL + 1.25 * MM, y, FLOOR + RBAY),
            rot=(0, math.pi / 2, 0), verts=32, mat=M["tin"])
        coil("spr%d" % i, LX / 2 - WALL - 1.2 * MM, LX / 2 - WALL - 7.4 * MM,
             5.2 * MM, 0.38 * MM, 6.0, (y, FLOOR + RBAY), M["spring"])
        cyl("sprb%d" % i, 5.6 * MM, 0.9 * MM, (LX / 2 - WALL - 0.85 * MM, y, FLOOR + RBAY),
            rot=(0, math.pi / 2, 0), verts=32, mat=M["tin"])
    for body, size, y in (("18650", 4.6 * MM, -0.030), ("3.7V", 4.6 * MM, -0.010),
                          ("x4", 4.0 * MM, 0.008)):
        cu = bpy.data.curves.new("t", 'FONT')
        cu.body = body
        cu.size = size
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        ob = bpy.data.objects.new("t_" + body, cu)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (-0.030, y, FLOOR + 0.0002)
        ob.data.materials.append(M["ink"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            cube("tab%d%d" % (sx, sy), (7.0 * MM, 5.0 * MM, 2.4 * MM),
                 (sx * (LX / 2 - 6.0 * MM), sy * (LY / 2 + 1.4 * MM), LZ * 0.30),
                 bevel=0.5 * MM, mat=M["abs"])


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
    init()
    build()
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type in ('MESH', 'CURVE')]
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
    _bg.inputs[0].default_value = (0.93, 0.93, 0.91, 1.0)
    _bg.inputs[1].default_value = 0.75
    nt.links.new(_bg.outputs[0], _out.inputs[0])
    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 3.0)), (size * 2.2, size * 2.2), 1.10, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.6, size * 1.4)), (size * 1.8, size * 1.2), 0.45, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.4, size * 0.6, size * 1.2)), (size * 1.4, size * 1.0), 0.30, ctr)
    ml.frame(sc, ctr, size, elev=0.92, side=0.62, front=-0.78, dist=2.20, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
