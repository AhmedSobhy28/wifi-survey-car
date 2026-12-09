"""HC-SR04 ultrasonic module, built from scratch at real dimensions (45 x 20 x 15 mm).

Reference: /downloads/parts/src/hcsr04.jpg (CC0).
  blender -b -P hcsr04_hw.py -- <out.png> <width> <samples>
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
T = 1.6 * MM
TOP = T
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
        # roughness and colour break-up so nothing is perfectly uniform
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
    M["mask"] = mk("mask_red", "#660d13", 0.0, 0.50, 0.10, 520, var=0.10)
    M["ink"] = mk("silk_ink", "#e8e6df", 0.0, 0.55, 0.02, 900)
    M["black"] = mk("anodised_black", "#141417", 1.0, 0.55, 0.05, 950, 0.2, var=0.08)
    M["blue"] = mk("nylon_blue", "#0d3358", 0.0, 0.46, 0.08, 640, var=0.06)
    M["brass"] = mk("brass", "#a87a30", 1.0, 0.30, 0.03, 1100, var=0.12)
    M["nickel"] = mk("nickel", "#a4a4a1", 1.0, 0.28, 0.04, 1200, var=0.08)
    M["epoxy"] = mk("epoxy_black", "#050507", 0.0, 0.64, 0.02, 900)
    M["alu"] = mk("alu_matte", "#9c9c98", 1.0, 0.52, 0.04, 1100, var=0.10)
    M["tin"] = mk("solder_tin", "#b0b0ad", 1.0, 0.34, 0.07, 1500)
    M["tan"] = mk("ceramic_tan", "#8a6a4a", 0.0, 0.5, 0.05, 900)
    M["hole"] = mk("hole_dark", "#040404", 0.0, 0.75, 0.0)


def tame(mat, spec):
    try:
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Specular IOR Level"].default_value = spec
    except Exception:
        pass
    return mat


def cube(name, size, loc, rot=(0, 0, 0), bevel=0.0, mat=None, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = seg
        md.limit_method = 'ANGLE'
    if mat:
        ob.data.materials.append(mat)
    return ob


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=64, mat=None, bevel=0.0, fill='NGON'):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts, end_fill_type=fill)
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
    """Boolean difference, applied, cutter removed."""
    md = target.modifiers.new("cut", 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def text(body, size_mm, loc, rot=(0, 0, 0), mat=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = body
    ob.data.size = size_mm * MM
    ob.data.extrude = 0.000015
    ob.data.align_x = 'CENTER'
    ob.data.align_y = 'CENTER'
    if mat:
        ob.data.materials.append(mat)
    return ob


def can_mesh(name, r, h, loc, mat, segs=96):
    """Explicit closed cylinder: two rings plus triangle-fan caps, no primitives."""
    import bmesh, math
    verts = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        verts.append((r * math.cos(a), r * math.sin(a), -h / 2.0))
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        verts.append((r * math.cos(a), r * math.sin(a), h / 2.0))
    cb = len(verts); verts.append((0.0, 0.0, -h / 2.0))
    ct = len(verts); verts.append((0.0, 0.0, h / 2.0))
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((i, j, segs + j, segs + i))
        faces.append((cb, j, i))
        faces.append((ct, segs + i, segs + j))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    me.update()
    if mat:
        me.materials.append(mat)
    return ob


def fillet(name, r, d, loc, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=d, location=loc,
                                     major_segments=20, minor_segments=8)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    return ob


def terminal(prefix, pins, cx, cy):
    """KF301-style block, 8 x 9 mm per pin group, real holes cut with booleans."""
    pitch, depth, h = 5.08 * MM, 7.2 * MM, 7.2 * MM
    length = pins * pitch
    body = cube(prefix + "_body", (depth, length, h), (cx, cy, TOP + h / 2), bevel=0.0004, mat=M["blue"])
    outward = 1 if cx > 0 else -1
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        # screw well: real cylindrical hole from the top face, 4 mm deep
        w = cyl(prefix + "_cut%d" % i, 0.0019, 0.0042, (cx, cy + off, TOP + h - 0.0021), verts=32)
        cut(body, w)
        # wire window: real rectangular hole through the outward face
        win = cube(prefix + "_win%d" % i, (0.0090, 0.0034, 0.0034),
                   (cx + outward * 0.0028, cy + off, TOP + 0.0034))
        cut(body, win)
    # screw heads sit inside the wells, a slot across each
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        cyl(prefix + "_head%d" % i, 0.0016, 0.0018, (cx, cy + off, TOP + h - 0.0026), verts=32, mat=M["brass"])
        cube(prefix + "_slot%d" % i, (0.0028, 0.0006, 0.0008), (cx, cy + off, TOP + h - 0.0018), mat=M["hole"])
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        cube(prefix + "_winfill%d" % i, (0.0012, 0.0032, 0.0032),
             (cx + outward * 0.0016, cy + off, TOP + 0.0034), mat=M["hole"])
    # the wire clamp inside the window
    cube(prefix + "_clamp%d" % 0, (0.0020, length * 0.8, 0.0022),
         (cx - outward * 0.0005, cy, TOP + 0.0038), mat=M["nickel"])


def diode(prefix, x, y, rotz=0.0):
    cube(prefix, (0.0052, 0.0030, 0.0026), (x, y, TOP + 0.0013), rot=(0, 0, rotz), bevel=0.0002, mat=M["epoxy"])
    cube(prefix + "_band", (0.0014, 0.0031, 0.0027),
         (x + 0.0019 * math.cos(rotz), y + 0.0019 * math.sin(rotz), TOP + 0.0013), rot=(0, 0, rotz), mat=M["tin"])
    cube(prefix + "_lead", (0.0014, 0.0020, 0.0005),
         (x - 0.0030 * math.cos(rotz), y - 0.0030 * math.sin(rotz), TOP + 0.00025), rot=(0, 0, rotz), mat=M["tin"])



def build():
    init()
    tame(M["epoxy"], 0.25)
    M["mesh"] = mk("mesh_black", "#040404", 0.0, 0.86, 1.00, 2600)
    _mb = M["mesh"].node_tree.nodes["Principled BSDF"]
    if "Specular IOR Level" in _mb.inputs:
        _mb.inputs["Specular IOR Level"].default_value = 0.06
    M["mask"] = mk("mask_blue", "#12406e", 0.0, 0.42, 0.08, 620, var=0.10)
    M["can"] = mk("turned_alu", "#d9d9d6", 1.0, 0.11, 0.03, 1600, var=0.05)
    M["face"] = mk("mesh_face", "#2b2b2a", 0.55, 0.62, 0.02, 1800)
    # ---------------- PCB 45 x 20 x 1.6
    pcb = cube("pcb", (0.045, 0.020, T), (0.0, 0.0, T / 2), bevel=0.0004, mat=M["mask"])
    # ---------------- two transducers, 16 mm cans, 12 mm tall
    for i, cx in enumerate((-0.0110, 0.0110)):
        can_mesh("tr%d_can" % i, 0.0082, 0.0124, (cx, 0.0010, TOP + 0.0062), M["can"])
        # the face of a real transducer is a dark mesh behind a bright rim: without that
        # contrast the can reads as a white dome
        cyl("tr%d_mesh" % i, 0.0072, 0.0006, (cx, 0.0010, TOP + 0.0116), verts=96, mat=M["face"])
        cyl("tr%d_groove1" % i, 0.0052, 0.0005, (cx, 0.0010, TOP + 0.0119), verts=96, mat=M["face"])
        cyl("tr%d_groove2" % i, 0.0030, 0.0005, (cx, 0.0010, TOP + 0.0121), verts=96, mat=M["face"])
        fillet("tr%d_rim" % i, 0.0079, 0.00045, (cx, 0.0010, TOP + 0.0123), M["can"])
    # ---------------- corner mounting holes
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = cyl("mhole%d%d" % (sx > 0, sy > 0), 1.1 * MM, 6.0 * MM,
                    (sx * 20.5 * MM, sy * 8.0 * MM, TOP), verts=32, mat=M["hole"])
            cut(pcb, h)

    # ---------------- 4-pin header on the near edge
    for i in range(4):
        x = -0.00381 + i * 0.00254
        cube("pin%d" % i, (0.00064, 0.00064, 0.0110), (x, -0.0072, TOP - 0.0030), mat=M["tin"])
        cube("pad%d" % i, (0.0018, 0.0018, 0.0004), (x, -0.0072, TOP + 0.0002), mat=M["tin"])
    cube("hdr_body", (0.0112, 0.0026, 0.0024), (0.0, -0.0072, TOP + 0.0012), bevel=0.0002, mat=M["epoxy"])
    # ---------------- crystal and the small IC
    cube("xtal", (0.0045, 0.0020, 0.0016), (0.0, 0.0032, TOP + 0.0008), bevel=0.0003, mat=M["alu"])
    cube("ic", (0.0042, 0.0042, 0.0010), (0.0, -0.0022, TOP + 0.0005), bevel=0.0002, mat=M["epoxy"])
    # ---------------- silkscreen
    text("HC-SR04", 1.6, (0.0, 0.0084, TOP + 0.00002), mat=M["ink"])
    text("T", 2.2, (-0.0195, 0.0006, TOP + 0.00002), mat=M["ink"])
    text("R", 2.2, (0.0195, -0.0020, TOP + 0.00002), mat=M["ink"])
    text("VCC GND", 1.0, (-0.0020, -0.0042, TOP + 0.00002), mat=M["ink"])
    text("trig echo", 1.0, (0.0070, -0.0042, TOP + 0.00002), mat=M["ink"])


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
    sc.view_settings.exposure = -0.70

    build()
    # recalc normals outward on the transducer cylinders (suspected inverted faces)
    import bmesh
    for nm in ("tr0_can", "tr1_can", "tr0_mesh", "tr1_mesh", "tr0_rim", "tr1_rim"):
        ob = bpy.data.objects.get(nm)
        if not ob:
            continue
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data); bm.free()
        ob.data.update()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)
    ml.setup_world(sc, 0.60)
    # replace the Nishita sky with a plain even studio world: the reference is a white sweep
    w = sc.world
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD':
            nt.nodes.remove(n)
    _out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    _bg = nt.nodes.new("ShaderNodeBackground")
    _bg.inputs[0].default_value = (0.92, 0.92, 0.90, 1.0)
    _bg.inputs[1].default_value = 0.85
    nt.links.new(_bg.outputs[0], _out.inputs[0])
    ml.ground(sc, ctr, size, mn.z - size * 0.02)
    ml.card(sc, "top",   ctr + Vector(( 0.0,       0.0,       size*3.0)), (size*1.0, size*1.0), 1.60, ctr)
    ml.card(sc, "front", ctr + Vector(( 0.0,      -size*2.6,  size*1.4)), (size*1.8, size*1.2), 0.45, ctr)
    ml.card(sc, "side",  ctr + Vector(( size*2.4,  size*0.6,  size*1.2)), (size*1.4, size*1.0), 0.30, ctr)
    ml.card(sc, "fill2", ctr + Vector((-size*1.6,  size*0.2,  size*3.4)), (size*1.8, size*1.8), 0.90, ctr)
    # white bounce card under the board: the gap between the cans needs fill from below
    ml.card(sc, "bounce", ctr + Vector((0.0, -size*0.2, -size*1.1)), (size*1.6, size*1.6), 1.20, ctr)
    ml.frame(sc, ctr, size, elev=0.42, side=0.55, front=-0.75, dist=2.60, lens=85, fstop=16)

    sc.render.filepath = OUT
    bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/hcsr04.blend")
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
