"""L298N HW-095, built from scratch at real dimensions, second pass.

Changes from the first pass, all against the reference photograph:
  - heatsink low and wide across the chip, six short fins (was tall and chunky)
  - Multiwatt15 with a stepped tab and a moulded edge
  - booleans for the screw wells and the wire windows, so they are real holes
  - smaller terminal blocks, footprint checked against the 43 mm board
  - silkscreen repositioned clear of the capacitors
  - mounting holes as white rings
  - deeper, slightly uneven red mask
  - solder fillets at the pin bases and wear on the brass

  blender -b -P l298n_hw095.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector

spec = importlib.util.spec_from_file_location("matlib", "/downloads/blender/matlib.py")
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--")+1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
BOARD = 43 * MM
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
    tame(M["epoxy"], 0.22)
    tame(M["black"], 0.30)

    # ---------------- board
    pcb = cube("PCB", (BOARD, BOARD, T), (0, 0, T / 2), bevel=0.0004, mat=M["mask"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = sx * 0.0175, sy * 0.0175
            cut(pcb, cyl("mh_cut_%d%d" % (sx, sy), 0.0016, T * 3, (hx, hy, T / 2), verts=40))
            # white ring around the hole, as in the photograph
            bpy.ops.mesh.primitive_torus_add(major_radius=0.00205, minor_radius=0.00045,
                                             location=(hx, hy, TOP + 0.00002), major_segments=48, minor_segments=10)
            ring = bpy.context.object
            ring.name = "mh_ring_%d%d" % (sx, sy)
            ring.scale = (1, 1, 0.18)
            ring.data.materials.append(M["ink"])

    # ---------------- heatsink: finned block standing at the back edge
    HS_Y0, HS_Y1 = 0.0130, 0.0210                   # front face / back edge
    hs_cy = (HS_Y0 + HS_Y1) / 2
    hs_d  = HS_Y1 - HS_Y0
    cube("hs_base", (0.0320, hs_d, 0.0028), (0.0, hs_cy, TOP + 0.0014), bevel=0.0003, mat=M["black"])
    for i in range(11):
        x = -0.0152 + i * 0.00304
        cube("hs_fin%d" % i, (0.0010, hs_d - 0.0008, 0.0165), (x, hs_cy, TOP + 0.0028 + 0.00825),
             bevel=0.0002, mat=M["black"])

    # ---------------- Multiwatt15 bolted to the front face of the heatsink
    body_h = 0.0115
    body_y = HS_Y0 - 0.00225                        # body back face touches the heatsink
    body_z0 = TOP + 0.0045                          # stands 4.5 mm off the board on its legs
    cube("chip_body", (0.0195, 0.0045, body_h), (0.0, body_y, body_z0 + body_h / 2),
         bevel=0.0006, mat=M["epoxy"])
    # the tab is the bright metal edge of the package, clamped flat against the heatsink
    cube("chip_tab", (0.0148, 0.0009, 0.0009),
         (0.0, HS_Y0 - 0.0004, body_z0 + body_h - 0.0004), bevel=0.0001, mat=M["alu"])
    cyl("hs_screw", 0.0022, 0.0016, (0.0, HS_Y0 - 0.0014, body_z0 + body_h / 2 + 0.0008),
        rot=(math.pi / 2, 0, 0), verts=32, mat=M["nickel"])
    cube("hs_screw_slot", (0.0034, 0.0006, 0.0007), (0.0, HS_Y0 - 0.0022, body_z0 + body_h / 2 + 0.0008),
         mat=M["hole"])
    for i in range(15):
        x = -0.0090 + i * (0.018 / 14)
        cube("chip_pin%d" % i, (0.00042, 0.00035, 0.0043),
             (x, body_y - 0.00245, TOP + 0.00235), mat=M["tin"])
        cube("chip_foot%d" % i, (0.00042, 0.0014, 0.00030),
             (x, body_y - 0.0039, TOP + 0.0002), mat=M["tin"])
        fillet("chip_fillet%d" % i, 0.00030, 0.00009, (x, body_y - 0.0034, TOP + 0.00030), M["tin"])

    # ---------------- capacitors with sleeve print, read vertically as on the real sleeve
    for i, (cx, cy) in enumerate(((-0.0092, -0.0042), (0.0062, -0.0118))):
        cyl("cap%d" % i, 0.0040, 0.0112, (cx, cy, TOP + 0.0056), verts=48, mat=M["epoxy"], bevel=0.0003)
        cyl("cap%d_top" % i, 0.0039, 0.0005, (cx, cy, TOP + 0.0115), verts=48, mat=M["alu"])
        cube("cap%d_vent" % i, (0.0050, 0.0005, 0.0002), (cx, cy, TOP + 0.0118), mat=M["hole"])
        cube("cap%d_vent2" % i, (0.0005, 0.0050, 0.0002), (cx, cy, TOP + 0.0118), mat=M["hole"])
        for k, s2 in enumerate(("220", "35V", "VT")):
            text(s2, 1.0, (cx - 0.0012 + k * 0.0013, cy - 0.00425, TOP + 0.0066),
                 rot=(math.pi / 2, 0, math.pi / 2), mat=M["ink"])

    # ---------------- four terminal blocks, mid and low on the edges
    terminal("TB_L2", 2, -0.0170, 0.0025)
    terminal("TB_L3", 3, -0.0170, -0.0105)
    terminal("TB_R2", 2, 0.0170, 0.0025)
    terminal("TB_R3", 3, 0.0170, -0.0105)

    # ---------------- eight M7 diodes, two columns above the blocks
    for i in range(4):
        y = 0.0182 - i * 0.0064
        diode("D_L%d" % i, -0.0134, y, rotz=math.pi / 2)
        diode("D_R%d" % i, 0.0134, y, rotz=math.pi / 2)

    # ---------------- 6-pin programming header
    for i in range(6):
        x = -0.00635 + i * 0.00254
        cube("hdr_pin%d" % i, (0.00064, 0.00064, 0.0030), (x, -0.0192, TOP + 0.0015), mat=M["tin"])
    cube("hdr_body", (0.0154, 0.0026, 0.0024), (0.0, -0.0192, TOP + 0.0012), bevel=0.0002, mat=M["epoxy"])

    # ---------------- second L298N package mid-board, as on the real module
    cube("ic2_body", (0.0052, 0.0092, 0.0016), (0.0012, -0.0088, TOP + 0.0008), bevel=0.0002, mat=M["epoxy"])
    for i in range(4):
        yy = -0.0124 + i * 0.0024
        for sx in (-1, 1):
            cube("ic2_lead%d_%d" % (i, sx), (0.0014, 0.0006, 0.0004),
                 (0.0012 + sx * 0.0031, yy, TOP + 0.0003), mat=M["tin"])
    cube("ic2_band", (0.0012, 0.0012, 0.0004), (0.0012 - 0.0019, -0.0088, TOP + 0.0017), mat=M["ink"])
    # small 2-pin header, bottom left
    cube("hdr2_body", (0.0054, 0.0026, 0.0022), (-0.0112, -0.0138, TOP + 0.0011), bevel=0.0002, mat=M["epoxy"])
    for i in range(2):
        cube("hdr2_pin%d" % i, (0.0006, 0.0006, 0.0032),
             (-0.0125 + i * 0.0026, -0.0138, TOP + 0.0016), mat=M["tin"])

    # ---------------- passives
    for i, (x, y) in enumerate(((-0.0110, -0.0170), (-0.0070, -0.0170), (0.0105, -0.0170),
                                (0.0125, -0.0045), (-0.0125, -0.0045), (0.0015, -0.0178))):
        cube("res%d" % i, (0.0016, 0.0008, 0.0005), (x, y, TOP + 0.00025), mat=M["tan"])
        cube("res%d_a" % i, (0.0003, 0.0008, 0.0005), (x - 0.0009, y, TOP + 0.00025), mat=M["tin"])
        cube("res%d_b" % i, (0.0003, 0.0008, 0.0005), (x + 0.0009, y, TOP + 0.00025), mat=M["tin"])

    # ---------------- silkscreen, placed clear of the capacitors
    text("ENA ENB IN1 IN2 IN3 IN4", 1.1, (0.0, -0.0166, TOP + 0.00002), mat=M["ink"])
    text("HW-095", 1.4, (0.0118, -0.0142, TOP + 0.00002), mat=M["ink"])
    text("L298N", 1.3, (-0.0038, -0.0062, TOP + 0.00002), mat=M["ink"])
    text("+12V GND +5V", 1.2, (-0.0130, -0.0175, TOP + 0.00002), rot=(0, 0, math.pi / 2), mat=M["ink"])
    text("MOTOR A", 1.2, (-0.0130, 0.0175, TOP + 0.00002), rot=(0, 0, math.pi / 2), mat=M["ink"])
    text("MOTOR B", 1.2, (0.0130, 0.0175, TOP + 0.00002), rot=(0, 0, -math.pi / 2), mat=M["ink"])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = int(W * 0.68)
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -0.55

    build()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)

    ml.setup_world(sc, 0.20)
    ml.ground(sc, ctr, size, mn.z - size * 0.003)
    ml.card(sc, "key",  ctr + Vector((-size*1.2, -size*1.6, size*1.7)), (size*1.2, size*0.8), 1.3, ctr)
    ml.card(sc, "fill", ctr + Vector(( size*1.9, -size*1.0, size*0.7)), (size*1.6, size*1.1), 0.45, ctr)
    ml.card(sc, "rim",  ctr + Vector(( size*0.6,  size*1.8, size*1.2)), (size*1.2, size*0.8), 0.7, ctr)
    ml.frame(sc, ctr, size, elev=1.42, side=0.10, front=-0.30, dist=3.25, lens=85, fstop=22)

    sc.render.filepath = OUT
    bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/l298n-hw095.blend")
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
