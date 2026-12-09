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
import bpy, os, sys, math, importlib.util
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

PL, PW, PT = 176.0 * MM, 122.0 * MM, 3.0 * MM
CUT = 18.0 * MM
STAND_H = 34.0 * MM
MOT_Y = 44.0 * MM
HOLE = 1.6 * MM


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.06, scale=900, detail=6.0, dist=0.0015):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = dist
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
    except KeyError:
        pass
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def init():
    # speckled cast acrylic: coarser noise at a real 0.4 mm bump so the sheen breaks
    # up across the plate instead of reading as flat card
    M["acryl"] = mk("ch_acryl", "#0b0b0d", 0.0, 0.42, 1.0, 260, detail=8.0, dist=0.00045)
    # a thin acrylic sheen on top of the texture, so the plate catches the card like plastic
    _ac = M["acryl"].node_tree.nodes["Principled BSDF"]
    for _k, _v in (("Coat Weight", 0.20), ("Coat Roughness", 0.22)):
        if _k in _ac.inputs:
            _ac.inputs[_k].default_value = _v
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


# SparkFun's stated overall 196 x 126 mm fixes the bounding box; the reference photo is in perspective
SCX = 126.0 / 570.0
SCY = 161.0 / 698.0   # plate length from the photo ratio (~1.28); 196 mm is the envelope with caster and mounts
OUTLINE = [(250,150),(590,150),(700,205),(738,790),(695,848),(215,848),(175,790),(168,205)]
# plate B (TOP deck: motor slots and hub pattern, as in the product shot) in reference px of shadow_plates_crop.png; centre (453,499)
B_C = (453, 499)
B_RECT = [((435,279),94,142)]
B_SLOT = [((314,440),57,90),((568,440),57,90),((359,659),14,40),((541,659),14,40),
          ((430,170),55,9),((215,368),55,8),((660,368),55,8),((218,511),55,8),((670,509),55,8),
          ((440,438),50,35)]
B_SLANT = [((232,192),55,9,-30),((630,192),55,9,30),((243,801),55,9,30),((670,801),55,9,-30),((430,826),55,9,0)]
B_HOLES = [(293,170),(368,170),(492,170),(566,170)] + \
    [(440+55*math.cos(k*math.pi/4), 438+55*math.sin(k*math.pi/4)) for k in range(8)]
# plate A (BOTTOM deck); centre (1090,505)
A_C = (1090, 505)
A_RECT = [((1062,410),207,105),((1100,720),240,184)]
A_SLOT = [((887,305),14,40),((1049,298),14,40),((1214,305),14,40),((1073,522),14,40),
          ((842,467),55,8),((853,613),55,8),((1010,174),50,9)]
A_SLANT = [((838,196),55,9,-30),((1238,194),55,9,30),((890,808),55,9,30),((1105,833),55,9,0)]
A_HOLES = [(1040,208)]


def px2m(p, c):
    return ((c[1] - p[1]) * SCY * MM, (p[0] - c[0]) * SCX * MM)   # (x forward, y sideways)


def plate(name, z0, c, rects, slots, slants, holes):
    import bmesh
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    vs = [bm.verts.new((*px2m(p, B_C), 0)) for p in OUTLINE]
    f = bm.faces.new(vs[::-1] if False else vs)
    bm.normal_update()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += PT
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob.location.z = z0
    ob.data.materials.append(M["acryl"])
    bpy.context.view_layer.objects.active = ob
    def cutter(loc, dx, dy, rot=0.0):
        x, y = px2m(loc, c)
        return cube("c", (dy * SCY * MM, dx * SCX * MM, PT * 4), (x, y, z0 + PT / 2), rot=(0, 0, math.radians(rot)))
    for loc, w, h in rects:
        cut(ob, cutter(loc, w, h))
    for loc, w, h in slots:
        cut(ob, cutter(loc, w, h))
    for loc, w, h, a in slants:
        cut(ob, cutter(loc, w, h, a))
    for p in holes:
        x, y = px2m(p, c)
        cut(ob, cyl("h", 1.8 * MM, PT * 4, (x, y, z0 + PT / 2), verts=24))
    md = ob.modifiers.new("b", 'BEVEL'); md.width = 0.35 * MM; md.segments = 1
    return ob


STAND_H = 30.0 * MM


def build():
    plate("plate_bottom", 0.0, A_C, A_RECT, A_SLOT, A_SLANT, A_HOLES)
    plate("plate_top", STAND_H + PT, B_C, B_RECT, B_SLOT, B_SLANT, B_HOLES)
    # side struts: upright acrylic plates between the decks with a hub-hole disc (8-hole ring + centre hole)
    PW_half = 126.0 / 2 * MM
    for sy in (-1, 1):
        for (xc, ln) in ((42.0, 26.0), (-18.0, 22.0)):
            yc = sy * (PW_half - 7.0 * MM)
            st = cube("strut", (ln * MM, PT, STAND_H + 2 * PT * 0.0), (xc * MM, yc, PT + STAND_H / 2), mat=M["acryl"], bevel=0.5 * MM)
            if xc > 0:
                hz = PT + STAND_H / 2
                for k in range(8):
                    ang = k * math.pi / 4
                    cut(st, cyl("sh", 1.3 * MM, PT * 4, (xc * MM + 8.0 * MM * math.cos(ang), yc, hz + 8.0 * MM * math.sin(ang)),
                                rot=(math.pi / 2, 0, 0), verts=20))
                cut(st, cyl("sc", 3.2 * MM, PT * 4, (xc * MM, yc, hz), rot=(math.pi / 2, 0, 0), verts=32))
            else:
                # motor clearance arc cut from the lower edge
                cut(st, cyl("arc", 7.0 * MM, PT * 4, (xc * MM, yc, PT), rot=(math.pi / 2, 0, 0), verts=48))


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
    _bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    _bg.inputs[1].default_value = float(os.environ.get('BGS', '1.0'))
    nt.links.new(_bg.outputs[0], _out.inputs[0])
    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 2.4)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.4, size * 1.0)), (size * 1.7, size * 1.0), 0.50, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.2, size * 0.5, size * 1.0)), (size * 1.3, size * 0.9), 0.32, ctr)
    ml.frame(sc, ctr, size,
             elev=float(os.environ.get('ELEV', 0.95)),
             side=float(os.environ.get('SIDE', 0.9)),
             front=float(os.environ.get('FRONT', 0.45)),
             dist=float(os.environ.get('DIST', 2.30)),
             lens=float(os.environ.get('LENS', 85)), fstop=16)
    if not os.environ.get("NOKEY"):
        bpy.ops.object.light_add(type='SUN', location=(0, 0, 1))
        k = bpy.context.object; k.data.energy = 2.2; k.data.angle = math.radians(8)
        k.rotation_euler = (math.radians(40), math.radians(-25), math.radians(-35))
    if not os.environ.get("NOFILL"):
        for sgn in (-1, 1):
            bpy.ops.object.light_add(type='AREA', location=(0.0, sgn * 0.30, 0.03))
            f = bpy.context.object; f.data.energy = 12; f.data.size = 0.25
            f.rotation_euler = (math.radians(-90 * sgn), 0, 0) if sgn else (0, 0, 0)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
