"""L298N HW-095 module, built from scratch at real dimensions.

The library asset was the wrong variant: oversized heatsink, two terminal blocks,
no chip in the silhouette. This builds the board in the reference photograph.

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
T = 1.6 * MM           # board thickness
TOP = T                # board top surface

M = {}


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
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0002
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def init():
    M["mask"] = mk("mask_red", "#8d111c", 0.0, 0.36, 0.14, 480)      # solder mask
    M["ink"] = mk("silk_ink", "#eceae4", 0.0, 0.52, 0.02, 900)
    M["black"] = mk("anodised_black", "#131316", 1.0, 0.52, 0.05, 900, 0.25)
    M["blue"] = mk("nylon_blue", "#0c3159", 0.0, 0.44, 0.09, 620)
    M["brass"] = mk("brass", "#b08033", 1.0, 0.24, 0.03, 1100)
    M["nickel"] = mk("nickel", "#a8a8a5", 1.0, 0.26, 0.04, 1200)
    M["epoxy"] = mk("epoxy_black", "#0b0b0e", 0.0, 0.34, 0.04, 900)
    M["tin"] = mk("solder_tin", "#b6b6b3", 1.0, 0.30, 0.06, 1400)
    M["tan"] = mk("ceramic_tan", "#8a6a4a", 0.0, 0.5, 0.05, 900)
    M["hole"] = mk("hole_dark", "#050505", 0.0, 0.7, 0.0)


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


def text(body, size_mm, loc, rot=(0, 0, 0), mat=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = body
    ob.data.size = size_mm * MM
    ob.data.extrude = 0.00002
    ob.data.align_x = 'CENTER'
    ob.data.align_y = 'CENTER'
    if mat:
        ob.data.materials.append(mat)
    return ob


def terminal(prefix, pins, cx, cy, along="y"):
    """KF301 style block: body, wire windows facing out, brass screw sunk in a well."""
    pitch, depth, h = 5.08 * MM, 8.0 * MM, 9.0 * MM
    length = pins * pitch
    sx, sy = (depth, length) if along == "y" else (length, depth)
    cube(prefix + "_body", (sx, sy, h), (cx, cy, TOP + h / 2), bevel=0.0005, mat=M["blue"])
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        if along == "y":
            wx, wy = cx + (sx / 2 - 0.0004) * (-1 if cx < 0 else 1), cy + off
            ws = (0.0012, 0.0036, 0.0034)
        else:
            wx, wy = cx + off, cy + (sy / 2 - 0.0004) * (-1 if cy < 0 else 1)
            ws = (0.0036, 0.0012, 0.0034)
        cube(prefix + "_win%d" % i, ws, (wx, wy, TOP + 0.0042), mat=M["hole"])
        # recessed well, brass head sitting below the body's top face, dark slot across it
        x, y = (cx, cy + off) if along == "y" else (cx + off, cy)
        cyl(prefix + "_well%d" % i, 0.0027, 0.0014, (x, y, TOP + h + 0.0005), verts=32, mat=M["hole"])
        cyl(prefix + "_head%d" % i, 0.0019, 0.0010, (x, y, TOP + h + 0.0008), verts=32, mat=M["brass"])
        cube(prefix + "_slot%d" % i, (0.0034, 0.0006, 0.0006), (x, y, TOP + h + 0.0013), mat=M["hole"])


def diode(prefix, x, y, rotz=0.0):
    """M7 / SMA: 4.3 x 2.6 x 2.2 mm black body with a silver band."""
    cube(prefix, (0.0043, 0.0026, 0.0022), (x, y, TOP + 0.0011), rot=(0, 0, rotz), bevel=0.0002, mat=M["epoxy"])
    cube(prefix + "_band", (0.0011, 0.0027, 0.0023),
         (x + 0.0017 * math.cos(rotz), y + 0.0017 * math.sin(rotz), TOP + 0.0011), rot=(0, 0, rotz), mat=M["nickel"])


def build():
    init()
    # --- board
    cube("PCB", (BOARD, BOARD, T), (0, 0, T / 2), bevel=0.0004, mat=M["mask"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("mh_%d%d" % (sx, sy), 0.0016, T + 0.0002, (sx * 0.0175, sy * 0.0175, T / 2), verts=32, mat=M["hole"])
            cyl("mh_ring_%d%d" % (sx, sy), 0.0024, 0.00012, (sx * 0.0175, sy * 0.0175, TOP + 0.00005), verts=32, mat=M["tin"])

    # --- heatsink: wide flat base plate with five thin folded fins and a central clamp screw
    hs_y0, hs_y1 = 0.007, 0.027
    cube("hs_base", (0.021, hs_y1 - hs_y0, 0.0020), (0.0, (hs_y0 + hs_y1) / 2, TOP + 0.0010), bevel=0.0003, mat=M["black"])
    for i in range(5):
        x = -0.0085 + i * 0.00425
        cube("hs_fin%d" % i, (0.0013, hs_y1 - hs_y0, 0.0135), (x, (hs_y0 + hs_y1) / 2, TOP + 0.0020 + 0.00675),
             bevel=0.0002, mat=M["black"])
    cyl("hs_screw", 0.0026, 0.0012, (0.0, (hs_y0 + hs_y1) / 2, TOP + 0.0020 + 0.0006), verts=32, mat=M["nickel"])
    cube("hs_screw_slot", (0.0042, 0.0007, 0.0006), (0.0, (hs_y0 + hs_y1) / 2, TOP + 0.0020 + 0.0011), mat=M["hole"])

    # --- L298N in a Multiwatt15 package, clamped to the front of the heatsink
    cube("chip_body", (0.019, 0.0042, 0.0140), (0.0, hs_y0 - 0.0022, TOP + 0.0072), bevel=0.0004, mat=M["epoxy"])
    cube("chip_tab", (0.016, 0.0010, 0.0110), (0.0, hs_y0 - 0.0006, TOP + 0.0074), bevel=0.0002, mat=M["tin"])
    for i in range(15):
        x = -0.0095 + i * (0.019 / 14)
        cube("chip_pin%d" % i, (0.0006, 0.0005, 0.0072), (x, hs_y0 - 0.0042, TOP + 0.0036), mat=M["tin"])
        cube("chip_foot%d" % i, (0.0006, 0.0020, 0.0004), (x, hs_y0 - 0.0052, TOP + 0.0002), mat=M["tin"])

    # --- two 220 uF electrolytics with sleeve print
    for i, (cx, cy) in enumerate(((-0.0075, -0.0035), (0.0065, -0.0115))):
        cyl("cap%d" % i, 0.0040, 0.0115, (cx, cy, TOP + 0.00575), verts=48, mat=M["epoxy"], bevel=0.0003)
        cyl("cap%d_top" % i, 0.0039, 0.0006, (cx, cy, TOP + 0.0118), verts=48, mat=M["nickel"])
        for k in range(3):
            text("220 35V VT" if k == 0 else ("220" if k == 1 else "35V"), 1.4,
                 (cx, cy - 0.00402, TOP + 0.0078 - k * 0.0024), rot=(math.pi / 2, 0, 0), mat=M["ink"])

    # --- four terminal blocks
    terminal("TB_L2", 2, -0.0170, 0.0105)
    terminal("TB_L3", 3, -0.0170, -0.0085)
    terminal("TB_R2", 2, 0.0170, 0.0105)
    terminal("TB_R3", 3, 0.0170, -0.0085)

    # --- eight M7 diodes flanking the heatsink, clear of the terminal blocks
    for i in range(4):
        y = 0.0180 - i * 0.0052
        diode("D_L%d" % i, -0.0110, y, rotz=math.pi / 2)
        diode("D_R%d" % i, 0.0110, y, rotz=math.pi / 2)

    # --- 6-pin programming header along the bottom edge
    for i in range(6):
        x = -0.00635 + i * 0.00254
        cube("hdr_pin%d" % i, (0.00064, 0.00064, 0.0032), (x, -0.0192, TOP + 0.0016), mat=M["tin"])
    cube("hdr_body", (0.0154, 0.0026, 0.0026), (0.0, -0.0192, TOP + 0.0013), bevel=0.0002, mat=M["epoxy"])

    # --- a few passives so the empty mask is not empty
    for i, (x, y) in enumerate(((-0.0100, -0.0165), (-0.0060, -0.0165), (0.0100, -0.0165),
                                (0.0135, -0.0015), (-0.0135, -0.0015), (0.0020, -0.0175))):
        cube("res%d" % i, (0.0016, 0.0008, 0.0005), (x, y, TOP + 0.00025), mat=M["tan"])
        cube("res%d_a" % i, (0.0003, 0.0008, 0.0005), (x - 0.0009, y, TOP + 0.00025), mat=M["tin"])
        cube("res%d_b" % i, (0.0003, 0.0008, 0.0005), (x + 0.0009, y, TOP + 0.00025), mat=M["tin"])

    # --- silkscreen, as real geometry: the labels in the photograph
    text("ENA ENB IN1 IN2 IN3 IN4", 1.15, (0.0, -0.0125, TOP + 0.00003), mat=M["ink"])
    text("HW-095", 1.7, (0.0150, 0.0018, TOP + 0.00003), mat=M["ink"])
    text("L298N", 1.8, (0.0, 0.0025, TOP + 0.00003), mat=M["ink"])
    text("+12V  GND  +5V", 1.3, (-0.0163, -0.0180, TOP + 0.00003), rot=(0, 0, math.pi / 2), mat=M["ink"])
    text("MOTOR A", 1.3, (-0.0163, 0.0185, TOP + 0.00003), rot=(0, 0, math.pi / 2), mat=M["ink"])
    text("MOTOR B", 1.3, (0.0163, 0.0185, TOP + 0.00003), rot=(0, 0, -math.pi / 2), mat=M["ink"])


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
    sc.view_settings.exposure = -0.7

    build()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)

    ml.setup_world(sc, 0.22)
    ml.ground(sc, ctr, size, mn.z - size * 0.003)
    ml.card(sc, "key",  ctr + Vector((-size*1.3, -size*1.7, size*1.9)), (size*1.3, size*0.9), 1.6, ctr)
    ml.card(sc, "fill", ctr + Vector(( size*2.0, -size*1.0, size*0.7)), (size*1.8, size*1.2), 0.55, ctr)
    ml.card(sc, "rim",  ctr + Vector(( size*0.7,  size*1.9, size*1.3)), (size*1.3, size*0.9), 0.8, ctr)
    ml.frame(sc, ctr, size, elev=1.35, side=0.30, front=-0.62, dist=3.0, lens=100, fstop=22)

    sc.render.filepath = OUT
    bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/l298n-hw095.blend")
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()
