"""Four 20 cm male-to-female jumper wires, the part the page had as a grey box.

  Four leads, 200 mm along the insulation, muted rainbow (red, orange, yellow, green), a
  black 1-pin housing at each end with the metal pin showing, and a natural slack bend in
  the bundle so they do not read as sticks. The extra length over the straight run is taken
  up by the arch and the lateral sway, not by a coil, so four of them read at a glance on
  the page's turntable.

  Dimensions: 1.1 mm insulation (24 AWG lead), 2.54 mm pitch housing 2.5 x 1.4 x 6.0 mm,
  pin 0.64 mm square.

  blender -b -P jumper_hw.py -- <out.png> <width> <samples>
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

a = sys.argv[sys.argv.index("--") + 1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
M = {}

CHORD = 175.0
TARGET_LEN = 200.0
WIRE_R = 0.55
SPACING = 2.6


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.04, scale=1200):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00008
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def init():
    M["red"] = mk("jw_red", "#6f2c28", 0.0, 0.36)
    M["orange"] = mk("jw_orange", "#85501f", 0.0, 0.36)
    M["yellow"] = mk("jw_yellow", "#7d7029", 0.0, 0.36)
    M["green"] = mk("jw_green", "#2d5136", 0.0, 0.36)
    M["housing"] = mk("jw_housing", "#121214", 0.0, 0.52)
    M["tin"] = mk("jw_tin", "#c2c2be", 1.0, 0.30)


def cube(name, dims, loc, rot=(0, 0, 0), bevel=0.0, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = dims
    if bevel:
        md = ob.modifiers.new("bev", 'BEVEL'); md.width = bevel; md.segments = 3
    if mat:
        ob.data.materials.append(mat)
    return ob


RISE = 12.0          # mm the lead lifts off the plane at its middle


def path_points(sway, phase, xoff=0.0):
    """Mostly flat, like a lead laid down: a lateral S-bend carries the slack, with a small
    lift at the middle so it is not a stick. The four leads stay a bundle, not a bow."""
    pts = []
    n = 48
    for k in range(n + 1):
        t = k / n
        x = xoff - CHORD / 2 + t * CHORD
        z = RISE * math.sin(math.pi * t) - 0.8 * math.sin(2 * math.pi * t + phase)
        y = sway * math.sin(2 * math.pi * t + phase) + SPACING * phase / math.pi
        pts.append((x, y, z))
    return pts


def poly_len(pts):
    return sum((Vector(b) - Vector(a)).length for a, b in zip(pts, pts[1:]))


def solve_sway(phase, xoff):
    """Bisect the lateral swing until the lead measures 200 mm."""
    lo, hi = 0.0, 90.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if poly_len(path_points(mid, phase, xoff)) < TARGET_LEN:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def lead(name, sway, phase, xoff, mat):
    pts = path_points(sway, phase, xoff)
    cu = bpy.data.curves.new(name, type='CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = WIRE_R * MM
    cu.bevel_resolution = 3
    cu.resolution_u = 3
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        sp.points[i].co = (x * MM, y * MM, z * MM, 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.object
    ob.name = name
    return ob, pts


def build():
    objs = []
    specs = (("red", M["red"], 0.0), ("orange", M["orange"], 0.35),
             ("yellow", M["yellow"], 0.70), ("green", M["green"], 1.05))
    for i, (tag, mat, phase) in enumerate(specs):
        xoff = (i - 1.5) * 4.0
        sway = solve_sway(phase, xoff)
        print("LEAD", tag, "len_mm", round(poly_len(path_points(sway, phase, xoff)), 1),
              "sway_mm", round(sway, 1))
        ob, pts = lead("jw_%s" % tag, sway, phase, xoff, mat)
        objs.append(ob)
        for end, sign in (("a", -1.0), ("b", 1.0)):
            p = Vector(pts[0] if sign < 0 else pts[-1])
            q = Vector(pts[1] if sign < 0 else pts[-2])
            d = (p - q).normalized()
            ang = math.atan2(d.y, d.x)
            c = p + d * 2.4
            objs.append(cube("jw_%s_hous%s" % (tag, end), (6.0 * MM, 2.5 * MM, 1.4 * MM),
                             (c.x * MM, c.y * MM, c.z * MM), rot=(0, 0, ang), bevel=0.22 * MM,
                             mat=M["housing"]))
            pc = p + d * 5.4
            objs.append(cube("jw_%s_pin%s" % (tag, end), (5.0 * MM, 0.64 * MM, 0.64 * MM),
                             (pc.x * MM, pc.y * MM, pc.z * MM), rot=(0, 0, ang), mat=M["tin"]))
    return objs


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W; sc.render.resolution_y = int(W * 0.8)
    sc.view_settings.view_transform = 'Standard'
    init()
    objs = build()
    bpy.context.view_layer.update()
    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2; size = max(mx - mn)
    ml.setup_world(sc, 1.25)
    ml.card(sc, "top", ctr + Vector((0, 0, size * 2.4)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0, -size * 2.4, size * 1.0)), (size * 1.7, size * 1.0), 0.50, ctr)
    ml.frame(sc, ctr, size, elev=0.55, side=-0.55, front=-0.85, dist=2.4, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
