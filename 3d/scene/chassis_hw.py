"""2WD acrylic chassis, built from the user's own photo of the car plus the maker's sheet.

References (saved in 3d/ref/chassis/):
  redbot.jpg          - the user's own car: black acrylic, two plates, clipped-corner
                        outline, standoffs, TT motors at the rear, ball caster at the front
  digit-parts sheet   - maker's page for this body set: ~4.2 mm machined acrylic plate,
                        overall length ~180 mm, height ~65 mm, M3 hardware, 65 mm tyres,
                        caster front, two DC 3-6 V gearmotors

Plate 176 x 122 x 4.2 mm, clipped corners 18 mm, 6 M3 standoffs at 34 mm, motor slots at
+/-44 mm, caster boss at the front centre.

  blender -b -P chassis_hw.py -- <out.png> <width> <samples>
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

PL, PW, PT = 176.0 * MM, 122.0 * MM, 4.2 * MM
CUT = 18.0 * MM
STAND_H = 34.0 * MM
MOT_Y = 44.0 * MM
HOLE = 1.6 * MM


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.06, scale=900):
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
    bp.inputs["Distance"].default_value = 0.0001
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def init():
    M["acryl"] = mk("ch_acryl", "#111113", 0.0, 0.30, 0.04, 1100)
    M["brass"] = mk("ch_stand", "#8d7a4e", 1.0, 0.38, 0.05, 1400)
    M["steel"] = mk("ch_steel", "#b9b9b6", 1.0, 0.30, 0.04, 1500)
    M["hole"] = mk("ch_hole", "#050506", 0.0, 0.9, 0.0, 900)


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


def plate(name, z0):
    ob = cube(name, (PL, PW, PT), (0, 0, z0 + PT / 2), bevel=0.5 * MM, mat=M["acryl"])
    # clipped corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = cube("cc", (CUT * 2, CUT * 2, PT * 4),
                     (sx * (PL / 2 - CUT / 2 + CUT * 0.5), sy * (PW / 2 - CUT / 2 + CUT * 0.5), z0),
                     rot=(0, 0, math.pi / 4))
            cut(ob, c)
    return ob


def build():
    bot = plate("plate_bottom", 0.0)
    top = plate("plate_top", STAND_H + PT)

    # standoffs (6) + their screws
    sx = PL / 2 - 16.0 * MM
    sy = PW / 2 - 14.0 * MM
    for x in (-sx, 0.0, sx):
        for y in (-sy, sy):
            cyl("stand%d_%d" % (int(x * 1e4), int(y * 1e4)), 3.2 * MM, STAND_H,
                (x, y, STAND_H / 2 + PT), verts=6, mat=M["brass"], bevel=0.3 * MM)
            cut(top, cyl("h%d_%d" % (int(x * 1e4), int(y * 1e4)), HOLE, PT * 3, (x, y, top.location.z), verts=24))
            cut(bot, cyl("hb%d_%d" % (int(x * 1e4), int(y * 1e4)), HOLE, PT * 3, (x, y, PT / 2), verts=24))

    # motor slots in the bottom plate
    for sy2 in (-MOT_Y, MOT_Y):
        slot = cube("slot%d" % int(sy2 * 1e4), (34.0 * MM, 11.0 * MM, PT * 4), (-18.0 * MM, sy2, PT / 2))
        cut(bot, slot)
        for dx in (-30.0 * MM, -6.0 * MM):
            cut(bot, cyl("mh%d%d" % (int(sy2 * 1e4), int(dx * 1e4)), HOLE, PT * 4,
                         (dx, sy2, PT / 2), verts=24))

    # caster boss at the front centre
    cyl("caster_boss", 9.0 * MM, 2.0 * MM, (PL / 2 - 26.0 * MM, 0, PT), verts=48, mat=M["steel"], bevel=0.4 * MM)
    for yy in (-6.5 * MM, 6.5 * MM):
        cut(bot, cyl("cb%d" % int(yy * 1e4), HOLE, PT * 4, (PL / 2 - 26.0 * MM, yy, PT / 2), verts=24))

    # mounting holes over the top deck (grid, as on the part)
    for x in (-60.0 * MM, -30.0 * MM, 0.0, 30.0 * MM, 60.0 * MM):
        for y in (-30.0 * MM, 0.0, 30.0 * MM):
            cut(top, cyl("th%d%d" % (int(x * 1e4), int(y * 1e4)), HOLE, PT * 4,
                         (x, y, top.location.z), verts=24))

    # motor brackets: acrylic L-plates holding the TT gearboxes
    for sy3 in (-MOT_Y, MOT_Y):
        cube("bracket%d" % int(sy3 * 1e4), (26.0 * MM, 3.0 * MM, 20.0 * MM),
             (-18.0 * MM, sy3 + (8.0 * MM if sy3 > 0 else -8.0 * MM), PT + 10.0 * MM),
             mat=M["acryl"], bevel=0.4 * MM)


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
    sc.view_settings.exposure = -0.35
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
    _bg.inputs[0].default_value = (0.93, 0.93, 0.91, 1.0)
    _bg.inputs[1].default_value = 0.90
    nt.links.new(_bg.outputs[0], _out.inputs[0])
    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 2.4)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.4, size * 1.0)), (size * 1.7, size * 1.0), 0.50, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.2, size * 0.5, size * 1.0)), (size * 1.3, size * 0.9), 0.32, ctr)
    ml.frame(sc, ctr, size, elev=0.62, side=-0.55, front=-0.80, dist=2.30, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
